"""Nuoseklumo testai: python3 -m unittest discover -s tests -v"""
import glob
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def jl(p):
    return [json.loads(l) for l in Path(p).open(encoding="utf-8") if l.strip()]


def norm(s):
    s = (s or "").replace("\xa0", " ").replace("“", '"').replace("„", '"').replace("–", "-").replace("—", "-")
    return re.sub(r"\s+", " ", s).strip().lower()


class Pipeline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.prov = {r["id"]: r for r in jl(ROOT / "data" / "provisions.jsonl")}
        cls.ledger = jl(ROOT / "data" / "coverage.jsonl")

    def test_parser_sanity(self):
        arts = {r["straipsnis"] for r in self.prov.values() if r["straipsnis"] != "priedas"}
        self.assertEqual(len(arts), 257)           # 260 straipsnių, 85-88 neteko galios (+72¹)
        self.assertIn("72^1", arts)
        self.assertNotIn("721", arts)              # sulipęs viršutinis indeksas atpažintas

    def test_full_coverage(self):
        scope = [r for r in self.ledger if r["status"] == "in-scope"]
        self.assertGreater(len(scope), 1000)
        self.assertEqual([r["id"] for r in scope if r.get("faults") != "done"], [])
        self.assertEqual([r["id"] for r in scope if r.get("assess") != "done"], [])

    def test_every_provision_accounted_for(self):
        ids = {r["id"] for r in self.ledger}
        self.assertEqual(ids, set(self.prov))      # nė viena nuostata nėra už registro ribų

    def test_all_quotes_in_text(self):
        for f in glob.glob(str(ROOT / "data" / "reading" / "faults" / "*.jsonl")) + \
                 glob.glob(str(ROOT / "data" / "reading" / "assess" / "*.jsonl")):
            for d in jl(f):
                self.assertIn(norm(d["q"]), norm(self.prov[d["id"]]["text"]), d["fid"])

    def test_every_finding_has_second_reading(self):
        v = {d["fid"] for f in glob.glob(str(ROOT / "data" / "reading" / "verdicts" / "*.jsonl")) for d in jl(f)}
        for f in glob.glob(str(ROOT / "data" / "reading" / "faults" / "*.jsonl")):
            if f.endswith("A1.jsonl"):
                continue  # kontrolinė dalis tikrinama atskirai
            for d in jl(f):
                self.assertIn(d["fid"], v)

    def test_public_results_have_no_long_dashes(self):
        for f in ["README.md", "REPRODUCE.md", "results/recommendations.md", "results/assessment.md"]:
            t = (ROOT / f).read_text(encoding="utf-8")
            self.assertNotIn("—", t, f)
            self.assertNotIn("–", t, f)

    def test_circumventable_not_in_public_results(self):
        for f in glob.glob(str(ROOT / "results" / "*")):
            if Path(f).is_file():
                self.assertNotIn('"flag": "circumventable"', Path(f).read_text(encoding="utf-8"), f)


if __name__ == "__main__":
    unittest.main()


class MechanicalChecks(unittest.TestCase):
    def test_list_and_range_expansion(self):
        import sys
        sys.path.insert(0, str(ROOT / "tools"))
        from mech_checks import RE_LIST_ART, RE_LIST_PART, expand
        self.assertEqual(expand("14, 15 ir 16"), [14, 15, 16])
        self.assertEqual(expand("6-11"), list(range(6, 12)))
        t = "šio kodekso 14, 15 ir 999 straipsniuose; 63 straipsnio 1, 2 ir 40 dalyse"
        self.assertEqual([expand(m["nums"]) for m in RE_LIST_ART.finditer(t)], [[14, 15, 999]])
        self.assertEqual([(m["art"], expand(m["nums"])) for m in RE_LIST_PART.finditer(t)], [("63", [1, 2, 40])])


if __name__ == "__main__" and False:
    pass
