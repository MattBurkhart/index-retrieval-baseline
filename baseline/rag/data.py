"""The three chunk files over the refreshed claims, by the measurement's own builder (baseline/chunks.py).

Nothing of the design changes: one chunk to a claim, and windows of 1,000 and 2,000 characters. Only the state
files differ, and the folder the files are written to.

    python3 -m baseline.rag.data build     write data/rag/chunks/
    python3 -m baseline.rag.data check     say what differs from a fresh build; exit 1 if anything does
"""
import json
import sys

from .. import chunks, slices
from . import CHUNKS, SLICES, SOURCE_SHA256


def build():
    """{file name: bytes} for the three chunk files and their SOURCE.json."""
    return chunks.build(SLICES, SOURCE_SHA256)


def problems():
    return [f"data/rag/chunks/{line}" for line in chunks.problems(CHUNKS, SLICES, SOURCE_SHA256)]


def load_slices():
    """{state code: state file}, every file verified."""
    return slices.load_all(SLICES, SOURCE_SHA256)


def rows():
    """{chunk file: its number of rows}, from the committed record."""
    record = json.loads((CHUNKS / "SOURCE.json").read_text(encoding="utf-8"))
    return {name: record["files"][name]["rows"] for name in chunks.FILES}


def main(argv):
    if argv[1:] == ["build"]:
        CHUNKS.mkdir(parents=True, exist_ok=True)
        for name, data in build().items():
            (CHUNKS / name).write_bytes(data)
        record = json.loads((CHUNKS / "SOURCE.json").read_text(encoding="utf-8"))
        for name in chunks.FILES:
            f = record["files"][name]
            print(f"{name}: {f['rows']} rows, {f['chars']} characters, sha256 {f['sha256'][:16]}")
        return 0
    if argv[1:] == ["check"]:
        bad = problems()
        print("\n".join(bad) if bad else "the refreshed chunk files are what the builder gives")
        return 1 if bad else 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
