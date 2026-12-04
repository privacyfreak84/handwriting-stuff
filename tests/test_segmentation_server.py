import json,re,threading,unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.error import HTTPError
from urllib.request import Request,urlopen
from tools.glyph_annotations import new_annotation_document
from tools.segmentation_server import Handler,Server
ROOT=Path(__file__).parents[1];SOURCE=ROOT/'data/raw/handwriting-capture-2026-12-04-13-35.json';HTML=ROOT/'tools/glyph_workbench.html'
@unittest.skipUnless(SOURCE.exists(),'source capture not present')
class ServerTests(unittest.TestCase):
 def setUp(self):
  self.tmp=TemporaryDirectory();self.sidecar=Path(self.tmp.name)/'annotations.json';self.server=Server(('127.0.0.1',0),Handler,SOURCE,self.sidecar,HTML);self.thread=threading.Thread(target=self.server.serve_forever,daemon=True);self.thread.start();self.base=f'http://127.0.0.1:{self.server.server_address[1]}'
 def tearDown(self):self.server.shutdown();self.server.server_close();self.thread.join(timeout=2);self.tmp.cleanup()
 def req(self,path,payload=None):
  data=None if payload is None else json.dumps(payload).encode();req=Request(self.base+path,data=data,headers={'Content-Type':'application/json'})
  with urlopen(req) as r:return r.status,json.loads(r.read().decode())
 def test_bootstrap_and_sample_points(self):
  _,boot=self.req('/api/bootstrap');self.assertEqual(boot['source']['sample_count'],159);sid=boot['samples'][0]['id'];_,sample=self.req('/api/sample/'+sid);self.assertEqual(len(sample['strokes'][0][0]),6)
 def test_simple_review_is_default_and_advanced_editor_is_optional(self):
  with urlopen(self.base+'/') as response:html=response.read().decode('utf-8')
  self.assertIn('Looks right',html);self.assertIn('Needs fixing',html);self.assertNotIn('Glyph annotation',html)
  ids=set(re.findall(r'\bid="([A-Za-z][A-Za-z0-9_-]*)"',html));refs=set(re.findall(r"\$\('([^']+)'\)",html))
  self.assertEqual(refs-ids,set(),f'Quick review references missing HTML elements: {sorted(refs-ids)}')
  with urlopen(self.base+'/advanced') as response:advanced=response.read().decode('utf-8')
  self.assertIn('Glyph annotation',advanced)
  ids=set(re.findall(r'\bid="([A-Za-z][A-Za-z0-9_-]*)"',advanced));refs=set(re.findall(r"\$\('([^']+)'\)",advanced))
  self.assertEqual(refs-ids,set(),f'Advanced editor references missing HTML elements: {sorted(refs-ids)}')
 def test_proposal_endpoint(self):
  d=new_annotation_document(SOURCE);sid=d['sample_reviews'][0]['sample_id'];_,result=self.req('/api/propose',{'sample_id':sid,'document':d});self.assertGreater(result['stats']['created'],0);self.assertTrue(all(x['review_status']=='proposed' for x in result['annotations']))
 def test_atomic_save_and_revision_conflict(self):
  d=new_annotation_document(SOURCE);sid=d['sample_reviews'][0]['sample_id'];d['annotations'].append({'id':'a','sample_id':sid,'text':'a','kind':'glyph','case':'lower','word_position':'isolated','tempo_tags':[],'confidence':1,'components':[{'stroke_index':0,'start_point':0,'end_point':4}],'metrics':{},'notes':''});_,saved=self.req('/api/save',{'expected_revision':0,'document':d});self.assertEqual(saved['revision'],1);self.assertTrue(self.sidecar.exists())
  with self.assertRaises(HTTPError) as caught:self.req('/api/save',{'expected_revision':0,'document':d})
  self.assertEqual(caught.exception.code,409)
 def test_quick_review_decision_saves_without_manual_editor(self):
  d=new_annotation_document(SOURCE)
  sid=d["sample_reviews"][0]["sample_id"]
  sample=self.server.samples_by_id[sid]
  proposals,_=__import__("tools.glyph_proposals",fromlist=["propose_sample_annotations"]).propose_sample_annotations(sample)
  d["annotations"].extend(proposals)
  review=d["sample_reviews"][0]
  review["quick_review"]="good";review["status"]="reviewed"
  for annotation in proposals:
   annotation["review_status"]="reviewed"
   annotation["source_method"]="human-reviewed"
   annotation["confidence"]=0.8
  _,saved=self.req('/api/save',{"expected_revision":0,"document":d})
  self.assertTrue(saved["ok"])
  stored=json.loads(self.sidecar.read_text())
  self.assertEqual(stored["sample_reviews"][0]["quick_review"],"good")
  self.assertTrue(all(a["review_status"]=="reviewed" for a in stored["annotations"]))
 def test_bad_ranges_yield_422(self):
  d=new_annotation_document(SOURCE);d['annotations'].append({'id':'bad','sample_id':d['sample_reviews'][0]['sample_id'],'text':'x','kind':'glyph','components':[{'stroke_index':999,'start_point':0,'end_point':1}]})
  with self.assertRaises(HTTPError) as caught:self.req('/api/validate',d)
  self.assertEqual(caught.exception.code,422)
if __name__=='__main__':unittest.main()
