"""Unit tests for the evidence-gate claims parsing (Fase 3, 7 Des 2026).

Two guard gaps fixed this round (see EXPERIMENTS.md §9):
  1. a malformed claims.json used to silently become "no claims";
  2. a run ending with 0 claims used to pass the gate trivially.
_parse_claims_file distinguishes "malformed" from "empty" so the gate
can fail explicitly in both cases; the end-to-end behaviour (FAILED
ledger entry + repair round) is covered by test_mock_e2e.py.
"""
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from harness import _load_rulepack, _parse_claims_file  # noqa: E402


class TestParseClaimsFile(unittest.TestCase):
    def test_valid_list(self):
        claims, err = _parse_claims_file(json.dumps(
            [{"claim": "wall", "value": 200, "unit": "mm",
              "source": "notes.txt:1"}]))
        self.assertIsNone(err)
        self.assertEqual(len(claims), 1)
        self.assertEqual(claims[0]["value"], 200)

    def test_wrapped_dict_unwrapped(self):
        claims, err = _parse_claims_file(json.dumps(
            {"claims": [{"claim": "x", "value": 1}]}))
        self.assertIsNone(err)
        self.assertEqual(len(claims), 1)

    def test_empty_list_is_not_an_error(self):
        # Empty is reported by the caller as "no claims" (gate failure),
        # not by the parser as malformed -- the distinction matters.
        claims, err = _parse_claims_file("[]")
        self.assertIsNone(err)
        self.assertEqual(claims, [])

    def test_malformed_json(self):
        # The killed mv run wrote markdown, not JSON.
        claims, err = _parse_claims_file(
            "# claims\n- wall 200 mm (notes.txt:1)\n")
        self.assertEqual(claims, [])
        self.assertIsNotNone(err)
        self.assertIn("not valid JSON", err)

    def test_truncated_json(self):
        claims, err = _parse_claims_file('[{"claim": "x", "value": 1')
        self.assertEqual(claims, [])
        self.assertIsNotNone(err)

    def test_non_list_json(self):
        claims, err = _parse_claims_file(json.dumps({"a": 1}))
        self.assertEqual(claims, [])
        self.assertIsNotNone(err)
        self.assertIn("not a JSON list", err)

    def test_scalar_json(self):
        claims, err = _parse_claims_file("42")
        self.assertEqual(claims, [])
        self.assertIsNotNone(err)


class TestLoadRulepack(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="ple-rulepacks-")
        with open(os.path.join(self.dir, "mv-conveyance-study.md"), "w") as fh:
            fh.write("# Rule pack: mv-conveyance-study\n"
                     "# TRIGGERS: conveyance study | medium-voltage conveyance\n\n"
                     "RULE: never reuse one design across items.\n")
        with open(os.path.join(self.dir, "frame-extension-method.md"), "w") as fh:
            fh.write("# Rule pack: frame-extension-method\n"
                     "# TRIGGERS: frame extension\n\n"
                     "RULE: check shoring capacity per stage.\n")

    def test_match_by_trigger(self):
        name, text = _load_rulepack(
            "Prepare a medium-voltage conveyance study for circuits C01-C07.",
            pack_dir=self.dir)
        self.assertEqual(name, "mv-conveyance-study.md")
        self.assertIn("never reuse one design", text)

    def test_case_insensitive(self):
        name, _ = _load_rulepack("FRAME EXTENSION method note",
                                 pack_dir=self.dir)
        self.assertEqual(name, "frame-extension-method.md")

    def test_no_match(self):
        name, text = _load_rulepack(
            "Write a validation memo for the fire test.", pack_dir=self.dir)
        self.assertIsNone(name)
        self.assertIsNone(text)

    def test_missing_dir(self):
        name, text = _load_rulepack("conveyance study",
                                    pack_dir="/nonexistent-dir-xyz")
        self.assertIsNone(name)
        self.assertIsNone(text)


if __name__ == "__main__":
    unittest.main()
