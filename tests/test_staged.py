"""Staged verification tests: per-sheet workbook audit + gaps.

Regression for the mv-strong run (9 Des 2026): the model filled every
sheet yet left rollup columns empty, labor columns identical across 34
rows, and the Register full of literal "Requirement"/"Value" text --
and stopped after 12 calls. A row-count check alone would have passed
that workbook, so the audit checks values: empty columns, constant
(placeholder) columns, and empty sheets. Gaps send the model back for
a repair stage instead of accepting a thin zip.
"""
import base64
import json
import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from harness import _WORKBOOK_AUDIT_SCRIPT, _workbook_gaps  # noqa: E402

try:
    import openpyxl  # noqa: F401
    HAS_OPENPYXL = True
except ImportError:
    HAS_OPENPYXL = False


def _audit(sheets):
    return {"workbook": "output/submission.zip", "sheets": sheets}


class TestWorkbookGaps(unittest.TestCase):
    def test_no_audit_is_no_gaps(self):
        self.assertEqual(_workbook_gaps(None), [])
        self.assertEqual(_workbook_gaps({}), [])

    def test_clean_audit_is_no_gaps(self):
        audit = _audit({
            "Items": {"rows": 7, "empty_cols": [], "constant_cols": []},
            "Register": {"rows": 41, "empty_cols": [], "constant_cols": []},
        })
        self.assertEqual(_workbook_gaps(audit), [])

    def test_empty_sheet_is_a_gap(self):
        audit = _audit({
            "Pulls": {"rows": 0, "empty_cols": ["length_ft"],
                      "constant_cols": []},
        })
        gaps = _workbook_gaps(audit)
        self.assertEqual(len(gaps), 2)  # no rows + the empty column
        self.assertIn("Pulls", gaps[0])

    def test_empty_column_is_a_gap(self):
        audit = _audit({
            "Alternatives": {"rows": 34,
                             "empty_cols": ["direct_cost_usd"],
                             "constant_cols": []},
        })
        gaps = _workbook_gaps(audit)
        self.assertEqual(len(gaps), 1)
        self.assertIn("direct_cost_usd", gaps[0])

    def test_constant_column_is_a_gap(self):
        # mv-strong Alternatives: labor_mh 100 in all 34 rows.
        audit = _audit({
            "Alternatives": {"rows": 34, "empty_cols": [],
                             "constant_cols": ["labor_mh"]},
        })
        gaps = _workbook_gaps(audit)
        self.assertEqual(len(gaps), 1)
        self.assertIn("labor_mh", gaps[0])
        self.assertIn("placeholder", gaps[0])

    def test_multiple_gaps_listed(self):
        audit = _audit({
            "Alternatives": {"rows": 34,
                             "empty_cols": ["direct_cost_usd",
                                            "total_project_cost_usd"],
                             "constant_cols": ["labor_mh", "labor_usd"]},
            "Register": {"rows": 41, "empty_cols": [],
                         "constant_cols": ["requirement"]},
        })
        gaps = _workbook_gaps(audit)
        self.assertEqual(len(gaps), 5)


@unittest.skipUnless(HAS_OPENPYXL, "openpyxl not installed")
class TestWorkbookAuditScript(unittest.TestCase):
    def _run_audit(self, tmpdir):
        payload = base64.b64encode(
            _WORKBOOK_AUDIT_SCRIPT.encode("utf-8")).decode("ascii")
        cmd = ["python3", "-c",
               f"import base64; exec(base64.b64decode({payload!r}))"]
        proc = subprocess.run(cmd, cwd=tmpdir, capture_output=True,
                              text=True, timeout=60)
        self.assertEqual(proc.returncode, 0, proc.stderr[-2000:])
        return json.loads(proc.stdout.strip().splitlines()[-1])

    def _fixture_zip(self, tmpdir, sheets):
        import openpyxl
        from zipfile import ZipFile
        wb = openpyxl.Workbook()
        wb.remove(wb.active)
        for name, rows in sheets.items():
            ws = wb.create_sheet(name)
            for row in rows:
                ws.append(row)
        xlsx = os.path.join(tmpdir, "book.xlsx")
        wb.save(xlsx)
        os.makedirs(os.path.join(tmpdir, "output"), exist_ok=True)
        os.makedirs(os.path.join(tmpdir, "_harness"), exist_ok=True)
        with ZipFile(os.path.join(tmpdir, "output", "submission.zip"),
                     "w") as zf:
            zf.write(xlsx, "conveyance_study.xlsx")

    def test_audit_finds_constant_and_empty_columns(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            self._fixture_zip(tmpdir, {
                "Alternatives": [
                    ["item", "labor_mh", "direct_cost_usd"],
                    ["C01", 100, None],
                    ["C02", 100, None],
                    ["C03", 100, None],
                    ["C04", 100, None],
                    ["C05", 100, None],
                ],
                "Items": [
                    ["item", "length_ft"],
                    ["C01", 900],
                    ["C02", 1100],
                ],
            })
            result = self._run_audit(tmpdir)
            alt = result["sheets"]["Alternatives"]
            self.assertEqual(alt["rows"], 5)
            self.assertEqual(alt["empty_cols"], ["direct_cost_usd"])
            self.assertEqual(alt["constant_cols"], ["labor_mh"])
            self.assertEqual(_workbook_gaps(result), [
                "sheet Alternatives: column direct_cost_usd is entirely empty",
                "sheet Alternatives: column labor_mh has the same value in "
                "every row -- placeholder fill, recompute per item",
            ])

    def test_audit_clean_workbook_has_no_gaps(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            self._fixture_zip(tmpdir, {
                "Items": [
                    ["item", "length_ft"],
                    ["C01", 900],
                    ["C02", 1100],
                    ["C03", 400],
                    ["C04", 1200],
                    ["C05", 800],
                    ["C06", 950],
                ],
            })
            result = self._run_audit(tmpdir)
            self.assertEqual(_workbook_gaps(result), [])

    def test_audit_no_workbook_returns_empty(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            result = self._run_audit(tmpdir)
            self.assertIsNone(result["workbook"])
            self.assertEqual(result["sheets"], {})
            self.assertEqual(_workbook_gaps(result), [])


if __name__ == "__main__":
    unittest.main()
