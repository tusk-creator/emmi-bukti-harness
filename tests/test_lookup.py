"""Unit tests for lookup.py (BM25 paragraph retrieval)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lookup import bm25  # noqa: E402

PARAS = [
    {"file": "code.txt", "line": 1,
     "text": "The parapet anchorage force uses a cantilever lever arm. "
             "SDC-02 section 12.11.2.2.1 gives the lever arm for anchorage force."},
    {"file": "site.txt", "line": 40,
     "text": "The site layout places the car park to the north of the main "
             "building, with drainage falling to the east."},
    {"file": "code.txt", "line": 90,
     "text": "Example: worked calculation of Fpx from FEMA P-2192 equation "
             "12.10-1, with its minimum and maximum values."},
]


class TestLookup(unittest.TestCase):
    def test_returns_the_right_passage(self):
        hits = bm25(PARAS, "parapet anchorage lever arm")
        self.assertTrue(hits)
        self.assertEqual(hits[0]["file"], "code.txt")
        self.assertIn("parapet", hits[0]["text"].lower())

    def test_examples_preferred(self):
        hits = bm25(PARAS, "Fpx formula", prefer_examples=True)
        self.assertTrue(hits)
        self.assertIn("FEMA", hits[0]["text"])

    def test_no_match_returns_empty(self):
        self.assertEqual(bm25(PARAS, "quantum flux capacitor"), [])


if __name__ == "__main__":
    unittest.main()
