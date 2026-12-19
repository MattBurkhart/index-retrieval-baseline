"""The answering notebook and the one new file the owner uploads for it. Public data only.

  upload/rag_agent/agent_code.jsonl    the answering path's code and data, one file to a line
  notebooks/rag_agent.py               the notebook, run by hand, made here and never edited by hand
  data/rag/agent_manifest.json         the upload file's SHA-256, and each bundled file's

The notebook reads three files from the volume. Two are there since the refresh and are not built again: the
bundle of the 51 state files, and the made-up public questions (data/rag/upload_manifest.json holds their
hashes). The third is the code bundle. Each line of it holds a file's path inside the folder
baseline/rag/answering/, its SHA-256 and its text, whole. The notebook checks the bundle's hash, then each file's,
unpacks them on its own disk and imports them from there: so Databricks runs the bytes this Mac tests.

**What is not in the bundle:** the barred list, which never goes to Databricks; Ask's test set, which this
repository never copies; and the line of Ask's wordings file that names it (an owner's ruling). Two files of
the folder stay on the Mac because the notebook has no use for them: Ask's own instructions, which the adapted
ones are held to, and the copy of Ask's pipeline, which the path here is held to.

**The nine new questions are built in only while the file that holds them records the research chat's
reading** of each text (baseline/rag/questions.py). Then this builder writes a second question file,
public_questions_new.jsonl, and the notebook is made to read it with the 38. The reading is recorded (the
owner's ruling of 17 December 2026), so both are built. With a text unread, neither the file nor the notebook's
reading of it is.

    python3 -m baseline.rag.agent build     write upload/rag_agent/, the manifest and notebooks/rag_agent.py
    python3 -m baseline.rag.agent check     rebuild in memory and compare; exit 1 if anything differs
"""
import ast
import hashlib
import json
import sys

from .. import upload
from . import DATA, EXPORT_SHA256, MANIFEST, ROOT, SOURCE_SHA256, data, questions, vendor
from .refresh import SEPARATOR, baseline_code, md

AGENT_UPLOAD = ROOT / "upload" / "rag_agent"
AGENT_MANIFEST = DATA / "agent_manifest.json"
AGENT_NOTEBOOK = ROOT / "notebooks" / "rag_agent.py"
BUNDLE = "agent_code.jsonl"
NEW_QUESTIONS = "public_questions_new.jsonl"
ALREADY_UPLOADED = ("state_files.jsonl", "public_questions.jsonl")      # by the refresh; their hashes are its

# The files of baseline/rag/answering/ that the notebook runs, in the order they are bundled.
CODE = ("__init__.py", "adapter.py", "pipeline.py", "prompt.py", "selftest.py", "show.py", "tracing.py",
        "ask/__init__.py", "ask/barred.py", "ask/checks.py", "ask/contract.py", "ask/figures.py", "ask/prompt.py",
        "ask/render.py", "ask/retrieve.py", "ask/scope.py", "ask/states.py", "ask/wording.py", "ask/wordings.json",
        "ask/texts.json", "prompts/answer_retrieved_v1.md", "fixtures.json", "expected.json")
STAYS_ON_THE_MAC = ("ask/pipeline.py", "prompts/answer_v3.md")
# What the measurement's notebook already has for looking at an index, taken as it stands (its cell 6).
TAKEN = ("WorkspaceClient", "IDLE", "PIPELINE_STATES", "UPDATE_RUNNING", "plain", "look", "failure", "running")
STEPS = ("1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12")


class AgentError(Exception):
    """The answering notebook can't be built from what is here."""


def _sha(data_):
    return hashlib.sha256(data_).hexdigest()


def code_files():
    """{path inside the package: bytes} of what is bundled, each a copy or a file of this repository's own."""
    out = {}
    for path in CODE:
        body = (vendor.PACKAGE / path).read_bytes()
        if path in vendor.COPIES and _sha(body) != vendor.COPIES[path]:
            raise AgentError(f"{path}: the copy of Ask's file doesn't have its recorded SHA-256")
        if body.decode("utf-8").encode("utf-8") != body:
            raise AgentError(f"{path} would not come back byte for byte")
        out[path] = body
    held = {str(p.relative_to(vendor.PACKAGE)) for p in vendor.PACKAGE.rglob("*")
            if p.is_file() and "__pycache__" not in p.parts}
    if held != set(CODE) | set(STAYS_ON_THE_MAC):
        raise AgentError("the package holds a file that is neither bundled nor named as staying on the Mac")
    return out


def code_bundle(files=None):
    files = code_files() if files is None else files
    return "".join(json.dumps({"file": path, "sha256": _sha(body), "text": body.decode("utf-8")},
                              ensure_ascii=False, separators=(",", ":")) + "\n"
                   for path, body in files.items()).encode("utf-8")


def build():
    """{file name: bytes} of what is built for upload: the code bundle, and the nine once they are read."""
    out = {BUNDLE: code_bundle()}
    new = questions.usable_new()
    if new:
        out[NEW_QUESTIONS] = "".join(
            upload._line({"id": q["id"], "question": q["question"], "states": q["states"]}) for q in new).encode("utf-8")
    return out


def expected(files):
    """{file name: SHA-256} of every file the notebook reads from the volume, in the order it lists them."""
    before = json.loads(MANIFEST.read_text(encoding="utf-8"))["files"]
    out = {name: before[name]["sha256"] for name in ALREADY_UPLOADED}
    out.update({name: _sha(body) for name, body in files.items()})
    return out


def manifest(files):
    return (json.dumps({
        "what": "The files the answering notebook reads from the volume. Two were uploaded for the refresh and "
                "are not built again. The code bundle is built by baseline/rag/agent.py: the answering path's "
                "code and data, public and holding no barred hash and nothing made from the test set.",
        "files": expected(files),
        "bundled": {path: _sha(body) for path, body in code_files().items()},
        "questions": {"the 38": True, "the nine new ones": NEW_QUESTIONS in files}},
        indent=1) + "\n").encode("utf-8")


# ---- the notebook ---------------------------------------------------------------------------------------------

def taken_from_the_measurement(baseline=None):
    """The measurement notebook's own code for looking at an index, as it stands: one import, three settings and
    four functions of its cell 6."""
    text = upload.NOTEBOOK.read_text(encoding="utf-8") if baseline is None else baseline
    code = "\n\n".join(baseline_code(text)["6"])
    found = {}
    for node in ast.parse(code).body:
        if isinstance(node, ast.FunctionDef):
            name = node.name
        elif isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
            name = node.targets[0].id
        elif isinstance(node, ast.Try) and isinstance(node.body[0], ast.ImportFrom):
            name = node.body[0].names[0].name
        else:
            continue
        if name in TAKEN and name not in found:
            lines = code.splitlines()[node.lineno - 1:node.end_lineno]
            found[name] = "\n".join(lines)
    if set(found) != set(TAKEN):
        raise AgentError("the measurement's notebook doesn't hold the code this notebook takes from its cell 6")
    return found


def _dict(name, values):
    return name + " = {\n" + "".join(f'    "{k}": "{v}",\n' for k, v in values.items()) + "}"


HEAD = """
# The answering notebook: made-up public questions, answered from retrieved claims, under Ask's check

**Run this by hand, one cell at a time, following `docs/build-record/rag_agent_runbook.md`.** Read what each
cell prints before running the next. **If a cell's check fails, stop, and send the cell's printed line.**

**Public data only.** The questions are the made-up public ones, read from the uploaded file. There is no cell
that takes a typed question. Nothing made from Ask's test set is uploaded, read or asked here. That is the
owner's rule.

**What it does.** For each question it finds the states, searches the index for those states' claims, sends
the claims and the question to the hosted model under Ask's instructions, holds the model's answer to Ask's
contract and check, and shows only what passes, with the sources from the state files. One run to a question.

**One reason of Ask's check is not run here: the barred list never goes to Databricks.** It runs on the Mac,
over the downloaded results. **No answer is used outside this notebook, in a film, a lab or a document, until
the Mac's check has passed.**

**It starts no update and deletes nothing.** It reads the index as the refresh left it.

**Every number this notebook prints or writes came out of Databricks.** It stays private to the repository
unless Databricks gives written permission.

The notebook prints no token and no address. The clients make a token for themselves inside the notebook;
nobody copies or keeps one.
"""

CELLS = (
    ("1", "Install the clients", """
This step is two small cells: the install, then a restart of Python. Run both. **This is the first thing not
established:** if the install is refused, stop, and send what the cell printed, without anything from the
address bar.
""", ['# MAGIC %pip install databricks-ai-search databricks-openai "mlflow[databricks]>=3.1.0"',
      "dbutils.library.restartPython()"]),
    ("2", "The names and the settings", """
**The only cell you edit.** The first four names are the refresh notebook's. Leave `SEND_FORMAT` and `TRACE` as
they are unless cell 8 tells you to change one. You should see the settings printed back.
""", ['''
CATALOG = "workspace"               # your catalog, as Catalog Explorer shows it
SCHEMA = "retrieval_baseline"
VOLUME = "files"
ENDPOINT = "retrieval-baseline"     # the endpoint the index is on
RUN_ID = "rag-second"               # a short name for this run: letters, digits and hyphens
MODEL = "databricks-gpt-oss-120b"   # the model's endpoint name: the client calls the workspace's serving endpoints
SEND_FORMAT = True                  # False sends the model no answer format. Change it only if cell 8 says to
TRACE = True                        # False makes no trace. Change it only if cell 8 says to
LEAVE_OUT = []                      # cell 10 shows every answer but those of these question ids

import re

assert re.fullmatch(r"[a-z0-9-]{1,40}", RUN_ID), "RUN_ID: lower-case letters, digits and hyphens only"
assert re.fullmatch(r"[A-Za-z0-9._-]{1,80}", MODEL), "MODEL: a plain name"
assert isinstance(SEND_FORMAT, bool) and isinstance(TRACE, bool), "SEND_FORMAT and TRACE: True or False"
FQ = f"{CATALOG}.{SCHEMA}"
FOLDER = f"/Volumes/{CATALOG}/{SCHEMA}/{VOLUME}"
INDEX = "r1_managed"                # the index Databricks embedded itself: it takes a question as text
K = 20                              # the most claims asked of the index for one question
REASONING_EFFORT = "medium"
MAX_TOKENS = 8000                   # reasoning and the answer together
PAUSE = 2.0                         # seconds between questions: no quota is published, so the notebook goes gently
PAUSE_SEARCH = 0.25                 # seconds between searches in cell 7
SETTINGS = {"model": MODEL, "reasoning_effort": REASONING_EFFORT, "max_tokens": MAX_TOKENS,
            "structured_output": SEND_FORMAT}
RECORD = {"run_id": RUN_ID, "schema": SCHEMA, "endpoint": ENDPOINT, "index": INDEX, "k": K,
          "settings": dict(SETTINGS), "trace": TRACE, "pause_seconds": PAUSE, "steps": {}, "errors": []}
print(f"run {RUN_ID}: model {MODEL}, effort {REASONING_EFFORT}, at most {MAX_TOKENS} tokens, k {K}, "
      f"format {'sent' if SEND_FORMAT else 'not sent'}, trace {'on' if TRACE else 'off'}")
print(f"the files are read from: {FOLDER}")
''']),
    ("3", "Check the uploaded files", """
Each file's SHA-256 is compared with the hash the repository recorded when it built the file. You should see
`@@FILES@@ of @@FILES@@ files match`. Anything else: stop, and send the line the cell printed.
""", ['''
import hashlib
import json
import time

# The hashes in data/rag/agent_manifest.json. A test in the repository fails if these differ from it.
@@EXPECTED@@


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


bad = []
for name, want in EXPECTED.items():
    try:
        if sha256_of(f"{FOLDER}/{name}") != want:
            bad.append(f"{name}: not the file the repository built")
    except OSError:
        bad.append(f"{name}: not uploaded")
print(f"{len(EXPECTED) - len(bad)} of {len(EXPECTED)} files match")
for line in bad:
    print("STOP:", line)
assert not bad, "a file is missing or changed"
RECORD["files"] = dict(EXPECTED)
''']),
    ("4", "Unpack the state files", """
The 51 state files are taken out of their bundle onto the notebook's own disk, each checked against the hash
their record gives. Every later step reads a claim's text from these files, never from the index. You should see
`51 state files, one export, @@CLAIMS@@ claims`.
""", ['''
import os
import tempfile

# The record of the 51 files, as the repository pins it, and the index's export they are cut from.
SOURCE_SHA256 = "@@SOURCE_SHA256@@"
EXPORT_SHA256 = "@@EXPORT_SHA256@@"
WANT_CLAIMS = @@CLAIMS@@


def sha256_text(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


WORK = tempfile.mkdtemp(prefix="rag-agent-")
SLICES_DIR = os.path.join(WORK, "slices")
os.makedirs(SLICES_DIR)
with open(f"{FOLDER}/state_files.jsonl", encoding="utf-8") as f:
    rows = [json.loads(line) for line in f]
assert rows and rows[0]["file"] == "SOURCE.json" and sha256_text(rows[0]["text"]) == SOURCE_SHA256, \\
    "STOP: the bundle doesn't begin with the pinned record of the state files"
source = json.loads(rows[0]["text"])
names = [r["file"] for r in rows]
bad = [r["file"] for r in rows[1:]
       if sha256_text(r["text"]) != r["sha256"] or source["files"].get(r["file"], {}).get("sha256") != r["sha256"]
       or source["files"][r["file"]].get("state") != r["state"]]
assert not bad and len(set(names)) == len(names) and set(names) == set(source["files"]) | {"SOURCE.json"}, \\
    "STOP: a state file in the bundle is not the file its record names"
assert source["export_sha256"] == EXPORT_SHA256, "STOP: the state files are not of the export the repository pins"
for r in rows:
    with open(os.path.join(SLICES_DIR, r["file"]), "wb") as f:
        f.write(r["text"].encode("utf-8"))
claims = sum(len(json.loads(r["text"])["page"]["lines"]) for r in rows[1:])
print(f"{len(rows) - 1} state files, one export, {claims} claims")
assert len(rows) - 1 == 51 and claims == WANT_CLAIMS, f"STOP: there should be 51 state files and {WANT_CLAIMS} claims"
RECORD["state_files"] = {"files": len(rows) - 1, "claims": claims, "source_sha256": SOURCE_SHA256,
                         "export_sha256": EXPORT_SHA256}
''']),
    ("5", "Unpack the code, and run the check's fixtures", """
The answering path's code is taken out of its bundle, each file checked against its hash, and imported from
the notebook's own disk. Then the check's fixtures are run: for each reason of Ask's check, a sentence that
must fail for that reason alone and a twin that must pass. **No model is called.** You should see
`@@FIXTURES@@ of @@FIXTURES@@ fixtures give the Mac's results`, then the reasons run here, then the one that is
not.
""", ['''
import sys

# Each bundled file's SHA-256, as data/rag/agent_manifest.json records it.
@@CODE_FILES@@

CODE_DIR = os.path.join(WORK, "code")
with open(f"{FOLDER}/agent_code.jsonl", encoding="utf-8") as f:
    rows = [json.loads(line) for line in f]
assert [r["file"] for r in rows] == list(CODE_FILES) \\
    and all(sha256_text(r["text"]) == CODE_FILES[r["file"]] for r in rows), \\
    "STOP: the code bundle doesn't hold the files the repository built"
for r in rows:
    path = os.path.join(CODE_DIR, "answering", *r["file"].split("/"))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(r["text"].encode("utf-8"))
for name in [m for m in sys.modules if m == "answering" or m.startswith("answering.")]:
    del sys.modules[name]                   # a second run of this cell imports the files it has just unpacked
sys.path.insert(0, CODE_DIR)

from answering import adapter, pipeline, prompt, selftest, show, tracing
from answering.ask import states as ask_states

AGENT = pipeline.Agent(SLICES_DIR, settings=SETTINGS, k=K, index_name=INDEX)
problems = selftest.problems(SLICES_DIR)
fixtures = [f["id"] for f in selftest.load(selftest.FIXTURES)["fixtures"]]
failed = sorted({line.split(":")[0] for line in problems} & set(fixtures))
print(f"{len(fixtures) - len(failed)} of {len(fixtures)} fixtures give the Mac's results")
for line in problems:
    print("STOP:", line)
assert not problems, "the check here does not give the Mac's results"
print("reasons run here:", ", ".join(AGENT.reasons_run))
print(f"not run here: {pipeline.BARRED_REASON}. It runs on the Mac, over the downloaded results")
RECORD["code"] = dict(CODE_FILES)
RECORD["instructions_sha256"] = AGENT.instructions_sha256
RECORD["reasons_run"] = list(AGENT.reasons_run)
RECORD["reason_not_run_here"] = pipeline.BARRED_REASON
RECORD["fixtures"] = len(fixtures)
''']),
    ("6", "Look at the index", """
The index is read as the refresh left it. **This cell starts nothing.** You should see its state, then
`r1_managed: taken as built`. If it is not built, or an update is running, stop: the refresh notebook is the one
that syncs it.
""", ['''
from databricks.ai_search.client import AISearchClient

@@TAKEN@@


HANDLES = {}
try:
    HANDLES[INDEX] = AISearchClient().get_index(endpoint_name=ENDPOINT, index_name=f"{FQ}.{INDEX}")
except Exception as e:
    code = plain(getattr(e, "error_code", None))
    raise RuntimeError(f"STOP: {INDEX} could not be found: {type(e).__name__}"
                       + (f", error class {code}" if code else "")) from None
seen = look(INDEX)
print(f"{INDEX}: {seen['state']}, ready {seen['ready']}, rows {seen['rows']}, "
      + ("an update is running" if running(seen) else "no update running"))
assert not failure(seen), f"STOP: {INDEX} has failed: state {failure(seen)}"
assert seen["ready"] and seen["rows"] == WANT_CLAIMS and not running(seen), \\
    f"STOP: {INDEX} should be built, with {WANT_CLAIMS} rows and no update running"
print(f"{INDEX}: taken as built. This notebook starts no update")
RECORD["index_seen"] = {key: seen[key] for key in ("state", "ready", "rows", "pipeline", "update")}
SEARCH = adapter.searcher(HANDLES[INDEX], K)
''']),
    ("7", "Retrieval only", """
Every question that names one state or two is searched for, with no model. Each claim the index returns is
looked up in the state files of the states asked for. You should see `@@SEARCHED@@ of @@SEARCHED@@ questions
searched`, and no line starting `STOP`.
""", ['''
QUESTION_FILES = @@QUESTION_FILES@@
QUESTIONS = []
for name in QUESTION_FILES:
    with open(f"{FOLDER}/{name}", encoding="utf-8") as f:
        QUESTIONS += [json.loads(line) for line in f]
assert len({q["id"] for q in QUESTIONS}) == len(QUESTIONS) == @@QUESTIONS@@, "STOP: the questions are not the ones built"

t0 = time.time()
RETRIEVAL, to_search, not_borne_out = {}, 0, []
for q in QUESTIONS:
    found, declined = ask_states.scope(q["question"])
    assert found == q["states"], f"STOP: {q['id']}: the state finder here doesn't find the states the file records"
    if declined or not found:
        RETRIEVAL[q["id"]] = None               # no search: more states than Ask allows, or none
        continue
    to_search += 1
    try:
        RETRIEVAL[q["id"]] = len(adapter.retrieve_for(q["question"], found, SEARCH, SLICES_DIR).ranked)
    except Exception as e:
        not_borne_out.append(q["id"])
        RECORD["errors"].append({"step": "retrieval only", "question": q["id"], "error": pipeline.class_name(e)})
    time.sleep(PAUSE_SEARCH)
print(f"{to_search - len(not_borne_out)} of {to_search} questions searched: "
      "every claim returned is in the state files of the states asked for")
for qid in not_borne_out:
    print(f"STOP: {qid}: the search's answer is not borne out by the state files")
assert not not_borne_out, "the index is not the index of these state files"
RECORD["retrieval_only"] = dict(RETRIEVAL)
RECORD["steps"]["retrieval_only_seconds"] = round(time.time() - t0, 1)
''']),
    ("8", "The smoke: one question through the whole path", """
The first question is asked once, with a trace if `TRACE` is on. **This is the first call to the model.** You
should see one line with its outcome and its counts, and one with its tokens.

**One run to a question, kept under the run's id.** Once the model has answered, that answer is the question's
one run, whatever the check makes of it, and this cell does not ask it again: not when the cell is run again,
and not after a restart. Only a call that brought no answer back is tried again. To run everything afresh, give
`RUN_ID` another name in cell 2: the earlier run's files stay as they are.

If the cell stops, it says what failed, by the error's class and never its message:
- **tracing could not make a span:** set `TRACE = False` in cell 2, run cells 2 and 5 again, then this cell;
- **the model call failed:** send the printed line. If the reply is that the answer format was refused, set
  `SEND_FORMAT = False` in cell 2, run cells 2 and 5 again, then this cell. Nothing switches by itself.
""", ['''
from databricks_openai import DatabricksOpenAI

MODEL_CALL = prompt.hosted(DatabricksOpenAI())
if TRACE:
    import mlflow
    from mlflow.entities import Document, SpanType

    TRACER = tracing.Mlflow(mlflow, Document, {kind: getattr(SpanType, kind) for kind in tracing.KINDS})
    try:
        with TRACER.span("smoke", "CHAIN") as span:
            span.inputs({"run_id": RUN_ID})
    except Exception as e:
        raise RuntimeError(f"STOP: tracing could not make a span: {type(e).__name__}") from None
else:
    TRACER = tracing.NoTrace()
TAGS = {"run_id": RUN_ID, "export_sha256": EXPORT_SHA256, "code_sha256": EXPECTED["agent_code.jsonl"]}
NO_ANSWER_CAME = ("retrieval", "model_error", "error")      # the search or the model gave nothing back

# What this run id's results were made under. Results made under other settings are never mixed with these.
OUT = f"{FOLDER}/out/{RUN_ID}"
os.makedirs(OUT, exist_ok=True)
MADE_UNDER = {"settings": dict(SETTINGS), "trace": TRACE, "k": K, "index": INDEX,
              "code_sha256": EXPECTED["agent_code.jsonl"], "export_sha256": EXPORT_SHA256}
RESULTS = {}
if os.path.exists(f"{OUT}/partial.jsonl"):
    with open(f"{OUT}/made_under.json", encoding="utf-8") as f:
        assert json.load(f) == MADE_UNDER, \\
            "STOP: this run id has results made under other settings. Give RUN_ID another name in cell 2"
    with open(f"{OUT}/partial.jsonl", encoding="utf-8") as f:
        RESULTS = {kept["id"]: kept for kept in map(json.loads, f)}


def keep():
    """Write what is done so far, so a stopped run keeps it."""
    with open(f"{OUT}/made_under.json", "w", encoding="utf-8") as f:
        f.write(json.dumps(MADE_UNDER) + "\\n")
    with open(f"{OUT}/partial.jsonl", "wb") as f:
        f.write(pipeline.results_file([RESULTS[q["id"]] for q in QUESTIONS if q["id"] in RESULTS]))


def ask_one(q):
    """One question through the whole path, once. Its line for the results file. An error nothing else caught
    is recorded by its class, and the question shows nothing."""
    try:
        return pipeline.record(q["id"], pipeline.answer(AGENT, q["question"], SEARCH, MODEL_CALL, TRACER,
                                                        qid=q["id"], tags=TAGS))
    except Exception as e:
        RECORD["errors"].append({"step": "answer", "question": q["id"], "error": pipeline.class_name(e)})
        return pipeline.errored(q["id"], e)


def told(line):
    return (f"{line['id']}: {line['outcome']}" + (f" ({line['failure']})" if line["failure"] else "")
            + (f", error class {line['error']}" if line["error"] else "")
            + f", {line['drafted']} drafted, {line['passed']} passed, {line['withheld']} withheld")


def keep_try(line):
    """Add this try of the smoke, and how it ended, to tries.jsonl. A volume takes no append to a file that is
    there, and no random write: so the file is read, the line is added in memory, and the whole file is written
    again, in one sequential write."""
    path = f"{OUT}/tries.jsonl"
    before = ""
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            before = f.read()
    with open(path, "w", encoding="utf-8") as f:
        f.write(before + json.dumps({"question": line["id"], "outcome": line["outcome"], "failure": line["failure"],
                                     "error": line["error"], "format_sent": SEND_FORMAT, "trace": TRACE}) + "\\n")


t0 = time.time()
if QUESTIONS[0]["id"] in RESULTS:
    line = RESULTS[QUESTIONS[0]["id"]]
    print("kept from this run id's earlier smoke, and not asked again:")
else:
    line = ask_one(QUESTIONS[0])
    if line["failure"] not in NO_ANSWER_CAME:      # an answer came back: it is kept first, before anything can fail
        RESULTS[line["id"]] = line
        keep()
    keep_try(line)                                 # then the try, and how it ended
print(told(line))
print(f"tokens: input {line['usage']['input']}, output {line['usage']['output']}, "
      f"reasoning blocks {line['reasoning_blocks']}")
RECORD["steps"]["smoke_seconds"] = round(time.time() - t0, 1)
RECORD["smoke"] = {"question": line["id"], "outcome": line["outcome"], "failure": line["failure"],
                   "error": line["error"]}
if line["failure"] in NO_ANSWER_CAME:
    what = {"retrieval": "the search failed", "model_error": "the model call failed"}.get(line["failure"],
                                                                                          "the path stopped")
    raise RuntimeError(f"STOP: {what}" + (f": error class {line['error']}" if line["error"] else ""))
''']),
    ("9", "Every question", """
Each question is asked once, with a pause between questions. The smoke's question is not asked again: its run
is its one run. What is done so far is written after each question, so a stopped run keeps what it has, and
running the cell again goes on from there. You should see one line to a question, then the counts.

**A question whose call fails is counted as failed, and is not asked again.** If three in a row bring no answer
back, the cell stops before asking more: send its last lines.
""", ['''
t0 = time.time()
in_a_row = 0
for q in QUESTIONS:
    asked = q["id"] not in RESULTS
    if asked:
        RESULTS[q["id"]] = ask_one(q)
        keep()
        in_a_row = in_a_row + 1 if RESULTS[q["id"]]["failure"] in NO_ANSWER_CAME else 0
    print(told(RESULTS[q["id"]]))
    assert in_a_row < 3, ("STOP: three questions in a row brought no answer back. They are counted as failed. "
                          "Running this cell again goes on with the questions not yet asked")
    if asked:
        time.sleep(PAUSE)
COUNTS = {outcome: sum(line["outcome"] == outcome for line in RESULTS.values()) for outcome in pipeline.OUTCOMES}
print(", ".join(f"{outcome} {n}" for outcome, n in COUNTS.items()))
print(f"{len(RESULTS)} of {len(QUESTIONS)} questions run, one run each")
assert len(RESULTS) == len(QUESTIONS), "STOP: a question has no result"
RECORD["steps"]["questions_seconds"] = round(time.time() - t0, 1)
RECORD["outcomes"] = dict(COUNTS)
''']),
    ("10", "Show the answers", """
Each answer as a reader would see it: only the sentences that passed, with their sources from the state files,
or the fixed text. **Not for use outside this notebook until the Mac's check has passed.** If that check names
a question, put its id in `LEAVE_OUT` in cell 2, run cell 2, then run this cell again: cells 3 to 9 need no
second run.
""", ['''
print("NOT FOR USE outside this notebook until the Mac's check of the downloaded results has passed.")
print()
shown = 0
for q in QUESTIONS:
    line = RESULTS.get(q["id"])
    if line is not None and q["id"] not in LEAVE_OUT and line["shown"] is not None:
        print(show.card(q["id"], q["question"], line, AGENT.texts))
        shown += 1
print(f"{shown} answers shown" + (f", {len(LEAVE_OUT)} left out" if LEAVE_OUT else ""))
''']),
    ("11", "Write the results", """
Three files go to the volume, in a folder named for the run. Download all three, as the runbook says. You should
see three paths and one hash.
""", ['''
import datetime

body = pipeline.results_file([RESULTS[q["id"]] for q in QUESTIONS if q["id"] in RESULTS])
RECORD["written_utc"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
RECORD["questions"] = len(RESULTS)
with open(f"{OUT}/tries.jsonl", encoding="utf-8") as f:
    RECORD["smoke_tries"] = [json.loads(line) for line in f]
RECORD["clients"] = {}
for package in ("databricks-ai-search", "databricks-openai", "mlflow"):
    try:
        from importlib.metadata import version
        RECORD["clients"][package] = version(package)
    except Exception:
        RECORD["clients"][package] = "version not found"
with open(f"{OUT}/results.jsonl", "wb") as f:
    f.write(body)
with open(f"{OUT}/results.sha256", "w", encoding="utf-8") as f:
    f.write(hashlib.sha256(body).hexdigest() + "  results.jsonl\\n")
with open(f"{OUT}/run_record.json", "w", encoding="utf-8") as f:
    f.write(json.dumps(RECORD, indent=1) + "\\n")
for name in ("results.jsonl", "results.sha256", "run_record.json"):
    print(f"{OUT}/{name}")
print("sha256 of results.jsonl:", hashlib.sha256(body).hexdigest())
print(f"errors recorded: {len(RECORD['errors'])}")
''']),
    ("12", "Nothing is deleted", """
This notebook made no table, no index and no endpoint, and deletes none. The traces stay in the notebook's own
experiment, and the files stay in the volume.
""", ['''
print("nothing deleted: this notebook made no table, no index and no endpoint")
''']),
)


def notebook(files=None, baseline=None):
    """The answering notebook's text, with the hashes of `files` and of the bundled code."""
    files = build() if files is None else files
    taken = taken_from_the_measurement(baseline)
    code = code_files()
    qs = questions.every()
    slices = data.load_slices()
    fill = {
        "@@EXPECTED@@": _dict("EXPECTED", expected(files)),
        "@@FILES@@": str(len(expected(files))),
        "@@CODE_FILES@@": _dict("CODE_FILES", {path: _sha(body) for path, body in code.items()}),
        "@@SOURCE_SHA256@@": SOURCE_SHA256,
        "@@EXPORT_SHA256@@": EXPORT_SHA256,
        "@@CLAIMS@@": str(sum(len(d["page"]["lines"]) for d in slices.values())),
        "@@FIXTURES@@": str(len(json.loads(code["fixtures.json"])["fixtures"])),
        "@@TAKEN@@": "\n\n\n".join(taken[name] for name in TAKEN).replace("\n\n\nIDLE", "\n\nIDLE")
                     .replace("\n\n\nPIPELINE_STATES", "\nPIPELINE_STATES").replace("\n\n\nUPDATE_RUNNING",
                                                                                    "\nUPDATE_RUNNING"),
        "@@QUESTION_FILES@@": json.dumps(["public_questions.jsonl"] + ([NEW_QUESTIONS] if NEW_QUESTIONS in files
                                                                       else [])),
        "@@QUESTIONS@@": str(len(qs)),
        "@@SEARCHED@@": str(sum(1 <= len(q["states"]) <= 2 for q in qs)),
    }
    parts = ["# Databricks notebook source\n" + md(HEAD)]
    for label, title, words, cells in CELLS:
        parts.append(md(f"## Cell {label}. {title}\n" + words.strip("\n")))
        parts += [cell.strip("\n") for cell in cells]
    text = ("\n\n" + SEPARATOR + "\n\n").join(parts) + "\n"
    for mark, value in fill.items():
        if mark not in text:
            raise AgentError(f"the notebook's text doesn't hold {mark}")
        text = text.replace(mark, value)
    if "@@" in text:
        raise AgentError("a mark in the notebook's text was not filled")
    return text


def problems(files=None):
    out = []
    files = build() if files is None else files
    try:
        if AGENT_MANIFEST.read_bytes() != manifest(files):
            out.append("data/rag/agent_manifest.json is not what the builder gives")
    except OSError:
        out.append("data/rag/agent_manifest.json is missing")
    try:
        if AGENT_NOTEBOOK.read_text(encoding="utf-8") != notebook(files):
            out.append("notebooks/rag_agent.py is not what the generator gives")
    except OSError:
        out.append("notebooks/rag_agent.py is missing")
    return out


def main(argv):
    if argv[1:] == ["build"]:
        files = build()
        AGENT_UPLOAD.mkdir(parents=True, exist_ok=True)
        for old in AGENT_UPLOAD.iterdir():
            if old.is_file():
                old.unlink()
        for name, body in files.items():
            (AGENT_UPLOAD / name).write_bytes(body)
        AGENT_MANIFEST.write_bytes(manifest(files))
        AGENT_NOTEBOOK.write_text(notebook(files), encoding="utf-8")
        for name, body in files.items():
            print(f"{name}: {len(body):,} bytes, sha256 {_sha(body)}")
        return 0
    if argv[1:] == ["check"]:
        bad = problems()
        print("\n".join(bad) if bad else "the answering notebook and its manifest are what the builders give")
        return 1 if bad else 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
