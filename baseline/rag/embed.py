"""The refreshed chunks' vectors, made on this Mac with the same open model, the same way (baseline/embed.py).

Run it with the virtual environment's own Python. It reads data/rag/chunks/ and writes data/rag/vectors/: one
file of float32 numbers to an arm, in the chunk file's row order, and a SOURCE.json of the same shape as the
measurement's. The vectors are committed as the model made them.

    .venv/bin/python -m baseline.rag.embed          embed the three refreshed chunk files; about 7 minutes

Every chunk is embedded again, the unchanged ones too: a row's numbers can differ in their last places with
the rows it is batched with, so no vector is carried over from data/vectors/.

Public data only. No question is embedded here: the made-up questions' vectors in data/public/ are of the
questions' own text and do not change with the claims. The model runs offline: nothing is fetched or sent.
"""
import hashlib
import json
import sys

from .. import chunks, embed
from . import CHUNKS, VECTORS


def embed_chunks():
    import numpy as np
    model = embed.load_model()
    VECTORS.mkdir(parents=True, exist_ok=True)
    chunk_record = json.loads((CHUNKS / "SOURCE.json").read_text(encoding="utf-8"))
    files = {}
    for arm, name in embed.ARMS.items():
        rows = chunks.load(name, CHUNKS)
        texts = [r["text"] for r in rows]
        tokens = embed.token_counts(model, texts)
        if max(tokens) > embed.MAX_TOKENS:
            raise SystemExit(f"{name}: a chunk is longer than {embed.MAX_TOKENS} tokens and would be cut")
        vectors = embed.embed_documents(model, texts)
        norms = np.linalg.norm(vectors.astype("f8"), axis=1)
        data = vectors.tobytes()
        (VECTORS / f"{arm}.f32").write_bytes(data)
        files[f"{arm}.f32"] = {
            "sha256": hashlib.sha256(data).hexdigest(), "rows": len(rows), "dim": embed.DIM,
            "chunk_file": name, "chunk_file_sha256": chunk_record["files"][name]["sha256"],
            "tokens": {"min": min(tokens), "max": max(tokens), "total": sum(tokens)},
            "norm": {"min": round(float(norms.min()), 6), "max": round(float(norms.max()), 6)},
            "rows_nearest_to_themselves": embed.self_retrieval(vectors)}
        print(f"{arm}: {len(rows)} vectors, {sum(tokens)} tokens, longest {max(tokens)}, "
              f"{files[f'{arm}.f32']['rows_nearest_to_themselves']} of {len(rows)} nearest to themselves")
    record = {
        "what": "The refreshed chunks' vectors, made by baseline/rag/embed.py with the open model. Committed as "
                "made; never hand-edited. A row is a chunk, in its chunk file's row order.",
        "model": embed.MODEL, "format": "little-endian float32, rows of 1,024 numbers, no header",
        "normalized": "each vector has length 1, so the dot product is the cosine",
        "documents": "embedded as they are, with no instruction",
        "query_prompt": embed.QUERY_PROMPT, "max_tokens": embed.MAX_TOKENS, "batch": embed.BATCH, "device": "cpu",
        "arithmetic": "float32 (the stored 16-bit weights, widened)",
        "libraries": embed.versions(), "files": files}
    (VECTORS / "SOURCE.json").write_text(json.dumps(record, indent=1, ensure_ascii=False) + "\n",
                                         encoding="utf-8")


def main(argv):
    if len(argv) == 1:
        embed_chunks()
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
