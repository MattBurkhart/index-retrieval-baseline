# Databricks notebook source
# MAGIC %md
# MAGIC # Retrieval baseline: the public-data run
# MAGIC
# MAGIC **Run this by hand, one cell at a time, following `docs/runbook.md`.** Read what each cell prints before
# MAGIC running the next. **If a cell's check fails, stop, and send the cell's printed line** (the runbook says
# MAGIC how).
# MAGIC
# MAGIC **Public data only.** This notebook uses the index's public claims, cut into chunks and as a table, and
# MAGIC made-up public questions. Nothing made from Ask's test set is uploaded, read or searched here: no question,
# MAGIC no question's vector, no case id. That is the owner's rule.
# MAGIC
# MAGIC **It can be run again from cell 1.** A table that already holds its file's rows is not written again, and
# MAGIC an index that is built is taken as it is, with no sync. Such a line ends `taken as built`.
# MAGIC
# MAGIC **Every number this notebook prints or writes came out of Databricks.** It stays private to the
# MAGIC repository unless Databricks gives written permission.
# MAGIC
# MAGIC The notebook prints no token and no address. The search client makes a token for itself inside the
# MAGIC notebook; nobody copies or keeps one.

# COMMAND ----------

# MAGIC %md
# MAGIC ## Cell 1. Install the search client
# MAGIC This step is two small cells: the install, then a restart of Python. Run both. If the install is refused,
# MAGIC stop: Free Edition limits what a notebook can download, and the runbook says what to report.

# COMMAND ----------

# MAGIC %pip install databricks-ai-search

# COMMAND ----------

dbutils.library.restartPython()

# COMMAND ----------

# MAGIC %md
# MAGIC ## Cell 2. The names
# MAGIC **The only cell you edit.** It makes the schema and the volume if they are not there, and prints the folder to
# MAGIC upload the files into. Then upload the files, as the runbook's step 7 says, before running cell 3.

# COMMAND ----------

CATALOG = "workspace"               # your catalog, as Catalog Explorer shows it
SCHEMA = "retrieval_baseline"
VOLUME = "files"
ENDPOINT = "retrieval-baseline"     # Free Edition allows one endpoint; if you have one already, put its name here
RUN_ID = "first-look"               # a short name for this run: letters, digits and hyphens
TEAR_DOWN = False                   # cell 13 deletes what this notebook made only if this is True

import re

assert re.fullmatch(r"[a-z0-9-]{1,40}", RUN_ID), "RUN_ID: lower-case letters, digits and hyphens only"
FQ = f"{CATALOG}.{SCHEMA}"
FOLDER = f"/Volumes/{CATALOG}/{SCHEMA}/{VOLUME}"
spark.sql(f"CREATE SCHEMA IF NOT EXISTS {FQ}")
spark.sql(f"CREATE VOLUME IF NOT EXISTS {FQ}.{VOLUME}")
RECORD = {"run_id": RUN_ID, "schema": SCHEMA, "endpoint": ENDPOINT, "steps": {}, "errors": [], "tables": {}}
print(f"schema {FQ} and volume {VOLUME} are there")
print(f"upload the files into: {FOLDER}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Cell 3. Check the uploaded files
# MAGIC Each file's SHA-256 is compared with the hash the repository recorded when it built the file. You should see
# MAGIC `8 of 8 files match`. Anything else: stop, and send the line the cell printed.

# COMMAND ----------

import hashlib
import json
import time

# The hashes in data/upload_manifest.json. A test in the repository fails if these differ from it.
EXPECTED = {
    "r1.jsonl": "29a4e20b58f9ca84fe9460858616c7f0db309e7159ebbb57d538ff4465e5a50a",
    "r2a.jsonl": "733aa15a54f137f6be5c5436e60a2bb62605194db2a6ef8a708907af350c3590",
    "r2b.jsonl": "8cb938638efc482b14feb8cb1b9dcf717ad9b93a33d2d0e268774032218aa65f",
    "public_questions.jsonl": "acef303ba870f14cbecc743eaba952b547a0c2f26d9c6b1340ce98e70ecc32b8",
    "public_query_vectors.jsonl": "5881acf468bb1516908e3401245d208cdeaf3050e13ee16186603ef8ce4a4451",
    "local_exact.jsonl": "4f7b0ac5afad6a079a66c1827b05512f849f299b1a92135af08b48b882bbfc9c",
    "claims.jsonl": "e83a7a604168539a971b8d46e9f3c6d57d7df9bd1b74c006fbbc066901907ab2",
    "claims_columns.json": "3020ee87a09b0db6039042650f7e946d101744075ba5daea5dcfd22da046a094",
}
EXPECTED = {name: h for name, h in EXPECTED.items() if h}       # a file not built yet has no hash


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
HAVE_VECTOR_QUERIES = "public_query_vectors.jsonl" in EXPECTED and "local_exact.jsonl" in EXPECTED
print(f"{len(EXPECTED) - len(bad)} of {len(EXPECTED)} files match")
for line in bad:
    print("STOP:", line)
assert not bad, "a file is missing or changed"
RECORD["files"] = dict(EXPECTED)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Cell 4. Make the tables
# MAGIC One table to a chunk file, with a fixed schema and the change data feed on, which the index needs. A table
# MAGIC that already holds exactly its file's rows is left as it is: writing it again would make its index stale.
# MAGIC You should see `r1: 686 rows`, `r2a: 634 rows` and `r2b: 324 rows`, each ending `written` or
# MAGIC `taken as built`.

# COMMAND ----------

from pyspark.sql import types as T

S, I = T.StringType(), T.IntegerType()
VECTOR = T.StructField("vector", T.ArrayType(T.FloatType()))
SCHEMAS = {
    "r1": T.StructType([T.StructField(n, S) for n in ("chunk_id", "state", "state_name", "kind", "tier", "grade")]
                       + [T.StructField("not_settled", T.BooleanType()), T.StructField("n_chars", I),
                          T.StructField("text", S), VECTOR]),
    "r2": T.StructType([T.StructField(n, S) for n in ("chunk_id", "state", "state_name")]
                       + [T.StructField(n, I) for n in ("size", "overlap", "seq", "start", "end")]
                       + [T.StructField("claim_ids", T.ArrayType(S)), T.StructField("n_chars", I),
                          T.StructField("text", S), VECTOR]),
}
WANT_ROWS = {"r1": 686, "r2a": 634, "r2b": 324}
WHOLE = "chunk_id IS NOT NULL AND text IS NOT NULL AND size(vector) = 1024"
WRITTEN = set()         # the tables this run wrote: their indexes need a sync


def table_or_none(name):
    """The table, or None if it is not there."""
    try:
        t = spark.table(name)
        t.columns
        return t
    except Exception:
        return None


def holds(name, df):
    """How a table compares with its file's rows: "same", "different" or "not there". The rows are compared
    whole, both ways. If Spark can't compare them, they are counted, and the answer says so."""
    t = table_or_none(name)
    if t is None:
        return "not there"
    if list(t.columns) != list(df.columns) or t.count() != df.count():
        return "different"
    try:
        same = df.exceptAll(t).count() == 0 and t.exceptAll(df).count() == 0
    except Exception as e:
        return f"same count, rows not compared ({type(e).__name__})"
    return "same" if same else "different"


def keep_or_write(name, df):
    """Write the table from its file's rows, unless it holds them already. Returns how it went."""
    found = holds(name, df)
    if found.startswith("same"):
        return "taken as built" if found == "same" else f"taken as built ({found})"
    df.write.mode("overwrite").option("overwriteSchema", "true").saveAsTable(name)
    return "written"


def property_of(name, key):
    """A table property's value, or None."""
    rows = spark.sql(f"SHOW TBLPROPERTIES {name} ('{key}')").collect()
    return str(rows[0][1]).strip() if rows else None


t0 = time.time()
for name in ("r1", "r2a", "r2b"):
    full = f"{FQ}.{name}"
    df = spark.read.schema(SCHEMAS["r1" if name == "r1" else "r2"]).json(f"{FOLDER}/{name}.jsonl")
    how = keep_or_write(full, df)
    if how == "written":
        WRITTEN.add(name)
    if (property_of(full, "delta.enableChangeDataFeed") or "").lower() != "true":
        spark.sql(f"ALTER TABLE {full} SET TBLPROPERTIES (delta.enableChangeDataFeed = true)")
    t = spark.table(full)
    n = t.count()
    whole = t.where(WHOLE).count()
    print(f"{name}: {n} rows, {whole} of them whole, {how}")
    assert n == WANT_ROWS[name] and whole == n, f"STOP: {name} should have {WANT_ROWS[name]} whole rows"
    RECORD["tables"][name] = how
RECORD["steps"]["tables_seconds"] = round(time.time() - t0, 1)
RECORD["rows"] = dict(WANT_ROWS)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Cell 4b. The table for Genie
# MAGIC The index's public claims as one table, one row a claim, in the schema `default` of your catalog. Each
# MAGIC column's meaning is written into the table as its comment, where Genie reads it. Nothing here needs the
# MAGIC endpoint or an index. You should see `state_captive_claims: 686 rows, 51 states`, then `4 of 4 column
# MAGIC counts are as built on the Mac`.

# COMMAND ----------

with open(f"{FOLDER}/claims_columns.json", encoding="utf-8") as f:
    CLAIMS = json.load(f)
GENIE_TABLE = f"{CATALOG}.{CLAIMS['schema']}.{CLAIMS['table']}"
TYPES = {"string": S, "boolean": T.BooleanType(), "date": T.DateType(), "array<string>": T.ArrayType(S)}
spark.sql(f"CREATE SCHEMA IF NOT EXISTS {CATALOG}.{CLAIMS['schema']}")
df = spark.read.schema(T.StructType([T.StructField(c["name"], TYPES[c["type"]]) for c in CLAIMS["columns"]])) \
    .json(f"{FOLDER}/claims.jsonl")
how = keep_or_write(GENIE_TABLE, df)
if how == "written" or property_of(GENIE_TABLE, "baseline.columns_sha256") != EXPECTED["claims_columns.json"]:
    assert not any("'" in c["comment"] or "\\" in c["comment"] for c in CLAIMS["columns"]), "STOP: a comment"
    spark.sql(f"COMMENT ON TABLE {GENIE_TABLE} IS '{CLAIMS['comment']}'")
    for c in CLAIMS["columns"]:
        spark.sql(f"ALTER TABLE {GENIE_TABLE} ALTER COLUMN `{c['name']}` COMMENT '{c['comment']}'")
    spark.sql(f"ALTER TABLE {GENIE_TABLE} SET TBLPROPERTIES "
              f"('baseline.columns_sha256' = '{EXPECTED['claims_columns.json']}')")
    how += ", comments written"
t = spark.table(GENIE_TABLE)
n, states = t.count(), t.select("state").distinct().count()
print(f"{CLAIMS['table']}: {n} rows, {states} states, {len(CLAIMS['columns'])} columns, {how}")
assert n == 686 and states == 51, "STOP: the table for Genie should have 686 rows over 51 states"
# Spark reads a value it can't parse as null, and says nothing. So one column of each type is counted.
counted = {where: t.where(where).count() for where in CLAIMS["checks"]}
wrong = sorted(where for where, want in CLAIMS["checks"].items() if counted[where] != want)
print(f"{len(counted) - len(wrong)} of {len(counted)} column counts are as built on the Mac")
assert not wrong, f"STOP: the table for Genie has other counts than the file for: {wrong}"
RECORD["tables"][CLAIMS["table"]] = how

# COMMAND ----------

# MAGIC %md
# MAGIC ## Cell 5. The endpoint
# MAGIC Makes the one endpoint if it is not there, and waits for it. This can take several minutes. You should see
# MAGIC `endpoint ONLINE`. If it says another endpoint exists, put that endpoint's name in cell 2 and run from there.

# COMMAND ----------

from databricks.ai_search.client import AISearchClient

client = AISearchClient()


def endpoint_state():
    return client.get_endpoint(ENDPOINT).get("endpoint_status", {}).get("state")


t0 = time.time()
existing = [e.get("name") for e in client.list_endpoints().get("endpoints", [])]
if ENDPOINT not in existing:
    if existing:
        raise RuntimeError(f"STOP: this workspace already has {len(existing)} endpoint(s), and Free Edition "
                           "allows one. Put that endpoint's name in ENDPOINT in cell 2, and run again from cell 2.")
    client.create_endpoint(name=ENDPOINT, endpoint_type="STANDARD")
while endpoint_state() != "ONLINE":
    assert time.time() - t0 < 1800, "STOP: the endpoint is not online after 30 minutes"
    time.sleep(20)
RECORD["steps"]["endpoint_seconds"] = round(time.time() - t0, 1)
RECORD["endpoint_made_here"] = ENDPOINT not in existing
print(f"endpoint ONLINE after {RECORD['steps']['endpoint_seconds']} seconds")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Cell 6. The indexes over the vectors made on the Mac
# MAGIC Three Delta Sync indexes, one to a table, each using the `vector` column as it was uploaded. Sync is
# MAGIC triggered by hand, and query logging is off.
# MAGIC
# MAGIC **One at a time.** Free Edition runs one index update at a time, and an index can say it is ready before
# MAGIC its update has ended. So the cell waits for each update to end before it starts the next. It prints a line
# MAGIC each time an index's state changes, which can take many minutes for the first index.
# MAGIC
# MAGIC **An index that is already built is taken as it is,** with no sync.
# MAGIC
# MAGIC You should see three lines: `r1_self: 686 rows indexed`, then `r2a_self: 634` and `r2b_self: 324`, each
# MAGIC ending `taken as built` or with its seconds. A line starting `STOP` names the index, its state and the
# MAGIC error class: stop, send that line, and see the runbook.

# COMMAND ----------

try:
    from databricks.sdk import WorkspaceClient          # to read an index's pipeline, and cell 8's list
except ImportError:
    WorkspaceClient = None                              # then the index's own state is all there is to go by

POLL = 20                                       # seconds between looks at an index
IDLE = "ONLINE_NO_PENDING_UPDATE"               # the index's own word for: no update is running or waiting
PIPELINE_STATES = {"DEPLOYING", "STARTING", "RUNNING", "STOPPING", "DELETED", "RECOVERING", "FAILED", "RESETTING",
                   "IDLE"}
UPDATE_RUNNING = {"QUEUED", "CREATED", "WAITING_FOR_RESOURCES", "INITIALIZING", "RESETTING", "SETTING_UP_TABLES",
                  "RUNNING", "STOPPING"}
OUR_INDEXES = ("r1_self", "r2a_self", "r2b_self", "r1_managed")
HANDLES = {}                                    # index name -> the client's handle for it
RECORD["index_states"] = {}
RECORD["counts"] = {"indexes_made": 0, "syncs_started": 0}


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


def stop_on_failure(index, seen):
    """Stop the cell at once if the index or its update has failed. The state and the error class, nothing else."""
    what = failure(seen)
    if what:
        RECORD["errors"].append({"index": index, "state": what, "error": seen["error"]})
        raise RuntimeError(f"STOP: {index} failed: state {what}, "
                           + (f"error class {seen['error']}" if seen["error"] else "no error class given"))


def note(index, seen, t0):
    """Print a line when what Databricks says of an index changes, and keep it for the record."""
    told = [seen["state"], seen["pipeline"], seen["update"], seen["ready"], seen["rows"]]
    log = RECORD["index_states"].setdefault(index, [])
    if not log or log[-1][1:] != told:
        log.append([round(time.time() - t0, 1)] + told)
        print(f"  {index}: {seen['state']}, pipeline {seen['pipeline'] or 'not named'}"
              + (f", its last update {seen['update']}" if seen["update"] else "") + f", rows {seen['rows']}")


def quiet(minutes=20):
    """Wait until no update of any of this notebook's indexes is running: one index pipeline at a time.
    In a run that goes well there is nothing to wait for, since each index's update has been waited out."""
    t0, said = time.time(), False
    while True:
        busy = []
        for index in OUR_INDEXES:
            if index not in HANDLES and client.index_exists(index_name=f"{FQ}.{index}"):
                HANDLES[index] = client.get_index(index_name=f"{FQ}.{index}")
            if index in HANDLES:
                seen = look(index)
                note(index, seen, t0)
                if running(seen):
                    busy.append(index)
        if not busy:
            return
        if time.time() - t0 >= minutes * 60:
            raise RuntimeError(f"STOP: an update of {', '.join(busy)} still shows as running after {minutes} "
                               f"minutes. Nothing was started.")
        if not said:
            print(f"  waiting for the update of {', '.join(busy)} to end before anything is started "
                  f"(at most {minutes} minutes)")
            said = True
        time.sleep(POLL)


def wait_built(index, rows, minutes=45, more=20):
    """Wait until the index is ready with `rows` rows and its update has ended. Stop at once on a failed state.
    Returns (seconds until it was ready with its rows, seconds until its update had ended)."""
    t0, ready_after = time.time(), None
    while True:
        seen = look(index)
        note(index, seen, t0)
        stop_on_failure(index, seen)
        waited = round(time.time() - t0, 1)
        if seen["ready"] and seen["rows"] == rows:
            if ready_after is None:
                ready_after = waited
            if not running(seen):
                return ready_after, waited
            if waited - ready_after >= more * 60:
                raise RuntimeError(f"STOP: {index} is ready, but its update has not ended {more} minutes later: "
                                   f"state {seen['state']}, pipeline {seen['pipeline']}")
        elif waited >= minutes * 60:
            raise RuntimeError(f"STOP: {index} is not ready after {minutes} minutes: state {seen['state']}, "
                               f"rows {seen['rows']}")
        time.sleep(POLL)


def ask_databricks(index, done, f):
    """Make one call that changes something. If it is refused, stop with the error's type and class and no
    message: a message can hold the workspace's address."""
    try:
        return f()
    except Exception as e:
        code = plain(getattr(e, "error_code", None))
        raise RuntimeError(f"STOP: {index} could not be {done}: {type(e).__name__}"
                           + (f", error class {code}" if code else "")) from None


def build(table, index, rows, resync=False, **how):
    """Make the index, or take the one that is there. Never while another update is running.
    Returns "taken as built", or wait_built's two numbers. `resync`: the table was written in this run."""
    full = f"{FQ}.{index}"
    if client.index_exists(index_name=full):
        HANDLES[index] = client.get_index(index_name=full)
        quiet()                                 # an update that is already running is left to end
        seen = look(index)
        stop_on_failure(index, seen)
        if seen["ready"] and seen["rows"] == rows and not resync:
            return "taken as built"
        ask_databricks(index, "synced", HANDLES[index].sync)
        RECORD["counts"]["syncs_started"] += 1
        time.sleep(POLL)                        # the new update takes a moment to show
    else:
        quiet()
        common = dict(endpoint_name=ENDPOINT, source_table_name=f"{FQ}.{table}", index_name=full,
                      pipeline_type="TRIGGERED", primary_key="chunk_id")

        def make():
            try:
                return client.create_delta_sync_index(**common, **how, payload_logging_enabled=False)
            except TypeError:
                # A client that does not know the logging setting: make the index, then turn logging off.
                ix = client.create_delta_sync_index(**common, **how)
                client.update_index_payload_logging(index_name=full, payload_logging_enabled=False)
                return ix

        HANDLES[index] = ask_databricks(index, "made", make)
        RECORD["counts"]["indexes_made"] += 1
    return wait_built(index, rows)


def told(index, rows, went):
    """Record how an index went, and say it in one line."""
    if went == "taken as built":
        RECORD["steps"][f"{index}_sync_seconds"] = went
        return f"{index}: {rows} rows indexed, taken as built"
    RECORD["steps"][f"{index}_sync_seconds"], RECORD["steps"][f"{index}_update_ended_seconds"] = went
    return f"{index}: {rows} rows indexed, ready after {went[0]} seconds, its update ended after {went[1]} seconds"


INDEXES = {}
for name in ("r1", "r2a", "r2b"):
    went = build(name, f"{name}_self", WANT_ROWS[name], resync=name in WRITTEN, embedding_dimension=1024,
                 embedding_vector_column="vector", columns_to_sync=["chunk_id", "state"])
    INDEXES[name] = HANDLES[f"{name}_self"]
    print(told(f"{name}_self", WANT_ROWS[name], went))
RECORD["logging"] = "every index this notebook makes is made with query payload logging off"

# COMMAND ----------

# MAGIC %md
# MAGIC ## Cell 7. A check with public data: does a chunk find itself?
# MAGIC Forty chunks of each index are searched with their own vectors. You should see `40 of 40` three times.

# COMMAND ----------

PAUSE = 0.25            # seconds between queries: no quota is published, so the notebook goes gently


def hits_of(response):
    """[(chunk id, score)] from a search response, in rank order. The score is the column named `score`."""
    columns = [c["name"] for c in response["manifest"]["columns"]]
    if "chunk_id" not in columns or "score" not in columns:
        raise RuntimeError(f"STOP: a search's answer has the columns {columns}, not chunk_id and score")
    at, score = columns.index("chunk_id"), columns.index("score")
    return [(row[at], float(row[score])) for row in (response.get("result", {}).get("data_array") or [])]


RECORD["self_retrieval"] = {}
for name in ("r1", "r2a", "r2b"):
    rows = spark.table(f"{FQ}.{name}").select("chunk_id", "vector").orderBy("chunk_id").collect()
    sample = rows[::max(1, len(rows) // 40)][:40]
    found = 0
    for row in sample:
        got = hits_of(INDEXES[name].similarity_search(query_vector=list(row["vector"]), columns=["chunk_id"],
                                                      num_results=1))
        found += bool(got) and got[0][0] == row["chunk_id"]
        time.sleep(PAUSE)
    RECORD["self_retrieval"][name] = [found, len(sample)]
    print(f"{name}_self: {found} of {len(sample)} chunks find themselves first")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Cell 8. An index with embeddings Databricks makes
# MAGIC Takes the first hosted embedding model your workspace lists as a serving endpoint, in the order ruled, and
# MAGIC builds one more index over the claim chunks from their text. If none is listed, it says so, and cell 9
# MAGIC has nothing to run. On Free Edition the hosted models show under Unity Gateway, and the Serving page can be
# MAGIC empty. The listing this cell asks for returned them all the same on the owner's run of 13 December 2026, so
# MAGIC expect this cell to build `r1_managed`, or to take it as built.

# COMMAND ----------

ORDER = ["databricks-qwen3-embedding-0-6b", "databricks-gte-large-en", "databricks-bge-large-en"]
listed = {e.name for e in WorkspaceClient().serving_endpoints.list()} if WorkspaceClient else set()
MODEL = next((m for m in ORDER if m in listed), None)
RECORD["hosted_embedding_models_listed"] = [m for m in ORDER if m in listed]
RECORD["hosted_embedding_model_used"] = MODEL
MANAGED = None
if MODEL is None:
    print("no hosted embedding model is listed as a serving endpoint: nothing is built here, and cell 9 is skipped")
else:
    went = build("r1", "r1_managed", WANT_ROWS["r1"], resync="r1" in WRITTEN, embedding_source_column="text",
                 embedding_model_endpoint_name=MODEL, columns_to_sync=["chunk_id", "state", "text"])
    MANAGED = HANDLES["r1_managed"]
    print(told("r1_managed", WANT_ROWS["r1"], went) + f"; embeddings by {MODEL}")
    if MODEL == "databricks-bge-large-en":
        print("note: this model reads 512 tokens, so the longest claims are cut off")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Cell 9. The made-up questions, as text
# MAGIC Searches the Databricks-made index with each made-up question: plain vector search, the same with the state
# MAGIC filter, and hybrid search with and without the filter. You should see `38 of 38` four times, or one line saying
# MAGIC the cell was skipped.

# COMMAND ----------

with open(f"{FOLDER}/public_questions.jsonl", encoding="utf-8") as f:
    QUESTIONS = [json.loads(line) for line in f]
RESULTS = {}


def run_arm(arm, search):
    """Run one arm over the made-up questions. An error is recorded by the question's id and the error's type."""
    RESULTS[arm], ok = {}, 0
    for q in QUESTIONS:
        try:
            RESULTS[arm][q["id"]] = hits_of(search(q))[:20]
            ok += 1
        except Exception as e:
            RESULTS[arm][q["id"]] = []
            RECORD["errors"].append({"arm": arm, "question": q["id"], "error": type(e).__name__})
        time.sleep(PAUSE)
    print(f"{arm}: {ok} of {len(QUESTIONS)} questions searched")


def state_filter(q):
    return {"filters": {"state": q["states"]}} if q["states"] else {}


if MANAGED is None:
    print("skipped: there is no Databricks-made index")
else:
    text = dict(columns=["chunk_id"], num_results=20)
    run_arm("R1m", lambda q: MANAGED.similarity_search(query_text=q["question"], **text))
    run_arm("R3m", lambda q: MANAGED.similarity_search(query_text=q["question"], **text, **state_filter(q)))
    run_arm("R1h", lambda q: MANAGED.similarity_search(query_text=q["question"], query_type="hybrid", **text))
    run_arm("R3h", lambda q: MANAGED.similarity_search(query_text=q["question"], query_type="hybrid", **text,
                                                       **state_filter(q)))

# COMMAND ----------

# MAGIC %md
# MAGIC ## Cell 10. The made-up questions, as vectors made on the Mac
# MAGIC Searches the three self-made indexes with each made-up question's vector, and the claim index again with the
# MAGIC state filter. You should see `38 of 38` four times.

# COMMAND ----------

if not HAVE_VECTOR_QUERIES:
    print("skipped: the made-up questions' vectors have not been built and uploaded yet")
else:
    with open(f"{FOLDER}/public_query_vectors.jsonl", encoding="utf-8") as f:
        QUERY_VECTORS = {row["id"]: row["vector"] for row in map(json.loads, f)}
    by_vector = dict(columns=["chunk_id"], num_results=20)
    for arm, name in (("R1", "r1"), ("R2a", "r2a"), ("R2b", "r2b")):
        run_arm(arm, lambda q, ix=INDEXES[name]: ix.similarity_search(query_vector=QUERY_VECTORS[q["id"]],
                                                                      **by_vector))
    run_arm("R3", lambda q: INDEXES["r1"].similarity_search(query_vector=QUERY_VECTORS[q["id"]], **by_vector,
                                                            **state_filter(q)))

# COMMAND ----------

# MAGIC %md
# MAGIC ## Cell 11. Compare with exact search on the Mac
# MAGIC The Mac searched the same vectors exactly, with nothing skipped. This cell says how often Databricks'
# MAGIC approximate search returned the same chunks. These counts stay private to the repository.

# COMMAND ----------

RECORD["compared_with_exact_search"] = {}
if not HAVE_VECTOR_QUERIES:
    print("skipped: there is nothing to compare until cell 10 has run")
else:
    LOCAL = {}
    with open(f"{FOLDER}/local_exact.jsonl", encoding="utf-8") as f:
        for row in map(json.loads, f):
            LOCAL.setdefault(row["arm"], {})[row["case"]] = [h[0] for h in row["hits"]]
    for arm in ("R1", "R2a", "R2b", "R3"):
        same_first = same_order = 0
        same_set = {5: 0, 10: 0, 20: 0}
        shared = 0
        for q in QUESTIONS:
            here = [cid for cid, _ in RESULTS[arm][q["id"]]]
            there = LOCAL[arm][q["id"]]
            same_first += here[:1] == there[:1]
            same_order += here == there
            for k in same_set:
                same_set[k] += set(here[:k]) == set(there[:k])
            shared += len(set(here) & set(there))
        n = len(QUESTIONS)
        RECORD["compared_with_exact_search"][arm] = {
            "questions": n, "same_first_chunk": same_first, "same_top_5_set": same_set[5],
            "same_top_10_set": same_set[10], "same_top_20_set": same_set[20], "same_top_20_in_order": same_order,
            "chunks_shared_of_all_returned_by_exact": [shared, sum(len(LOCAL[arm][q["id"]]) for q in QUESTIONS)]}
        print(f"{arm}: same first chunk {same_first} of {n}; same top-5 set {same_set[5]}; "
              f"same top-10 set {same_set[10]}; same top-20 set {same_set[20]}; same order {same_order}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Cell 12. Write the results
# MAGIC Three files go to the volume, in a folder named for the run. Download all three, as the runbook's last steps
# MAGIC say. You should see three paths and one hash.

# COMMAND ----------

import datetime
import os

OUT = f"{FOLDER}/out/{RUN_ID}"
os.makedirs(OUT, exist_ok=True)
lines = []
for arm, by_question in RESULTS.items():
    for qid in sorted(by_question):
        lines.append(json.dumps({"arm": arm, "case": qid,
                                 "hits": [[cid, round(score, 6)] for cid, score in by_question[qid]]},
                                separators=(",", ":")))
data = ("\n".join(lines) + "\n").encode("utf-8") if lines else b""
RECORD["written_utc"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
RECORD["arms"] = {arm: len(by_question) for arm, by_question in RESULTS.items()}
RECORD["pause_seconds"] = PAUSE
try:
    from importlib.metadata import version
    RECORD["client"] = {"databricks-ai-search": version("databricks-ai-search")}
except Exception:
    RECORD["client"] = {"databricks-ai-search": "version not found"}
with open(f"{OUT}/results.jsonl", "wb") as f:
    f.write(data)
with open(f"{OUT}/results.sha256", "w", encoding="utf-8") as f:
    f.write(hashlib.sha256(data).hexdigest() + "  results.jsonl\n")
with open(f"{OUT}/run_record.json", "w", encoding="utf-8") as f:
    f.write(json.dumps(RECORD, indent=1) + "\n")
for name in ("results.jsonl", "results.sha256", "run_record.json"):
    print(f"{OUT}/{name}")
print("sha256 of results.jsonl:", hashlib.sha256(data).hexdigest())
print(f"errors recorded: {len(RECORD['errors'])}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Cell 13. Tear down (only if you set `TEAR_DOWN = True` in cell 2)
# MAGIC Deletes the indexes, the tables, the table for Genie, and the endpoint if this notebook made it or it has
# MAGIC this notebook's name. It leaves the volume and its files, so download the results first. With
# MAGIC `TEAR_DOWN = False` it does nothing.

# COMMAND ----------

if not TEAR_DOWN:
    print("nothing deleted: TEAR_DOWN is False")
else:
    for index in ("r1_self", "r2a_self", "r2b_self", "r1_managed"):
        try:
            client.delete_index(endpoint_name=ENDPOINT, index_name=f"{FQ}.{index}")
            print(f"deleted index {index}")
        except Exception as e:
            print(f"index {index} not deleted: {type(e).__name__}")
    globals().get("HANDLES", {}).clear()
    if RECORD.get("endpoint_made_here") or ENDPOINT == "retrieval-baseline":
        try:
            client.delete_endpoint(ENDPOINT)
            print("deleted the endpoint")
        except Exception as e:
            print(f"endpoint not deleted: {type(e).__name__}")
    for name in ("r1", "r2a", "r2b"):
        spark.sql(f"DROP TABLE IF EXISTS {FQ}.{name}")
        print(f"dropped table {name}")
    if "GENIE_TABLE" in globals():
        spark.sql(f"DROP TABLE IF EXISTS {GENIE_TABLE}")
        print(f"dropped table {CLAIMS['table']}")
    else:
        print("the table for Genie is not dropped: run cell 4b first, then this cell again")
