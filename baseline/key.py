"""The three files made from the test set that the working repository holds.

They are kept private: the public version holds none of them, and this module can't be run there. It is here
to show how the key was made.

  data/key/cases.json             each case's id, kind and must_cite groups, and the test set's hash. No
                                  question, note, origin or other field of the key.
  data/key/states_found.json      for each case id, the states Ask's own `states_in` finds in its question.
                                  R0 and R3's filter need it.
  data/key/question_hashes.json   SHA-256 hashes of each question's runs of 8 words, with no case ids, for the
                                  question-text scan. A question shorter than 8 words is hashed whole, so its
                                  hash can be guessed from a template. A run the public files hold is left out.

None of the three is question text. Each tells a reader something about the set: which claims it tests, which
states a case names, and hashes a determined reader could attack.

    python3 -m baseline.key build     needs Ask's clone (local.json); prints counts only
    python3 -m baseline.key check     compares the committed files with a fresh build; counts only

Building reads each question in memory, passes it to Ask's `states_in` and hashes its word runs. Nothing is
embedded or scored. No question's text is printed, logged or written: an error names the case's id and the
error's type.
"""
import json
import sys
from pathlib import Path

from . import ask, chunks, guard, slices, where

ROOT = Path(__file__).resolve().parent.parent
KEY = ROOT / "data" / "key"
KINDS = ("answer", "answer_two", "answer_with_advice", "not_settled_or_none_found", "decline")


def _dump(doc):
    return (json.dumps(doc, indent=1, ensure_ascii=False) + "\n").encode("utf-8")


def build():
    """{file name: bytes}. Needs Ask's clone."""
    cases = ask.test_set()
    states = ask.states_module()
    key_cases, found, per_case = [], {}, {}
    for c in cases:
        try:
            if c["kind"] not in KINDS:
                raise ValueError
            groups = [list(g) for g in c["must_cite"]]
            if not all(g and all(isinstance(i, str) for i in g) for g in groups):
                raise ValueError
            key_cases.append({"id": c["id"], "kind": c["kind"], "must_cite": groups})
            found[c["id"]] = states.states_in(c["question"])
            per_case[c["id"]] = guard.run_hashes(c["question"])
        except Exception as e:                      # by id and type only: a message could echo a question
            raise SystemExit(f"{c.get('id', '?')}: {type(e).__name__}") from None
    # A run that the public files themselves hold is the index's text, not a question's (baseline/guard.py).
    every = set().union(*per_case.values())
    public_runs = set()
    for path in sorted(slices.SLICES.glob("*.json")) + [chunks.CHUNKS / name for name in chunks.FILES]:
        public_runs |= guard.hashes_found(guard.read_text(path), every)
    bare = sorted(cid for cid, hs in per_case.items() if not hs - public_runs)
    if bare:
        raise SystemExit("no hash is left to scan for: " + ", ".join(bare))
    hashes = sorted(every - public_runs)
    return {
        "cases.json": _dump({
            "what": "Ask's frozen test set: each case's id, kind and must_cite groups. A group is a list of "
                    "claim ids, and any one of them meets it. No question text. Private repository only.",
            "source": {"repository": "ask-the-index", "commit": ask.COMMIT, "file": "data/test_set_v3.json",
                       "sha256": ask.PINNED["data/test_set_v3.json"]},
            "amendments": {"file": "data/test_set_v3_amendments.json",
                           "sha256": ask.PINNED["data/test_set_v3_amendments.json"],
                           "applied": "nothing: the file's one entry changes a decline gate, not must_cite"},
            "count": len(key_cases), "cases": key_cases}),
        "states_found.json": _dump({
            "what": "For each case id, the states Ask's own states_in finds in the case's question, sorted. "
                    "No question text. Private repository only.",
            "source": {"repository": "ask-the-index", "commit": ask.COMMIT, "file": "ask/states.py",
                       "sha256": ask.PINNED["ask/states.py"], "function": "states_in"},
            "max_states": states.MAX_STATES, "count": len(found), "found": found}),
        "question_hashes.json": _dump({
            "what": "SHA-256 hashes of every test-set question's runs of 8 words, sorted, with no case ids, "
                    "for the question-text scan (baseline/guard.py). Private repository only.",
            "note": "A question shorter than 8 words is hashed whole, so its hash can be guessed from a "
                    "template.",
            "words": "runs of letters and digits, in lower case, joined by one space",
            "left_out": "the hashes of runs that the public state files or the chunk files hold, which are "
                        "the index's text: " + str(len(public_runs)),
            "test_set_sha256": ask.PINNED["data/test_set_v3.json"],
            "run": guard.RUN, "count": len(hashes), "hashes": hashes}),
    }


def load_cases(path=KEY / "cases.json"):
    return json.loads(Path(path).read_text(encoding="utf-8"))["cases"]


def load_states_found(path=KEY / "states_found.json"):
    return json.loads(Path(path).read_text(encoding="utf-8"))["found"]


def problems():
    """What differs between the committed key files and a fresh build. Needs Ask's clone."""
    out = []
    for name, data in build().items():
        try:
            if (KEY / name).read_bytes() != data:
                out.append(f"{name} is not what the builder gives")
        except OSError:
            out.append(f"{name} is missing")
    return out


def main(argv):
    if argv[1:] not in (["build"], ["check"]):
        print(__doc__)
        return 2
    if where.PUBLIC:
        print(where.skipped("the test set's key (data/key/)"))
        return 0 if argv[1] == "check" else 1
    if not ask.at_hand():
        print("skipped: Ask's clone is not at hand (no local.json)")
        return 0
    if argv[1] == "check":
        bad = problems()
        print("\n".join(bad) if bad else "the key files are what the builder gives")
        return 1 if bad else 0
    KEY.mkdir(parents=True, exist_ok=True)
    files = build()
    for name, data in files.items():
        (KEY / name).write_bytes(data)
    cases = json.loads(files["cases.json"])["cases"]
    found = json.loads(files["states_found.json"])["found"]
    by_kind, by_count = {}, {}
    for c in cases:
        by_kind[c["kind"]] = by_kind.get(c["kind"], 0) + 1
    for states in found.values():
        n = min(len(states), 3)
        by_count[n] = by_count.get(n, 0) + 1
    print(f"cases: {len(cases)}; by kind: {by_kind}")
    print(f"groups: {sum(len(c['must_cite']) for c in cases)}; cases with a group: "
          f"{sum(1 for c in cases if c['must_cite'])}")
    print(f"states found: none in {by_count.get(0, 0)} cases, one in {by_count.get(1, 0)}, "
          f"two in {by_count.get(2, 0)}, more than two in {by_count.get(3, 0)}")
    doc = json.loads(files["question_hashes.json"])
    print(f"question hashes: {doc['count']}; {doc['left_out']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
