"""Input digest: translate the project folder into something the model
can actually use, BEFORE any model call (zero model cost).

Lesson (measured by Norwin Yu, Nov 2026, on a PLE structural task):
rewriting the project documents raised the partial score from 0.559 to
0.618, and the conflict scan alone moved it to 0.706. The model could
calculate; it had simply not read the right numbers.

What this digest produces (DIGEST.md + digest.json in the workdir):
  - File inventory (every file, size, type).
  - Small tables in FULL: a 15-row schedule shown as 6 rows is the same
    as showing none. CSV tables are reproduced row by row.
  - DXF census: entity counts by type, layers, blocks, and EVERY label
    grouped by layer (panel marks, opening marks and sizes).
  - PDF/text rule lines: sentences containing `shall`, `=`, inequalities
    or units -- the lines that carry code clauses and numbers.
  - Conflict scan: every line containing superseded / differ / accepted
    by RFI / erected position / record set, quoted verbatim. This answers
    "which document governs".
  - Opening inference: classify opening marks by prefix (D door,
    P penetration, L window, EY equipment); a window run is still a pier,
    as a spandrel.

Only the Python standard library is used, so this runs inside the task
container with no extra install.
"""

from __future__ import annotations

import csv
import json
import math
import os
import re
import sys

CONFLICT_WORDS = [
    "superseded",
    "differ",
    "accepted by rfi",
    "erected position",
    "record set",
    "as-built",
    "as built",
    "revoked",
    "void",
    "supersede",
    "supersedes",
    "superseded",
    "governs",
]
RULE_RE = re.compile(
    r"\b(shall|must|required|maximum|minimum|not less than|not more than)\b"
    r"|[<>=]\s*\d|(?:\d+(?:\.\d+)?\s*(?:mm|cm|m|kip|kN|MPa|psi|kPa|kg|lb|ft|in|°|deg|%|Hz|kW|MW|A|V))",
    re.IGNORECASE,
)
OPENING_PREFIX = {"D": "door", "P": "penetration", "L": "window", "EY": "equipment"}

TEXT_EXTS = {".txt", ".md", ".csv", ".json", ".yaml", ".yml", ".xml", ".py"}
MAX_TEXT_BYTES = 2_000_000


def list_files(workdir: str) -> list[dict]:
    out = []
    for root, dirs, files in os.walk(workdir):
        dirs[:] = sorted(d for d in dirs if not d.startswith("."))
        for name in sorted(files):
            path = os.path.join(root, name)
            rel = os.path.relpath(path, workdir)
            try:
                size = os.path.getsize(path)
            except OSError:
                continue
            out.append({"path": rel, "size": size, "ext": os.path.splitext(name)[1].lower()})
    return out


def read_text(path: str) -> str:
    with open(path, "rb") as fh:
        raw = fh.read(MAX_TEXT_BYTES)
    return raw.decode("utf-8", errors="replace")


def extract_rule_lines(text: str) -> list[str]:
    lines = []
    for line in text.splitlines():
        line = line.strip()
        if len(line) > 300:
            continue
        if RULE_RE.search(line):
            lines.append(line)
    return lines[:200]


def conflict_scan(text: str, rel: str) -> list[dict]:
    hits = []
    for i, line in enumerate(text.splitlines(), start=1):
        low = line.lower()
        for word in CONFLICT_WORDS:
            if word in low:
                hits.append({"file": rel, "line": i, "word": word, "text": line.strip()[:300]})
                break
    return hits


def csv_tables(workdir: str, files: list[dict]) -> list[dict]:
    tables = []
    for info in files:
        if info["ext"] != ".csv":
            continue
        path = os.path.join(workdir, info["path"])
        try:
            with open(path, newline="", encoding="utf-8", errors="replace") as fh:
                rows = list(csv.reader(fh))
        except OSError:
            continue
        if not rows:
            continue
        tables.append(
            {
                "file": info["path"],
                "header": rows[0],
                "rows": rows[1:],
                "n_rows": len(rows) - 1,
            }
        )
    return tables


def dxf_census(text: str) -> dict:
    """Count DXF entities by type and collect TEXT/MTEXT labels by layer."""
    entities: dict[str, int] = {}
    labels_by_layer: dict[str, list[str]] = {}
    # DXF is pairs of (code, value) lines. Walk them in order.
    lines = [ln.strip() for ln in text.splitlines()]
    i = 0
    current_layer = "0"
    pending_type = None
    while i + 1 < len(lines):
        code, value = lines[i], lines[i + 1]
        i += 2
        if code == "0":
            pending_type = value
            if value in ("ENDSEC", "EOF"):
                pending_type = None
            elif value not in ("SECTION",):
                entities[value] = entities.get(value, 0) + 1
        elif code == "8" and pending_type:
            current_layer = value
        elif code in ("1", "10") and pending_type in ("TEXT", "MTEXT"):
            labels_by_layer.setdefault(current_layer, []).append(value[:120])
    return {"entities": entities, "labels_by_layer": labels_by_layer}


def classify_openings(labels_by_layer: dict[str, list[str]]) -> list[dict]:
    out = []
    for layer, labels in labels_by_layer.items():
        for label in labels:
            m = re.match(r"\s*([A-Za-z]+)[- ]?(\d+)", label)
            if not m:
                continue
            prefix = m.group(1).upper()
            kind = OPENING_PREFIX.get(prefix)
            if kind:
                out.append(
                    {"label": label, "prefix": prefix, "kind": kind, "layer": layer}
                )
    return out


def build_digest(workdir: str) -> dict:
    files = list_files(workdir)
    tables = csv_tables(workdir, files)
    rule_lines: list[dict] = []
    conflicts: list[dict] = []
    dxf: dict = {"entities": {}, "labels_by_layer": {}}
    for info in files:
        path = os.path.join(workdir, info["path"])
        if info["ext"] in TEXT_EXTS:
            try:
                text = read_text(path)
            except OSError:
                continue
            for line in extract_rule_lines(text):
                rule_lines.append({"file": info["path"], "text": line})
            conflicts.extend(conflict_scan(text, info["path"]))
        if info["ext"] == ".dxf":
            try:
                text = read_text(path)
            except OSError:
                continue
            census = dxf_census(text)
            for k, v in census["entities"].items():
                dxf["entities"][k] = dxf["entities"].get(k, 0) + v
            for layer, labels in census["labels_by_layer"].items():
                dxf["labels_by_layer"].setdefault(layer, []).extend(labels)
    openings = classify_openings(dxf["labels_by_layer"])
    return {
        "workdir": workdir,
        "n_files": len(files),
        "files": files,
        "tables": tables,
        "rule_lines": rule_lines[:200],
        "conflicts": conflicts,
        "dxf": dxf,
        "openings": openings,
    }


def render_markdown(digest: dict) -> str:
    lines = ["# Input digest (deterministic, no model calls)", ""]
    lines.append(f"Files scanned: {digest['n_files']}")
    lines.append("")
    lines.append("## File inventory")
    for f in digest["files"]:
        lines.append(f"- {f['path']} ({f['size']} bytes)")
    lines.append("")
    lines.append("## Tables (in full -- no row is dropped)")
    for t in digest["tables"]:
        lines.append(f"### {t['file']} ({t['n_rows']} rows)")
        lines.append(" | ".join(t["header"]))
        for row in t["rows"]:
            lines.append(" | ".join(row))
        lines.append("")
    lines.append("## Rule lines (shall / = / units)")
    for r in digest["rule_lines"]:
        lines.append(f"- [{r['file']}] {r['text']}")
    lines.append("")
    lines.append("## Conflict scan -- which document governs (verbatim)")
    if not digest["conflicts"]:
        lines.append("- No conflict lines found.")
    for c in digest["conflicts"]:
        lines.append(f"- [{c['file']}:{c['line']}] ({c['word']}) {c['text']}")
    lines.append("")
    lines.append("## DXF census")
    for k, v in sorted(digest["dxf"]["entities"].items()):
        lines.append(f"- {k}: {v}")
    for layer, labels in sorted(digest["dxf"]["labels_by_layer"].items()):
        lines.append(f"- Layer {layer}: {', '.join(labels[:20])}")
    lines.append("")
    lines.append("## Opening inference (D door / P penetration / L window / EY equipment)")
    for o in digest["openings"]:
        lines.append(f"- {o['label']} -> {o['kind']} (layer {o['layer']})")
    lines.append("")
    lines.append(
        "Note: a window run is still a pier, as a spandrel. "
        "Do NOT assume a typical value for any number in this digest: "
        "every number the deliverable uses must come from a line above, "
        "and must be listed in EVIDENCE.md with its source."
    )
    return "\n".join(lines)


def main(argv: list[str]) -> int:
    workdir = argv[1] if len(argv) > 1 else "."
    digest = build_digest(workdir)
    with open(os.path.join(workdir, "DIGEST.md"), "w", encoding="utf-8") as fh:
        fh.write(render_markdown(digest))
    with open(os.path.join(workdir, "digest.json"), "w", encoding="utf-8") as fh:
        json.dump(digest, fh, indent=2)
    print(
        f"digest: {digest['n_files']} files, "
        f"{len(digest['tables'])} tables, "
        f"{len(digest['rule_lines'])} rule lines, "
        f"{len(digest['conflicts'])} conflict lines, "
        f"{len(digest['openings'])} openings"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
