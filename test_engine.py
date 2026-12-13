import unittest
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from engine import WEIGHTS, score, holdings, overlap, performance

TODAY=date(2026,1,1)
def row(key, points, state="verified", observed="2026-01-01"):
    return dict(criterion=key, points=points, state=state, source="Synthetic test", as_of=observed)

class EngineTests(unittest.TestCase):
    def test_weights(self):
        self.assertEqual(sum(WEIGHTS.values()),100)
    def test_empty(self):
        self.assertEqual(score([],as_of=TODAY)["status"],"INCOMPLETE")
    def test_complete(self):
        r=score([row(k,v) for k,v in WEIGHTS.items()],as_of=TODAY)
        self.assertEqual(r["final_score"],100)
        self.assertFalse(r["trade_authorized"])
    def test_provisional(self):
        r=score([row("pe",10,"provisional")],as_of=TODAY)
        self.assertEqual(r["earned_points"],10)
        self.assertEqual(r["verified_weight"],0)
        self.assertIsNone(r["final_score"])
    def test_stale(self):
        r=score([row("pe",10,observed="2024-01-01")],as_of=TODAY)
        self.assertEqual(r["pending"]["pe"],"stale")
        self.assertEqual(r["earned_points"],0)
    def test_bounds(self):
        with self.assertRaises(ValueError):
            score([row("pe",13)],as_of=TODAY)
    def test_duplicate(self):
        with self.assertRaises(ValueError):
            score([row("pe",10),row("pe",10)],as_of=TODAY)
    def test_missing_with_points(self):
        with self.assertRaises(ValueError):
            score([row("pe",1,"missing")],as_of=TODAY)
    def test_bad_policy(self):
        with self.assertRaises(ValueError):
            score([row("pe",1,"approved_policy")],as_of=TODAY)
    def test_overlap(self):
        self.assertAlmostEqual(overlap({"A":.7,"B":.3},{"A":.4,"C":.6}),.4)
    def test_holdings_incomplete(self):
        with TemporaryDirectory() as d:
            p=Path(d)/"h.csv"; p.write_text("security_id,weight\nA,0.2\n")
            with self.assertRaises(ValueError): holdings(p)
    def test_performance(self):
        with TemporaryDirectory() as d:
            p=Path(d)/"n.csv"; p.write_text("date,total_return_nav\n2026-01-01,100\n2026-01-02,110\n2026-01-03,99\n")
            r=performance(p)
            self.assertAlmostEqual(r["cumulative_total_return"],-.01)
            self.assertAlmostEqual(r["max_drawdown"],-.1)
if __name__=="__main__": unittest.main()
