"""BM25 paragraph retrieval over the task folder. No model calls, no cost.

Usage inside the task container:
    python3 lookup.py "parapet tributary height anchorage" [--examples]

Returns the top passages with file + line, preferring worked calculations
with --examples. The model calls this through the harness `lookup` tool
instead of re-reading whole files into context (re-reading is what made
the token bill explode in published PLE measurements: 22.75M input tokens
for one task, 99.5% cache hits, most of it re-reading drawings).
"""

from __future__ import annotations

import json
import math
import os
import re
import sys

TOKEN_RE = re.compile(r"[a-z0-9]+")
TEXT_EXTS = {".txt", ".md", ".csv", ".json", ".yaml", ".yml", ".xml", ".py"}
MAX_BYTES = 2_000_000


def tokens(text: str) -> list[str]:
    return TOKEN_RE.findall(text.lower())


def split_paragraphs(text: str) -> list[str]:
    parts = re.split(r"\n\s*\n", text)
    out = []
    for part in parts:
        part = part.strip()
        if len(part) >= 40:
            out.append(part)
    return out


def collect_paragraphs(workdir: str) -> list[dict]:
    paras = []
    for root, dirs, files in os.walk(workdir):
        dirs[:] = sorted(d for d in dirs if not d.startswith("."))
        for name in sorted(files):
            ext = os.path.splitext(name)[1].lower()
            if ext not in TEXT_EXTS:
                continue
            path = os.path.join(root, name)
            rel = os.path.relpath(path, workdir)
            try:
                with open(path, "rb") as fh:
                    text = fh.read(MAX_BYTES).decode("utf-8", errors="replace")
            except OSError:
                continue
            line_no = 0
            for para in split_paragraphs(text):
                line_no += para.count("\n") + 2
                paras.append({"file": rel, "line": line_no, "text": para})
    return paras


def bm25(paras: list[dict], query: str, top_k: int = 5,
         prefer_examples: bool = False) -> list[dict]:
    """Classic BM25 (k1=1.5, b=0.75) over paragraphs."""
    docs = [tokens(p["text"]) for p in paras]
    n = len(docs)
    if n == 0:
        return []
    avgdl = sum(len(d) for d in docs) / n
    df: dict[str, int] = {}
    for d in docs:
        for term in set(d):
            df[term] = df.get(term, 0) + 1
    qterms = tokens(query)
    scored = []
    for i, d in enumerate(docs):
        score = 0.0
        dl = len(d) or 1
        for term in qterms:
            if term not in df:
                continue
            f = d.count(term)
            idf = math.log(1 + (n - df[term] + 0.5) / (df[term] + 0.5))
            score += idf * (f * 2.5) / (f + 1.5 * (1 - 0.75 + 0.75 * dl / avgdl))
        if prefer_examples and re.search(r"(example|worked|calc|step\s*\d|e\.g\.)",
                                         paras[i]["text"], re.IGNORECASE):
            score *= 1.5
        scored.append((score, i))
    scored.sort(reverse=True)
    out = []
    for score, i in scored[:top_k]:
        if score <= 0:
            continue
        out.append({**paras[i], "score": round(score, 3)})
    return out


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print("usage: lookup.py \"query\" [--examples]", file=sys.stderr)
        return 2
    query = argv[1]
    prefer = "--examples" in argv
    workdir = os.environ.get("PLE_WORKDIR", ".")
    paras = collect_paragraphs(workdir)
    hits = bm25(paras, query, prefer_examples=prefer)
    print(json.dumps({"query": query, "n_paragraphs": len(paras), "hits": hits},
                     indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
