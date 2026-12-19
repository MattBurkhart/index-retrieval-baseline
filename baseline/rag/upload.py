"""The nine files the owner uploads for the refresh, by hand. Public data only.

Eight are the files of the measurement's run, built again over the refreshed claims (baseline/upload.py):

  upload/rag/r1.jsonl, r2a.jsonl, r2b.jsonl    each refreshed chunk file's rows, with its vector
  upload/rag/public_questions.jsonl            the made-up questions: the same bytes as before
  upload/rag/public_query_vectors.jsonl        their vectors: the same bytes as before
  upload/rag/local_exact.jsonl                 exact search's top 20 on this Mac, over the refreshed vectors
  upload/rag/claims.jsonl                      the refreshed claims, one row a claim, for the table for Genie
  upload/rag/claims_columns.json               each column's name, type and comment

The ninth is new, and is what the answering notebook reads its claims from:

  upload/rag/state_files.jsonl                 the 51 refreshed state files and their SOURCE.json, one to a line

Each line of the ninth holds a file's name, its SHA-256 and its text, whole. `unbundle` gives the files back
byte for byte and fails closed: SOURCE.json must have the pinned hash, and every state file the hash that
SOURCE.json records. The answering notebook is to read it the same way.

Nothing here is made from the test set. The files are not committed; data/rag/upload_manifest.json records each
one's SHA-256, and the refresh notebook holds the same hashes: its cell 3 fails if an uploaded file is not the
file built here.

    python3 -m baseline.rag.upload build     write upload/rag/, the manifest and notebooks/rag_refresh.py
    python3 -m baseline.rag.upload check     rebuild in memory and compare; exit 1 if anything differs
"""
import hashlib
import json
import sys
from pathlib import Path

from .. import exact, genie, public, results, slices, upload
from . import CHUNKS, MANIFEST, NOTEBOOK, SLICES, SOURCE_SHA256, UPLOAD, VECTORS, data

BUNDLE = "state_files.jsonl"
# In the order the notebook lists them: the eight of the measurement's run, then the bundle.
FILES = ("r1.jsonl", "r2a.jsonl", "r2b.jsonl", "public_questions.jsonl", "public_query_vectors.jsonl",
         "local_exact.jsonl", "claims.jsonl", "claims_columns.json", BUNDLE)
SAME_AS_BEFORE = ("public_questions.jsonl", "public_query_vectors.jsonl")


class BundleError(Exception):
    """The bundle is not the pinned state files. Nothing is read from it."""


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def bundle(slices_dir=SLICES, pinned=SOURCE_SHA256):
    """state_files.jsonl: SOURCE.json first, then each state file in SOURCE.json's order."""
    source = slices.load_source(slices_dir, pinned)
    slices.load_all(slices_dir, pinned)                             # every file verified before any is bundled
    lines = []
    for name in ["SOURCE.json"] + list(source["files"]):
        raw = (Path(slices_dir) / name).read_bytes()
        text = raw.decode("utf-8")
        if text.encode("utf-8") != raw:
            raise BundleError(f"{name} would not come back byte for byte")
        row = {"file": name, "sha256": _sha(raw), "text": text}
        if name != "SOURCE.json":
            row["state"] = source["files"][name]["state"]
        lines.append(json.dumps(row, ensure_ascii=False, separators=(",", ":")))
    return ("\n".join(lines) + "\n").encode("utf-8")


def unbundle(data, pinned=SOURCE_SHA256):
    """{file name: bytes} from the bundle's bytes, after every hash is checked. Fails closed."""
    try:
        rows = [json.loads(line) for line in data.decode("utf-8").splitlines()]
        files = {r["file"]: r["text"].encode("utf-8") for r in rows}
        if len(files) != len(rows) or rows[0]["file"] != "SOURCE.json":
            raise BundleError("the bundle repeats a file, or doesn't begin with SOURCE.json")
        if _sha(files["SOURCE.json"]) != pinned or any(_sha(files[r["file"]]) != r["sha256"] for r in rows):
            raise BundleError("a file in the bundle doesn't have its SHA-256")
        source = json.loads(files["SOURCE.json"])
        if set(files) != set(source["files"]) | {"SOURCE.json"}:
            raise BundleError("the bundle's files are not the ones SOURCE.json names")
        for r in rows[1:]:
            rec = source["files"][r["file"]]
            if r["sha256"] != rec["sha256"] or r["state"] != rec["state"]:
                raise BundleError(f"{r['file']} is not the file SOURCE.json records")
    except (ValueError, KeyError, TypeError, IndexError, AttributeError):
        raise BundleError("the bundle is not of the shape expected") from None
    return files


def build():
    """{file name: bytes}, in the order of FILES."""
    out = {}
    for name, arm in upload.CHUNK_FILES.items():
        rows, vectors = exact.load(arm, VECTORS, CHUNKS)
        out[name] = "".join(upload._line(r, v) for r, v in zip(rows, vectors)).encode("utf-8")
    all_slices = data.load_slices()
    qs = public.load(claim_ids={cid for d in all_slices.values() for cid in d["page"]["lines"]})
    out["public_questions.jsonl"] = "".join(
        upload._line({"id": q["id"], "question": q["question"], "states": q["states"]}) for q in qs).encode("utf-8")
    query_vectors = upload.public_query_vectors()
    if query_vectors is None:
        raise exact.VectorError("the made-up questions' vectors are not there")
    out["public_query_vectors.jsonl"] = "".join(
        upload._line({"id": qid}, v) for qid, v in query_vectors.items()).encode("utf-8")
    out["local_exact.jsonl"] = results.dump(
        exact.run(query_vectors, {q["id"]: q["states"] for q in qs}, VECTORS, CHUNKS))
    claims = genie.rows(all_slices)
    out["claims.jsonl"] = genie.rows_file(claims)
    out["claims_columns.json"] = genie.columns_file(claims)
    out[BUNDLE] = bundle()
    return {name: out[name] for name in FILES}


def manifest(files):
    return (json.dumps({
        "what": "The files built by baseline/rag/upload.py for the owner to upload by hand, for the refresh. "
                "Public data only: the refreshed chunks with their vectors, the made-up public questions, the "
                "refreshed claims as a table, and the 51 refreshed state files as one bundle. Nothing made from "
                "the test set.",
        "slices_source_sha256": SOURCE_SHA256,
        "files": {name: {"sha256": _sha(body), "bytes": len(body),
                         **({"rows": body.count(b"\n")} if name.endswith(".jsonl") else {})}
                  for name, body in sorted(files.items())}},
        indent=1) + "\n").encode("utf-8")


def problems(files=None):
    from . import refresh
    out = []
    files = build() if files is None else files
    try:
        if MANIFEST.read_bytes() != manifest(files):
            out.append("data/rag/upload_manifest.json is not what the upload builder gives")
    except OSError:
        out.append("data/rag/upload_manifest.json is missing")
    try:
        if NOTEBOOK.read_text(encoding="utf-8") != refresh.notebook(files):
            out.append("notebooks/rag_refresh.py is not what the generator gives")
    except OSError:
        out.append("notebooks/rag_refresh.py is missing")
    before = json.loads(upload.MANIFEST.read_text(encoding="utf-8"))["files"]
    for name in SAME_AS_BEFORE:
        if _sha(files[name]) != before[name]["sha256"]:
            out.append(f"{name} is not the file of the measurement's run")
    return out


def main(argv):
    from . import refresh
    if argv[1:] == ["build"]:
        files = build()
        UPLOAD.mkdir(parents=True, exist_ok=True)
        for old in UPLOAD.iterdir():
            if old.is_file():
                old.unlink()
        for name, body in files.items():
            (UPLOAD / name).write_bytes(body)
        MANIFEST.write_bytes(manifest(files))
        NOTEBOOK.write_text(refresh.notebook(files), encoding="utf-8")
        for name, body in files.items():
            print(f"{name}: {len(body):,} bytes, sha256 {_sha(body)}")
        return 0
    if argv[1:] == ["check"]:
        bad = problems()
        print("\n".join(bad) if bad else "the refresh's upload manifest and its notebook are what the builders give")
        return 1 if bad else 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
