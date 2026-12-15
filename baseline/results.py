"""A results file: for each arm and case, up to 20 chunk ids with their scores, in rank order. No text.

One JSON object to a line: {"arm": "R1", "case": "PQ-01", "hits": [["VT-DOM", 0.71234], ...]}.

The same shape comes from the stand-in retriever, from exact search on this Mac and from the notebook's download.
Reading one fails closed: the file is refused if any string in it is not an arm's name, a case's id or a chunk's
id, if a case is missing or repeated, if a chunk id is not in the arm's chunk file, or if scores are out of
order. A higher score is a nearer chunk.
"""
import json
import math
import re
from pathlib import Path

from . import chunks

TOP = 20

# Each arm's chunk file. R3 is R1's chunks with the state filter. The last four are Databricks' own variants,
# shown on public questions and never scored on the frozen set, by the owner's rule: `m` for embeddings
# Databricks makes, `h` for hybrid search.
ARM_CHUNKS = {"R1": "r1.jsonl", "R2a": "r2a.jsonl", "R2b": "r2b.jsonl", "R3": "r1.jsonl",
              "R1m": "r1.jsonl", "R3m": "r1.jsonl", "R1h": "r1.jsonl", "R3h": "r1.jsonl"}
_CASE = re.compile(r"(?:AQ|PQ)-\d{2}")
_CHUNK = re.compile(r"[A-Z]{2}-[A-Za-z0-9-]{1,24}")


class ResultsError(Exception):
    """A results file is not of the shape above. Nothing is scored from it."""


def chunk_ids(arm, chunks_dir=chunks.CHUNKS):
    return {r["chunk_id"] for r in chunks.load(ARM_CHUNKS[arm], chunks_dir)}


def check(results, case_ids, chunks_dir=chunks.CHUNKS):
    """Raise ResultsError unless `results` ({arm: {case: [(chunk id, score)]}}) is whole and well formed."""
    case_ids = list(case_ids)
    for arm, by_case in results.items():
        if arm not in ARM_CHUNKS:
            raise ResultsError("an arm that is not one of the arms")
        known = chunk_ids(arm, chunks_dir)
        if set(by_case) != set(case_ids):
            raise ResultsError(f"{arm}: the cases are not exactly the cases asked")
        for case, hits in by_case.items():
            if len(hits) > TOP:
                raise ResultsError(f"{arm} {case}: more than {TOP} results")
            ids = [h[0] for h in hits]
            if len(set(ids)) != len(ids) or not set(ids) <= known:
                raise ResultsError(f"{arm} {case}: a chunk id that is repeated or not in the arm's chunk file")
            scores = [h[1] for h in hits]
            if any(isinstance(s, bool) or not isinstance(s, (int, float)) or not math.isfinite(s) for s in scores):
                raise ResultsError(f"{arm} {case}: a score that is not a number")
            if any(a < b for a, b in zip(scores, scores[1:])):
                raise ResultsError(f"{arm} {case}: scores out of order")


def parse(data, case_ids, chunks_dir=chunks.CHUNKS):
    """{arm: {case: [(chunk id, score)]}} from a results file's bytes, after every check."""
    results = {}
    try:
        lines = data.decode("utf-8").splitlines()
    except UnicodeDecodeError:
        raise ResultsError("the file is not text") from None
    for n, line in enumerate(lines, 1):
        try:
            row = json.loads(line)
            if not isinstance(row, dict) or set(row) != {"arm", "case", "hits"}:
                raise ValueError
            arm, case, hits = row["arm"], row["case"], row["hits"]
            if arm not in ARM_CHUNKS or not isinstance(case, str) or not _CASE.fullmatch(case):
                raise ValueError
            if not isinstance(hits, list) or not all(
                    isinstance(h, list) and len(h) == 2 and isinstance(h[0], str) and _CHUNK.fullmatch(h[0])
                    for h in hits):
                raise ValueError
        except (ValueError, KeyError, TypeError):
            raise ResultsError(f"line {n} is not a result of the shape expected") from None
        if case in results.setdefault(arm, {}):
            raise ResultsError(f"line {n}: {arm} {case} is given twice")
        results[arm][case] = [(h[0], h[1]) for h in hits]
    check(results, case_ids, chunks_dir)
    return results


def load(path, case_ids, chunks_dir=chunks.CHUNKS):
    return parse(Path(path).read_bytes(), case_ids, chunks_dir)


def dump(results):
    """A results file's bytes: arms in the order given, cases sorted, scores to six places."""
    lines = []
    for arm, by_case in results.items():
        for case in sorted(by_case):
            hits = [[cid, round(float(score), 6)] for cid, score in by_case[case]]
            lines.append(json.dumps({"arm": arm, "case": case, "hits": hits}, separators=(",", ":")))
    return ("\n".join(lines) + "\n").encode("utf-8")
