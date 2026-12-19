"""Take the refreshed state files from a clone of Ask, at Ask's commit that pins the index's release.

    python3 -m baseline.rag.take <a clone of ask-the-index>     write data/rag/slices/
    python3 -m baseline.rag.take check                          check the committed files; needs no clone

The clone is read with `git --no-optional-locks show <commit>:<path>` and in no other way: nothing in it is
checked out, fetched or changed. Only two kinds of path are ever asked for: Ask's sums file, and a file under
data/slices/. Ask's test set is not one of them, and `show` refuses any other path.

Nothing is written unless everything matches:

  - SOURCE.json has the SHA-256 pinned in baseline/rag/__init__.py, and Ask's own sums file gives it the same;
  - it names the index's release by its commit and its export's hash;
  - each of the 51 state files has the SHA-256 that SOURCE.json records, and that Ask's sums file records.

Ask's PIN_LOG.json is not taken: it is Ask's own log of its pins, and nothing here reads it.
"""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

from .. import slices
from . import ASK_COMMIT, EXPORT_SHA256, INDEX_COMMIT, SLICES, SOURCE_SHA256

SUMS = "SHA256SUMS.txt"
FOLDER = "data/slices/"
_STATE_FILE = re.compile(r"[a-z]+(?:-[a-z]+)*\.json")


class TakeError(Exception):
    """The clone doesn't hold the files pinned here. Nothing is written."""


def show(clone, path):
    """One file's bytes at Ask's commit. Only the sums file and data/slices/ may be asked for."""
    name = path[len(FOLDER):] if path.startswith(FOLDER) else None
    if path != SUMS and name != "SOURCE.json" and not (name and _STATE_FILE.fullmatch(name)):
        raise TakeError("only Ask's sums file and its state files are read")
    r = subprocess.run(["git", "--no-optional-locks", "-C", str(clone), "show", f"{ASK_COMMIT}:{path}"],
                       capture_output=True)
    if r.returncode != 0:
        raise TakeError(f"{path} can't be read at Ask's commit")
    return r.stdout


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def check_source(source):
    """Raise TakeError unless a SOURCE.json names the index's release and 51 state files."""
    if source["index"]["commit_full"] != INDEX_COMMIT or source["export_sha256"] != EXPORT_SHA256:
        raise TakeError("SOURCE.json doesn't name the index's release")
    names = list(source["files"])
    if len(names) != 51 or not all(_STATE_FILE.fullmatch(n) for n in names):
        raise TakeError("SOURCE.json doesn't name 51 state files")


def take(clone):
    """{file name: bytes}: SOURCE.json and the 51 state files, every hash checked three ways."""
    sums = {}
    for line in show(clone, SUMS).decode("utf-8").splitlines():
        digest, _, path = line.partition("  ")
        if path.startswith(FOLDER):
            sums[path] = digest
    source_bytes = show(clone, FOLDER + "SOURCE.json")
    if _sha(source_bytes) != SOURCE_SHA256 or sums.get(FOLDER + "SOURCE.json") != SOURCE_SHA256:
        raise TakeError("SOURCE.json doesn't have the pinned SHA-256, here or in Ask's sums file")
    source = json.loads(source_bytes)
    check_source(source)
    out = {"SOURCE.json": source_bytes}
    for name, rec in source["files"].items():
        data = show(clone, FOLDER + name)
        if not _sha(data) == rec["sha256"] == sums.get(FOLDER + name):
            raise TakeError(f"{name} doesn't have the SHA-256 that SOURCE.json and Ask's sums file record")
        out[name] = data
    return out


def problems(slices_dir=SLICES):
    """What is wrong with the committed files; an empty list if nothing is. Needs no clone."""
    try:
        check_source(slices.load_source(slices_dir, SOURCE_SHA256))
        slices.load_all(slices_dir, SOURCE_SHA256)
        names = {p.name for p in Path(slices_dir).iterdir()}
        if names != set(slices.load_source(slices_dir, SOURCE_SHA256)["files"]) | {"SOURCE.json"}:
            return ["data/rag/slices/ holds a file that SOURCE.json doesn't name, or lacks one"]
    except (slices.SliceError, TakeError) as e:
        return [str(e)]
    return []


def main(argv):
    if argv[1:] == ["check"]:
        bad = problems()
        print("\n".join(bad) if bad else "the refreshed state files are the ones Ask pins")
        return 1 if bad else 0
    if len(argv) == 2:
        files = take(argv[1])
        SLICES.mkdir(parents=True, exist_ok=True)
        for old in SLICES.iterdir():
            old.unlink()
        for name, data in files.items():
            (SLICES / name).write_bytes(data)
        source = json.loads(files["SOURCE.json"])
        print(f"{len(files) - 1} state files and SOURCE.json, from Ask at {ASK_COMMIT[:7]}: "
              f"{sum(r['claims'] for r in source['files'].values())} claims, data date {source['data_date'][0]}")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
