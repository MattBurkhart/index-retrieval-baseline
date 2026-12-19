# Databricks notebook source
# MAGIC %md
# MAGIC # The answering notebook: made-up public questions, answered from retrieved claims, under Ask's check
# MAGIC
# MAGIC **Run this by hand, one cell at a time, following `docs/build-record/rag_agent_runbook.md`.** Read what each
# MAGIC cell prints before running the next. **If a cell's check fails, stop, and send the cell's printed line.**
# MAGIC
# MAGIC **Public data only.** The questions are the made-up public ones, read from the uploaded file. There is no cell
# MAGIC that takes a typed question. Nothing made from Ask's test set is uploaded, read or asked here. That is the
# MAGIC owner's rule.
# MAGIC
# MAGIC **What it does.** For each question it finds the states, searches the index for those states' claims, sends
# MAGIC the claims and the question to the hosted model under Ask's instructions, holds the model's answer to Ask's
# MAGIC contract and check, and shows only what passes, with the sources from the state files. One run to a question.
# MAGIC
# MAGIC **One reason of Ask's check is not run here: the barred list never goes to Databricks.** It runs on the Mac,
# MAGIC over the downloaded results. **No answer is used outside this notebook, in a film, a lab or a document, until
# MAGIC the Mac's check has passed.**
# MAGIC
# MAGIC **It starts no update and deletes nothing.** It reads the index as the refresh left it.
# MAGIC
# MAGIC **Every number this notebook prints or writes came out of Databricks.** It stays private to the repository
# MAGIC unless Databricks gives written permission.
# MAGIC
# MAGIC The notebook prints no token and no address. The clients make a token for themselves inside the notebook;
# MAGIC nobody copies or keeps one.

# COMMAND ----------

# MAGIC %md
# MAGIC ## Cell 1. Install the clients
# MAGIC This step is two small cells: the install, then a restart of Python. Run both. **This is the first thing not
# MAGIC established:** if the install is refused, stop, and send what the cell printed, without anything from the
# MAGIC address bar.

# COMMAND ----------

# MAGIC %pip install databricks-ai-search databricks-openai "mlflow[databricks]>=3.1.0"

# COMMAND ----------

dbutils.library.restartPython()

# COMMAND ----------

# MAGIC %md
# MAGIC ## Cell 2. The names and the settings
# MAGIC **The only cell you edit.** The first four names are the refresh notebook's. Leave `SEND_FORMAT` and `TRACE` as
# MAGIC they are unless cell 8 tells you to change one. You should see the settings printed back.

# COMMAND ----------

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

# COMMAND ----------

# MAGIC %md
# MAGIC ## Cell 3. Check the uploaded files
# MAGIC Each file's SHA-256 is compared with the hash the repository recorded when it built the file. You should see
# MAGIC `4 of 4 files match`. Anything else: stop, and send the line the cell printed.

# COMMAND ----------

import hashlib
import json
import time

# The hashes in data/rag/agent_manifest.json. A test in the repository fails if these differ from it.
EXPECTED = {
    "state_files.jsonl": "cb99ae28a003deba97e2ea75d9b34fcb62a12cdc9226d2b70c507b827d94562b",
    "public_questions.jsonl": "acef303ba870f14cbecc743eaba952b547a0c2f26d9c6b1340ce98e70ecc32b8",
    "agent_code.jsonl": "a7abafb016a8fcb317340993cedc77cf5a07ae94ee8057e754a1f622555d8397",
    "public_questions_new.jsonl": "773b2161cb580ee8bc8bfea92af37b86d9c94f1d42dbe4bec6bbf03ad3be31b3",
}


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

# COMMAND ----------

# MAGIC %md
# MAGIC ## Cell 4. Unpack the state files
# MAGIC The 51 state files are taken out of their bundle onto the notebook's own disk, each checked against the hash
# MAGIC their record gives. Every later step reads a claim's text from these files, never from the index. You should see
# MAGIC `51 state files, one export, 686 claims`.

# COMMAND ----------

import os
import tempfile

# The record of the 51 files, as the repository pins it, and the index's export they are cut from.
SOURCE_SHA256 = "a401e89aa34d70417f7e0de076866fcd4699b0860576c354226e6832037874db"
EXPORT_SHA256 = "56a8262fe4bd2fe1bbb1da471bed6d5a30877fb762e5838a79eaa9baf2e939bc"
WANT_CLAIMS = 686


def sha256_text(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


WORK = tempfile.mkdtemp(prefix="rag-agent-")
SLICES_DIR = os.path.join(WORK, "slices")
os.makedirs(SLICES_DIR)
with open(f"{FOLDER}/state_files.jsonl", encoding="utf-8") as f:
    rows = [json.loads(line) for line in f]
assert rows and rows[0]["file"] == "SOURCE.json" and sha256_text(rows[0]["text"]) == SOURCE_SHA256, \
    "STOP: the bundle doesn't begin with the pinned record of the state files"
source = json.loads(rows[0]["text"])
names = [r["file"] for r in rows]
bad = [r["file"] for r in rows[1:]
       if sha256_text(r["text"]) != r["sha256"] or source["files"].get(r["file"], {}).get("sha256") != r["sha256"]
       or source["files"][r["file"]].get("state") != r["state"]]
assert not bad and len(set(names)) == len(names) and set(names) == set(source["files"]) | {"SOURCE.json"}, \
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

# COMMAND ----------

# MAGIC %md
# MAGIC ## Cell 5. Unpack the code, and run the check's fixtures
# MAGIC The answering path's code is taken out of its bundle, each file checked against its hash, and imported from
# MAGIC the notebook's own disk. Then the check's fixtures are run: for each reason of Ask's check, a sentence that
# MAGIC must fail for that reason alone and a twin that must pass. **No model is called.** You should see
# MAGIC `14 of 14 fixtures give the Mac's results`, then the reasons run here, then the one that is
# MAGIC not.

# COMMAND ----------

import sys

# Each bundled file's SHA-256, as data/rag/agent_manifest.json records it.
CODE_FILES = {
    "__init__.py": "de991e3d8ac10bb3c0e05b0a5621c3fcae4d542b7ab646086f616d133a859ba9",
    "adapter.py": "1bca6ccdc9a74ef90555b73ebf184c7e96229790e0d579b707e123c3ca42e43c",
    "pipeline.py": "ef279757fb1a87e6c40d2c81dbcdf08b412b59896403df1d39c22470e0a0f341",
    "prompt.py": "7af48ea97dc9c0ced6ae131b6d42205295041a34bcfcf3ae198e88b01da99ce4",
    "selftest.py": "49176cba29b96edb91315dd89fb4e10fb93212f79296e901ed8688fd8ca90de7",
    "show.py": "f6ea4a8bd9686d8f8029bfbbaa985006ac887b278f3e2c29458cb46950b7607f",
    "tracing.py": "4ae2f409ab16baf4b285439f845ead1ef320cedbb4f44c8cd419d005fca11df2",
    "ask/__init__.py": "7fd07224ce1c6bd6acdad8c19d94b1785bce8b04cfdea782ded4597e26ef6622",
    "ask/barred.py": "d43ff1baa8f6c27704f59e64c0d07eac3f1573c2d75944f5e0e94cab290fea26",
    "ask/checks.py": "6692225e8fd7d64c67ae60f0474d001258e87168a0ae1331ddd730f6b9b76496",
    "ask/contract.py": "ff8ea7f30cb993ca7e302645dc590db6eff1d2c63fcbed1ef50245e07c71f404",
    "ask/figures.py": "6669889905c72b05c0925c8ea21810161bf57b6ef3feec5ad79e9c743c7a623e",
    "ask/prompt.py": "86410c996fc80fd7c1dd33355a345ab1a755c0bbe7e4489d60b406b32e7bbcdf",
    "ask/render.py": "e1309199b104b2494d90db7fe607464ed72a1e0e1fbb7e0dcd27243e14f1c154",
    "ask/retrieve.py": "cfd74748d4f90d75e91d481a59b707a508e75a3984f87d6ebf3f42e395ed2e32",
    "ask/scope.py": "c933e7457e3d6d711671a7c52aca048d033af1d27d2ff855b507f2e4c517c8e5",
    "ask/states.py": "b755d496a844735955cf4464f4ff7cfb4c77933e16fa52e7b310a1000af819e5",
    "ask/wording.py": "300c593a7dcfcd45328620456c9170b70c648df15e2901b15583282452310650",
    "ask/wordings.json": "6ab6d01f2630eb61d90b599fe7c3171775a530e4c4f7d00eeda2e8433ed6388b",
    "ask/texts.json": "8d6d61775b4f12b3c6cee4fdebaa5c07e0846cf511b21aadca8f9db134076ff6",
    "prompts/answer_retrieved_v1.md": "28a959d3649e93fb401111026163e63bb29a4a8d284f1e5d15dc9e0b55e35fe8",
    "fixtures.json": "089a965222e7291c00538434b6acacc77b945e12d03f79ae5689753e51261557",
    "expected.json": "fbf9b3c9a0e52b33ab67b0e1ac9236d69de52e9163466ad841d473d1eec32d02",
}

CODE_DIR = os.path.join(WORK, "code")
with open(f"{FOLDER}/agent_code.jsonl", encoding="utf-8") as f:
    rows = [json.loads(line) for line in f]
assert [r["file"] for r in rows] == list(CODE_FILES) \
    and all(sha256_text(r["text"]) == CODE_FILES[r["file"]] for r in rows), \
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

# COMMAND ----------

# MAGIC %md
# MAGIC ## Cell 6. Look at the index
# MAGIC The index is read as the refresh left it. **This cell starts nothing.** You should see its state, then
# MAGIC `r1_managed: taken as built`. If it is not built, or an update is running, stop: the refresh notebook is the one
# MAGIC that syncs it.

# COMMAND ----------

from databricks.ai_search.client import AISearchClient

try:
    from databricks.sdk import WorkspaceClient          # to read an index's pipeline, and cell 8's list
except ImportError:
    WorkspaceClient = None                              # then the index's own state is all there is to go by

IDLE = "ONLINE_NO_PENDING_UPDATE"               # the index's own word for: no update is running or waiting
PIPELINE_STATES = {"DEPLOYING", "STARTING", "RUNNING", "STOPPING", "DELETED", "RECOVERING", "FAILED", "RESETTING",
                   "IDLE"}
UPDATE_RUNNING = {"QUEUED", "CREATED", "WAITING_FOR_RESOURCES", "INITIALIZING", "RESETTING", "SETTING_UP_TABLES",
                  "RUNNING", "STOPPING"}


def plain(x):
    """A state's or an error class's name, such as PIPELINE_TYPE_QUOTA_EXCEEDED, or None. Only capital letters,
    digits, `_` and `.` pass: anything else could hold an address or an id, and is dropped."""
    x = getattr(x, "value", x)
    return x if isinstance(x, str) and re.fullmatch(r"[A-Z][A-Z0-9_.]{1,79}", x) else None


def look(index):
    """What Databricks says of one index now: state names, a row count and an error class. No message, no id."""
    d = HANDLES[index].describe()
    status = d.get("status") or {}
    seen = {"state": plain(status.get("detailed_state")) or "not given", "ready": bool(status.get("ready")),
            "rows": status.get("indexed_row_count"),
            "error": plain((status.get("failed_status") or {}).get("error_code")),
            "pipeline": None, "update": None}
    pipeline_id = (d.get("delta_sync_index_spec") or {}).get("pipeline_id")
    if pipeline_id and WorkspaceClient is None:
        seen["pipeline"] = "not readable (ImportError)"
    elif pipeline_id:
        try:
            p = WorkspaceClient().pipelines.get(pipeline_id=pipeline_id)
            seen["pipeline"] = plain(p.state) or "not given"
            seen["update"] = plain(p.latest_updates[0].state) if p.latest_updates else None
        except Exception as e:
            seen["pipeline"] = f"not readable ({type(e).__name__})"
    return seen


def failure(seen):
    """The failed state's name, or None."""
    if "FAILED" in seen["state"]:
        return seen["state"]
    if seen["pipeline"] == "FAILED":
        return "pipeline FAILED"
    if seen["update"] == "FAILED":
        return "update FAILED"
    return None


def running(seen):
    """Whether an update of this index is running or waiting to run. Free Edition's quota counts index pipelines
    whose update is running, so the pipeline's own state decides where the notebook can read it. Where it
    can't, the index's state decides."""
    if failure(seen):
        return False
    if seen["pipeline"] in PIPELINE_STATES:
        return seen["pipeline"] != "IDLE" or seen["update"] in UPDATE_RUNNING
    return seen["state"] != IDLE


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
assert seen["ready"] and seen["rows"] == WANT_CLAIMS and not running(seen), \
    f"STOP: {INDEX} should be built, with {WANT_CLAIMS} rows and no update running"
print(f"{INDEX}: taken as built. This notebook starts no update")
RECORD["index_seen"] = {key: seen[key] for key in ("state", "ready", "rows", "pipeline", "update")}
SEARCH = adapter.searcher(HANDLES[INDEX], K)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Cell 7. Retrieval only
# MAGIC Every question that names one state or two is searched for, with no model. Each claim the index returns is
# MAGIC looked up in the state files of the states asked for. You should see `42 of 42 questions
# MAGIC searched`, and no line starting `STOP`.

# COMMAND ----------

QUESTION_FILES = ["public_questions.jsonl", "public_questions_new.jsonl"]
QUESTIONS = []
for name in QUESTION_FILES:
    with open(f"{FOLDER}/{name}", encoding="utf-8") as f:
        QUESTIONS += [json.loads(line) for line in f]
assert len({q["id"] for q in QUESTIONS}) == len(QUESTIONS) == 47, "STOP: the questions are not the ones built"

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

# COMMAND ----------

# MAGIC %md
# MAGIC ## Cell 8. The smoke: one question through the whole path
# MAGIC The first question is asked once, with a trace if `TRACE` is on. **This is the first call to the model.** You
# MAGIC should see one line with its outcome and its counts, and one with its tokens.
# MAGIC
# MAGIC **One run to a question, kept under the run's id.** Once the model has answered, that answer is the question's
# MAGIC one run, whatever the check makes of it, and this cell does not ask it again: not when the cell is run again,
# MAGIC and not after a restart. Only a call that brought no answer back is tried again. To run everything afresh, give
# MAGIC `RUN_ID` another name in cell 2: the earlier run's files stay as they are.
# MAGIC
# MAGIC If the cell stops, it says what failed, by the error's class and never its message:
# MAGIC - **tracing could not make a span:** set `TRACE = False` in cell 2, run cells 2 and 5 again, then this cell;
# MAGIC - **the model call failed:** send the printed line. If the reply is that the answer format was refused, set
# MAGIC   `SEND_FORMAT = False` in cell 2, run cells 2 and 5 again, then this cell. Nothing switches by itself.

# COMMAND ----------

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
        assert json.load(f) == MADE_UNDER, \
            "STOP: this run id has results made under other settings. Give RUN_ID another name in cell 2"
    with open(f"{OUT}/partial.jsonl", encoding="utf-8") as f:
        RESULTS = {kept["id"]: kept for kept in map(json.loads, f)}


def keep():
    """Write what is done so far, so a stopped run keeps it."""
    with open(f"{OUT}/made_under.json", "w", encoding="utf-8") as f:
        f.write(json.dumps(MADE_UNDER) + "\n")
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
                                     "error": line["error"], "format_sent": SEND_FORMAT, "trace": TRACE}) + "\n")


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

# COMMAND ----------

# MAGIC %md
# MAGIC ## Cell 9. Every question
# MAGIC Each question is asked once, with a pause between questions. The smoke's question is not asked again: its run
# MAGIC is its one run. What is done so far is written after each question, so a stopped run keeps what it has, and
# MAGIC running the cell again goes on from there. You should see one line to a question, then the counts.
# MAGIC
# MAGIC **A question whose call fails is counted as failed, and is not asked again.** If three in a row bring no answer
# MAGIC back, the cell stops before asking more: send its last lines.

# COMMAND ----------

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

# COMMAND ----------

# MAGIC %md
# MAGIC ## Cell 10. Show the answers
# MAGIC Each answer as a reader would see it: only the sentences that passed, with their sources from the state files,
# MAGIC or the fixed text. **Not for use outside this notebook until the Mac's check has passed.** If that check names
# MAGIC a question, put its id in `LEAVE_OUT` in cell 2, run cell 2, then run this cell again: cells 3 to 9 need no
# MAGIC second run.

# COMMAND ----------

print("NOT FOR USE outside this notebook until the Mac's check of the downloaded results has passed.")
print()
shown = 0
for q in QUESTIONS:
    line = RESULTS.get(q["id"])
    if line is not None and q["id"] not in LEAVE_OUT and line["shown"] is not None:
        print(show.card(q["id"], q["question"], line, AGENT.texts))
        shown += 1
print(f"{shown} answers shown" + (f", {len(LEAVE_OUT)} left out" if LEAVE_OUT else ""))

# COMMAND ----------

# MAGIC %md
# MAGIC ## Cell 11. Write the results
# MAGIC Three files go to the volume, in a folder named for the run. Download all three, as the runbook says. You should
# MAGIC see three paths and one hash.

# COMMAND ----------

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
    f.write(hashlib.sha256(body).hexdigest() + "  results.jsonl\n")
with open(f"{OUT}/run_record.json", "w", encoding="utf-8") as f:
    f.write(json.dumps(RECORD, indent=1) + "\n")
for name in ("results.jsonl", "results.sha256", "run_record.json"):
    print(f"{OUT}/{name}")
print("sha256 of results.jsonl:", hashlib.sha256(body).hexdigest())
print(f"errors recorded: {len(RECORD['errors'])}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Cell 12. Nothing is deleted
# MAGIC This notebook made no table, no index and no endpoint, and deletes none. The traces stay in the notebook's own
# MAGIC experiment, and the files stay in the volume.

# COMMAND ----------

print("nothing deleted: this notebook made no table, no index and no endpoint")
