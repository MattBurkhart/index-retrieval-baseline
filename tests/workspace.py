"""A stand-in workspace, so the notebook's cells can be run offline: no Databricks, no Spark, no network.

It is this repository's own model, written from the first run's record, when an index was refused, and from the fields
Databricks' pages name (docs/sources.md, S8 and S9). It is not Databricks. What it stands for:

  - A clock that only moves when the notebook sleeps, so a 45-minute wait takes no time and can be measured.
  - Tables with rows, properties and comments. Every change to one is counted.
  - One endpoint, and Delta Sync indexes. Each index has a pipeline; each make or sync starts an update.
      * An update makes the index ready, with its rows, `ready_after` seconds in, and ends `update_takes`
        seconds in. Between the two the index is ready while its update still runs, as the first run found.
      * The quota: an update that starts while another index's update is running fails at once, with the error
        class the first run saw. The index is then OFFLINE_FAILED if it was never built.
      * `press_start` is the owner pressing Start on the pipeline's page.
  - A status message that holds a made-up workspace address and the pipeline's id, as the real one does, so a
    test can show that the notebook prints and records neither.
  - Searches answered by exact search over the table's own vectors.

`cells`, `run` and `defs` read the notebook itself, so the tests run the code the owner runs.
"""
import ast
import builtins
import collections
import contextlib
import io
import json
import re
import types

from baseline import exact, upload

QUOTA = "PIPELINE_TYPE_QUOTA_EXCEEDED"
ADDRESS = "dbc-0a1b2c3d-4e5f" + ".cloud." + "databricks" + ".com"       # made up; built here so no file holds one
WHOLE = "chunk_id IS NOT NULL AND text IS NOT NULL AND size(vector) = 1024"


class Clock:
    def __init__(self):
        self.now = 0.0

    def time(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds


def _frozen(x):
    return tuple(_frozen(v) for v in x) if isinstance(x, list) else x


class AnalysisException(Exception):
    """What the stand-in raises where Spark would refuse a statement."""


# ---- Spark ----------------------------------------------------------------------------------------------------

class Type:
    def __init__(self, *args):
        self.args = args


class Field:
    def __init__(self, name, kind):
        self.name = name


class Struct:
    def __init__(self, fields):
        self.names = [f.name for f in fields]


TYPES = types.SimpleNamespace(StringType=Type, IntegerType=Type, FloatType=Type, BooleanType=Type, DateType=Type,
                              ArrayType=Type, StructField=Field, StructType=Struct)


class Row(tuple):
    def __new__(cls, columns, values):
        row = super().__new__(cls, values)
        row.columns = columns
        return row

    def __getitem__(self, key):
        return super().__getitem__(self.columns.index(key) if isinstance(key, str) else key)


class Frame:
    def __init__(self, world, columns, rows):
        self.world, self.columns, self.rows = world, list(columns), list(rows)

    def count(self):
        return len(self.rows)

    _SIMPLE = ((r"(\w+) = true", lambda v: v is True), (r"(\w+) IS NOT NULL", lambda v: v is not None),
               (r"size\((\w+)\) > 0", lambda v: len(v or ()) > 0))

    def where(self, condition):
        for pattern, test in self._SIMPLE:
            m = re.fullmatch(pattern, condition)
            if m:
                at = self.columns.index(m.group(1))
                return Frame(self.world, self.columns, [r for r in self.rows if test(r[at])])
        if condition != WHOLE:
            raise AnalysisException("the stand-in doesn't know this condition")
        at = {c: self.columns.index(c) for c in ("chunk_id", "text", "vector")}
        return Frame(self.world, self.columns, [r for r in self.rows if r[at["chunk_id"]] is not None
                                                and r[at["text"]] is not None and len(r[at["vector"]] or ()) == 1024])

    def select(self, *columns):
        at = [self.columns.index(c) for c in columns]
        return Frame(self.world, columns, [tuple(r[i] for i in at) for r in self.rows])

    def distinct(self):
        return Frame(self.world, self.columns, list(dict.fromkeys(self.rows)))

    def orderBy(self, column):
        at = self.columns.index(column)
        return Frame(self.world, self.columns, sorted(self.rows, key=lambda r: r[at]))

    def collect(self):
        return [Row(self.columns, r) for r in self.rows]

    def exceptAll(self, other):
        if self.world.cant_compare:
            raise AnalysisException("the stand-in was told it can't compare rows")
        left = collections.Counter(self.rows)
        left.subtract(collections.Counter(other.rows))
        return Frame(self.world, self.columns, [r for r, n in left.items() for _ in range(max(n, 0))])

    @property
    def write(self):
        return Writer(self)


class Writer:
    def __init__(self, frame):
        self.frame = frame

    def mode(self, _):
        return self

    def option(self, *_):
        return self

    def saveAsTable(self, name):
        world = self.frame.world
        old = world.tables.get(name)
        world.tables[name] = Table(self.frame.columns, self.frame.rows, old.properties if old else None)
        world.changes.append(("table written", name))


class Table:
    def __init__(self, columns, rows, properties=None):
        self.columns, self.rows = list(columns), list(rows)
        self.properties, self.comments = dict(properties or {}), {}


class Reader:
    def __init__(self, world, schema=None):
        self.world, self.names = world, schema and schema.names

    def schema(self, schema):
        return Reader(self.world, schema)

    def json(self, path):
        with open(path, encoding="utf-8") as f:
            rows = [json.loads(line) for line in f]
        return Frame(self.world, self.names, [tuple(_frozen(r.get(n)) for n in self.names) for r in rows])


class Result:
    def __init__(self, rows):
        self.rows = rows

    def collect(self):
        return self.rows


class Spark:
    _STATEMENTS = (
        (r"CREATE (SCHEMA|VOLUME) IF NOT EXISTS ([\w.]+)", "_exists"),
        (r"SHOW TBLPROPERTIES ([\w.]+) \('([\w.]+)'\)", "_property"),
        (r"ALTER TABLE ([\w.]+) SET TBLPROPERTIES \('?([\w.]+)'? = '?(\w+)'?\)", "_set_property"),
        (r"COMMENT ON TABLE ([\w.]+) IS '([^'\\]*)'", "_table_comment"),
        (r"ALTER TABLE ([\w.]+) ALTER COLUMN `(\w+)` COMMENT '([^'\\]*)'", "_column_comment"),
        (r"DROP TABLE IF EXISTS ([\w.]+)", "_drop"),
    )

    def __init__(self, world):
        self.world, self.read = world, Reader(world)

    def table(self, name):
        if name not in self.world.tables:
            raise AnalysisException("the table is not there")
        t = self.world.tables[name]
        return Frame(self.world, t.columns, t.rows)

    def sql(self, text):
        for pattern, method in self._STATEMENTS:
            m = re.fullmatch(pattern, text)
            if m:
                return getattr(self, method)(*m.groups())
        raise AnalysisException("the stand-in doesn't know this statement: " + text[:60])

    def _exists(self, kind, name):
        return Result([])

    def _property(self, name, key):
        value = self.world.tables[name].properties.get(key, f"Table {name} does not have property: {key}")
        return Result([Row(["key", "value"], (key, value))])

    def _set_property(self, name, key, value):
        self.world.tables[name].properties[key] = value
        self.world.changes.append(("table property set", name))
        return Result([])

    def _table_comment(self, name, comment):
        self.world.tables[name].comments[""] = comment
        self.world.changes.append(("table comment written", name))
        return Result([])

    def _column_comment(self, name, column, comment):
        if column not in self.world.tables[name].columns:
            raise AnalysisException("no such column")
        self.world.tables[name].comments[column] = comment
        self.world.changes.append(("column comment written", name))
        return Result([])

    def _drop(self, name):
        if self.world.tables.pop(name, None) is not None:
            self.world.changes.append(("table dropped", name))
        return Result([])


# ---- AI Search ------------------------------------------------------------------------------------------------

class Refused(Exception):
    """What the stand-in's client raises. Its message holds an address, as a real one can."""
    def __init__(self, error_code):
        super().__init__(f"https://{ADDRESS}/api/2.0/vector-search/indexes refused the request")
        self.error_code = error_code


class Index:
    def __init__(self, world, name, table, how):
        self.world, self.name, self.table, self.how = world, name, table, how
        self.pipeline_id = f"0f0f{len(world.indexes):04d}-1111-2222-3333-444444444444"
        self.updates = []           # each {"start", "ready", "end", "failed"}

    # -- the pipeline
    def start_update(self):
        now = self.world.clock.now
        busy = any(i is not self and i.update_running() for i in self.world.indexes.values())
        fail = self.world.fail_next or (QUOTA if busy and self.world.quota else None)
        self.world.fail_next = None
        if fail:
            self.updates.append({"start": now, "ready": None, "end": now, "failed": fail})
        else:
            self.updates.append({"start": now, "ready": now + self.world.ready_after,
                                 "end": now + self.world.update_takes, "failed": None,
                                 "fails_at": self.world.fail_at and now + self.world.fail_at})

    def _failed(self, u):
        return u["failed"] or (QUOTA if u.get("fails_at") is not None and self.world.clock.now >= u["fails_at"]
                               else None)

    def update_running(self):
        u = self.updates[-1]
        return not self._failed(u) and u["start"] <= self.world.clock.now < u["end"]

    def built(self):
        """Whether some update has made the index's rows searchable by now."""
        now = self.world.clock.now
        return any(u["ready"] is not None and u["ready"] <= now and
                   (u.get("fails_at") is None or u["fails_at"] > u["ready"]) for u in self.updates)

    # -- what the client's handle gives
    def describe(self):
        u, now, built = self.updates[-1], self.world.clock.now, self.built()
        rows = len(self.world.tables[self.table].rows)
        status = {"index_url": f"{ADDRESS}/api/2.0/vector-search/endpoints/e/indexes/{self.name}",
                  "message": f"Check latest status: https://{ADDRESS}#joblist/pipelines/{self.pipeline_id}",
                  "ready": built, "indexed_row_count": rows if built else 0}
        failed = self._failed(u)
        if failed:
            status["detailed_state"] = "ONLINE_PIPELINE_FAILED" if built else "OFFLINE_FAILED"
            status["failed_status"] = {"error_code": failed,
                                       "error_message": f"the limit was reached. See https://{ADDRESS}"}
        elif now >= u["end"]:
            status["detailed_state"] = self.world.state_when_idle
        elif now >= u["ready"]:
            status["detailed_state"] = self.world.state_while_ending
        else:
            status["detailed_state"] = "ONLINE_TRIGGERED_UPDATE" if built else "PROVISIONING_INITIAL_SNAPSHOT"
        return {"name": self.name, "endpoint_name": "e", "primary_key": "chunk_id", "index_type": "DELTA_SYNC",
                "creator": "someone@" + "example" + ".com", "status": status,
                "delta_sync_index_spec": {"pipeline_id": self.pipeline_id, "pipeline_type": "TRIGGERED",
                                          "source_table": self.table}}

    def sync(self):
        if not self.built():
            raise Refused("BAD_REQUEST")                # "Sync now" refuses an index that never built
        self.world.changes.append(("sync started", self.name))
        self.start_update()

    def similarity_search(self, columns, query_vector=None, query_text=None, num_results=5, filters=None,
                          query_type=None):
        if not self.built():
            raise Refused("BAD_REQUEST")
        self.world.searches += 1
        t = self.world.tables[self.table]
        at = {c: t.columns.index(c) for c in ("chunk_id", "state", "vector")}
        rows = [{"chunk_id": r[at["chunk_id"]], "state": r[at["state"]]} for r in t.rows]
        states = set(filters["state"]) if filters else None
        if query_vector is None:                        # an index Databricks embedded itself, asked in text
            query_vector = self.world.vector_of(query_text)
        found = exact.search(query_vector, rows, [r[at["vector"]] for r in t.rows], num_results, states)
        names = list(columns) + (["score"] if self.world.scores else [])
        return {"manifest": {"column_count": len(names), "columns": [{"name": n} for n in names]},
                "result": {"row_count": len(found),
                           "data_array": [[cid] + ([score] if self.world.scores else []) for cid, score in found]}}


class Client:
    def __init__(self, world):
        self.world = world

    def list_endpoints(self):
        return {"endpoints": [{"name": n} for n in self.world.endpoints]}

    def get_endpoint(self, name):
        return {"name": name, "endpoint_status": {"state": self.world.endpoints[name]}}

    def create_endpoint(self, name, endpoint_type="STANDARD"):
        self.world.endpoints[name] = "ONLINE"
        self.world.changes.append(("endpoint made", name))

    def delete_endpoint(self, name):
        del self.world.endpoints[name]
        self.world.changes.append(("endpoint deleted", name))

    def index_exists(self, endpoint_name=None, index_name=None):
        return index_name in self.world.indexes

    def get_index(self, endpoint_name=None, index_name=None):
        if index_name not in self.world.indexes:
            raise Refused("RESOURCE_DOES_NOT_EXIST")
        return self.world.indexes[index_name]

    def create_delta_sync_index(self, endpoint_name, index_name, primary_key, source_table_name, pipeline_type,
                                payload_logging_enabled=None, **how):
        if index_name in self.world.indexes or source_table_name not in self.world.tables:
            raise Refused("RESOURCE_ALREADY_EXISTS" if index_name in self.world.indexes else "BAD_REQUEST")
        how.update(pipeline_type=pipeline_type, payload_logging_enabled=payload_logging_enabled)
        index = self.world.indexes[index_name] = Index(self.world, index_name, source_table_name, how)
        self.world.changes.append(("index made", index_name))
        self.world.made.append((self.world.clock.now, index_name))
        index.start_update()
        return index

    def delete_index(self, endpoint_name=None, index_name=None):
        del self.world.indexes[index_name]
        self.world.changes.append(("index deleted", index_name))


class State:
    """As the SDK gives a state: an object with a `value`."""
    def __init__(self, value):
        self.value = value


class Pipelines:
    def __init__(self, world):
        self.world = world

    def get(self, pipeline_id):
        if not self.world.pipelines_readable:
            raise PermissionError(f"https://{ADDRESS}/api/2.0/pipelines/{pipeline_id}")
        index = next(i for i in self.world.indexes.values() if i.pipeline_id == pipeline_id)
        latest = []
        for u in reversed(index.updates):
            failed = index._failed(u)
            state = "FAILED" if failed else "RUNNING" if self.world.clock.now < u["end"] else "COMPLETED"
            latest.append(types.SimpleNamespace(state=State(state), update_id="u", creation_time="t"))
        return types.SimpleNamespace(state=State("RUNNING" if index.update_running() else "IDLE"),
                                     latest_updates=latest)


class World:
    def __init__(self, folder=None, ready_after=40, update_takes=100, pipelines_readable=True, quota=True,
                 state_while_ending="ONLINE_TRIGGERED_UPDATE", state_when_idle="ONLINE_NO_PENDING_UPDATE"):
        self.folder = folder and str(folder)
        self.ready_after, self.update_takes = ready_after, update_takes
        self.pipelines_readable, self.quota, self.state_while_ending = pipelines_readable, quota, state_while_ending
        self.state_when_idle = state_when_idle
        self.fail_next = self.fail_at = None
        self.cant_compare, self.scores, self.sdk = False, True, True
        self.clock = Clock()
        self.time = types.SimpleNamespace(time=self.clock.time, sleep=self.clock.sleep)      # the notebook's `time`
        self.tables, self.endpoints, self.indexes = {}, {}, {}
        self.changes, self.made, self.searches = [], [], 0
        self.serving = []           # the endpoint names a notebook is given when it lists the serving endpoints
        self._vectors = None
        self.spark, self.client = Spark(self), Client(self)
        self.workspace_client = types.SimpleNamespace(
            pipelines=Pipelines(self),
            serving_endpoints=types.SimpleNamespace(list=lambda: [types.SimpleNamespace(name=n) for n in self.serving]))

    def vector_of(self, text):
        """The stand-in embeds nothing. For an index "Databricks embedded itself" it uses the Mac's own vectors:
        the table's for the chunks, and for a made-up question its uploaded vector, found by the question's
        text. Hybrid search is the same search here. So it models that such an index answers, and nothing about
        what a hosted model or a keyword search finds."""
        if self._vectors is None:
            with open(f"{self.folder}/public_query_vectors.jsonl", encoding="utf-8") as f:
                by_id = {row["id"]: row["vector"] for row in map(json.loads, f)}
            with open(f"{self.folder}/public_questions.jsonl", encoding="utf-8") as f:
                self._vectors = {q["question"]: by_id[q["id"]] for q in map(json.loads, f)}
        return self._vectors[text]

    def press_start(self, index_name):
        """The owner presses Start on the pipeline's page."""
        self.indexes[index_name].start_update()

    def table_from_file(self, name, file_name, columns, feed=True):
        """A table as an earlier run of the notebook left it."""
        frame = Reader(self, types.SimpleNamespace(names=list(columns))).json(f"{self.folder}/{file_name}")
        self.tables[name] = Table(frame.columns, frame.rows,
                                  {"delta.enableChangeDataFeed": "true"} if feed else None)

    def namespace(self):
        """What a notebook has before its first cell: `spark`, `dbutils`, and imports that lead here."""
        fakes = {"time": self.time,
                 "databricks.ai_search.client": types.SimpleNamespace(AISearchClient=lambda: self.client),
                 "databricks.sdk": types.SimpleNamespace(WorkspaceClient=lambda: self.workspace_client),
                 "pyspark.sql": types.SimpleNamespace(types=TYPES)}

        def find(name, globals=None, locals=None, fromlist=(), level=0):
            if name in fakes and (self.sdk or name != "databricks.sdk"):
                return fakes[name]
            if name.split(".")[0] in ("databricks", "pyspark"):
                raise ImportError(name)
            return builtins.__import__(name, globals, locals, fromlist, level)

        own = dict(vars(builtins), __import__=find)
        restart = types.SimpleNamespace(library=types.SimpleNamespace(restartPython=lambda: None))
        return {"__builtins__": own, "spark": self.spark, "dbutils": restart}


# ---- the notebook's own cells ---------------------------------------------------------------------------------

def notebook():
    return upload.NOTEBOOK.read_text(encoding="utf-8")


def cells(text=None):
    """[(label, code)]: each code cell with the number of the step it belongs to, such as "6" or "4b"."""
    out, label = [], None
    for part in (text or notebook()).split("# COMMAND ----------"):
        heading = re.search(r"^# MAGIC ## Cell (\w+)\.", part, re.M)
        if heading:
            label = heading.group(1)
        code = "\n".join(line for line in part.splitlines() if not line.startswith("# MAGIC")
                         and line != "# Databricks notebook source")
        if code.strip():
            out.append((label, code))
    return out


def change(text, old, new):
    """The notebook's text with one piece changed, for a control. The piece must be there exactly once."""
    if text.count(old) != 1:
        raise AssertionError("a control's piece of the notebook is not there exactly once")
    return text.replace(old, new)


def run(world, text=None, first="1", last="13", ns=None):
    """Run the notebook's cells in order against the stand-in, from step `first` to step `last`.
    Returns (namespace, what was printed, the error that stopped it or None)."""
    ns = world.namespace() if ns is None else ns
    labels = [label for label, _ in cells(text)]
    order = list(dict.fromkeys(labels))
    wanted = order[order.index(first):order.index(last) + 1]
    printed = io.StringIO()
    with contextlib.redirect_stdout(printed):
        for label, code in cells(text):
            if label in wanted:
                try:
                    exec(compile(code, f"cell {label}", "exec"), ns)
                except Exception as e:                      # a stopped cell: the owner would stop here too
                    return ns, printed.getvalue(), e
                if label == "2" and world.folder:
                    ns["FOLDER"] = world.folder             # the volume's folder is a folder on this Mac
    return ns, printed.getvalue(), None


def defs(world, label, text=None, **given):
    """A namespace holding one step's functions, imports and plain settings, and none of what the step does.
    For a test of one function. `given` supplies the names the functions use from earlier cells."""
    ns = world.namespace()
    ns.update(given)
    for cell_label, code in cells(text):
        if cell_label == label:
            keep = []
            for node in ast.parse(code).body:
                plain = isinstance(node, ast.Assign) and all(isinstance(t, ast.Name) for t in node.targets)
                if plain:
                    try:
                        ast.literal_eval(node.value)
                    except ValueError:
                        plain = False
                guarded_import = isinstance(node, ast.Try) and all(isinstance(n, (ast.Import, ast.ImportFrom))
                                                                   for n in node.body)
                if isinstance(node, (ast.Import, ast.ImportFrom, ast.FunctionDef)) or plain or guarded_import:
                    keep.append(node)
            exec(compile(ast.Module(body=keep, type_ignores=[]), f"cell {label}, functions only", "exec"), ns)
    return ns
