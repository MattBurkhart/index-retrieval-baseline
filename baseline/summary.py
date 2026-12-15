"""The measurement in summary, for the public version: results/summary.md, built from the scores and nothing else.

    python3 -m baseline.summary build     write results/summary.md, and stamp the finding into the public README
    python3 -m baseline.summary check     rebuild both and compare, byte for byte; exit 1 if either differs

The measurement's own files name the test set's cases by id, so they are kept private. This file is what the
public version holds in their place: aggregates only. It gives the groups met and the cases complete, by arm and
by k, and the median size of what each arm retrieves. It gives no case's id and no row for a case, and leaves
out the tables that come close to one: by kind of case, the rank of the first needed claim, the top scores, and
each size's smallest and largest value.

How it is kept to that:
  - it reads the `scored` part of the scores file, by the fixed names below. The case ids are all in the other
    part, which it never reads;
  - every value it writes must be a number. Anything else stops the build, so no text from the scores file can
    reach this one;
  - what it writes is scanned for a case id before it is returned.

The public version can't rebuild this file, since it doesn't hold the scores. There, `check` compares the
README's finding with this file's, and says the rest was skipped. The file names the scores it was built from,
by their SHA-256 and the working repository's commit.
"""
import hashlib
import json
import re
import sys
from pathlib import Path

from . import guard, slices, where

ROOT = Path(__file__).resolve().parent.parent
SCORES = ROOT / "results" / "frozen" / "scores.json"
OUT = ROOT / "results" / "summary.md"
SOURCE_COMMIT = "1b61620"                   # the working repository's commit that made the scores file
ARMS = ("R1", "R2a", "R2b", "R3")
KS = ("5", "10", "20")
WHAT = {"R0": "Ask as it is: every claim of the states the question names",
        "R1": "vector search, one chunk to a claim",
        "R2a": "vector search, the smaller windows",
        "R2b": "vector search, the larger windows",
        "R3": "R1, filtered to the states the question names"}
HEADING = "## Groups met, by arm"
BEGIN = "<!-- the finding: stamped from results/summary.md by baseline/summary.py, never typed -->"
END = "<!-- the end of the finding -->"


class SummaryError(Exception):
    """The scores are not of the shape expected, or something that is not a number was about to be written."""


def _number(value):
    """A value from the scores file, as it is written: a whole number with commas, or a decimal."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise SummaryError("a value that is not a number was about to be written")
    if float(value).is_integer():
        return f"{int(value):,}"
    return f"{value:,.1f}"


def _of(n, of):
    return f"{_number(n)} of {_number(of)}"


def finding(scored):
    """The finding, as the README gives it: one sentence on Ask's own retrieval, and the groups met by arm."""
    r0 = scored["R0"]
    lines = [f"Ask's own retrieval met {_of(r0['groups_met'], r0['groups'])} groups of needed claims. "
             f"Vector search met:", "",
             "| Arm | What it retrieves | Top 5 | Top 10 | Top 20 |", "|---|---|---|---|---|"]
    for arm in ARMS:
        cells = " | ".join(_of(scored[arm]["at"][k]["groups_met"], scored[arm]["at"][k]["groups"]) for k in KS)
        lines.append(f"| **{arm}** | {WHAT[arm][0].upper() + WHAT[arm][1:]} | {cells} |")
    whole = _of(r0["groups_met"], r0["groups"])
    lines.append(f"| **R0** | {WHAT['R0']} | {whole} | {whole} | {whole} |")
    lines += ["", "R0 has no top k. It retrieves a state whole, or two, so its count is the same in every column."]
    return "\n".join(lines)


def render(data):
    """results/summary.md, from the scores file's bytes."""
    try:
        scored = json.loads(data)["scored"]
        r0 = scored["R0"]
        cases = sum(r0["branches"].values())
        text = [
            "# The measurement, in summary", "",
            f"Ask's frozen test set of {_number(cases)} cases, scored on one Mac. The key lists, for "
            f"{_number(r0['cases'])} of them, the claims an answer needs: {_number(r0['groups'])} groups in all, "
            f"where any one claim of a group meets it. The other {_number(cases - r0['cases'])} are cases Ask "
            f"should decline, and need no claim.", "",
            "Only retrieval was measured. No model wrote an answer, and no target was set beforehand. The arms "
            "and the measures are set out in `docs/design.md`.", "",
            "This file is built by code, with `python3 -m baseline.summary build`, from the measurement's "
            "scores. Those name the test set's cases by id, so they are kept private. This file holds aggregates "
            "only: no case's id, and no row for a case.", "",
            "Nothing here came out of Databricks.", "",
            HEADING, "", finding(scored), "",
            "## Groups met and cases complete", "",
            "A group is met when one of its claims is among those retrieved. A case is complete when every one "
            "of its groups is met.", "",
            "| Arm | k | Groups met | Cases complete |", "|---|---|---|---|",
            f"| R0 | all it retrieves | {_of(r0['groups_met'], r0['groups'])} | "
            f"{_of(r0['cases_complete'], r0['cases'])} |"]
        for arm in ARMS:
            for k in KS:
                s = scored[arm]["at"][k]
                text.append(f"| {arm} | {k} | {_of(s['groups_met'], s['groups'])} | "
                            f"{_of(s['cases_complete'], s['cases'])} |")
        text += ["", "## Context size", "",
                 "The median, over the cases, of what an arm retrieves: the characters of its chunks' text, and "
                 "the distinct claims they hold.", "",
                 "| Arm | k | Median characters | Median distinct claims |", "|---|---|---|---|",
                 f"| R0 | all it retrieves | {_number(r0['context_chars']['median'])} | "
                 f"{_number(r0['context_claims']['median'])} |"]
        for arm in ARMS:
            for k in KS:
                s = scored[arm]["at"][k]
                text.append(f"| {arm} | {k} | {_number(s['context_chars']['median'])} | "
                            f"{_number(s['context_claims']['median'])} |")
        text += ["",
                 f"R0's row counts the claims' text, as the other rows do. As Ask lays the state files out for "
                 f"its model, headings included, the median is {_number(r0['sent_chars']['median'])} characters. "
                 f"The two are counted a little differently, so set them side by side with care.", "",
                 "## What this was built from", "",
                 f"- The scores file of the working repository, made at its commit `{SOURCE_COMMIT}`.",
                 f"- Its SHA-256: `{hashlib.sha256(data).hexdigest()}`.",
                 "- The public version can't rebuild this file, since it doesn't hold the scores. The check was "
                 "run before the public version was cut, and the cut's report records it.", ""]
    except (KeyError, TypeError, ValueError):
        raise SummaryError("the scores are not of the shape expected") from None
    out = "\n".join(text)
    if guard.case_id_hits(out):
        raise SummaryError("a case id was about to be written")
    return out.encode("utf-8")


def finding_in_summary(text):
    """The finding, as results/summary.md holds it: what is under its heading, up to the next one."""
    return text.split(HEADING + "\n", 1)[1].split("\n## ", 1)[0].strip("\n")


def finding_in_readme(text):
    """The finding, as the README holds it: what is between the two marks."""
    if text.count(BEGIN) != 1 or text.count(END) != 1:
        raise SummaryError("the README doesn't hold the finding's two marks, once each")
    return text.split(BEGIN, 1)[1].split(END, 1)[0].strip("\n")


def stamp(readme, summary):
    """The README's text with the summary's finding put between its two marks."""
    finding_in_readme(readme)
    head, rest = readme.split(BEGIN, 1)
    return head + BEGIN + "\n" + finding_in_summary(summary) + "\n" + END + rest.split(END, 1)[1]


def figures(text):
    """Every number in a Markdown text, but those inside a file's name, a hash or a web address."""
    text = re.sub(r"`[^`\n]*`|https?://[^\s)>]+", " ", text)
    return set(re.findall(r"\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?", text))


def data_counts():
    """The counts the public state files give: the files, their claims, and the fewest and most claims in one."""
    claims = [len(d["page"]["lines"]) for d in slices.load_all().values()]
    return {f"{n:,}" for n in (len(claims), sum(claims), min(claims), max(claims))}


def figures_from_nowhere(readme, summary, counts=None):
    """The README's figures that neither the summary nor the public state files give. There should be none."""
    return figures(readme) - figures(summary) - (data_counts() if counts is None else set(counts))


def problems(scores=SCORES, out=OUT, readme=None):
    """What differs between the committed summary and README and a rebuild."""
    readme = where.README if readme is None else readme
    bad = []
    try:
        readme_text = Path(readme).read_text(encoding="utf-8")
        summary_text = Path(out).read_text(encoding="utf-8")
        if finding_in_readme(readme_text) != finding_in_summary(summary_text):
            bad.append("the README's finding is not the one results/summary.md gives")
        if figures_from_nowhere(readme_text, summary_text):
            bad.append("the README holds a figure that neither results/summary.md nor the state files give")
    except (OSError, IndexError, SummaryError):
        return ["results/summary.md or the README is missing, or holds no finding"]
    if scores is not None:
        try:
            if Path(out).read_bytes() != render(Path(scores).read_bytes()):
                bad.append("results/summary.md is not what the code rebuilds")
        except (OSError, SummaryError) as e:
            bad.append(f"results/summary.md can't be rebuilt: {type(e).__name__}")
    return bad


def main(argv):
    if argv[1:] == ["build"]:
        if where.PUBLIC:
            print(where.skipped("the measurement's results by case (results/frozen/)") + ": nothing was built")
            return 1
        data = render(SCORES.read_bytes())
        OUT.write_bytes(data)
        where.README.write_text(stamp(where.README.read_text(encoding="utf-8"), data.decode("utf-8")),
                                encoding="utf-8")
        print(f"wrote {OUT.relative_to(ROOT)} and stamped the finding into {where.README.relative_to(ROOT)}")
        return 0
    if argv[1:] == ["check"]:
        bad = problems(scores=None if where.PUBLIC else SCORES)
        if bad:
            print("\n".join(bad))
            return 1
        print("the README's finding is the summary's; "
              + (where.skipped("the measurement's results by case (results/frozen/)")
                 + ", so the summary was not rebuilt" if where.PUBLIC
                 else "and the summary is what the code rebuilds from the scores"))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
