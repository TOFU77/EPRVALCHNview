"""配布用データの検査。先に python tools/build.py で docs/ を作っておく。  python -m unittest discover tests"""
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from open_data_core import inspect

SITE = "https://tofu77.github.io/EPRVALCHNview/"


class OpenData(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.err, cls.t = inspect(ROOT / "docs", SITE)
        cls.files = [json.loads(p.read_text(encoding="utf-8")) for p in (ROOT / "data/companies").glob("*.json")]

    def test_files_agree(self):
        self.assertEqual(self.err, [])

    def test_counts_match_company_files(self):
        f, n = self.files, {k: len(v) for k, v in self.t.items()}
        self.assertEqual(n["companies"], sum(len(c["segments"]) for c in f))
        self.assertEqual(n["events"], sum(len(c.get("events", [])) for c in f))
        self.assertEqual(n["relations"], sum(len(c.get("links", [])) for c in f))
        self.assertEqual(n["blocks"], sum(len(b) for c in f for dec in c.get("chains", {}).values() for b in dec.values()))

    def test_event_ids_are_the_fixed_ones(self):
        want = {f'E{e["index"]:03d}': (e["year"], e["title"], c["id"]) for c in json.loads((ROOT / "novelize/chapters.json").read_text(encoding="utf-8")) for e in c["events"]}
        got = {e["event_id"]: (e["year"], e["title"], e["article_url"].split("/")[-2]) for e in self.t["events"]}
        self.assertEqual(got, want)
        self.assertEqual(got["E062"][:2], (2004, "CCD から CMOS へ軸足を移す"))
        for e in self.t["events"]:
            self.assertTrue((ROOT / "docs" / e["article_url"].removeprefix(SITE) / "index.html").is_file())

    def test_references_resolve(self):
        blocks = {(b["decade"], b["block_id"]) for b in self.t["blocks"]}
        self.assertEqual(len(blocks), len(self.t["blocks"]))
        for r in self.t["relations"]:
            self.assertLessEqual({(r["decade"], r["from_block"]), (r["decade"], r["to_block"])}, blocks)
        words = {}
        for v in self.t["vocabulary"]:
            words.setdefault(v["code_type"], set()).add(v["id"])
        for b in self.t["blocks"]:
            for k, c in (("inputs", "flow"), ("outputs", "flow"), ("activities", "activity"), ("themes", "theme"), ("buys_themes", "theme"),
                         ("sells_themes", "theme"), ("product_kinds", "product_kind"), ("buys_kinds", "product_kind"), ("process_steps", "process_step")):
                self.assertLessEqual(set(b[k]), words[c], (b["block_id"], k))

    def test_basis_follows_the_record(self):
        for r in self.t["relations"]:
            self.assertEqual(r["basis"] == "documented", bool(r["source_url"]))
            if "未確認" in (r["note"] or ""):
                self.assertEqual(r["basis"], "unverified")

    def test_editor_memos_stay_private(self):
        text = "".join(p.read_text(encoding="utf-8") for p in (ROOT / "docs/data").glob("*.json"))
        for memo in (m for c in self.files for m in c.get("memo", [])):
            self.assertNotIn(memo, text)

    def test_reachable_by_plain_links(self):
        page = re.sub(r"<script.*?</script>", "", (ROOT / "docs/index.html").read_text(encoding="utf-8"), flags=re.S)
        self.assertIn('<a href="novelize/">事例を読む</a>', page)
        self.assertIn('<a href="data/">研究・分析用データ</a>', page)
        self.assertIn('<a href="guide/">はじめての方へ</a>', page)

    def test_guide_links_resolve(self):
        page = (ROOT / "docs/guide/index.html").read_text(encoding="utf-8")
        self.assertNotIn("{{", page)
        ids, refs = set(re.findall(r' id="([^"]+)"', page)), {e["event_id"] for e in self.t["events"]}
        for u in re.findall(r'(?:href|src)="([^"]+)"', page):
            if u.startswith("https://"):
                continue
            path, _, ref = u.partition("?event=")
            if u.startswith("#"):
                self.assertIn(u[1:], ids)
            else:
                p = ROOT / "docs/guide" / path
                self.assertTrue((p / "index.html" if path.endswith("/") else p).is_file(), u)
                self.assertTrue(not ref or ref in refs, u)


if __name__ == "__main__":
    unittest.main()
