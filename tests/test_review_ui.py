import glob, json, re, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HTML = ROOT / "tools/review_ui.html"


def embedded():
    h = HTML.read_text(encoding="utf-8")
    return json.loads(re.search(r"const DATA = (\{.*?\});\nconst SHA", h, re.S).group(1))


class ReviewPayload(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.words = embedded()["words"]

    def test_covers_all_alphabetic_prompts(self):
        cap = json.loads((ROOT / "data/raw/handwriting-capture-2026-12-04-13-35.json").read_text())
        self.assertEqual(len(self.words), sum(s["prompt"].isalpha() for s in cap["samples"]))

    def test_each_word_proposes_one_cut_fewer_than_letters_and_all_on_candidates(self):
        for w in self.words:
            self.assertEqual(len(w["prop"]["cuts"]), len(w["letters"]) - 1, w["prompt"])
            cand = {(c[0], c[1]) for c in w["cand"]}
            for c in w["prop"]["cuts"]:
                self.assertIn(tuple(c), cand, w["prompt"])
            self.assertEqual(len(w["prop"]["p"]), len(w["prop"]["cuts"]))
            self.assertTrue(all(0.0 <= c[2] <= 1.0 for c in w["cand"]))

    def test_prelabels_cover_gold_and_reviewed(self):
        ids = {w["sample_id"] for f in ("gold-boundaries.json", "reviewed-boundaries.json")
               for w in json.loads((ROOT / "data/gold" / f).read_text())["words"]}
        pre = {w["id"] for w in self.words if w["gold"]}
        self.assertEqual(pre, ids & {w["id"] for w in self.words})
        self.assertEqual(len(pre), len(self.words))  # every alphabetic sample has a human label or skip

    def test_every_delayed_stroke_has_a_proposed_owner(self):
        for w in self.words:
            self.assertEqual(sorted(map(int, w["prop"]["delayed"])), sorted(w["delayed"]), w["prompt"])


def _chromium():
    found = glob.glob("/opt/pw-browsers/chromium-*/chrome-linux*/chrome")
    return found[0] if found else None


class ReviewBrowser(unittest.TestCase):
    def test_drag_undo_accept_skip_export(self):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            self.skipTest("playwright not installed")
        with sync_playwright() as p:
            try:
                b = p.chromium.launch(executable_path=_chromium(), args=["--no-sandbox"]) if _chromium() else p.chromium.launch()
            except Exception as e:  # no browser binary available
                self.skipTest(f"no chromium: {e}")
            pg = b.new_page(viewport={"width": 1500, "height": 900}, accept_downloads=True)
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
            pg.goto(HTML.as_uri())
            find = """()=>{const w=W0(),st=S0(),G=geom(w);const r=cv.getBoundingClientRect(),sx=r.width/cv.width,sy=r.height/cv.height;
              for(let i=0;i<st.cuts.length;i++){const g0=G_of(w,st.cuts[i]),lo=(i>0?G_of(w,st.cuts[i-1]):0)+3,hi=(i<st.cuts.length-1?G_of(w,st.cuts[i+1]):G.pts.length-1)-3;
                const alt=w.cand.map(c=>G.idx[c[0]+':'+c[1]]).filter(g=>g!==undefined&&g>lo&&g<hi&&Math.hypot(G.pts[g].x-G.pts[g0].x,G.pts[g].y-G.pts[g0].y)*G.k>30)[0];
                if(alt===undefined)continue;const P0=G.pts[g0],P1=G.pts[alt];
                return {id:cur,i,before:st.cuts[i],alt:[P1.si,P1.pi],from:[r.left+G.px(P0.x)*sx,r.top+G.py(P0.y)*sy],to:[r.left+G.px(P1.x)*sx,r.top+G.py(P1.y)*sy]};}return null;}"""
            info = pg.evaluate(find)
            for _ in range(20):
                if info: break
                pg.keyboard.press("ArrowRight"); info = pg.evaluate(find)
            self.assertIsNotNone(info)
            i = info["i"]
            pg.mouse.move(*info["from"]); pg.mouse.down()
            pg.mouse.move(info["from"][0] + 4, info["from"][1] + 2); pg.mouse.move(*info["to"], steps=6); pg.mouse.up()
            self.assertEqual(pg.evaluate(f"S0().cuts[{i}]"), info["alt"])
            pg.keyboard.press("Backspace")
            self.assertEqual(pg.evaluate(f"S0().cuts[{i}]"), info["before"])
            pg.mouse.move(*info["from"]); pg.mouse.down()
            pg.mouse.move(info["from"][0] + 4, info["from"][1] + 2); pg.mouse.move(*info["to"], steps=6); pg.mouse.up()
            pg.keyboard.press("Enter")
            with pg.expect_download() as dl:
                pg.click("#export")
            out = json.load(open(dl.value.path()))
            mine = [w for w in out["words"] if w["sample_id"] == info["id"]]
            self.assertEqual(len(mine), 1)
            self.assertTrue(mine[0]["edited"])
            self.assertEqual([mine[0]["cuts"][i]["stroke_index"], mine[0]["cuts"][i]["point_index"]], info["alt"])
            self.assertEqual(errs, [])
            b.close()


if __name__ == "__main__":
    unittest.main()
