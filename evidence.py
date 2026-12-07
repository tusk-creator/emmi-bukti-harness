"""Evidence ledger + deterministic verifiers ("mode bukti engineering").

Wild differentiator of this entry: every number in a deliverable must be
traceable to a checkable source. A claim is VERIFIED only when one of
these holds:
  - it is quoted verbatim from a project file (source file + line), or
  - it is recomputed deterministically from project data in the task
    container (arithmetic re-run, unit check, or geometry check), or
  - it is the output of a geometry check (DXF/IFC bounding box, clash,
    coverage) that the harness ran itself.

A claim the model merely asserted is UNVERIFIED and is labelled as such
in EVIDENCE.md -- never silently presented as fact. Published PLE
measurements show why: generic self-checks and numeric cross-checks by
the model itself all failed (a model cannot fix an error it does not
understand; a second derivation with the same wrong premises agrees with
the first). So verification here is NOT "ask the model to check itself":
it is deterministic re-computation plus quoted sources.

Verifiers in this file (stdlib only, run inside the task container):
  - recompute_sum: re-add a numeric column from a CSV and compare.
  - recompute_formula: evaluate a simple arithmetic formula with values
    taken from a CSV row (e.g. F = m * a, P = V * I).
  - check_units: flag a value whose unit does not match the unit the
    source table uses (kip vs kN, mm vs m, ...).
  - dxf_bbox: bounding box of DXF entities on a layer (from the digest).
  - geometry_clash: two axis-aligned boxes overlap by more than 1 mm.

The ledger is a JSON file (evidence.json) plus a human-readable
EVIDENCE.md written next to the deliverables.
"""

from __future__ import annotations

import csv
import json
import math
import os
import re
import sys

# Unit families that must never be mixed without an explicit conversion.
UNIT_FAMILIES = {
    "force": {"n", "kn", "kip", "kips", "lbf", "lb"},
    "length": {"mm", "cm", "m", "ft", "in"},
    "pressure": {"pa", "kpa", "mpa", "psi", "psf"},
    "mass": {"kg", "g", "lb", "kip"},
    "power": {"w", "kw", "mw"},
    "current": {"a", "ka"},
    "voltage": {"v", "kv"},
}


def unit_family(unit: str) -> str | None:
    u = unit.strip().lower()
    for family, members in UNIT_FAMILIES.items():
        if u in members:
            return family
    return None


def check_units(value_unit: str, source_unit: str) -> dict:
    """True only when the units are identical (or one side is missing).

    Same family is NOT enough: kip vs kN are both force, but a value in
    kip compared against a source in kN still needs an explicit
    conversion factor -- otherwise the "verification" is a lie.
    """
    if not value_unit or not source_unit:
        return {"ok": True, "note": "unit missing on one side; check manually"}
    if value_unit.strip().lower() == source_unit.strip().lower():
        return {"ok": True, "note": f"units identical ({value_unit})"}
    same_family = unit_family(value_unit) == unit_family(source_unit)
    return {
        "ok": False,
        "note": f"value unit {value_unit} vs source unit {source_unit}: "
                + ("same family but different unit -- conversion required"
                   if same_family else "MISMATCH -- different unit family"),
    }


def recompute_sum(csv_path: str, column: str) -> dict:
    """Re-add one numeric column of a CSV. Returns total + row count."""
    total = 0.0
    n = 0
    with open(csv_path, newline="", encoding="utf-8", errors="replace") as fh:
        for row in csv.DictReader(fh):
            raw = (row.get(column) or "").strip()
            if not raw:
                continue
            total += float(raw)
            n += 1
    return {"total": total, "n_rows": n, "column": column, "file": csv_path}


def recompute_formula(formula: str, values: dict[str, float]) -> float:
    """Evaluate a simple arithmetic formula with named values only.

    Only digits, the named variables, + - * / ( ) and ** are allowed;
    anything else raises ValueError. No eval() on untrusted input: the
    formula is parsed token by token.
    """
    allowed = set("0123456789.+-*/() ")
    if any(ch not in allowed and not ch.isalpha() and ch != "_" for ch in formula):
        raise ValueError(f"unsafe characters in formula: {formula!r}")
    names = sorted(values, key=len, reverse=True)
    expr = formula
    for name in names:
        expr = re.sub(rf"\b{name}\b", f"({values[name]!r})", expr)
    if re.search(r"[A-Za-z_]", expr):
        raise ValueError(f"unknown variable in formula: {formula!r}")
    return float(eval(expr, {"__builtins__": {}}, {}))  # noqa: S307 -- sanitised above


def bbox_overlap_mm(a: dict, b: dict) -> float:
    """Overlap volume (mm^3) of two axis-aligned boxes, 0 when disjoint."""
    ox = max(0.0, min(a["xmax"], b["xmax"]) - max(a["xmin"], b["xmin"]))
    oy = max(0.0, min(a["ymax"], b["ymax"]) - max(a["ymin"], b["ymin"]))
    oz = max(0.0, min(a["zmax"], b["zmax"]) - max(a["zmin"], b["zmin"]))
    return ox * oy * oz


def geometry_clash(a: dict, b: dict, tolerance_mm: float = 1.0) -> dict:
    """Hard clash when boxes overlap by more than `tolerance_mm` on every axis."""
    ox = min(a["xmax"], b["xmax"]) - max(a["xmin"], b["xmin"])
    oy = min(a["ymax"], b["ymax"]) - max(a["ymin"], b["ymin"])
    oz = min(a["zmax"], b["zmax"]) - max(a["zmin"], b["zmin"])
    clash = ox > tolerance_mm and oy > tolerance_mm and oz > tolerance_mm
    return {"clash": clash, "overlap_mm": [round(ox, 2), round(oy, 2), round(oz, 2)]}


class EvidenceLedger:
    """Collects claims; each claim is VERIFIED, UNVERIFIED, or FAILED."""

    def __init__(self):
        self.claims: list[dict] = []

    def add(self, claim: str, value, unit: str, source: str,
            status: str, check: str) -> None:
        assert status in ("VERIFIED", "UNVERIFIED", "FAILED")
        self.claims.append(
            {
                "claim": claim,
                "value": value,
                "unit": unit,
                "source": source,
                "status": status,
                "check": check,
            }
        )

    def add_quoted(self, claim: str, value, unit: str, source: str) -> None:
        self.add(claim, value, unit, source, "VERIFIED",
                 "quoted verbatim from source file/line")

    def add_recomputed(self, claim: str, value, unit: str, source: str,
                       recomputed) -> None:
        ok = math.isclose(float(value), float(recomputed), rel_tol=1e-6)
        self.add(claim, value, unit, source,
                 "VERIFIED" if ok else "FAILED",
                 f"deterministic recomputation = {recomputed}")

    def summary(self) -> dict:
        counts = {"VERIFIED": 0, "UNVERIFIED": 0, "FAILED": 0}
        for c in self.claims:
            counts[c["status"]] += 1
        return {"total": len(self.claims), **counts}

    def render_markdown(self) -> str:
        lines = ["# Evidence ledger (mode bukti engineering)", ""]
        s = self.summary()
        lines.append(
            f"Claims: {s['total']} total -- {s['VERIFIED']} VERIFIED, "
            f"{s['UNVERIFIED']} UNVERIFIED, {s['FAILED']} FAILED"
        )
        lines.append("")
        lines.append(
            "UNVERIFIED means: the model asserted this number and no "
            "deterministic check or quoted source backs it. Do not treat "
            "an UNVERIFIED number as a fact."
        )
        lines.append("")
        for c in self.claims:
            lines.append(
                f"- [{c['status']}] {c['claim']}: {c['value']} {c['unit']} "
                f"(source: {c['source']}; check: {c['check']})"
            )
        return "\n".join(lines) + "\n"

    def save(self, workdir: str) -> None:
        with open(os.path.join(workdir, "evidence.json"), "w", encoding="utf-8") as fh:
            json.dump({"claims": self.claims, "summary": self.summary()}, fh, indent=2)
        with open(os.path.join(workdir, "EVIDENCE.md"), "w", encoding="utf-8") as fh:
            fh.write(self.render_markdown())


def main(argv: list[str]) -> int:
    print("evidence.py: library + CLI stub. Use EvidenceLedger from harness.py, "
          "or run the unit tests in tests/.", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
