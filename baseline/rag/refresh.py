"""The refresh notebook, notebooks/rag_refresh.py, made by code from the measurement's notebook.

The measurement's notebook, notebooks/retrieval_baseline.py, is the record of the run that was measured and is
not changed. Its cells 1 to 8 already do most of a refresh: cell 4 writes a table whose rows are not its
file's, and cells 6 and 8 sync that table's index, one at a time. This module takes the code of those cells as
it stands and changes six settings, each by name:

  EXPECTED     cell 3: the nine refreshed files' hashes
  WANT_ROWS    cell 4: the refreshed chunk files' row counts
  RUN_ID       cell 2: another default
  TEAR_DOWN    cell 2: taken out, since this notebook deletes nothing on that setting
  SYNC         cell 2: new; the tables whose indexes are synced whether this run wrote them or not
  REBUILD      cell 2: new; one index to delete and make again, only if its sync was refused

Cell 6 is cut in two where its functions end, so that a cell of this notebook's own can stand between them.
Nothing else of the code differs, and a test proves it statement by statement (tests/test_rag.py).

Three cells are this notebook's own, and found after the plan was written:

  4c   adds SYNC's tables to the ones whose indexes are synced. The measurement's cells sync an index only
       when the same run wrote its table. If a run stops between the write and the sync, the next run finds the
       table right, and would take an index with the same number of rows as built, stale.
  5c   deletes the one index REBUILD names, once to a run id, and waits for it to be gone. The cell that built
       it the first time then builds it again.
  R    asks each index for each state's rows and compares them with the table's: the chunk ids, and for the
       index Databricks embeds, the text too. Row counts alone can't tell a refreshed index from a stale one:
       the claim chunks number the same before and after.

The notebook is written whole by `python3 -m baseline.rag.upload build`, and checked by its `check`.
"""
import hashlib
import re

from .. import upload
from . import data
from .upload import FILES

SEPARATOR = "# COMMAND ----------"
OWN = ("4c", "5c", "R")                 # the cells that are this notebook's own
CHANGED = ("EXPECTED", "WANT_ROWS", "RUN_ID", "TEAR_DOWN", "SYNC", "REBUILD")
_HEADING = re.compile(r"^# MAGIC ## Cell (\w+)\.", re.M)
_EXPECTED = re.compile(r'EXPECTED = \{\n(?:    "[^\n]*\n)+\}\n')


class RefreshError(Exception):
    """The measurement's notebook is not of the shape this module was written for. Nothing is made."""


def baseline_code(text):
    """{step: [its code parts, as they stand]} for the measurement's notebook."""
    out, label = {}, None
    for part in text.split(SEPARATOR):
        heading = _HEADING.search(part)
        if heading:
            label = heading.group(1)
        elif label and part.strip() and "# MAGIC %md" not in part:
            out.setdefault(label, []).append(part.strip("\n"))
    return out


def change(text, old, new):
    """`text` with one piece changed. The piece must be there exactly once."""
    if text.count(old) != 1:
        raise RefreshError("a piece of the measurement's notebook is not there exactly once")
    return text.replace(old, new)


def md(text):
    """A markdown cell: each line of `text` behind the notebook's own mark."""
    return "\n".join(["# MAGIC %md"] + [("# MAGIC " + line).rstrip() for line in text.strip("\n").splitlines()])


HEAD = """
# Refresh: the claims as the index released them on 16 December 2026

**Run this by hand, one cell at a time, following `docs/build-record/rag_refresh_runbook.md`.** Read
what each cell prints before running the next. **If a cell's check fails, stop, and send the cell's printed
line.**

**Public data only.** This notebook uses the index's public claims, cut into chunks and as a table, made-up
public questions, and the 51 public state files as one bundle. Nothing made from Ask's test set is uploaded,
read or searched here: no question, no question's vector, no case id. That is the owner's rule.

**What it does.** It writes each table again from its refreshed file, then syncs each index, one at a time,
then asks each index whether it holds its table's rows. Cells 1 to 8 are the cells of the measurement's
notebook, with the refreshed files' hashes and row counts. Cells 4c, 5c and R are this notebook's own.

**It can be run again from cell 1.** A table that already holds its file's rows is not written again. An index
is synced again each time, unless you take its table out of `SYNC` in cell 2.

**Every number this notebook prints came out of Databricks.** It stays private to the repository unless
Databricks gives written permission.

The notebook prints no token and no address. The search client makes a token for itself inside the notebook;
nobody copies or keeps one.
"""

CELL_MD = {
    "1": """
## Cell 1. Install the search client
This step is two small cells: the install, then a restart of Python. Run both. If the install is refused,
stop.
""",
    "2": """
## Cell 2. The names
**The only cell you edit.** Leave the names as they are: they are the ones the measurement's run made. It
prints the folder to upload the nine files into. Upload them, as the runbook's step 3 says, before cell 3.

- `SYNC`: leave it as it is. Every index is then synced in this run.
- `REBUILD`: leave it empty. Put an index's name there only if its sync was refused, as the runbook's last
  section says, and empty it again as soon as cell 5c has printed its line.
""",
    "3": """
## Cell 3. Check the uploaded files
Each file's SHA-256 is compared with the hash the repository recorded when it built the file. You should see
`9 of 9 files match`. Anything else: stop, and send the line the cell printed.
""",
    "4": """
## Cell 4. Write the tables again
One table to a chunk file. A table whose rows are not its file's is written again, whole. You should see
`r1: {r1} rows`, `r2a: {r2a} rows` and `r2b: {r2b} rows`, each ending `written`. On a second pass each ends
`taken as built`.
""",
    "4b": """
## Cell 4b. The table for Genie
The refreshed public claims as one table, one row a claim. You should see `state_captive_claims: 686 rows,
51 states`, then `4 of 4 column counts are as built on the Mac`.
""",
    "4c": """
## Cell 4c. Which indexes this run syncs
The cells below sync an index when this run wrote its table. This cell adds the tables named in `SYNC`, so
that a second pass still syncs an index the first pass did not reach. You should see
`this run syncs the indexes of: r1, r2a, r2b`.
""",
    "5": """
## Cell 5. The endpoint
Finds the endpoint as built, and waits for it if it is not online. You should see `endpoint ONLINE`.
""",
    "5b": """
## Cell 5b. The index steps
The steps cells 5c, 6 and 8 use: how an index is looked at, waited for, synced or made. This cell changes
nothing and prints nothing. Run it and go on.
""",
    "5c": """
## Cell 5c. Delete one index, only if its sync was refused
With `REBUILD` empty this does nothing, and you should see `nothing deleted: REBUILD names no index`.

With an index named, it waits until no update is running, deletes that one index, and waits for it to be
gone. Cell 6 or cell 8 then makes it again from its table. It deletes an index once to a run id, and no more.
""",
    "6": """
## Cell 6. Sync the three indexes over the vectors made on the Mac
**One at a time.** The cell waits for each index's update to end before it starts the next, and prints a line
each time an index's state changes.

You should see three lines: `r1_self: {r1} rows indexed`, then `r2a_self: {r2a}` and `r2b_self: {r2b}`, each
with its seconds. A line starting `STOP` names the index, its state and the error class: stop, send that
line, and see the runbook's last section.
""",
    "7": """
## Cell 7. A check with public data: does a chunk find itself?
Forty chunks of each index are searched with their own vectors. You should see `40 of 40` three times.
""",
    "8": """
## Cell 8. Sync the index with embeddings Databricks makes
Syncs `r1_managed`, the index the answering notebook will search. Databricks embeds the changed rows again.
You should see `r1_managed: {r1} rows indexed`, with its seconds and the model's name.
""",
    "R": """
## Cell R. Is each index its table?
For every state, each index is asked for that state's rows, and they are compared with the table's: the chunk
ids, and for `r1_managed` the text too. A row count can't show this: the claim chunks number the same before
and after the refresh.

You should see four lines ending `states hold exactly their table's rows`, then `4 of 4 indexes are their
tables`. A line that names states, or a `STOP`: wait five minutes and run this cell once more, and if it says
the same, send the lines.
""",
}

SETTINGS_OLD = (
    'RUN_ID = "first-look"               # a short name for this run: letters, digits and hyphens\n'
    'TEAR_DOWN = False                   # cell 13 deletes what this notebook made only if this is True\n')
SETTINGS_NEW = (
    'RUN_ID = "refresh-1"                # a short name for this run: letters, digits and hyphens\n'
    'SYNC = ("r1", "r2a", "r2b")         # the tables whose indexes this run syncs, written in this run or not\n'
    'REBUILD = ""                        # one index to delete and make again, only if its sync was refused\n')
HASHES_OLD = "# The hashes in data/upload_manifest.json. A test in the repository fails if these differ from it."
HASHES_NEW = "# The hashes in data/rag/upload_manifest.json. A test in the repository fails if these differ."
ROWS_OLD = 'WANT_ROWS = {"r1": 686, "r2a": 634, "r2b": 324}'
LOOP = "\n\n\nINDEXES = {}\n"               # where cell 6's functions end and what it does begins

CELL_4C = '''
assert isinstance(SYNC, tuple) and set(SYNC) <= set(WANT_ROWS), "STOP: SYNC holds r1, r2a and r2b only"
WRITTEN.update(SYNC)
RECORD["synced_whether_written_or_not"] = sorted(SYNC)
print("this run syncs the indexes of:", ", ".join(sorted(WRITTEN)) or "no table")
'''

CELL_5C = '''
import os

MARK = f"{FOLDER}/out/{RUN_ID}/deleted_{REBUILD}"       # a file that says this run id deleted the index once
if not REBUILD:
    print("nothing deleted: REBUILD names no index")
elif REBUILD not in OUR_INDEXES:
    raise RuntimeError("STOP: REBUILD is not one of this notebook's four indexes")
elif os.path.exists(MARK):
    print(f"nothing deleted: the run {RUN_ID} deleted {REBUILD} once already. Empty REBUILD in cell 2")
elif not client.index_exists(index_name=f"{FQ}.{REBUILD}"):
    print(f"nothing deleted: {REBUILD} is not there. Its cell makes it")
else:
    quiet()                                             # never while an update of any index is running
    ask_databricks(REBUILD, "deleted",
                   lambda: client.delete_index(endpoint_name=ENDPOINT, index_name=f"{FQ}.{REBUILD}"))
    HANDLES.pop(REBUILD, None)
    os.makedirs(os.path.dirname(MARK), exist_ok=True)
    with open(MARK, "w", encoding="utf-8") as f:
        f.write("deleted once\\n")
    t0 = time.time()
    while client.index_exists(index_name=f"{FQ}.{REBUILD}"):
        if time.time() - t0 >= 600:
            raise RuntimeError(f"STOP: {REBUILD} still shows as there 10 minutes after it was deleted")
        time.sleep(POLL)
    RECORD["index_deleted"] = REBUILD
    print(f"deleted index {REBUILD}: its cell makes it again from its table. Now empty REBUILD in cell 2")
'''

CELL_R = '''
def answer_rows(response, names):
    """[(a value to each named column)] from a search's answer, whatever order its columns come in."""
    columns = [c["name"] for c in response["manifest"]["columns"]]
    if not set(names) <= set(columns):
        raise RuntimeError(f"STOP: a search's answer has the columns {columns}, not {list(names)}")
    at = [columns.index(n) for n in names]
    return [tuple(row[i] for i in at) for row in (response.get("result", {}).get("data_array") or [])]


def states_off(table, index, names, query):
    """(the states where an index's rows are not exactly its table's, the number of states). One search to a
    state: filtered to it, and asking for more rows than it holds."""
    by_state = {}
    for row in spark.table(f"{FQ}.{table}").orderBy("chunk_id").collect():
        by_state.setdefault(row["state"], []).append(row)
    off = []
    for state, rows in sorted(by_state.items()):
        want = sorted(tuple(row[n] for n in names) for row in rows)
        got = answer_rows(index.similarity_search(columns=list(names), num_results=len(rows) + 10,
                                                  filters={"state": [state]}, **query(rows[0])), names)
        if sorted(got) != want:
            off.append(state)
        time.sleep(PAUSE)
    return off, len(by_state)


CHECKED = {}
for name in ("r1", "r2a", "r2b"):
    CHECKED[f"{name}_self"] = states_off(name, INDEXES[name], ("chunk_id",),
                                         lambda row: {"query_vector": list(row["vector"])})
assert MANAGED is not None, "STOP: r1_managed is not there, and the answering notebook needs it"
CHECKED["r1_managed"] = states_off("r1", MANAGED, ("chunk_id", "text"),
                                   lambda row: {"query_text": row["state_name"]})
RECORD["index_is_its_table"] = {index: {"states": n, "not": off} for index, (off, n) in CHECKED.items()}
for index, (off, n) in CHECKED.items():
    print(f"{index}: {n - len(off)} of {n} states hold exactly their table's rows"
          + (f"; not: {', '.join(off)}" if off else ""))
stale = [index for index, (off, _) in CHECKED.items() if off]
print(f"{len(CHECKED) - len(stale)} of {len(CHECKED)} indexes are their tables")
assert not stale, "STOP: not its table's rows: " + ", ".join(stale)
'''


def expected_block(files):
    """Cell 3's table of hashes, for the nine files in their order."""
    if tuple(files) != FILES:
        raise RefreshError("the upload files are not the nine, in order")
    lines = [f'    "{name}": "{hashlib.sha256(body).hexdigest()}",' for name, body in files.items()]
    return "EXPECTED = {\n" + "\n".join(lines) + "\n}\n"


def notebook(files, baseline=None, rows=None):
    """The refresh notebook's text, whole. `files` is {upload file: bytes}; `baseline` is the measurement's
    notebook's text, and `rows` each chunk file's number of rows: both are read from the repository if not given."""
    text = upload.NOTEBOOK.read_text(encoding="utf-8") if baseline is None else baseline
    rows = data.rows() if rows is None else rows
    n = {arm: rows[f"{arm}.jsonl"] for arm in ("r1", "r2a", "r2b")}
    code = baseline_code(text)
    for label in ("1", "2", "3", "4", "4b", "5", "6", "7", "8"):
        want = 2 if label == "1" else 1
        if len(code.get(label, ())) != want:
            raise RefreshError(f"the measurement's notebook has no cell {label} of the shape expected")
    cell2 = change(code["2"][0], SETTINGS_OLD, SETTINGS_NEW)
    cell3 = change(code["3"][0], HASHES_OLD, HASHES_NEW)
    if len(_EXPECTED.findall(cell3)) != 1:
        raise RefreshError("cell 3's table of hashes is not there exactly once")
    cell3 = _EXPECTED.sub(lambda m: expected_block(files), cell3)
    cell4 = change(code["4"][0], ROWS_OLD, f'WANT_ROWS = {{"r1": {n["r1"]}, "r2a": {n["r2a"]}, "r2b": {n["r2b"]}}}')
    if code["6"][0].count(LOOP) != 1:
        raise RefreshError("cell 6 is not functions and then a loop")
    functions, loop = code["6"][0].split(LOOP)
    loop = LOOP.strip("\n") + "\n" + loop

    def cell(label, *parts):
        return [md(CELL_MD[label].format(**n))] + [p.strip("\n") for p in parts]

    parts = ["# Databricks notebook source\n" + md(HEAD)]
    parts += cell("1", *code["1"]) + cell("2", cell2) + cell("3", cell3) + cell("4", cell4)
    parts += cell("4b", code["4b"][0]) + cell("4c", CELL_4C) + cell("5", code["5"][0])
    parts += cell("5b", functions) + cell("5c", CELL_5C) + cell("6", loop)
    parts += cell("7", code["7"][0]) + cell("8", code["8"][0]) + cell("R", CELL_R)
    return f"\n\n{SEPARATOR}\n\n".join(parts) + "\n"
