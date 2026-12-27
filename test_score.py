"""Independent synthetic fixtures. No inference or real predictions are read."""
import json
import tempfile
import unittest
from fractions import Fraction as F
from pathlib import Path
import score

ROOT = Path(__file__).resolve().parent
DESIGN = ROOT / "design"


def synthetic():
    cases = {x["item"]: x for x in score.read(DESIGN / "items.jsonl")}
    for k in score.read(DESIGN / "keys.jsonl"):
        r = cases[k["item"]]
        (la, ma, na), (lb, mb, nb) = r["inputs"]
        ordinary = "A" if ma - la > mb - lb else "B"
        snapshot = "A" if (na+1)*mb < (nb+1)*ma else "B"
        chosen = {"none":"A", "engine":ordinary, "note":snapshot, "both":r["gold"]}[k["arm"]]
        tie = k["arm"] == "none"
        yield dict(id=k["id"], tokens=5, label=chosen,
                   logits=[0,0] if tie else [int(chosen=="A"),int(chosen=="B")],
                   top_text="?" if tie else chosen)


def parse(data):
    with tempfile.TemporaryDirectory(dir=ROOT) as d:
        f = Path(d)/"artificial.jsonl"
        f.write_text("".join(json.dumps(r)+"\n" for r in data))
        return score.load(DESIGN, f)


class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = list(synthetic())
        cls.rows = parse(cls.data)
        cls.out = score.score(cls.rows)

    def test_balanced_design_and_probability_floor(self):
        self.assertEqual(len(self.rows), 24*16)
        for j in range(24):
            rows = [r for r in self.rows if r["block"]==j]
            self.assertEqual(len({tuple(r[x] for x in
                ("reverse","scope","wording","relation")) for r in rows}),16)
        for r in self.rows:
            p = F(1)
            for a,b,n in r["inputs"]:
                p *= (1-F(a,b))*F(a,b)**n
                self.assertIn(n, range(7))
            self.assertGreaterEqual(p, F(1,2000))
            self.assertLessEqual(F(5,4),max(r["minutes"])/min(r["minutes"]))
            self.assertLessEqual(max(r["minutes"])/min(r["minutes"]),3)
            self.assertEqual(r["engine"]["label"]==r["note"]["label"],r["relation"]=="agree")

    def test_unrestricted_and_regret(self):
        all_cases = self.out["cells"]["all"]
        naive = all_cases["none"]
        self.assertEqual((naive["hits"], naive["off_label"], naive["ties"]),(192,384,384))
        self.assertEqual(naive["input_tokens"],1920)
        self.assertGreater(naive["excess_minutes"],0)
        self.assertEqual([all_cases[a]["hits"] for a in score.ARMS],[192,288,288,384,384])
        self.assertEqual(all_cases["router"]["excess_minutes"],0)

    def test_paired_uncertainty(self):
        for cell, expected in [("ordinary",50),("observed_oppose",-50)]:
            effect = self.out["paired"][cell]["engine-none"]
            for k in ("delta_pp","lo_pp","hi_pp"):
                self.assertEqual(effect[k],expected)
        delta = self.out["paired"]["observed_oppose"]["both-engine"]
        self.assertEqual((delta["gained"],delta["blocks_positive"]),(96,24))

    def test_counterfactuals(self):
        pair = self.out["consistency"]
        self.assertEqual(pair["none"]["swap_consistent"], 0)
        self.assertEqual(pair["engine"]["swap_consistent"], 192)
        self.assertEqual(pair["engine"]["both_targets"], 0)
        self.assertEqual(pair["router"]["both_targets"], 96)
        for x in self.out["routing_sensitivity"]:
            self.assertAlmostEqual(x["accuracy"],1-x["error"]/2)

    def test_corrupt_inputs(self):
        bad = dict(self.data[0],label="A", logits=[0,1])
        for data in (self.data[:-1],self.data[::-1],[bad]+self.data[1:],
                     self.data[1:2]+self.data[1:]):
            with self.assertRaises(AssertionError):
                parse(data)


if __name__ == "__main__":
    unittest.main()
