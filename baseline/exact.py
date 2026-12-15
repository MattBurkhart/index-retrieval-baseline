"""Exact nearest-neighbour search over the committed vectors, on this Mac, with the standard library only.

The frozen set is scored here and nowhere else, by the owner's rule: every chunk's score is computed, none is skipped,
so there is no approximation to account for. Vectors have length 1, so the dot product is the cosine. Results
are ordered by score, highest first, and by chunk id where scores tie.

A clean clone needs no model for this: it reads data/vectors/, which baseline/embed.py wrote.
"""
import array
import hashlib
import json
import math
import sys
from pathlib import Path

from . import chunks

ROOT = Path(__file__).resolve().parent.parent
VECTORS = ROOT / "data" / "vectors"
DIM = 1024
ARM_VECTORS = {"R1": "r1", "R2a": "r2a", "R2b": "r2b", "R3": "r1"}


class VectorError(Exception):
    """A vector file is missing, changed or not the one its record describes."""


def read_f32(data, dim=DIM):
    """Rows of `dim` floats from little-endian float32 bytes."""
    if len(data) % (4 * dim):
        raise VectorError("the file is not whole rows of vectors")
    a = array.array("f")
    a.frombytes(data)
    if sys.byteorder != "little":
        a.byteswap()
    return [a[i:i + dim].tolist() for i in range(0, len(a), dim)]


def load(name, vectors_dir=VECTORS, chunks_dir=chunks.CHUNKS):
    """(chunk rows, vectors) for `r1`, `r2a` or `r2b`, after the hashes are checked: the vector file against its
    record, and the record's chunk file against the chunk file here."""
    record = json.loads((Path(vectors_dir) / "SOURCE.json").read_text(encoding="utf-8"))["files"][f"{name}.f32"]
    data = (Path(vectors_dir) / f"{name}.f32").read_bytes()
    if hashlib.sha256(data).hexdigest() != record["sha256"]:
        raise VectorError(f"{name}.f32 doesn't have the SHA-256 its record gives")
    chunk_record = json.loads((Path(chunks_dir) / "SOURCE.json").read_text(encoding="utf-8"))
    if record["chunk_file_sha256"] != chunk_record["files"][record["chunk_file"]]["sha256"]:
        raise VectorError(f"{name}.f32 was made from another version of {record['chunk_file']}")
    rows = chunks.load(record["chunk_file"], chunks_dir)
    vectors = read_f32(data)
    if len(vectors) != len(rows) or record["rows"] != len(rows):
        raise VectorError(f"{name}.f32 doesn't hold one vector to a chunk")
    return rows, vectors


_dot = getattr(math, "sumprod", None) or (lambda a, b: sum(x * y for x, y in zip(a, b)))


def search(query, rows, vectors, top=20, states=None):
    """[(chunk id, score)]: the `top` nearest chunks to a query vector. With `states`, only chunks of those
    states are searched: R3's filter."""
    scored = [(_dot(query, v), r["chunk_id"]) for r, v in zip(rows, vectors)
              if states is None or r["state"] in states]
    scored.sort(key=lambda x: (-x[0], x[1]))
    return [(cid, score) for score, cid in scored[:top]]


def run(query_vectors, states_found, vectors_dir=VECTORS, chunks_dir=chunks.CHUNKS, top=20):
    """{arm: {case id: [(chunk id, score)]}} for R1, R2a, R2b and R3, by exact search.

    `query_vectors` is {case id: vector}; `states_found` is {case id: [state codes]}. R3 filters R1's chunks to
    every state found, however many; with none found it searches them all, as R1 does."""
    out = {}
    for arm, name in ARM_VECTORS.items():
        rows, vectors = load(name, vectors_dir, chunks_dir)
        out[arm] = {}
        for case, q in query_vectors.items():
            states = set(states_found[case]) if arm == "R3" and states_found[case] else None
            out[arm][case] = search(q, rows, vectors, top, states)
    return out
