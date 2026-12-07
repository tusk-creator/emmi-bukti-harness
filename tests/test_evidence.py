"""Unit tests for evidence.py (evidence ledger + deterministic verifiers)."""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from evidence import (  # noqa: E402
    EvidenceLedger,
    check_units,
    geometry_clash,
    recompute_formula,
    recompute_sum,
)


class TestEvidence(unittest.TestCase):
    def test_recompute_sum(self):
        with tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False) as fh:
            fh.write("item,load_kN\nA,100\nB,250\nC,50\n")
            path = fh.name
        result = recompute_sum(path, "load_kN")
        self.assertEqual(result["total"], 400.0)
        self.assertEqual(result["n_rows"], 3)

    def test_recompute_formula(self):
        self.assertAlmostEqual(
            recompute_formula("m * a", {"m": 10.0, "a": 9.81}), 98.1
        )
        with self.assertRaises(ValueError):
            recompute_formula("__import__('os').system('id')", {})

    def test_unit_mismatch_is_failed_not_hidden(self):
        check = check_units("kip", "kN")
        self.assertFalse(check["ok"])
        self.assertTrue(check_units("kN", "kN")["ok"])

    def test_geometry_clash(self):
        a = {"xmin": 0, "xmax": 10, "ymin": 0, "ymax": 10, "zmin": 0, "zmax": 10}
        b = {"xmin": 5, "xmax": 15, "ymin": 5, "ymax": 15, "zmin": 5, "zmax": 15}
        self.assertTrue(geometry_clash(a, b)["clash"])
        c = {"xmin": 20, "xmax": 30, "ymin": 20, "ymax": 30, "zmin": 20, "zmax": 30}
        self.assertFalse(geometry_clash(a, c)["clash"])

    def test_ledger_counts_unverified_honestly(self):
        ledger = EvidenceLedger()
        ledger.add_quoted("wall thickness", 200, "mm", "notes.txt:1")
        ledger.add("seismic weight", 3449, "kip", "nowhere",
                   "UNVERIFIED", "no source given")
        ledger.add_recomputed("total load", 400, "kN", "schedule.csv",
                              recomputed=400.0)
        ledger.add_recomputed("wrong total", 999, "kN", "schedule.csv",
                              recomputed=400.0)
        summary = ledger.summary()
        self.assertEqual(summary, {"total": 4, "VERIFIED": 2,
                                   "UNVERIFIED": 1, "FAILED": 1})


if __name__ == "__main__":
    unittest.main()
