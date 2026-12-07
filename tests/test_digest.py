"""Unit tests for digest.py (deterministic input digest)."""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from digest import build_digest  # noqa: E402


def _synthetic_task():
    d = tempfile.mkdtemp(prefix="ple-task-")
    # 15-row schedule: the digest must reproduce ALL rows, not a sample.
    with open(os.path.join(d, "schedule.csv"), "w") as fh:
        fh.write("pier,mark,height_m,load_kN\n")
        for i in range(1, 16):
            fh.write(f"P{i},W{i},{3.0 + i * 0.1:.1f},{100 + i * 10}\n")
    with open(os.path.join(d, "notes.txt"), "w") as fh:
        fh.write(
            "The wall shall be 200 mm thick.\n"
            "Erected positions differ from PC-101 Rev 2, accepted by RFI-041.\n"
            "The design load must not exceed 500 kN.\n"
        )
    with open(os.path.join(d, "plan.dxf"), "w") as fh:
        fh.write(
            "  0\nSECTION\n  2\nENTITIES\n"
            "  0\nLINE\n  8\nWALL\n"
            "  0\nTEXT\n  8\nOPENINGS\n  1\nD-101\n"
            "  0\nTEXT\n  8\nOPENINGS\n  1\nL-202\n"
            "  0\nTEXT\n  8\nOPENINGS\n  1\nP-303\n"
            "  0\nENDSEC\n  0\nEOF\n"
        )
    return d


class TestDigest(unittest.TestCase):
    def test_full_tables_and_conflicts(self):
        d = _synthetic_task()
        digest = build_digest(d)
        self.assertEqual(digest["n_files"], 3)
        self.assertEqual(len(digest["tables"]), 1)
        self.assertEqual(digest["tables"][0]["n_rows"], 15,
                         "a 15-row schedule must be reproduced in full")
        self.assertEqual(len(digest["tables"][0]["rows"][14]), 4)
        self.assertEqual(len(digest["conflicts"]), 1)
        self.assertIn("RFI-041", digest["conflicts"][0]["text"])
        self.assertTrue(any("shall" in r["text"] for r in digest["rule_lines"]))
        kinds = {o["label"]: o["kind"] for o in digest["openings"]}
        self.assertEqual(kinds.get("D-101"), "door")
        self.assertEqual(kinds.get("L-202"), "window")
        self.assertEqual(kinds.get("P-303"), "penetration")
        self.assertEqual(digest["dxf"]["entities"].get("LINE"), 1)
        self.assertEqual(digest["dxf"]["entities"].get("TEXT"), 3)


if __name__ == "__main__":
    unittest.main()
