"""The files the owner uploads to his workspace by hand. Public data only.

By the owner's rule, nothing made from the test set goes to Databricks: no question text, no question's vector,
no states-found record and no case id. What goes up is the public chunks with the vectors made on this Mac, and
the made-up public questions.

  upload/r1.jsonl, r2a.jsonl, r2b.jsonl    each chunk file's rows, with a `vector` of 1,024 numbers added
  upload/public_questions.jsonl            each made-up question's id, text and the states found in it

Two more files are built once the made-up questions have been embedded (baseline/embed.py):

  upload/public_query_vectors.jsonl        each made-up question's id and vector
  upload/local_exact.jsonl                 exact search's top 20 on this Mac, for the notebook to compare with

And two for the Genie table (baseline/genie.py), built from the slices alone:

  upload/claims.jsonl                      the index's public claims, one row a claim
  upload/claims_columns.json               each column's name, type and comment

The files are built from committed files, are not committed themselves, and are scanned by the question-text
test like everything else. data/upload_manifest.json records each one's SHA-256, and the notebook holds the same
hashes: its second cell fails if an uploaded file is not the file built here.

    python3 -m baseline.upload build     write upload/ and data/upload_manifest.json
    python3 -m baseline.upload check     rebuild in memory and compare with the manifest; exit 1 if it differs
"""
import hashlib
import json
import re
import sys
from pathlib import Path

from . import chunks, exact, genie, public, results

ROOT = Path(__file__).resolve().parent.parent
UPLOAD = ROOT / "upload"
MANIFEST = ROOT / "data" / "upload_manifest.json"
PUBLIC_VECTORS = ROOT / "data" / "public" / "query_vectors.f32"      # with its record, query_vectors.json
CHUNK_FILES = {"r1.jsonl": "r1", "r2a.jsonl": "r2a", "r2b.jsonl": "r2b"}


def _number(x):
    """A float32 as text that reads back to the same float32."""
    return format(x, ".9g")


def _line(row, vector=None):
    text = json.dumps(row, ensure_ascii=False, separators=(",", ":"))
    if vector is None:
        return text + "\n"
    return text[:-1] + ',"vector":[' + ",".join(_number(x) for x in vector) + "]}\n"


def public_query_vectors():
    """{question id: vector}, or None while the made-up questions have not been embedded."""
    if not PUBLIC_VECTORS.exists():
        return None
    qs = public.load()
    data = PUBLIC_VECTORS.read_bytes()
    record = json.loads(PUBLIC_VECTORS.with_suffix(".json").read_text(encoding="utf-8"))
    if hashlib.sha256(data).hexdigest() != record["sha256"]:
        raise exact.VectorError("query_vectors.f32 doesn't have the SHA-256 its record gives")
    if hashlib.sha256(public.QUESTIONS.read_bytes()).hexdigest() != record["questions_sha256"]:
        raise exact.VectorError("the made-up questions have changed since their vectors were made")
    vectors = exact.read_f32(data)
    if len(vectors) != len(qs):
        raise exact.VectorError("the made-up questions' vectors are not one to a question")
    return {q["id"]: v for q, v in zip(qs, vectors)}


def build():
    """{file name: bytes}."""
    out = {}
    for name, arm in CHUNK_FILES.items():
        rows, vectors = exact.load(arm)
        out[name] = "".join(_line(r, v) for r, v in zip(rows, vectors)).encode("utf-8")
    qs = public.load()
    out["public_questions.jsonl"] = "".join(
        _line({"id": q["id"], "question": q["question"], "states": q["states"]}) for q in qs).encode("utf-8")
    query_vectors = public_query_vectors()
    if query_vectors is not None:
        out["public_query_vectors.jsonl"] = "".join(
            _line({"id": qid}, v) for qid, v in query_vectors.items()).encode("utf-8")
        out["local_exact.jsonl"] = results.dump(exact.run(query_vectors, {q["id"]: q["states"] for q in qs}))
    claims = genie.rows()
    out["claims.jsonl"] = genie.rows_file(claims)
    out["claims_columns.json"] = genie.columns_file(claims)
    return out


def manifest(files):
    return (json.dumps({
        "what": "The files built by baseline/upload.py for the owner to upload by hand. Public data only: the "
                "chunks with their vectors, the made-up public questions, and the index's public claims as a "
                "table. Nothing made from the test set.",
        "files": {name: {"sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data),
                         **({"rows": data.count(b"\n")} if name.endswith(".jsonl") else {})}
                  for name, data in sorted(files.items())}},
        indent=1) + "\n").encode("utf-8")


NOTEBOOK = ROOT / "notebooks" / "retrieval_baseline.py"
OPTIONAL = ("public_query_vectors.jsonl", "local_exact.jsonl")
GENIE_FILES = ("claims.jsonl", "claims_columns.json")
_EXPECTED = re.compile(r'^    "([a-z0-9_.]+\.jsonl?)": "([0-9a-f]{64}|)",$', re.M)


def notebook_hashes(text):
    """{file name: hash} as the notebook's EXPECTED block holds them; a file not built yet has ""."""
    return dict(_EXPECTED.findall(text))


def stamp(text, files):
    """The notebook's text with each file's hash written into its EXPECTED block."""
    hashes = {name: hashlib.sha256(data).hexdigest() for name, data in files.items()}
    if set(notebook_hashes(text)) != set(CHUNK_FILES) | {"public_questions.jsonl"} | set(OPTIONAL) | set(GENIE_FILES):
        raise ValueError("the notebook's EXPECTED block does not list the upload files")
    return _EXPECTED.sub(lambda m: f'    "{m.group(1)}": "{hashes.get(m.group(1), "")}",', text)


def problems():
    out = []
    files = build()
    try:
        if MANIFEST.read_bytes() != manifest(files):
            out.append("data/upload_manifest.json is not what the upload builder gives")
    except OSError:
        out.append("data/upload_manifest.json is missing")
    text = NOTEBOOK.read_text(encoding="utf-8")
    if stamp(text, files) != text:
        out.append("the notebook's file hashes are not the upload manifest's")
    return out


def main(argv):
    if argv[1:] == ["build"]:
        files = build()
        UPLOAD.mkdir(exist_ok=True)
        for old in UPLOAD.iterdir():
            if old.is_file():
                old.unlink()
        for name, data in files.items():
            (UPLOAD / name).write_bytes(data)
        MANIFEST.write_bytes(manifest(files))
        NOTEBOOK.write_text(stamp(NOTEBOOK.read_text(encoding="utf-8"), files), encoding="utf-8")
        for name, data in sorted(files.items()):
            print(f"{name}: {len(data):,} bytes, sha256 {hashlib.sha256(data).hexdigest()[:16]}")
        return 0
    if argv[1:] == ["check"]:
        bad = problems()
        print("\n".join(bad) if bad else "the upload manifest and the notebook's hashes are what the builder gives")
        return 1 if bad else 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
