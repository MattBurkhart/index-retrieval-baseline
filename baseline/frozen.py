"""The measurement: Ask's frozen 75, scored on this Mac for R0 to R3, and nowhere else.

    python3 -m baseline.frozen run       search and score; needs the questions' vectors in private/frozen/
    python3 -m baseline.frozen check     compare what is committed with a rebuild; exit 1 if it differs

The questions' vectors are made by `baseline.embed frozen` into private/, which git ignores. They are never
committed and never uploaded. `run` searches the committed chunk vectors with them, exactly: every chunk's
score is computed and none is skipped. It writes results/frozen/:

  results.jsonl   for each arm and case: the case's id and 20 chunk ids with their scores. No text.
  SOURCE.json     what was run, and the SHA-256 of every file it was run from
  scores.json     the measures of docs/design.md, as the scorer gives them
  tables.md       the same, as tables

A clean clone has no question vector, so its rebuild starts from results.jsonl, the way it starts from a file
a model or Databricks made: `check` rebuilds scores.json and tables.md from it, the chunk
files and the key. Where the vectors are at hand, `check` also runs the search again and compares.

Nothing here reads, prints or writes a question's text. Cases are named by id.
"""
import hashlib
import json
import sys
from pathlib import Path

from . import chunks, exact, key, r0, results, score, slices, tables, where

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "results" / "frozen"
PRIVATE = ROOT / "private" / "frozen"
ARMS = ("R1", "R2a", "R2b", "R3")
TOGETHER = {"the three answer kinds": ("answer", "answer_two", "answer_with_advice")}
FILES = ("results.jsonl", "SOURCE.json", "scores.json", "tables.md")

TITLE = "The frozen 75 on this Mac: R0 to R3"
NOTE = ("Ask's frozen test set, 75 cases, scored on this Mac only. R0 is Ask as it is: the states "
        "its own function finds, and every claim of those states. R1, R2a and R2b are exact nearest-neighbour "
        "search over the open model's vectors of the three chunkings, top 20. R3 is R1 filtered to the states "
        "found. Nothing here came out of Databricks, and no model wrote an answer: only retrieval is measured. "
        "The measures were fixed at stop 1, before any run, and no target was set. Cases are named by id; no "
        "question's text is in this file.")


class FrozenError(Exception):
    """The questions' vectors are missing, changed or not for these cases. Nothing is scored."""


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def at_hand(private=PRIVATE):
    return (Path(private) / "query_vectors.f32").is_file() and (Path(private) / "query_vectors.json").is_file()


def query_vectors(private=PRIVATE):
    """({case id: vector}, the vectors' record), after the checks: the file against its record, the record
    against the committed key."""
    record = json.loads((Path(private) / "query_vectors.json").read_text(encoding="utf-8"))
    data = (Path(private) / "query_vectors.f32").read_bytes()
    if hashlib.sha256(data).hexdigest() != record["sha256"]:
        raise FrozenError("the questions' vectors don't have the SHA-256 their record gives")
    doc = json.loads((key.KEY / "cases.json").read_text(encoding="utf-8"))
    if record["test_set_sha256"] != doc["source"]["sha256"]:
        raise FrozenError("the questions' vectors were made from another test set")
    ids = [c["id"] for c in doc["cases"]]
    vectors = exact.read_f32(data)
    if record["ids"] != ids or len(vectors) != len(ids):
        raise FrozenError("the questions' vectors are not one to a case, in the key's order")
    made_with = json.loads((exact.VECTORS / "SOURCE.json").read_text(encoding="utf-8"))
    if record["model"] != made_with["model"] or record["query_prompt"] != made_with["query_prompt"]:
        raise FrozenError("the questions' vectors were not made as the chunks' record says queries are made")
    return dict(zip(ids, vectors)), record


def marks(private=PRIVATE, rows=(0, 37, 74), numbers=3):
    """For a few of the questions' vectors, their first numbers as they would show in a file: as float32 bytes,
    and as text in the two forms this repository writes a number."""
    data = (Path(private) / "query_vectors.f32").read_bytes()
    out = []
    for row in rows:
        start = row * 4 * exact.DIM
        chunk = data[start:start + 4 * numbers]
        values = exact.read_f32(chunk, numbers)[0]
        out.append(chunk)
        for form in (lambda x: format(x, ".9g"), repr):
            for joiner in (",", ", "):
                out.append(joiner.join(form(x) for x in values).encode("utf-8"))
    return out


def leaks(paths, private=PRIVATE):
    """The files among `paths` that hold the start of a question's vector, as bytes or as text. A screen: it
    knows the forms this repository writes, and no other."""
    wanted = marks(private)
    return [str(p) for p in paths if any(m in Path(p).read_bytes() for m in wanted)]


def search(private=PRIVATE):
    """(a results file's bytes, the vectors' record): exact search for the four arms, 75 cases each."""
    vectors, record = query_vectors(private)
    return results.dump(exact.run(vectors, key.load_states_found())), record


def source(data, record):
    """SOURCE.json: what the search was run from. It holds hashes, names and counts, and no vector."""
    vector_record = json.loads((exact.VECTORS / "SOURCE.json").read_text(encoding="utf-8"))
    doc = {
        "what": "Exact nearest-neighbour search on this Mac, for Ask's frozen 75 cases, by baseline/frozen.py. "
                "results.jsonl is committed as the search made it. scores.json and tables.md are rebuilt from "
                "it, the chunk files and the key.",
        "ruling": "The frozen 75 are scored on the Mac only. Nothing here went to Databricks.",
        "arms": {"R1": "686 chunks, one to a claim", "R2a": "634 windows of 1,000 characters, 200 of overlap",
                 "R2b": "324 windows of 2,000 characters, 400 of overlap",
                 "R3": "R1's chunks, filtered to the states Ask's states_in finds; no filter where it finds none"},
        "search": "the dot product of vectors of length 1, which is the cosine; every chunk scored; top 20; "
                  "ties broken by chunk id; scores rounded to six places",
        "results_sha256": hashlib.sha256(data).hexdigest(),
        "cases": record["rows"],
        "question_vectors": {
            "where": "private/frozen/query_vectors.f32, which git ignores: never committed, never uploaded",
            "sha256": record["sha256"], "model": record["model"], "query_prompt": record["query_prompt"],
            "libraries": record["libraries"]},
        "chunk_vectors": {name: f["sha256"] for name, f in vector_record["files"].items()},
        "chunk_vectors_record_sha256": _sha(exact.VECTORS / "SOURCE.json"),
        "chunk_files_record_sha256": _sha(chunks.CHUNKS / "SOURCE.json"),
        "key": {name: _sha(key.KEY / name) for name in ("cases.json", "states_found.json")},
    }
    return (json.dumps(doc, indent=1, ensure_ascii=False) + "\n").encode("utf-8")


def not_complete(cases, ranked, rows, k):
    """The ids of the cases with a group that is not met by the top k chunks."""
    held = {r["chunk_id"]: chunks.claims_held(r) for r in rows}
    out = []
    for c in cases:
        got = {i for cid, _ in ranked[c["id"]][:k] for i in held[cid]}
        if c["must_cite"] and not all(any(i in got for i in g) for g in c["must_cite"]):
            out.append(c["id"])
    return out


def measures(data):
    """({arm: the scorer's output}, {arm: {k: ids of the cases not complete}}) from a results file's bytes."""
    cases, found = key.load_cases(), key.load_states_found()
    ranked = results.parse(data, [c["id"] for c in cases])
    if tuple(ranked) != ARMS:
        raise FrozenError("the results are not for exactly the four arms")
    all_slices, names = slices.load_all(), slices.state_names()
    scored = {"R0": score.score_r0(cases, found, all_slices, names, chunks.load("r1.jsonl"), TOGETHER)}
    r0_got = {c["id"]: set(r0.retrieve(found[c["id"]], all_slices)) for c in cases}
    missed = {"R0": {"all": [c["id"] for c in cases if c["must_cite"]
                             and not all(any(i in r0_got[c["id"]] for i in g) for g in c["must_cite"])]}}
    for arm in ARMS:
        rows = chunks.load(results.ARM_CHUNKS[arm])
        scored[arm] = score.score_arm(cases, ranked[arm], rows, TOGETHER)
        missed[arm] = {str(k): not_complete(cases, ranked[arm], rows, k) for k in score.KS}
    return scored, missed


def _missed_table(missed):
    out = ["", "## The cases not complete, by id", "",
           "A case is listed where at least one of its groups is not met. This is the second table's count, "
           "named. It is a list and no new measure, added at stop 3b before any result was seen.", "",
           "| Arm | k | Cases not complete |", "|---|---|---|"]
    for arm, by_k in missed.items():
        for k, ids in by_k.items():
            out.append(f"| {arm} | {k} | {', '.join(ids) if ids else 'none'} |")
    return "\n".join(out) + "\n"


def computed(data):
    """{file name: bytes} for scores.json and tables.md, from a results file's bytes."""
    scored, missed = measures(data)
    text = tables.render(TITLE, NOTE, key.load_cases(), scored) + _missed_table(missed)
    doc = {"scored": scored, "not_complete": missed}
    return {"scores.json": (json.dumps(doc, indent=1) + "\n").encode("utf-8"), "tables.md": text.encode("utf-8")}


def problems(out=OUT, private=PRIVATE):
    """What differs between the committed files and a rebuild. The second value says whether the search itself
    was run again, which needs the questions' vectors."""
    out, bad = Path(out), []
    try:
        data = (out / "results.jsonl").read_bytes()
        record = json.loads((out / "SOURCE.json").read_text(encoding="utf-8"))
    except OSError:
        return ["results/frozen/ is missing a file"], False
    if hashlib.sha256(data).hexdigest() != record["results_sha256"]:
        bad.append("results/frozen/results.jsonl doesn't have the SHA-256 its record gives")
    for name, want in computed(data).items():
        try:
            if (out / name).read_bytes() != want:
                bad.append(f"results/frozen/{name} is not what the code rebuilds")
        except OSError:
            bad.append(f"results/frozen/{name} is missing")
    searched = at_hand(private)
    if searched:
        again, vectors = search(private)
        if again != data:
            bad.append("results/frozen/results.jsonl is not what the search gives from the questions' vectors")
        if source(again, vectors) != (out / "SOURCE.json").read_bytes():
            bad.append("results/frozen/SOURCE.json is not what the code rebuilds")
    return bad, searched


def main(argv):
    if where.PUBLIC and argv[1:] in (["run"], ["check"]):
        print(where.skipped("the measurement's results by case (results/frozen/)"))
        return 0 if argv[1] == "check" else 1
    if argv[1:] == ["run"]:
        if not at_hand():
            print("the questions' vectors are not at hand: run .venv/bin/python -m baseline.embed frozen")
            return 1
        try:
            data, record = search()
        except (FrozenError, exact.VectorError, results.ResultsError) as e:
            print(f"refused: {e}")
            return 1
        OUT.mkdir(parents=True, exist_ok=True)
        files = dict({"results.jsonl": data, "SOURCE.json": source(data, record)}, **computed(data))
        for name, content in files.items():
            (OUT / name).write_bytes(content)
        print(f"wrote {OUT.relative_to(ROOT)}: {len(ARMS)} arms, {record['rows']} cases each")
        return 0
    if argv[1:] == ["check"]:
        bad, searched = problems()
        if bad:
            print("\n".join(bad))
            return 1
        print("the frozen set's scores and tables are what the code rebuilds from the committed results"
              + ("; and the results are what the search gives" if searched
                 else " (the search was not run again: the questions' vectors are not at hand)"))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
