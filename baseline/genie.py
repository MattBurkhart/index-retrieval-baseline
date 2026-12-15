"""The table for Genie: the index's public claims, one row a claim.

Built from the pinned slices in data/slices/ and from nothing else. Nothing here comes from the test set.

  upload/claims.jsonl            one row a claim, 686 rows
  upload/claims_columns.json     each column's name, type and meaning; the notebook makes the table from it
  docs/genie_instructions.md     the Genie Agent's written instructions, for the owner to paste

**What a row holds.** The state, the kind of claim, its tier and grade, whether it is not settled, the claim's
own fields with the values the slices hold, and its sources' citations.

**What a row leaves out.** Every record label of the index's own: the claim's id, the ids of the claims it rests
on, and the ids of its sources. A value is never rewritten: a field is copied as the slice holds it, or left
out whole. Where a field holds a list of records, it is written as JSON text with any source id taken out.

    python3 -m baseline.genie build      write docs/genie_instructions.md, and print the table's counts
    python3 -m baseline.genie check      rebuild in memory and compare; exit 1 if anything differs
"""
import json
import re
import sys
from pathlib import Path

from . import slices

ROOT = Path(__file__).resolve().parent.parent
INSTRUCTIONS = ROOT / "docs" / "genie_instructions.md"
QUESTIONS = ROOT / "data" / "public" / "genie_questions.json"
SCHEMA = "default"                           # in the owner's catalog: workspace.default
TABLE = "state_captive_claims"

# (column, type, where it comes from, what it means). The meaning becomes the column's comment in the table, so
# it holds no apostrophe and no backslash, and says nothing the slices do not show.
COLUMNS = (
    ("state", "string", "page.c", "Two-letter code of the state the claim is about, such as VT. The District of Columbia is DC."),
    ("state_name", "string", "page.n", "Full name of the state, such as Vermont."),
    ("kind", "string", "kind", "Short code for the kind of claim. One of: dom, fronted, directrate, reach, buydirect, meet, home, charge, searched, open, overlay, profile, profile_v1."),
    ("kind_question", "string", "meta.kn", "The question that this kind of claim answers, in plain words, such as Captive law or Tax if you buy direct."),
    ("tier", "string", "meta.tiers[t].k", "Letter for how far the claim has been checked against its source: A, B, C, D or E, or n/a. Null where the index gives the claim no tier."),
    ("tier_meaning", "string", "meta.tiers[t].w", "The tier in words, such as Verified, or Searched, none found. Two different meanings share the letter B."),
    ("grade", "string", "grade", "How the claim is supported, in the words of the index, such as Sourced (statute). Free text that often starts with Sourced, Derived, Computed, Searched, Judgment or Open item. Null where none is given."),
    ("not_settled", "boolean", "ns", "True where the index marks the claim as not settled."),
    ("unpublished_source", "boolean", "unpub", "True where the claim rests on a source that is not published."),
    ("read_date", "date", "read", "The date the claim was last read against its sources. Null where none is recorded."),
    ("value", "string", "v", "The short answer of the claim, such as 2%, Yes, or A captive can be formed here. Text, even where it looks like a number."),
    ("label", "string", "L", "The label shown for the claim. Often the same as value."),
    ("pure_label", "string", "pL", "For a claim of kind dom: the label for a captive with a single owner."),
    ("citation", "string", "citation", "For a claim of kind fronted: the legal citation for the premium tax."),
    ("authority", "string", "authority", "The legal authority the claim rests on, as cited."),
    ("why", "string", "why", "For a claim of kind reach: the reason given."),
    ("reason", "string", "reason", "For a claim of kind meet: the reason given."),
    ("status", "string", "status", "A status in words, such as Yes, No or Status not confirmed. Null for most claims."),
    ("basis", "string", "basis", "The words of the source that the claim rests on."),
    ("pure_basis", "string", "pure_basis", "For a claim of kind dom: the basis for the single-owner label."),
    ("pure_note", "string", "pure_note", "A note on the single-owner label."),
    ("note", "string", "note", "A note on the claim."),
    ("also", "string", "also", "For a claim of kind overlay: what else applies."),
    ("what", "string", "what", "For a claim of kind searched: what was searched for."),
    ("result", "string", "result", "For a claim of kind searched: what the search found."),
    ("name", "string", "name", "For a claim of kind charge: the name of the charge."),
    ("line", "string", "line", "For a claim of kind charge: the line of insurance the charge falls on, such as Fire insurance or All lines."),
    ("topic", "string", "topic", "For a claim of kind charge: a short code for its group. One of: premium_addons, wc_charges, wc_structure, other_charges, insurer_level, direct_path, guaranty."),
    ("rate", "string", "rate", "For a claim of kind charge: the rate, as text."),
    ("base", "string", "base", "For a claim of kind charge: what the rate is charged on."),
    ("rate_note", "string", "rate_note", "For a claim of kind charge: a note on the rate."),
    ("payer", "string", "payer", "For a claim of kind charge: who pays it."),
    ("period", "string", "period", "For a claim of kind charge: the period it covers, such as Annual."),
    ("fronted", "string", "fronted", "For a claim of kind charge: whether it falls on a fronted policy, in words."),
    ("direct", "string", "direct", "For a claim of kind charge: whether it falls on buying direct, in words."),
    ("trigger_event", "string", "trig", "For a claim of kind charge: the event that sets the charge off, where there is one."),
    ("flags", "array<string>", "in", "Short codes the index puts on a claim, such as can_form, fronted_taxed, direct_taxed, buy_allowed, home_avoids, addon and contingent. Empty for most claims."),
    ("notes", "array<string>", "notes", "Further notes on the claim, one to an entry."),
    ("open_items", "array<string>", "open", "For a formation profile: points not yet read, one to an entry."),
    ("points_json", "string", "pts", "Points made under the claim, as JSON text: a list of records with p, the point, and cit, its citation. Null where there are none."),
    ("later_json", "string", "later", "Changes that take effect later, as JSON text: a list of records with from, value, field and note. Null where there are none."),
    ("profile_rows_json", "string", "rows", "For a formation profile: its rows, as JSON text: a list of lists of label, text and a short code. Null for other claims."),
    ("extra_json", "string", "x", "Further fields of a claim of kind directrate, as JSON text. Null where there are none."),
    ("citations", "array<string>", "src", "The citations of the sources the claim rests on, one to an entry. Empty where the claim names no source."),
)
NAMES = tuple(c[0] for c in COLUMNS)
_SCALARS = {name: key for name, kind, key, _ in COLUMNS if kind == "string" and "." not in key
            and not name.endswith("_json") and key != "kind"}
_LISTS = {"flags": "in", "notes": "notes", "open_items": "open"}
_JSON = {"points_json": "pts", "later_json": "later", "profile_rows_json": "rows", "extra_json": "x"}

# A record label of the index's own: a claim's id, a source's id, or one of the project's record numbers.
_SOURCE_ID = re.compile(r"\bsrc-[0-9a-f]{6,}\b")
_PROJECT_ID = re.compile(r"\b[A-Z]-SITE-\d+\b")


class GenieError(Exception):
    """The table can't be built as ruled."""


def _strip_sources(x):
    if isinstance(x, dict):
        return {k: _strip_sources(v) for k, v in x.items() if k != "source"}
    if isinstance(x, list):
        return [_strip_sources(v) for v in x]
    return x


def _citations(line, sources):
    """A claim's sources' citations, as Ask's claim text gives them: the citation, then any edition in brackets."""
    out = []
    for sid in line.get("src") or []:
        s = sources[sid]
        told = " ".join(x for x in (s.get("cit"), f"[{s['ed']}]" if s.get("ed") else None) if x)
        if told and told not in out:
            out.append(told)
    return out


def row_of(line, slice_):
    meta, page = slice_["meta"], slice_["page"]
    tier = None if line["t"] is None else meta["tiers"][line["t"]]
    row = {
        "state": page["c"], "state_name": page["n"],
        "kind": line["kind"], "kind_question": meta["kn"].get(line["kind"]),
        "tier": tier and tier["k"], "tier_meaning": tier and tier["w"],
        "grade": line["grade"], "not_settled": bool(line["ns"]), "unpublished_source": bool(line["unpub"]),
        "read_date": line["read"],
    }
    for name, key in _SCALARS.items():
        value = line.get(key)
        if value is not None and not isinstance(value, str):
            raise GenieError(f"the field {key} is not text in a claim of {page['c']}")
        row[name] = value or None
    for name, key in _LISTS.items():
        value = line.get(key) or []
        if not all(isinstance(v, str) for v in value):
            raise GenieError(f"the field {key} is not a list of text in a claim of {page['c']}")
        row[name] = list(value)
    for name, key in _JSON.items():
        value = _strip_sources(line.get(key))
        row[name] = json.dumps(value, ensure_ascii=False, separators=(",", ":")) if value else None
    row["citations"] = _citations(line, {s["id"]: s for s in page["sources"]})
    return {name: row[name] for name in NAMES}


def known_fields():
    """Every key a claim may have: the ones laid out as columns, and the three record labels left out."""
    return set(_SCALARS.values()) | set(_LISTS.values()) | set(_JSON.values()) | {
        "id", "dep", "src", "kind", "t", "grade", "ns", "unpub", "read"}


def _strings(x):
    if isinstance(x, str):
        yield x
    elif isinstance(x, dict):
        for v in x.values():
            yield from _strings(v)
    elif isinstance(x, list):
        for v in x:
            yield from _strings(v)


def labels_in(row, claim_ids):
    """The record labels a row holds, sorted: a source's id or a project record number anywhere in its text, and
    a claim's id standing as a whole value. A source's own words may hold a form number that looks like a claim's
    id (one citation does), so a claim's id inside longer text is not counted."""
    found = set()
    for name, value in row.items():
        if name.endswith("_json") and value:
            value = json.loads(value)
        for text in _strings(value):
            found |= set(_SOURCE_ID.findall(text)) | set(_PROJECT_ID.findall(text))
            if text in claim_ids:
                found.add(text)
    return sorted(found)


def rows(all_slices=None):
    """The table's rows, in the slices' order: by state code, then as each state's file lists its claims."""
    all_slices = slices.load_all() if all_slices is None else all_slices
    out, claim_ids = [], {cid for s in all_slices.values() for cid in s["page"]["lines"]}
    for code, s in all_slices.items():
        for cid, line in s["page"]["lines"].items():
            extra = set(line) - known_fields()
            if extra:
                raise GenieError(f"a claim of {code} has a field the table doesn't lay out: {sorted(extra)}")
            out.append(row_of(line, s))
    found = {label for r in out for label in labels_in(r, claim_ids)}
    if found:
        raise GenieError(f"the table would hold {len(found)} of the index's record labels")
    return out


def rows_file(table_rows):
    return "".join(json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n" for r in table_rows).encode("utf-8")


# One check to a column type. Spark reads a value it can't parse as null and says nothing, so the notebook counts.
CHECKS = ("not_settled = true", "read_date IS NOT NULL", "value IS NOT NULL", "size(citations) > 0")


def checks(table_rows):
    """{condition: the number of rows that meet it}, counted here from the rows."""
    return {"not_settled = true": sum(r["not_settled"] is True for r in table_rows),
            "read_date IS NOT NULL": sum(r["read_date"] is not None for r in table_rows),
            "value IS NOT NULL": sum(r["value"] is not None for r in table_rows),
            "size(citations) > 0": sum(len(r["citations"]) > 0 for r in table_rows)}


def columns_file(table_rows=None):
    for name, kind, _, meaning in COLUMNS:
        if "'" in meaning or "\\" in meaning or len(meaning) > 400:
            raise GenieError(f"the meaning of {name} can't be written as a column comment")
    return (json.dumps({
        "what": "The columns of the table of the index's public claims, one row a claim. The notebook makes the "
                "table from this file: each column's name, type and comment.",
        "schema": SCHEMA, "table": TABLE, "comment": TABLE_COMMENT,
        "checks": checks(rows() if table_rows is None else table_rows),
        "columns": [{"name": name, "type": kind, "comment": meaning} for name, kind, _, meaning in COLUMNS]},
        indent=1, ensure_ascii=False) + "\n").encode("utf-8")


TABLE_COMMENT = ("Public claims of the State Captive Index, one row a claim, 686 rows over the 50 states and the "
                 "District of Columbia. Each row says what one source-backed claim about captive insurance law and "
                 "premium taxes holds for one state. Built from the public state files of the index.")

GENERAL_INSTRUCTIONS = """\
This agent answers questions about one table: {table}. It is the State Captive Index's public claims about captive insurance law and premium taxes in the 50 states and the District of Columbia, one row a claim, 686 rows.

Rules:
- Answer from this table only. Do not use general knowledge about insurance law or taxes, and do not use any other table.
- If the table does not hold what a question asks for, answer exactly: not in this table. Do not guess, and do not offer an answer from outside the table.
- A question about what a law means, whether something is allowed, or what someone should do is not a question for this table. Answer: not in this table. You may add that the table can list the claims the index holds for a state.
- Each row is one claim about one state. To count states, count distinct values of state. To count claims, count rows.
- The column kind says what sort of claim a row is. Filter on kind before you read value: the same column holds a tax rate for one kind and Yes or No for another.
- The columns value, rate, base and period are text, as the index words them. Do not turn them into numbers unless the question asks for it, and say so when you do.
- A row with not_settled true is a point the index has not settled. Say so whenever such a row is part of an answer.
- The columns tier and grade say how well a claim is supported. Report them as they are. Do not rank states or claims by them unless asked.
- Use state for the two-letter code and state_name for the full name. The District of Columbia is DC.
- Show the SQL you ran when asked.
"""


def instructions():
    """docs/genie_instructions.md, whole."""
    full = f"workspace.{SCHEMA}.{TABLE}"
    lines = [
        "# The Genie Agent's written instructions",
        "",
        "For whoever sets up the Genie Agent, by hand. This file is built by",
        "`python3 -m baseline.genie build` from the same list of columns as the table, so the two can't differ.",
        "",
        "**No session has opened Genie.** The owner set the agent up by hand on 13 December 2026, on Free Edition,",
        "and section 4 is as his screen had it. What Genie's pages say is in `docs/sources.md`, S11.",
        "",
        "**Public data only.** The table holds the index's public claims. Ask the agent made-up public questions",
        "only, and none until the research chat has read them against the test set (`data/public/genie_questions.json`).",
        "How well Genie answers is a number about Databricks: it is kept private.",
        "",
        "## 1. What the table holds",
        "",
        f"`{full}`, made by the notebook's cell 4b from `upload/claims.jsonl`.",
        "",
        "- One row a claim: 686 rows, over the 50 states and the District of Columbia.",
        "- Each row is one source-backed claim of the State Captive Index about one state: whether a captive can be",
        "  formed there, the premium tax on a fronted policy, the tax on buying direct, other charges on premium,",
        "  searches that found nothing, and open items.",
        "- The values are the index's own words, copied from its public state files. Nothing is reworded.",
        "- It holds no record label of the index's own: no claim id, no source id.",
        "",
        "## 2. The general instructions, to paste",
        "",
        "In the agent, choose **Configure**, then **Instructions**, then **General Instructions**, and paste",
        "everything between the two lines. That is where the owner's screen had it on 13 December 2026. The pages",
        "call the place the Text tab, and the screen has none.",
        "",
        "```text",
        GENERAL_INSTRUCTIONS.format(table=full).rstrip("\n"),
        "```",
        "",
        "The page on tuning an agent says general text instructions apply to every prompt, and that what matters only",
        "to some prompts belongs in the table's own comments. So the columns' meanings are not pasted: cell 4b writes",
        "each one into the table as the column's comment, where Genie reads it.",
        "",
        "## 3. What each column means",
        "",
        "Cell 4b writes these into the table as comments. They are listed here to read, not to paste.",
        "",
        "| Column | Type | The slices' field | What it means |",
        "|---|---|---|---|",
    ]
    for name, kind, key, meaning in COLUMNS:
        lines.append(f"| `{name}` | {kind} | `{key}` | {meaning} |")
    lines += [
        "",
        "## 4. Setting the agent up",
        "",
        "1. Run the notebook's cell 4b. It should print `state_captive_claims: 686 rows`.",
        "2. In the sidebar choose **Genie Agents**, then **New**. Pick the table above as the only data source, and",
        "   choose **Create**. If Genie Code opens and suggests descriptions or queries, don't accept them: the table",
        "   carries its own comments.",
        "3. Paste section 2's text into **Configure**, **Instructions**, **General Instructions**, and save.",
        "4. Ask no Genie question that the research chat has not read against the test set. Ask them one at a",
        "   time, each in a new chat, and note for each whether the answer matches the one in",
        "   `data/public/genie_questions.json`.",
        "",
        "If a step is not as written here, stop and say what the screen shows. Steps 2 and 3 are as the owner saw",
        "them on 13 December 2026, as the record of that run has it.",
        "No session has opened the console.",
        "",
    ]
    return "\n".join(lines).encode("utf-8")


# ---- the made-up questions for Genie ---------------------------------------------------------------------------

GENIE_KINDS = ("count", "list", "filter", "not_in_table")
_GQ = re.compile(r"GQ-\d{2}")


def load_questions(path=None):
    """The made-up questions for Genie: {"id", "kind", "question", "states", "sql", "answer"}.
    `sql` is a reference query in SQL that both SQLite and Databricks read, over the bare table name. `answer` is
    what it gives on this Mac: {"columns": [...], "rows": [[...]]}. A `not_in_table` question has neither."""
    doc = json.loads(Path(path or QUESTIONS).read_text(encoding="utf-8"))
    qs = doc["questions"]
    if [q["id"] for q in qs] != [f"GQ-{i:02d}" for i in range(1, len(qs) + 1)] or doc["count"] != len(qs):
        raise GenieError("the ids are not GQ-01 onwards, in order")
    for q in qs:
        if set(q) != {"id", "kind", "question", "states", "sql", "answer"} or q["kind"] not in GENIE_KINDS:
            raise GenieError(f"{q.get('id')}: not a question of the shape expected")
        if not isinstance(q["question"], str) or not q["question"].strip() or q["states"] != sorted(set(q["states"])):
            raise GenieError(f"{q['id']}: no question, or states not sorted")
        if (q["kind"] == "not_in_table") != (q["sql"] is None and q["answer"] == "not in this table"):
            raise GenieError(f"{q['id']}: only a `not_in_table` question has no query, and its answer is the refusal")
    return qs


def database(table_rows=None):
    """The table in an SQLite database in memory, for checking the reference queries. Lists are JSON text."""
    import sqlite3
    db = sqlite3.connect(":memory:")
    names = [c[0] for c in COLUMNS]
    db.execute(f"CREATE TABLE {TABLE} ({', '.join(names)})")
    flat = [[json.dumps(r[n], ensure_ascii=False) if isinstance(r[n], list) else r[n] for n in names]
            for r in (rows() if table_rows is None else table_rows)]
    db.executemany(f"INSERT INTO {TABLE} VALUES ({', '.join('?' * len(names))})", flat)
    return db


def answer(db, sql):
    found = db.execute(sql)
    return {"columns": [d[0] for d in found.description], "rows": [list(r) for r in found.fetchall()]}


def question_problems():
    out = []
    try:
        qs = load_questions()
    except (OSError, ValueError, KeyError, GenieError) as e:
        return [f"data/public/genie_questions.json: {type(e).__name__}"]
    db = database()
    for q in qs:
        if q["sql"] is not None and answer(db, q["sql"]) != q["answer"]:
            out.append(f"{q['id']}: its answer is not what its query gives on the table")
    db.close()
    return out


def problems():
    out = question_problems()
    try:
        if INSTRUCTIONS.read_bytes() != instructions():
            out.append("docs/genie_instructions.md is not what the builder gives")
    except OSError:
        out.append("docs/genie_instructions.md is missing")
    return out


def main(argv):
    if argv[1:] == ["build"]:
        table_rows = rows()
        columns_file()
        INSTRUCTIONS.write_bytes(instructions())
        print(f"{len(table_rows)} rows, {len(COLUMNS)} columns; wrote docs/genie_instructions.md")
        return 0
    if argv[1:] == ["check"]:
        bad = problems()
        print("\n".join(bad) if bad else "the Genie instructions are what the builder gives, and each Genie "
                                         "question's answer is what its query gives")
        return 1 if bad else 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
