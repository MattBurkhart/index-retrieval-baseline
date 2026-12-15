"""What is computed from a download the owner made on Databricks. Kept private, with the download.

    python3 -m baseline.databricks build first-look     write results/databricks_computed/first-look/
    python3 -m baseline.databricks check                compare every committed run with a rebuild

The download is three files in results/databricks/<run id>/, committed as downloaded (baseline/intake.py). This
module reads them and nothing else from Databricks, and writes results/databricks_computed/<run id>/:

  scores.json   the measures, on the 38 made-up public questions and their made-up key
  tables.md     the same as tables, with the comparisons below

**Every number here came out of Databricks. By the owner's rule it is kept private unless Databricks gives
written permission.** So the public version holds no download and nothing computed from one, no table for the
showcase is built from it, and no public text holds any of it: a test reads them.

The made-up questions and their key are the session's own, written from public claims. They are not Ask's test
set and say nothing about it. The frozen 75 never went to Databricks.

What is compared:
  - each of Databricks' rankings over the Mac's vectors (R1, R2a, R2b, R3) with exact search on the Mac over the
    same vectors (computed here from the files, not taken from the notebook's own count);
  - the index Databricks embedded itself (R1m, R3m) with the index over the Mac's vectors (R1, R3);
  - hybrid search (R1h, R3h) with plain search over the same index (R1m, R3m).
"""
import hashlib
import json
import sys
from pathlib import Path

from . import chunks, intake, public, results, score, slices, tables, upload, where

ROOT = Path(__file__).resolve().parent.parent
DOWNLOADS = ROOT / "results" / "databricks"
COMPUTED = ROOT / "results" / "databricks_computed"
SELF, OTHERS = ("R1", "R2a", "R2b", "R3"), ("R1m", "R3m", "R1h", "R3h")
PAIRS = (("R1m", "R1", "embedded by Databricks, against the Mac's vectors"),
         ("R3m", "R3", "the same, both with the state filter"),
         ("R1h", "R1m", "hybrid search, against plain search over the same index"),
         ("R3h", "R3m", "the same, both with the state filter"))
KS = (1, 5, 10, 20)

PRIVATE_LINE = ("**PRIVATE to this repository. Every number in this file came out of Databricks, and none may "
                "go into public text unless Databricks gives written permission.**")
NOTE = (PRIVATE_LINE + " The questions are the 38 made-up public ones, and the key is the session's own "
        "reading of the public claims. This is not Ask's test set and says nothing about it: the frozen 75 never "
        "went to Databricks, and they are scored on the Mac in `results/frozen/`. R0 is computed on the Mac. "
        "R1, R2a, R2b and R3 are Databricks' search over the vectors the Mac made. R1m and R3m are its search "
        "over an index it embedded itself, with the questions sent as text. R1h and R3h are hybrid search over "
        "that index.")


def agreement(a, b):
    """How far ranking `a` agrees with ranking `b`, over the questions: {case: [(chunk id, score)]} each."""
    out = {"questions": len(a)}
    for k in KS:
        shared = [len({c for c, _ in a[q][:k]} & {c for c, _ in b[q][:k]}) for q in a]
        returned = [min(k, len(b[q])) for q in a]
        out[f"top_{k}"] = {"same_set": sum(s == n == min(k, len(a[q])) for s, n, q in zip(shared, returned, a)),
                           "shared": sum(shared), "of": sum(returned)}
    out["same_order_top_20"] = sum([c for c, _ in a[q]] == [c for c, _ in b[q]] for q in a)
    return out


def score_relation(theirs, mine):
    """Whether Databricks' score is 1 / (1 + squared distance) of the Mac's cosine, hit by hit: the count of hits
    compared, how many have the Mac's own score, and the largest gap from that formula."""
    hits = same = 0
    gap = 0.0
    for q in theirs:
        cos = dict(mine[q])
        for cid, s in theirs[q]:
            if cid not in cos:
                continue
            hits += 1
            same += abs(s - cos[cid]) < 5e-7
            gap = max(gap, abs(s - 1 / (1 + (2 - 2 * cos[cid]))))
    return {"hits": hits, "with_the_macs_score": same, "largest_gap_from_formula": round(gap, 6)}


def computed(folder):
    """{file name: bytes} for a run's scores.json and tables.md, from its three downloaded files."""
    ranked, record = intake.take(folder)
    questions = public.load()
    if tuple(sorted(ranked)) != tuple(sorted(SELF + OTHERS)):
        raise intake.IntakeError("the download does not hold exactly the eight arms")
    built = upload.build()
    local = results.parse(built["local_exact.jsonl"], [q["id"] for q in questions])
    files = {name: hashlib.sha256(data).hexdigest() for name, data in built.items()}
    all_slices, names = slices.load_all(), slices.state_names()
    scored = {"R0": score.score_r0(questions, {q["id"]: q["states"] for q in questions}, all_slices, names,
                                   chunks.load("r1.jsonl"))}
    for arm in SELF + OTHERS:
        scored[arm] = score.score_arm(questions, ranked[arm], chunks.load(results.ARM_CHUNKS[arm]))
    doc = {
        "private": "Every number here came out of Databricks: private to this repository.",
        "run_id": record.get("run_id"),
        "results_sha256": hashlib.sha256((Path(folder) / "results.jsonl").read_bytes()).hexdigest(),
        "uploaded_files_are_the_manifests": [sum(record.get("files", {}).get(n) == h for n, h in files.items()),
                                             len(files)],
        "hosted_embedding_model_used": record.get("hosted_embedding_model_used"),
        "against_exact_search_on_the_mac": {arm: agreement(ranked[arm], local[arm]) for arm in SELF},
        "score_against_the_macs_cosine": {arm: score_relation(ranked[arm], local[arm]) for arm in SELF},
        "pairs": {f"{a} against {b}": agreement(ranked[a], ranked[b]) for a, b, _ in PAIRS},
        "results_per_arm": {arm: sum(len(h) for h in ranked[arm].values()) for arm in SELF + OTHERS},
        "scored": scored}

    text = tables.render(f"Run `{record.get('run_id')}` on Databricks: the made-up public questions", NOTE,
                         questions, scored)
    out = ["", "## Databricks' search against exact search on the Mac, over the same vectors", "", PRIVATE_LINE, "",
           "| Arm | Questions | Same first chunk | Same top-5 set | Same top-10 set | Same top-20 set | "
           "Same order | Chunks shared in the top 20 |", "|---|---|---|---|---|---|---|---|"]
    for arm in SELF:
        a = doc["against_exact_search_on_the_mac"][arm]
        out.append(f"| {arm} | {a['questions']} | {a['top_1']['same_set']} | {a['top_5']['same_set']} | "
                   f"{a['top_10']['same_set']} | {a['top_20']['same_set']} | {a['same_order_top_20']} | "
                   f"{a['top_20']['shared']} of {a['top_20']['of']} |")
    out += ["", "| Arm | Hits compared | Hits with the Mac's own score | Largest gap from 1 / (1 + (2 − 2 × cosine)) |",
            "|---|---|---|---|"]
    for arm in SELF:
        r = doc["score_against_the_macs_cosine"][arm]
        out.append(f"| {arm} | {r['hits']:,} | {r['with_the_macs_score']} | {r['largest_gap_from_formula']:.6f} |")
    out += ["", "The formula is fitted from the files, not read on a Databricks page.", "",
            "## One ranking against another", "", PRIVATE_LINE, "",
            "Each cell counts the questions where the two top-k sets are the same, then the chunks the two share "
            "out of those the second returned.", "",
            "| Pair | What differs | Same first chunk | Top 5 | Top 10 | Top 20 | Same order |",
            "|---|---|---|---|---|---|---|"]
    for a, b, what in PAIRS:
        p = doc["pairs"][f"{a} against {b}"]
        cells = " | ".join(f"{p[f'top_{k}']['same_set']} of {p['questions']}; {p[f'top_{k}']['shared']} of "
                           f"{p[f'top_{k}']['of']}" for k in (5, 10, 20))
        out.append(f"| {a} against {b} | {what} | {p['top_1']['same_set']} of {p['questions']} | {cells} | "
                   f"{p['same_order_top_20']} of {p['questions']} |")
    n, of = doc["uploaded_files_are_the_manifests"]
    out += ["", f"The run record's file hashes are the upload manifest's for {n} of {of} files. "
            f"The hosted embedding model the notebook used: `{doc['hosted_embedding_model_used']}`."]
    return {"scores.json": (json.dumps(doc, indent=1) + "\n").encode("utf-8"),
            "tables.md": (text + "\n".join(out) + "\n").encode("utf-8")}


def runs():
    return sorted(p.name for p in DOWNLOADS.iterdir() if p.is_dir()) if DOWNLOADS.is_dir() else []


def problems():
    out = []
    for run in runs():
        try:
            fresh = computed(DOWNLOADS / run)
        except (intake.IntakeError, results.ResultsError, OSError, ValueError) as e:
            out.append(f"results/databricks/{run} is refused: {type(e).__name__}")
            continue
        for name, data in fresh.items():
            try:
                if (COMPUTED / run / name).read_bytes() != data:
                    out.append(f"results/databricks_computed/{run}/{name} is not what the code rebuilds")
            except OSError:
                out.append(f"results/databricks_computed/{run}/{name} is missing")
    return out


def main(argv):
    if where.PUBLIC and argv[1:2] in (["build"], ["check"]):
        print(where.skipped("the Databricks download (results/databricks/)"))
        return 0 if argv[1] == "check" else 1
    if len(argv) == 3 and argv[1] == "build":
        try:
            files = computed(DOWNLOADS / argv[2])
        except (intake.IntakeError, results.ResultsError, OSError, ValueError) as e:
            print(f"refused: {e}")
            return 1
        (COMPUTED / argv[2]).mkdir(parents=True, exist_ok=True)
        for name, data in files.items():
            (COMPUTED / argv[2] / name).write_bytes(data)
        print(f"wrote results/databricks_computed/{argv[2]}. These numbers stay private to this repository.")
        return 0
    if argv[1:] == ["check"]:
        bad = problems()
        print("\n".join(bad) if bad else
              f"the tables computed from {len(runs())} Databricks download(s) are what the code rebuilds")
        return 1 if bad else 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
