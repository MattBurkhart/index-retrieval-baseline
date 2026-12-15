"""The three chunk files, built from the public state files (docs/design.md).

  R1    one chunk to a claim: 686 chunks.
  R2a   windows of 1,000 characters, overlapping by 200, cut through each state's claims joined in file order.
  R2b   windows of 2,000 characters, overlapping by 400.

Every chunk begins with its state's line, `Vermont (VT)`, then a blank line. Sizes are in characters, so the cut
needs no tokenizer and gives the same bytes on any machine.

A window HOLDS a claim when it contains at least half of the claim's characters, or, for a claim longer than the
window size, when at least half of the window is that claim's text. A window retrieves the ids of the claims it
holds. The builder fails if any claim is held by no window.

    python3 -m baseline.chunks build     write data/chunks/
    python3 -m baseline.chunks check     say what differs from a fresh build; exit 1 if anything does
"""
import hashlib
import json
import sys
from pathlib import Path

from . import layout, slices

ROOT = Path(__file__).resolve().parent.parent
CHUNKS = ROOT / "data" / "chunks"

WINDOWS = {"r2a": (1000, 200), "r2b": (2000, 400)}      # arm: (size, overlap), in characters
LETTER = {"r2a": "a", "r2b": "b"}
JOIN = "\n\n"                                           # between a state's claims, and after the state line
MAX_TEXT_BYTES = 32764                                  # the index's limit for an embedding source column
FILES = ("r1.jsonl", "r2a.jsonl", "r2b.jsonl")


class ChunkError(Exception):
    """The chunks can't be built as designed."""


def claims_of(slice_):
    """[(claim id, line, text)] for one state file, in the file's order."""
    return [(cid, line, layout.claim_text(line, slice_)) for cid, line in slice_["page"]["lines"].items()]


def r1_rows(all_slices, names):
    rows = []
    for code, d in all_slices.items():
        tiers = d["meta"]["tiers"]
        for cid, line, body in claims_of(d):
            text = layout.with_state_line(code, names[code], body)
            rows.append({
                "chunk_id": cid, "state": code, "state_name": names[code], "kind": line["kind"],
                "tier": "none" if line["t"] is None else tiers[line["t"]]["k"],
                "grade": line["grade"] or "none", "not_settled": bool(line.get("ns")),
                "n_chars": len(text), "text": text})
    return sorted(rows, key=lambda r: r["chunk_id"])


def state_body(slice_):
    """(the state's claim texts joined, {claim id: (start, end)})."""
    parts, spans, at = [], {}, 0
    for cid, _, body in claims_of(slice_):
        spans[cid] = (at, at + len(body))
        parts.append(body)
        at += len(body) + len(JOIN)
    return JOIN.join(parts), spans


def windows(length, size, overlap):
    """[(start, end)]: a window every `size - overlap` characters; the last one is the remainder."""
    if not 0 <= overlap < size or length <= 0:
        raise ChunkError("a window needs a size above its overlap, and some text")
    step, out, start = size - overlap, [], 0
    while True:
        end = min(start + size, length)
        out.append((start, end))
        if end == length:
            return out
        start += step


def holds(span, window, size):
    """Whether a window holds a claim: at least half of the claim, or, for a claim longer than the window size,
    at least half of the window."""
    a, b = span
    s, e = window
    shared = min(b, e) - max(a, s)
    if shared <= 0:
        return False
    return 2 * shared >= (b - a) or ((b - a) > size and 2 * shared >= (e - s))


def r2_rows(all_slices, names, arm):
    size, overlap = WINDOWS[arm]
    rows = []
    for code, d in all_slices.items():
        body, spans = state_body(d)
        wins = windows(len(body), size, overlap)
        if len(wins) > 99:
            raise ChunkError(f"{code} has more windows than a two-digit number holds")
        held = set()
        for seq, (s, e) in enumerate(wins, 1):
            ids = [cid for cid, span in spans.items() if holds(span, (s, e), size)]
            held.update(ids)
            text = layout.with_state_line(code, names[code], body[s:e])
            rows.append({
                "chunk_id": f"{code}-{LETTER[arm]}-{seq:02d}", "state": code, "state_name": names[code],
                "size": size, "overlap": overlap, "seq": seq, "start": s, "end": e, "claim_ids": ids,
                "n_chars": len(text), "text": text})
        missing = sorted(set(spans) - held)
        if missing:
            raise ChunkError(f"{arm}: no window holds {', '.join(missing)}")
    return sorted(rows, key=lambda r: r["chunk_id"])


def dump(rows):
    """Rows as JSON lines: UTF-8, one object to a line, keys in the order built."""
    return "".join(json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n" for r in rows).encode("utf-8")


def build(slices_dir=slices.SLICES, pinned=slices.SOURCE_SHA256):
    """{file name: bytes} for the three chunk files and their SOURCE.json."""
    all_slices = slices.load_all(slices_dir, pinned)
    names = slices.state_names(slices_dir, pinned)
    source = slices.load_source(slices_dir, pinned)
    rows = {"r1.jsonl": r1_rows(all_slices, names),
            "r2a.jsonl": r2_rows(all_slices, names, "r2a"),
            "r2b.jsonl": r2_rows(all_slices, names, "r2b")}
    for name, rs in rows.items():
        for r in rs:
            if len(r["text"].encode("utf-8")) > MAX_TEXT_BYTES:
                raise ChunkError(f"{r['chunk_id']} is over the index's limit for a text column")
        if len({r["chunk_id"] for r in rs}) != len(rs):
            raise ChunkError(f"{name} repeats a chunk id")
    out = {name: dump(rs) for name, rs in rows.items()}
    record = {
        "what": "The chunk files, built by baseline/chunks.py from the pinned state files. Never hand-edited.",
        "slices": {"source_sha256": hashlib.sha256((Path(slices_dir) / "SOURCE.json").read_bytes()).hexdigest(),
                   "export_sha256": source["export_sha256"], "index_commit": source["index"]["commit_full"],
                   "data_date": source["data_date"]},
        "design": {"claim_text": "Ask's claim_text (ask/prompt.py at ecaba9e), copied in baseline/layout.py",
                   "state_line": "the state's name and code, then a blank line, in front of every chunk",
                   "r2a": {"size": 1000, "overlap": 200}, "r2b": {"size": 2000, "overlap": 400},
                   "holds": "a window holds a claim when it has at least half of the claim's characters, or, "
                            "for a claim longer than the window size, when at least half of the window is that "
                            "claim's text"},
        "files": {name: {"sha256": hashlib.sha256(out[name]).hexdigest(), "rows": len(rows[name]),
                         "chars": sum(r["n_chars"] for r in rows[name])} for name in FILES}}
    out["SOURCE.json"] = (json.dumps(record, indent=1, ensure_ascii=False) + "\n").encode("utf-8")
    return out


def load(name, chunks_dir=CHUNKS):
    """The rows of one committed chunk file, after its hash is checked against SOURCE.json."""
    record = json.loads((Path(chunks_dir) / "SOURCE.json").read_text(encoding="utf-8"))
    data = (Path(chunks_dir) / name).read_bytes()
    if hashlib.sha256(data).hexdigest() != record["files"][name]["sha256"]:
        raise ChunkError(f"{name} doesn't have the SHA-256 that data/chunks/SOURCE.json records")
    return [json.loads(line) for line in data.decode("utf-8").splitlines()]


def claims_held(row):
    """The claim ids a chunk retrieves: its own id for a claim chunk, the claims it holds for a window."""
    return row["claim_ids"] if "claim_ids" in row else [row["chunk_id"]]


def problems(chunks_dir=CHUNKS, slices_dir=slices.SLICES, pinned=slices.SOURCE_SHA256):
    """What differs between the committed chunk files and a fresh build; an empty list if nothing does."""
    fresh, out = build(slices_dir, pinned), []
    for name, data in fresh.items():
        try:
            if (Path(chunks_dir) / name).read_bytes() != data:
                out.append(f"{name} is not what the builder gives")
        except OSError:
            out.append(f"{name} is missing")
    return out


def main(argv):
    if argv[1:] == ["build"]:
        CHUNKS.mkdir(parents=True, exist_ok=True)
        for name, data in build().items():
            (CHUNKS / name).write_bytes(data)
        record = json.loads((CHUNKS / "SOURCE.json").read_text(encoding="utf-8"))
        for name in FILES:
            f = record["files"][name]
            print(f"{name}: {f['rows']} rows, {f['chars']} characters, sha256 {f['sha256'][:16]}")
        return 0
    if argv[1:] == ["check"]:
        bad = problems()
        print("\n".join(bad) if bad else "the chunk files are what the builder gives")
        return 1 if bad else 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
