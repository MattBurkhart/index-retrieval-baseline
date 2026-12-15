"""The chunks' vectors, made on this Mac with the open embedding model.

This is the one module that needs the virtual environment and the model's files. Run it with the environment's
own Python. It reads the committed chunk files and writes data/vectors/: one file of float32 numbers to an arm,
in the chunk file's row order, and a SOURCE.json that records the model, its revision, the libraries and every
file's SHA-256. The vectors are committed as the model made them: a clean clone has no model, so every rebuild
starts from these files, the way it starts from a results file that Databricks made.

    .venv/bin/python -m baseline.embed chunks              embed the three chunk files (public data only)
    .venv/bin/python -m baseline.embed public-questions    embed the made-up public questions (public data only)

    .venv/bin/python -m baseline.embed frozen              embed the frozen 75, into private/ only

Stop 2 embedded the public chunks. The made-up public questions were embedded on 13 December 2026, on the
owner's word after the research chat's check of stop 2. The test set's questions were embedded at stop 3b, on
the owner's word after his rerun on Databricks. Their vectors go to private/, which git ignores: they are never
committed and never uploaded, by the owner's rule. That command reads each question in memory from Ask's clone and
prints counts only. An error there names its type and nothing else, since a message could echo a question.

A document is embedded as it is. The model's card gives a query its own instruction; QUERY_PROMPT below is
that instruction, as the model's settings file holds it, fixed here before any query is embedded.

The model runs offline: nothing is fetched and nothing is sent.
"""
import hashlib
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"
os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
os.environ["TOKENIZERS_PARALLELISM"] = "false"
os.environ["HF_HOME"] = str(ROOT / ".venv" / "hf-home")       # nothing is written outside the environment

from . import chunks                                            # noqa: E402

MODEL_DIR = ROOT / "models" / "Qwen3-Embedding-0.6B"
VECTORS = ROOT / "data" / "vectors"
MODEL = {"repository": "Qwen/Qwen3-Embedding-0.6B", "revision": "97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3",
         "weights_sha256": "0437e45c94563b09e13cb7a64478fc406947a93cb34a7e05870fc8dcd48e23fd",
         "licence": "Apache-2.0 (docs/sources.md, S7)"}
DIM = 1024
MAX_TOKENS = 8192                   # the longest chunk is far shorter; the script fails if one is not
BATCH = 8
QUERY_PROMPT = "Instruct: Given a web search query, retrieve relevant passages that answer the query\nQuery:"
ARMS = {"r1": "r1.jsonl", "r2a": "r2a.jsonl", "r2b": "r2b.jsonl"}


def load_model():
    """The model, from its verified local files, on the processor (not the graphics chip), offline."""
    sys.path.insert(0, str(ROOT / "tools"))
    import fetch_model
    if not all(fetch_model.good(name) for name in fetch_model.FILES):
        raise SystemExit("the model's files are missing or changed: run tools/fetch_model.py")
    import torch
    from sentence_transformers import SentenceTransformer
    torch.manual_seed(0)
    # The weights are stored as 16-bit numbers. They are widened to float32, which this processor runs faster.
    model = SentenceTransformer(str(MODEL_DIR), device="cpu", local_files_only=True,
                                model_kwargs={"dtype": torch.float32})
    model.max_seq_length = MAX_TOKENS
    if model.prompts.get("query") != QUERY_PROMPT:
        raise SystemExit("the model's own query instruction is not the one fixed in this module")
    return model


def token_counts(model, texts):
    return [len(ids) for ids in model.tokenizer(texts, add_special_tokens=True)["input_ids"]]


def embed_documents(model, texts):
    """An array of len(texts) rows and DIM columns, float32, each row of length 1."""
    import numpy as np
    out = model.encode(texts, batch_size=BATCH, normalize_embeddings=True, convert_to_numpy=True,
                       show_progress_bar=False)
    out = np.asarray(out, dtype="<f4")
    if out.shape != (len(texts), DIM):
        raise SystemExit("the model gave vectors of another shape")
    return out


def embed_queries(model, texts):
    """The same, for queries: each carries the model's own query instruction, QUERY_PROMPT."""
    import numpy as np
    out = model.encode(texts, batch_size=BATCH, prompt_name="query", normalize_embeddings=True,
                       convert_to_numpy=True, show_progress_bar=False)
    out = np.asarray(out, dtype="<f4")
    if out.shape != (len(texts), DIM):
        raise SystemExit("the model gave vectors of another shape")
    return out


def self_retrieval(vectors):
    """How many rows have themselves as their nearest row (exact search, by dot product)."""
    import numpy as np
    return int((np.argmax(vectors @ vectors.T, axis=1) == np.arange(len(vectors))).sum())


def versions():
    import numpy
    import sentence_transformers
    import torch
    import transformers
    return {"python": sys.version.split()[0], "torch": torch.__version__,
            "sentence_transformers": sentence_transformers.__version__, "transformers": transformers.__version__,
            "numpy": numpy.__version__}


def embed_chunks():
    import numpy as np
    model = load_model()
    VECTORS.mkdir(parents=True, exist_ok=True)
    chunk_record = json.loads((chunks.CHUNKS / "SOURCE.json").read_text(encoding="utf-8"))
    files = {}
    for arm, name in ARMS.items():
        rows = chunks.load(name)
        texts = [r["text"] for r in rows]
        tokens = token_counts(model, texts)
        if max(tokens) > MAX_TOKENS:
            raise SystemExit(f"{name}: a chunk is longer than {MAX_TOKENS} tokens and would be cut")
        vectors = embed_documents(model, texts)
        norms = np.linalg.norm(vectors.astype("f8"), axis=1)
        data = vectors.tobytes()
        (VECTORS / f"{arm}.f32").write_bytes(data)
        files[f"{arm}.f32"] = {
            "sha256": hashlib.sha256(data).hexdigest(), "rows": len(rows), "dim": DIM,
            "chunk_file": name, "chunk_file_sha256": chunk_record["files"][name]["sha256"],
            "tokens": {"min": min(tokens), "max": max(tokens), "total": sum(tokens)},
            "norm": {"min": round(float(norms.min()), 6), "max": round(float(norms.max()), 6)},
            "rows_nearest_to_themselves": self_retrieval(vectors)}
        print(f"{arm}: {len(rows)} vectors, {sum(tokens)} tokens, longest {max(tokens)}, "
              f"{files[f'{arm}.f32']['rows_nearest_to_themselves']} of {len(rows)} nearest to themselves")
    record = {
        "what": "The chunks' vectors, made by baseline/embed.py with the open model. Committed as made; never "
                "hand-edited. A row is a chunk, in its chunk file's row order.",
        "model": MODEL, "format": "little-endian float32, rows of 1,024 numbers, no header",
        "normalized": "each vector has length 1, so the dot product is the cosine",
        "documents": "embedded as they are, with no instruction",
        "query_prompt": QUERY_PROMPT, "max_tokens": MAX_TOKENS, "batch": BATCH, "device": "cpu",
        "arithmetic": "float32 (the stored 16-bit weights, widened)",
        "libraries": versions(), "files": files}
    (VECTORS / "SOURCE.json").write_text(json.dumps(record, indent=1, ensure_ascii=False) + "\n",
                                         encoding="utf-8")


def embed_public_questions():
    """data/public/query_vectors.f32: one vector to a made-up question, in the file's order. Public data."""
    from . import public
    model = load_model()
    qs = public.load()
    data = embed_queries(model, [q["question"] for q in qs]).tobytes()
    out = ROOT / "data" / "public"
    (out / "query_vectors.f32").write_bytes(data)
    record = {"what": "The made-up public questions' vectors, made by baseline/embed.py. Committed as made.",
              "model": MODEL, "query_prompt": QUERY_PROMPT, "rows": len(qs), "dim": DIM,
              "questions_sha256": hashlib.sha256(public.QUESTIONS.read_bytes()).hexdigest(),
              "sha256": hashlib.sha256(data).hexdigest(), "libraries": versions()}
    (out / "query_vectors.json").write_text(json.dumps(record, indent=1) + "\n", encoding="utf-8")
    print(f"{len(qs)} made-up questions embedded")


FROZEN = ROOT / "private" / "frozen"


def embed_frozen():
    """private/frozen/query_vectors.f32: one vector to a test-set case, in the test set's order, with its record.

    Never committed and never uploaded. Nothing made here is printed but counts: no question, and no message of
    an error."""
    from . import ask
    if not ask.at_hand():
        raise SystemExit("Ask's clone is not at hand (no local.json): nothing was embedded")
    model = load_model()
    cases = ask.test_set()
    try:
        texts = [c["question"] for c in cases]
        tokens = token_counts(model, texts)
        if max(tokens) > MAX_TOKENS:
            raise ValueError
        data = embed_queries(model, texts).tobytes()
    except Exception as e:                                  # by type only: a message could echo a question
        raise SystemExit(f"the questions could not be embedded: {type(e).__name__}") from None
    FROZEN.mkdir(parents=True, exist_ok=True)
    (FROZEN / "query_vectors.f32").write_bytes(data)
    record = {"what": "The frozen set's questions as vectors, made by baseline/embed.py. PRIVATE: never "
                      "committed, never uploaded. A row is a case, in the order of `ids`.",
              "model": MODEL, "query_prompt": QUERY_PROMPT, "rows": len(cases), "dim": DIM,
              "ids": [c["id"] for c in cases],
              "test_set_sha256": ask.PINNED["data/test_set_v3.json"],
              "sha256": hashlib.sha256(data).hexdigest(), "libraries": versions()}
    (FROZEN / "query_vectors.json").write_text(json.dumps(record, indent=1) + "\n", encoding="utf-8")
    print(f"{len(cases)} test-set questions embedded into private/frozen/; none longer than {MAX_TOKENS} tokens")


def main(argv):
    if argv[1:] == ["chunks"]:
        embed_chunks()
        return 0
    if argv[1:] == ["public-questions"]:
        embed_public_questions()
        return 0
    if argv[1:] == ["frozen"]:
        embed_frozen()
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
