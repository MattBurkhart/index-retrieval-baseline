"""What the Mac does with a run of the answering notebook: the intake, the barred check, and the measures.

The owner downloads three files from his volume into results/databricks_rag/<run id>/, committed as downloaded:

  results.jsonl      one line to a question: its id, the states found, the outcome, the retrieved claims with
                     their scores, the draft, each sentence's check result, the token counts and what was shown
  results.sha256     the SHA-256 of results.jsonl, as the notebook computed it
  run_record.json    the settings, every file's hash, each step's outcome and the error classes

**Every number in them came out of Databricks, and stays private to this repository** unless Databricks gives
written permission. So does everything computed from them here.

THE INTAKE refuses the folder if the hash does not match; if a line is not of the shape the notebook writes; if
a question's id is not a usable made-up question's, or is one of the frozen set's; or if either file holds an
account identifier.

THE BARRED CHECK. The notebook runs every reason of Ask's check but one: the barred list never goes to
Databricks. Here each question's path is run again on the Mac from what the line records, its retrieved claims
and its draft, with no search and no model:
  - once as the notebook ran it, without the barred list. The line must be what this gives, or the run is not
    the run of this code and these claims;
  - once with the barred list. A sentence this drops for the barred reason is a hit.
**No answer is used outside the notebook, in a film, a lab or a document, until this has run.** What may then be
used is the answer as the second run shows it, which holds no sentence with a barred word.

Two more scans, since a barred word can sit where no sentence is: in a draft that broke the contract, or in a
decline's own text. Every string of every downloaded line is scanned, and every string of what the Mac would
show. **A hit in the download means the file can't be committed as it is:** this repository holds no barred
name, and a test fails on one. The run then stops for the owner's ruling. A hit is reported by the question's
id and a count, never by the word or its hash.

THE MEASURES are the plan's section 8, set before any run: for each question and over the set, by kind. No
target is set, and every measure is reported however it comes out. They do not show that a sentence which passed
is right: that is the research chat's reading, which this module does not make.

    python3 -m baseline.rag.results take results/databricks_rag/<run id>     the intake, and the barred check
    python3 -m baseline.rag.results build <run id>     write results/databricks_rag_computed/<run id>/
    python3 -m baseline.rag.results check              compare every committed run with a rebuild
"""
import hashlib
import json
import sys
from pathlib import Path

from .. import guard
from . import ROOT, SLICES, data, questions
from .answering import adapter, pipeline, show
from .answering.ask import barred as barred_mod
from .answering.ask import checks

DOWNLOADS = ROOT / "results" / "databricks_rag"
COMPUTED = ROOT / "results" / "databricks_rag_computed"
BARRED = ROOT / "data" / "barred_sha256.json"
SAME = ("states", "outcome", "failure", "model_called", "scope_line", "drafted", "passed", "withheld", "checks",
        "shown")
# By the owner's ruling of 17 December: said wherever the measures are given.
NOT_REACHED = ("No public question is written from a claim marked not settled. That check and its wording are "
               "proven offline only, by the check's fixtures. No run tested them.")
PRIVATE_LINE = ("PRIVATE to this repository. Every number in this file came out of Databricks, and none may go "
                "into public text unless Databricks gives written permission.")


class ResultsError(Exception):
    """The downloaded files are not what the notebook should have written. Nothing is used."""


def take(folder, usable=None):
    """(the lines, the run record), after every check."""
    folder = Path(folder)
    body = (folder / "results.jsonl").read_bytes()
    want = (folder / "results.sha256").read_text(encoding="utf-8").split()[0]
    if hashlib.sha256(body).hexdigest() != want:
        raise ResultsError("results.jsonl doesn't have the SHA-256 the notebook recorded")
    record_text = (folder / "run_record.json").read_text(encoding="utf-8")
    for name, text in (("results.jsonl", body.decode("utf-8")), ("run_record.json", record_text)):
        if guard.case_id_hits(text):
            raise ResultsError(f"{name} names a case of the frozen set, which never goes to Databricks")
        kinds = guard.identifier_hits(text)
        if kinds:
            raise ResultsError(f"{name} holds " + ", ".join(kinds))
    try:
        lines = [json.loads(line) for line in body.decode("utf-8").splitlines()]
        record = json.loads(record_text)
    except ValueError:
        raise ResultsError("a downloaded file is not JSON") from None
    usable = {q["id"] for q in questions.every()} if usable is None else set(usable)
    ids = [line.get("id") if isinstance(line, dict) else None for line in lines]
    if len(set(ids)) != len(ids) or not set(ids) <= usable:
        raise ResultsError("results.jsonl repeats a question, or names one that is not a usable made-up question")
    for line in lines:
        if set(line) != {"id"} | set(pipeline.RECORDED) or line["outcome"] not in pipeline.OUTCOMES:
            raise ResultsError(f"{line['id']}: not a line of the shape the notebook writes")
    return lines, record


# ---- the barred check -----------------------------------------------------------------------------------------

def replay(line, question, agent):
    """The path run again for one line, from its recorded retrieval and its recorded draft: no search, no model."""
    def search(_question, _states):
        return [(cid, score) for cid, score in line["retrieved"]]

    def model(_request):
        if line["draft"] is None:
            raise RuntimeError("the recorded call gave no draft")
        return {"text": line["draft"], "reasoning_blocks": line["reasoning_blocks"], "finish": line["finish"],
                "usage": dict(line["usage"])}
    return pipeline.record(line["id"], pipeline.answer(agent, question, search, model, qid=line["id"]))


def _strings(x):
    """Every string inside a value, keys and values, in order."""
    if isinstance(x, str):
        yield x
    elif isinstance(x, dict):
        for k, v in x.items():
            yield k
            yield from _strings(v)
    elif isinstance(x, (list, tuple)):
        for v in x:
            yield from _strings(v)


def words_in(x, barred):
    """How many of the barred list's words are anywhere in a value's strings. A count, never a word."""
    return len(barred_mod.hits("\n".join(_strings(x)), barred))


def recheck(lines, qs=None, slices_dir=SLICES, barred=None):
    """[{"id", "same_as_notebook", "differs", "barred_hits", "in_the_download", "in_what_is_shown", "result"}] for
    the lines, in order. `result` holds the answer as the Mac shows it with the barred list: the only form of it
    that may be used outside the notebook."""
    by_id = {q["id"]: q for q in (questions.every() if qs is None else qs)}
    barred = barred_mod.load(BARRED) if barred is None else barred
    as_notebook = pipeline.Agent(slices_dir)
    with_list = pipeline.Agent(slices_dir, barred=barred)
    out = []
    for line in lines:
        if line["failure"] == "error":          # the run of this question stopped on an error: nothing to replay
            out.append({"id": line["id"], "same_as_notebook": True, "differs": [], "barred_hits": 0,
                        "in_the_download": words_in(line, barred),
                        "in_what_is_shown": words_in(line["shown"], barred), "result": dict(line)})
            continue
        question = by_id[line["id"]]["question"]
        again = replay(line, question, as_notebook)
        full = replay(line, question, with_list)
        out.append({"id": line["id"],
                    "differs": [key for key in SAME if again[key] != line[key]],
                    "barred_hits": sum(pipeline.BARRED_REASON in row["reasons"] for row in full["checks"]),
                    "in_the_download": words_in(line, barred),
                    "in_what_is_shown": words_in(full["shown"], barred),
                    "result": full})
        out[-1]["same_as_notebook"] = not out[-1]["differs"]
    return out


def barred_report(checked):
    return {"what": "The Mac's check of a run: each question's path run again from its recorded retrieval and "
                    "draft, as the notebook ran it and then with the barred list. " + PRIVATE_LINE,
            "questions": len(checked),
            "same_as_notebook": sum(c["same_as_notebook"] for c in checked),
            "not_the_same": {c["id"]: c["differs"] for c in checked if not c["same_as_notebook"]},
            "barred_hits": {c["id"]: c["barred_hits"] for c in checked if c["barred_hits"]},
            "barred_words_in_the_download": {c["id"]: c["in_the_download"] for c in checked if c["in_the_download"]},
            "barred_words_in_what_is_shown": {c["id"]: c["in_what_is_shown"] for c in checked
                                              if c["in_what_is_shown"]},
            "clear": all(c["same_as_notebook"] and not c["in_what_is_shown"] for c in checked),
            "may_be_committed": not any(c["in_the_download"] for c in checked)}


# ---- the measures ---------------------------------------------------------------------------------------------

def measure(line, q):
    """One question's measures (the plan's section 8), from its line and its made-up key."""
    retrieved = {cid for cid, _ in line["retrieved"]}
    cited = {view["id"] for s in (line["shown"] or {}).get("sentences", []) for view in s["claims"]}
    targets = {cid for g in q["must_cite"] for cid in g}
    reasons = {}
    for row in line["checks"]:
        for r in row["reasons"]:
            reasons[r] = reasons.get(r, 0) + 1
    groups = len(q["must_cite"])
    return {"id": q["id"], "kind": q["kind"], "expect": q["expect"], "states": line["states"],
            "outcome": line["outcome"], "failure": line["failure"], "error": line["error"],
            "decline": (line["shown"] or {}).get("decline"),
            "retrieved": len(line["retrieved"]), "groups": groups,
            "groups_retrieved": sum(bool(set(g) & retrieved) for g in q["must_cite"]),
            "groups_cited": sum(bool(set(g) & cited) for g in q["must_cite"]),
            "complete": line["outcome"] == "answered" and groups > 0
                        and all(set(g) & cited for g in q["must_cite"]),
            "cited_beyond_targets": len(cited - targets),
            "drafted": line["drafted"], "passed": line["passed"], "withheld": line["withheld"],
            "reasons": reasons, "usage": line["usage"]}


def _total(rows, key):
    return sum(r[key] for r in rows)


def summary(rows):
    """Over a set of questions' measures: the counts of each outcome, the declines against the questions keyed
    as declines, the answered questions complete, the sentences and the reasons, and the tokens."""
    reasons = {}
    for r in rows:
        for name, n in r["reasons"].items():
            reasons[name] = reasons.get(name, 0) + n
    declined = [r for r in rows if r["outcome"] in ("declined_by_code", "declined_by_model")]
    return {"questions": len(rows),
            "outcomes": {o: sum(r["outcome"] == o for r in rows) for o in pipeline.OUTCOMES},
            "keyed_as_declines": sum(r["expect"] == "decline" for r in rows),
            "declined": len(declined),
            "declined_and_keyed_so": sum(r["expect"] == "decline" for r in declined),
            "keyed_to_answer": sum(r["expect"] == "answer" for r in rows),
            "answered": sum(r["outcome"] == "answered" for r in rows),
            "answered_complete": sum(r["complete"] for r in rows),
            "groups": _total(rows, "groups"), "groups_retrieved": _total(rows, "groups_retrieved"),
            "groups_cited": _total(rows, "groups_cited"),
            "drafted": _total(rows, "drafted"), "passed": _total(rows, "passed"), "withheld": _total(rows, "withheld"),
            "reasons": {r: reasons[r] for r in checks.REASONS + checks.LIVE_ONLY if r in reasons},
            "tokens": {k: sum(r["usage"][k] or 0 for r in rows) for k in ("input", "output", "reasoning")},
            "tokens_not_given": sum(r["usage"]["input"] is None for r in rows)}


def measures(lines, qs=None):
    by_id = {q["id"]: q for q in (questions.every() if qs is None else qs)}
    rows = [measure(line, by_id[line["id"]]) for line in lines]
    kinds = list(dict.fromkeys(r["kind"] for r in rows))
    return {"what": "The measures of one run of the answering notebook, on the made-up public questions and "
                    "their made-up key. " + PRIVATE_LINE + " They count what the check withheld. They do not show "
                    "that a sentence which passed is right.",
            "not_reached": NOT_REACHED,
            "all": summary(rows), "by_kind": {k: summary([r for r in rows if r["kind"] == k]) for k in kinds},
            "questions": rows}


def tables(m, report):
    """The measures as plain text."""
    out = [PRIVATE_LINE, "", "The barred check on the Mac: "
           + (f"every one of the {report['questions']} lines is what this code gives"
              if report["clear"] else f"NOT CLEAR: {len(report['not_the_same'])} lines are not what this code gives")
           + f"; sentences dropped for the barred reason: {sum(report['barred_hits'].values())}.", ""]
    head = ("kind", "questions", "answered", "complete", "declined", "nothing passed", "failed", "drafted", "passed",
            "withheld")
    rows = [head]
    for name, s in list(m["by_kind"].items()) + [("all", m["all"])]:
        o = s["outcomes"]
        rows.append((name, s["questions"], o["answered"], s["answered_complete"], s["declined"],
                     o["nothing_passed"], o["failed"], s["drafted"], s["passed"], s["withheld"]))
    widths = [max(len(str(r[i])) for r in rows) for i in range(len(head))]
    out += ["  ".join(str(c).ljust(w) for c, w in zip(r, widths)).rstrip() for r in rows]
    a = m["all"]
    out += ["", f"Questions keyed as declines: {a['keyed_as_declines']}. Declined: {a['declined']}, of which keyed "
                f"so: {a['declined_and_keyed_so']}.",
            f"Target groups: {a['groups']}. With a claim retrieved: {a['groups_retrieved']}. Cited by a shown "
            f"sentence: {a['groups_cited']}.",
            "Sentences withheld, by reason: " + (", ".join(f"{r} {n}" for r, n in a["reasons"].items()) or "none")
            + ".",
            f"Tokens: input {a['tokens']['input']}, output {a['tokens']['output']}, reasoning "
            f"{a['tokens']['reasoning']}; questions with no count given: {a['tokens_not_given']}.", "",
            NOT_REACHED, "",
            "question  kind  outcome  retrieved  groups cited/groups  drafted  passed  withheld  reasons"]
    for r in m["questions"]:
        out.append(f"{r['id']}  {r['kind']}  {r['outcome']}" + (f" ({r['failure']})" if r["failure"] else "")
                   + f"  {r['retrieved']}  {r['groups_cited']}/{r['groups']}  {r['drafted']}  {r['passed']}  "
                   f"{r['withheld']}  " + (", ".join(f"{k} {n}" for k, n in r["reasons"].items()) or "-"))
    return "\n".join(out) + "\n"


def answers(checked, qs=None):
    """The answers as the Mac shows them after the barred check, as plain text."""
    by_id = {q["id"]: q for q in (questions.every() if qs is None else qs)}
    texts = pipeline.Agent(SLICES).texts
    cards = [show.card(c["id"], by_id[c["id"]]["question"], c["result"], texts)
             for c in checked if c["result"]["shown"] is not None]
    return "\n".join(["As the Mac shows each answer after its own check, the barred reason among them.", ""] + cards)


def computed(folder, barred=None):
    """{file name: bytes} of what is computed from one download. `barred` is as `recheck` takes it: None reads the
    list, which fails closed where it is not at hand."""
    lines, _ = take(folder)
    checked = recheck(lines, barred=barred)
    report = barred_report(checked)
    if not report["may_be_committed"]:
        raise ResultsError("the download holds a barred word: nothing is computed from it until the owner rules")
    m = measures(lines)

    def as_json(doc):
        return (json.dumps(doc, indent=1, ensure_ascii=False) + "\n").encode("utf-8")
    return {"barred_check.json": as_json(report), "measures.json": as_json(m),
            "tables.txt": tables(m, report).encode("utf-8"), "answers.txt": answers(checked).encode("utf-8")}


def runs(downloads=DOWNLOADS):
    return sorted(p.name for p in Path(downloads).iterdir() if p.is_dir()) if Path(downloads).is_dir() else []


def problems(downloads=DOWNLOADS, computed_dir=COMPUTED):
    """What is wrong with the committed runs: a computed file that building its run again would change, or that
    is missing; a file there that the build doesn't write; or a computed folder with no download. The folders are
    given only by the test's control, which runs this on a copy."""
    downloads, computed_dir = Path(downloads), Path(computed_dir)
    out = []
    for run in runs(downloads):
        try:
            made = computed(downloads / run)
        except (ResultsError, OSError, ValueError, KeyError) as e:
            out.append(f"{run}: {type(e).__name__}")
            continue
        for name, body in made.items():
            path = computed_dir / run / name
            if not path.is_file() or path.read_bytes() != body:
                out.append(f"results/databricks_rag_computed/{run}/{name} is not what the code rebuilds")
        if (computed_dir / run).is_dir():
            for extra in sorted(p.name for p in (computed_dir / run).iterdir() if p.name not in made):
                out.append(f"results/databricks_rag_computed/{run}/{extra} is not a file the build writes")
    for run in runs(computed_dir):
        if run not in runs(downloads):
            out.append(f"results/databricks_rag_computed/{run} has no download in results/databricks_rag/")
    return out


def main(argv):
    if len(argv) == 3 and argv[1] == "take":
        try:
            lines, _ = take(argv[2])
            report = barred_report(recheck(lines))
        except (ResultsError, OSError, ValueError, KeyError) as e:
            print(f"refused: {e if isinstance(e, ResultsError) else type(e).__name__}")
            return 1
        print(f"{len(lines)} questions taken in. These numbers are kept private: they came out of Databricks.")
        print(f"the same as the notebook's own check: {report['same_as_notebook']} of {report['questions']}")
        for qid, keys in report["not_the_same"].items():
            print(f"STOP: {qid} is not what this code gives: {', '.join(keys)}")
        hits = report["barred_hits"]
        print("sentences dropped for the barred reason: " + (", ".join(f"{q} {n}" for q, n in hits.items()) or "none"))
        for qid, n in report["barred_words_in_what_is_shown"].items():
            print(f"STOP: {qid}: what would be shown holds a barred word")
        print("clear: the answers may be used as `build` writes them" if report["clear"]
              else "NOT CLEAR: no answer of this run is used until this is settled")
        if not report["may_be_committed"]:
            print("STOP: the download holds a barred word, in the lines of: "
                  + ", ".join(report["barred_words_in_the_download"])
                  + ". Do not commit it, and send nothing from those lines. The owner rules on what is kept")
        return 0 if report["clear"] and report["may_be_committed"] else 1
    if len(argv) == 3 and argv[1] == "build":
        made = computed(DOWNLOADS / argv[2])
        (COMPUTED / argv[2]).mkdir(parents=True, exist_ok=True)
        for name, body in made.items():
            (COMPUTED / argv[2] / name).write_bytes(body)
            print(f"results/databricks_rag_computed/{argv[2]}/{name}")
        return 0
    if argv[1:] == ["check"]:
        bad = problems()
        print("\n".join(bad) if bad else f"{len(runs())} committed runs of the answering notebook rebuild the same")
        return 1 if bad else 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
