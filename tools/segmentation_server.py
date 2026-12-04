#!/usr/bin/env python3
"""Local-only web server for the handwriting glyph segmentation workbench."""
from __future__ import annotations
import argparse, errno, json, mimetypes, os, sys, tempfile, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(Path(__file__).resolve().parent))
from glyph_annotations import DEFAULT_CAPTURE, DEFAULT_SIDECAR, load_capture_index, new_annotation_document, normalise_for_save, parse_stroke_points, sha256_file, validate_document
from glyph_proposals import propose_sample_annotations

class Handler(BaseHTTPRequestHandler):
    server_version="HandwritingWorkbench/1.0"
    @property
    def app(self): return self.server
    def log_message(self,fmt,*args): print(f"[{self.log_date_time_string()}] {fmt % args}")
    def send_json(self,status,payload):
        body=json.dumps(payload,ensure_ascii=False,separators=(",",":")).encode()
        self.send_response(status);self.send_header("Content-Type","application/json; charset=utf-8");self.send_header("Content-Length",str(len(body)));self.send_header("Cache-Control","no-store");self.end_headers();self.wfile.write(body)
    def read_json(self):
        try: length=int(self.headers.get("Content-Length","0"))
        except ValueError: raise ValueError("invalid Content-Length")
        if length<=0 or length>20*1024*1024: raise ValueError("request body must be between 1 byte and 20 MB")
        try: return json.loads(self.rfile.read(length).decode())
        except (UnicodeDecodeError,json.JSONDecodeError) as e: raise ValueError(f"invalid JSON: {e}")
    def do_GET(self):
        path=urlparse(self.path).path
        if path=="/api/bootstrap": self.bootstrap()
        elif path.startswith("/api/sample/"): self.sample(unquote(path.removeprefix("/api/sample/")))
        elif path in {"/","/index.html"}: self.static(self.app.review_html_path)
        elif path=="/advanced": self.static(self.app.html_path)
        else: self.send_json(404,{"error":"not found"})
    def do_POST(self):
        try: body=self.read_json()
        except ValueError as e: self.send_json(400,{"ok":False,"errors":[str(e)]});return
        path=urlparse(self.path).path
        if path=="/api/validate":
            errors=validate_document(body,self.app.capture_path)
            self.send_json(200 if not errors else 422,{"ok":not errors,"errors":errors,"annotation_count":len(body.get("annotations",[])) if isinstance(body,dict) and isinstance(body.get("annotations"),list) else None})
        elif path=="/api/save": self.save(body)
        elif path=="/api/propose": self.propose(body)
        else: self.send_json(404,{"error":"not found"})
    def sidecar(self):
        if not self.app.sidecar_path.exists(): return new_annotation_document(self.app.capture_path)
        doc=json.loads(self.app.sidecar_path.read_text(encoding="utf-8"))
        errors=validate_document(doc,self.app.capture_path)
        if errors: raise RuntimeError("existing annotation sidecar is invalid: "+"; ".join(errors[:5]))
        return doc
    def bootstrap(self):
        summaries=[]
        for sample in self.app.capture["samples"]:
            counts=self.app.sample_index[sample["id"]]["stroke_point_counts"]
            summaries.append({"id":sample["id"],"prompt":sample.get("prompt",""),"pass":sample.get("pass",1),"order":sample.get("order",0),"n_strokes":len(counts),"n_points":sum(counts),"point_counts":counts})
        try: doc=self.sidecar()
        except Exception as e: self.send_json(500,{"error":str(e)});return
        self.send_json(200,{"source":{"capture_file":self.app.capture_path.name,"sha256":self.app.capture_hash,"exported_at":self.app.capture.get("exportedAt"),"sample_count":len(summaries),"total_strokes":sum(x["n_strokes"] for x in summaries),"total_points":sum(x["n_points"] for x in summaries)},"samples":summaries,"document":doc})
    def sample(self,sid):
        source=self.app.samples_by_id.get(sid)
        if source is None: self.send_json(404,{"error":f"sample {sid!r} not found"});return
        try: strokes=[parse_stroke_points(x) for x in source["strokes"]]
        except Exception as e: self.send_json(500,{"error":f"cannot decode sample: {e}"});return
        self.send_json(200,{"id":sid,"prompt":source.get("prompt",""),"pass":source.get("pass",1),"order":source.get("order",0),"strokes":strokes})
    def propose(self,body):
        if not isinstance(body,dict) or not isinstance(body.get("document"),dict): self.send_json(400,{"ok":False,"errors":["request must contain a document object"]});return
        sid=body.get("sample_id")
        if not isinstance(sid,str) or sid not in self.app.samples_by_id: self.send_json(404,{"ok":False,"errors":["sample_id does not exist in source capture"]});return
        errors=validate_document(body["document"],self.app.capture_path)
        if errors: self.send_json(422,{"ok":False,"errors":errors});return
        annotations,stats=propose_sample_annotations(self.app.samples_by_id[sid],existing_annotations=body["document"].get("annotations",[]))
        self.send_json(200,{"ok":True,"annotations":annotations,"stats":stats})
    def save(self,body):
        if not isinstance(body,dict) or not isinstance(body.get("document"),dict): self.send_json(400,{"ok":False,"errors":["request must contain a document object"]});return
        try: current=self.sidecar()
        except Exception as e: self.send_json(500,{"ok":False,"errors":[str(e)]});return
        expected=body.get("expected_revision");revision=current.get("revision",0)
        if expected!=revision: self.send_json(409,{"ok":False,"conflict":True,"current_revision":revision,"errors":["annotation file changed since loaded; export local edits before reloading"]});return
        errors=validate_document(body["document"],self.app.capture_path)
        if errors: self.send_json(422,{"ok":False,"errors":errors});return
        saved=normalise_for_save(body["document"],revision+1);path=self.app.sidecar_path;path.parent.mkdir(parents=True,exist_ok=True)
        fd,tmp=tempfile.mkstemp(prefix=path.name+".",suffix=".tmp",dir=path.parent)
        try:
            with os.fdopen(fd,"w",encoding="utf-8",newline="\n") as out:
                json.dump(saved,out,ensure_ascii=False,indent=2);out.write("\n");out.flush();os.fsync(out.fileno())
            os.replace(tmp,path)
        except Exception:
            try: os.unlink(tmp)
            except OSError: pass
            raise
        self.send_json(200,{"ok":True,"revision":saved["revision"],"updated_at":saved["updated_at"]})
    def static(self,path):
        if not path.is_file(): self.send_json(500,{"error":f"UI missing: {path}"});return
        body=path.read_bytes();kind=mimetypes.guess_type(path.name)[0] or "text/html"
        self.send_response(200);self.send_header("Content-Type",kind+"; charset=utf-8");self.send_header("Content-Length",str(len(body)));self.send_header("Cache-Control","no-cache");self.end_headers();self.wfile.write(body)

class Server(ThreadingHTTPServer):
    daemon_threads=True
    def __init__(self,address,handler,capture,sidecar,html):
        self.capture_path=capture;self.sidecar_path=sidecar;self.html_path=html;self.review_html_path=ROOT/"tools/phase2_review.html"
        self.capture,self.sample_index=load_capture_index(capture);self.samples_by_id={s["id"]:s for s in self.capture["samples"]};self.capture_hash=sha256_file(capture)
        super().__init__(address,handler)

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("--capture",type=Path,default=ROOT/DEFAULT_CAPTURE);parser.add_argument("--annotations",type=Path,default=ROOT/DEFAULT_SIDECAR);parser.add_argument("--host",default="127.0.0.1");parser.add_argument("--port",type=int,default=8765);parser.add_argument("--no-browser",action="store_true");args=parser.parse_args()
    capture=args.capture.resolve()
    if not capture.is_file(): parser.error(f"capture file does not exist: {capture}")
    if args.host not in {"127.0.0.1","localhost","::1"}: parser.error("the workbench may only bind to loopback addresses")
    try:
        server=Server((args.host,args.port),Handler,capture,args.annotations.resolve(),ROOT/"tools/glyph_workbench.html")
    except OSError as exc:
        if exc.errno != errno.EADDRINUSE or args.port != 8765:
            raise
        server=None
        for candidate in range(8766,8786):
            try:
                server=Server((args.host,candidate),Handler,capture,args.annotations.resolve(),ROOT/"tools/glyph_workbench.html")
                print(f"Port 8765 is already in use; using {candidate} instead.",flush=True)
                break
            except OSError as retry:
                if retry.errno != errno.EADDRINUSE: raise
        if server is None: raise RuntimeError("Ports 8765–8785 are all in use. Stop an old server or choose --port.")
    url=f"http://127.0.0.1:{server.server_address[1]}/"
    print("Personal Handwriting Quick Review",flush=True);print(f"Capture: {capture}",flush=True);print(f"Annotations: {args.annotations.resolve()}",flush=True);print(f"Source SHA-256: {server.capture_hash}",flush=True);print(f"Samples: {len(server.samples_by_id)}",flush=True);print(f"Open: {url}",flush=True);print(f"Advanced editor (optional): {url}advanced",flush=True)
    if not args.no_browser: webbrowser.open(url)
    try: server.serve_forever()
    except KeyboardInterrupt: print("\nStopping workbench.")
    finally: server.server_close()
    return 0
if __name__=="__main__": raise SystemExit(main())
