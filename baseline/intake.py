"""Taking in what the notebook wrote: three files the owner downloads from his volume into
results/databricks/<run id>/, committed as downloaded.

  results.jsonl      for each arm and made-up question: the question's id and up to 20 chunk ids with scores
  results.sha256     the SHA-256 of results.jsonl, as the notebook computed it
  run_record.json    times, durations, index and model names, row counts and the comparison with exact search

The intake refuses the folder if results.jsonl holds any string that is not an arm's name, a made-up question's
id or a chunk's id; if the hash does not match; if a case id is one of the frozen set's; or if the run record
holds an account identifier. Every number here came out of Databricks, so by the owner's rule it is kept private
unless Databricks gives written permission. No table for the showcase is built from it, and the public version
holds no download.

    python3 -m baseline.intake results/databricks/<run id>
"""
import hashlib
import json
import sys
from pathlib import Path

from . import guard, public, results


class IntakeError(Exception):
    """The downloaded files are not what the notebook should have written. Nothing is used."""


def take(folder):
    """{arm: {question id: [(chunk id, score)]}} and the run record, after every check."""
    folder = Path(folder)
    data = (folder / "results.jsonl").read_bytes()
    want = (folder / "results.sha256").read_text(encoding="utf-8").split()[0]
    if hashlib.sha256(data).hexdigest() != want:
        raise IntakeError("results.jsonl doesn't have the SHA-256 the notebook recorded")
    if guard.CASE_PREFIX.encode() in data:
        raise IntakeError("results.jsonl names a case of the frozen set, which never goes to Databricks")
    ranked = results.parse(data, [q["id"] for q in public.load()])
    record_text = (folder / "run_record.json").read_text(encoding="utf-8")
    record = json.loads(record_text)
    kinds = guard.identifier_hits(record_text)
    if kinds:
        raise IntakeError("run_record.json holds " + ", ".join(kinds))
    return ranked, record


def main(argv):
    if len(argv) != 2:
        print(__doc__)
        return 2
    try:
        ranked, record = take(argv[1])
    except (IntakeError, results.ResultsError, OSError, ValueError) as e:
        print(f"refused: {e}")
        return 1
    for arm, by_case in ranked.items():
        print(f"{arm}: {len(by_case)} questions, {sum(len(h) for h in by_case.values())} results")
    print("taken in. These numbers are kept private: they came out of Databricks.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
