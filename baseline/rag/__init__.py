"""The refreshed claims, for the answering notebook: beside the measurement's files, and apart from them.

The measurement stands on data/slices/, data/chunks/ and data/vectors/, which are the index's claims as Ask
pinned them on 10 December 2026. Nothing here changes them. What is here is the same three things again, built
from the index's release of 16 December 2026 as Ask pins it, in a folder of their own:

  data/rag/slices/     the 51 state files and their SOURCE.json, byte for byte Ask's (baseline/rag/take.py)
  data/rag/chunks/     the three chunk files, by the measurement's own builder (baseline/rag/data.py)
  data/rag/vectors/    their vectors, by the same open model, offline (baseline/rag/embed.py)
  upload/rag/          the nine files the owner uploads by hand; not committed (baseline/rag/upload.py)
  data/rag/upload_manifest.json     each upload file's SHA-256
  notebooks/rag_refresh.py          the refresh notebook, made by code from the measurement's notebook
                                    (baseline/rag/refresh.py)

Public data only. Nothing here is made from Ask's test set, and nothing here reads it.

This package is not part of the public version: public/ALLOWLIST.txt leaves it out, with everything it builds.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
DATA = ROOT / "data" / "rag"
SLICES = DATA / "slices"
CHUNKS = DATA / "chunks"
VECTORS = DATA / "vectors"
MANIFEST = DATA / "upload_manifest.json"
UPLOAD = ROOT / "upload" / "rag"
NOTEBOOK = ROOT / "notebooks" / "rag_refresh.py"

# Ask's commit that pins the index's release, on Ask's `main` since 16 December 2026, 23:51 PST.
ASK_COMMIT = "a5b8e0cffd059829b21f24d479a6a9499dc6fa8b"
# data/slices/SOURCE.json at that commit, as Ask's own SHA256SUMS.txt records it there.
SOURCE_SHA256 = "a401e89aa34d70417f7e0de076866fcd4699b0860576c354226e6832037874db"
# What that SOURCE.json has to say of the index: the release's commit and its export's hash.
INDEX_COMMIT = "9f75536acb8f626d52223bc715282268cee61cfb"
EXPORT_SHA256 = "56a8262fe4bd2fe1bbb1da471bed6d5a30877fb762e5838a79eaa9baf2e939bc"
