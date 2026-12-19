"""The refreshed claims, the nine upload files and the refresh notebook.

The notebook's cells are run offline against the stand-in workspace (tests/workspace.py), with one thing added
here: an index that holds the rows its last finished update read, and not its table's rows of the moment. Without
that, no test could tell a refreshed index from a stale one. It is this repository's model and not Databricks:
a passing test shows what the notebook does there, and the data stop's record lists what is not established.

Each control changes one named piece, and says before it runs what must then go wrong.
"""
import ast
import contextlib
import difflib
import hashlib
import io
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from baseline import ask, chunks, exact, guard, layout, public, results, slices, upload
from baseline import rag
from baseline.rag import data, refresh, take
from baseline.rag import upload as rag_upload
from tests import workspace as W

FQ = "workspace.retrieval_baseline"
GENIE = "workspace.default.state_captive_claims"
R1_COLUMNS = ("chunk_id", "state", "state_name", "kind", "tier", "grade", "not_settled", "n_chars", "text", "vector")
R2_COLUMNS = ("chunk_id", "state", "state_name", "size", "overlap", "seq", "start", "end", "claim_ids", "n_chars",
              "text", "vector")
INDEXES = ("r1_self", "r2a_self", "r2b_self", "r1_managed")
STEPS = ["1", "2", "3", "4", "4b", "4c", "5", "5b", "5c", "6", "7", "8", "R"]

_BUILT = {}


def built():
    """The nine files, built once for all the tests here."""
    if not _BUILT:
        _BUILT.update(rag_upload.build())
    return _BUILT


def ask_clone_with_the_pin():
    """The owner's clone of Ask, if local.json names one that holds Ask's commit of the pin. Else None."""
    try:
        clone = json.loads(ask.LOCAL.read_text(encoding="utf-8"))["ask_clone"]
        r = subprocess.run(["git", "--no-optional-locks", "-C", clone, "cat-file", "-e",
                            rag.ASK_COMMIT + "^{commit}"], capture_output=True)
        return clone if r.returncode == 0 else None
    except (OSError, ValueError, KeyError):
        return None


class TheRefreshedStateFiles(unittest.TestCase):
    def test_the_committed_files_are_the_ones_pinned(self):
        self.assertEqual(take.problems(), [])
        source = slices.load_source(rag.SLICES, rag.SOURCE_SHA256)
        self.assertEqual((source["index"]["commit_full"], source["export_sha256"]),
                         (rag.INDEX_COMMIT, rag.EXPORT_SHA256))
        self.assertEqual((len(source["files"]), sum(r["claims"] for r in source["files"].values())), (51, 686))

    def test_control_one_changed_byte_in_a_state_file_or_one_file_more_is_reported(self):
        """Said before running: with a space added to one state file, the check names that file. With a file
        that SOURCE.json doesn't name beside the others, it says so."""
        with tempfile.TemporaryDirectory() as d:
            copy = Path(d) / "s"
            shutil.copytree(rag.SLICES, copy)
            (copy / "vermont.json").write_bytes((copy / "vermont.json").read_bytes() + b" ")
            self.assertEqual(take.problems(copy), ["vermont.json doesn't have the SHA-256 that SOURCE.json records"])
            shutil.copy(rag.SLICES / "vermont.json", copy / "vermont.json")
            self.assertEqual(take.problems(copy), [])
            (copy / "PIN_LOG.json").write_text("[]", encoding="utf-8")
            self.assertEqual(len(take.problems(copy)), 1)

    def test_control_the_measurements_state_files_are_not_taken_for_the_refreshed_ones(self):
        """Said before running: the measurement's own folder fails the check, since its SOURCE.json has
        another hash. So the two sets can't be swapped unseen."""
        self.assertEqual(take.problems(slices.SLICES), ["SOURCE.json doesn't have the pinned SHA-256"])

    def test_nothing_but_the_sums_file_and_the_state_files_is_ever_asked_of_asks_clone(self):
        """The refusal comes before git is run: the clone named here does not exist."""
        for path in ("data/test_set_v3.json", "data/slices/PIN_LOG.json", "data/slices/../test_set_v3.json",
                     "ask/wordings.json", "data/slices/sub/alabama.json", "data/barred_sha256.json"):
            with self.assertRaises(take.TakeError) as refused:
                take.show("/nowhere", path)
            self.assertEqual(str(refused.exception), "only Ask's sums file and its state files are read", path)
        with self.assertRaises(take.TakeError) as unread:
            take.show("/nowhere", "data/slices/alabama.json")
        self.assertIn("can't be read", str(unread.exception))

    def test_the_measurements_files_are_as_they_were(self):
        self.assertEqual(hashlib.sha256((slices.SLICES / "SOURCE.json").read_bytes()).hexdigest(),
                         slices.SOURCE_SHA256)
        self.assertNotEqual(slices.SOURCE_SHA256, rag.SOURCE_SHA256)
        self.assertEqual(chunks.problems(), [])

    def test_ten_claims_differ_from_the_measurements_as_the_plan_found(self):
        old = {cid: line for d in slices.load_all().values() for cid, line in d["page"]["lines"].items()}
        new = {cid: line for d in data.load_slices().values() for cid, line in d["page"]["lines"].items()}
        self.assertEqual((sorted(set(new) - set(old)), sorted(set(old) - set(new))), (["NC-OPEN1"], ["GA-OPEN5"]))
        self.assertEqual(sorted(cid for cid in set(old) & set(new) if old[cid] != new[cid]),
                         ["AR-1", "AR-OPEN1", "GA-BUYDIRECT", "GA-OPEN4", "GA-PROFILE", "KS-3", "NC-FRONTED", "WI-1"])

    @unittest.skipUnless(ask_clone_with_the_pin(), "skipped: no clone of Ask at hand that holds the pin's commit")
    def test_the_committed_files_are_byte_for_byte_asks_at_its_pin(self):
        taken = take.take(ask_clone_with_the_pin())
        self.assertEqual(len(taken), 52)
        for name, body in taken.items():
            self.assertEqual((rag.SLICES / name).read_bytes(), body, name)

    @unittest.skipUnless(ask.at_hand(), "skipped: Ask's clone is not at hand (no local.json)")
    def test_every_refreshed_claims_text_is_asks_byte_for_byte(self):
        """Ask's claim layout is the same file at its pin of the release as at the commit pinned here."""
        names = slices.state_names(rag.SLICES, rag.SOURCE_SHA256)
        ask_claim_text, _ = ask.claim_layout(lambda code: names[code])
        n = 0
        for d in data.load_slices().values():
            for line in d["page"]["lines"].values():
                self.assertEqual(layout.claim_text(line, d).encode(), ask_claim_text(line, d).encode(), line["id"])
                n += 1
        self.assertEqual(n, 686)


class TheRefreshedChunksAndVectors(unittest.TestCase):
    def test_the_chunk_files_are_what_the_measurements_builder_gives(self):
        self.assertEqual(data.problems(), [])
        self.assertEqual(data.rows(), {"r1.jsonl": 686, "r2a.jsonl": 636, "r2b.jsonl": 325})

    def test_control_a_chunk_file_with_one_changed_character_is_reported(self):
        """Said before running: a copy of the chunk folder with one character changed in r2a.jsonl is reported
        as not what the builder gives, and only that file is."""
        with tempfile.TemporaryDirectory() as d:
            copy = Path(d) / "c"
            shutil.copytree(rag.CHUNKS, copy)
            body = (copy / "r2a.jsonl").read_bytes()
            (copy / "r2a.jsonl").write_bytes(body.replace(b"Vermont (VT)", b"Vermont (VT) ", 1))
            self.assertEqual(chunks.problems(copy, rag.SLICES, rag.SOURCE_SHA256),
                             ["r2a.jsonl is not what the builder gives"])

    def test_every_chunk_has_its_vector_from_the_same_model_as_the_measurements(self):
        mine = json.loads((rag.VECTORS / "SOURCE.json").read_text(encoding="utf-8"))
        theirs = json.loads((exact.VECTORS / "SOURCE.json").read_text(encoding="utf-8"))
        for key in ("model", "format", "normalized", "documents", "query_prompt", "max_tokens", "batch", "device",
                    "arithmetic", "libraries"):
            self.assertEqual(mine[key], theirs[key], key)
        for arm, n in (("r1", 686), ("r2a", 636), ("r2b", 325)):
            rows, vectors = exact.load(arm, rag.VECTORS, rag.CHUNKS)
            self.assertEqual((len(rows), len(vectors)), (n, n))
            self.assertEqual(mine["files"][f"{arm}.f32"]["rows_nearest_to_themselves"], n)
            for v in vectors[::50]:
                self.assertAlmostEqual(sum(x * x for x in v), 1.0, places=4)

    def test_control_the_measurements_vectors_are_refused_for_the_refreshed_chunks(self):
        """Said before running: the measurement's vectors with the refreshed chunk files are refused, since
        their record names another version of each chunk file."""
        with self.assertRaises(exact.VectorError):
            exact.load("r1", exact.VECTORS, rag.CHUNKS)

    def test_a_chunk_whose_text_did_not_change_keeps_its_vector_to_five_places(self):
        """Every chunk was embedded again. A row batched with other rows can differ in its last places, and
        no more: so the unchanged chunks are the same chunks to the index."""
        old_rows, old_vectors = exact.load("r1")
        new_rows, new_vectors = exact.load("r1", rag.VECTORS, rag.CHUNKS)
        old = {r["chunk_id"]: (r["text"], v) for r, v in zip(old_rows, old_vectors)}
        same = 0
        for r, v in zip(new_rows, new_vectors):
            if r["chunk_id"] in old and old[r["chunk_id"]][0] == r["text"]:
                self.assertGreater(sum(a * b for a, b in zip(v, old[r["chunk_id"]][1])), 0.99999, r["chunk_id"])
                same += 1
        self.assertEqual(same, 678)                             # 686, less the new claim and seven changed texts


class TheNineFiles(unittest.TestCase):
    def test_they_are_the_nine_and_the_manifest_and_the_notebook_are_theirs(self):
        files = built()
        self.assertEqual(tuple(files), rag_upload.FILES)
        self.assertEqual(len(files), 9)
        self.assertEqual(rag_upload.problems(files), [])
        manifest = json.loads(rag.MANIFEST.read_text(encoding="utf-8"))
        self.assertEqual({n: f["rows"] for n, f in manifest["files"].items() if "rows" in f},
                         {"r1.jsonl": 686, "r2a.jsonl": 636, "r2b.jsonl": 325, "public_questions.jsonl": 38,
                          "public_query_vectors.jsonl": 38, "local_exact.jsonl": 152, "claims.jsonl": 686,
                          "state_files.jsonl": 52})

    def test_the_questions_and_their_vectors_are_the_files_of_the_measurements_run(self):
        before = json.loads(upload.MANIFEST.read_text(encoding="utf-8"))["files"]
        after = json.loads(rag.MANIFEST.read_text(encoding="utf-8"))["files"]
        for name in rag_upload.FILES:
            same = name in before and before[name]["sha256"] == after[name]["sha256"]
            self.assertEqual(same, name in rag_upload.SAME_AS_BEFORE + ("claims_columns.json",), name)

    def test_control_a_changed_upload_file_is_reported(self):
        """Said before running: with one byte added to the bundle, the manifest and the notebook are both
        reported as not the builders'."""
        files = dict(built())
        files[rag_upload.BUNDLE] += b"\n"
        self.assertEqual(rag_upload.problems(files),
                         ["data/rag/upload_manifest.json is not what the upload builder gives",
                          "notebooks/rag_refresh.py is not what the generator gives"])

    def test_the_bundle_gives_back_the_52_files_byte_for_byte(self):
        files = rag_upload.unbundle(built()[rag_upload.BUNDLE])
        self.assertEqual(len(files), 52)
        self.assertEqual(sorted(files), sorted(p.name for p in rag.SLICES.iterdir()))
        for name, body in files.items():
            self.assertEqual((rag.SLICES / name).read_bytes(), body, name)

    def test_control_a_bundle_that_is_not_the_pinned_files_is_refused(self):
        """Said before running: each of these is refused, and nothing is read from it: a bundle with one
        character of a state's text changed; one with a line taken out; one with a line given twice; one whose
        lines are in another order, SOURCE.json not first; the measurement's state files, bundled the same way;
        and bytes that are not a bundle at all."""
        good = built()[rag_upload.BUNDLE]
        lines = good.decode("utf-8").splitlines(keepends=True)
        row = json.loads(lines[5])
        row["text"] = row["text"].replace("a", "b", 1)
        changed = lines[:5] + [json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n"] + lines[6:]
        old = rag_upload.bundle(slices.SLICES, slices.SOURCE_SHA256)
        for bad in ("".join(changed).encode(), "".join(lines[:-1]).encode(), "".join(lines + lines[-1:]).encode(),
                    "".join(lines[1:] + lines[:1]).encode(), old, b"not a bundle\n", b""):
            with self.assertRaises(rag_upload.BundleError):
                rag_upload.unbundle(bad)
        self.assertEqual(len(rag_upload.unbundle(old, slices.SOURCE_SHA256)), 52)      # it is whole, and the old one

    def test_exact_searchs_file_is_whole_and_over_the_refreshed_chunks(self):
        qs = public.load()
        found = results.parse(built()["local_exact.jsonl"], [q["id"] for q in qs], rag.CHUNKS)
        self.assertEqual(sorted(found), ["R1", "R2a", "R2b", "R3"])
        self.assertTrue(all(len(hits) == 20 for hits in found["R1"].values()))

    def test_no_upload_file_holds_a_case_id_an_identifier_or_a_label_of_the_records(self):
        for name, body in built().items():
            text = body.decode("utf-8")
            self.assertEqual(guard.case_id_hits(text), 0, name)
            self.assertEqual(guard.identifier_hits(text), [], name)
            self.assertNotRegex(text, r"\b[DFR]-SITE-\d", name)

    def test_the_upload_folder_holds_the_files_built_if_it_is_there(self):
        """upload/rag/ is not committed. Where it is, each file in it is the file the manifest records, so what
        the owner uploads is what was built. The whole-repository scans read that folder too."""
        if not rag.UPLOAD.is_dir():
            self.skipTest("skipped: upload/rag/ has not been built here")
        manifest = json.loads(rag.MANIFEST.read_text(encoding="utf-8"))["files"]
        self.assertEqual(sorted(p.name for p in rag.UPLOAD.iterdir()), sorted(manifest))
        for name, record in manifest.items():
            self.assertEqual(hashlib.sha256((rag.UPLOAD / name).read_bytes()).hexdigest(), record["sha256"], name)
        self.assertTrue(set(rag.UPLOAD.iterdir()) <= set(guard.files_to_scan()))


# ---- the refresh notebook -------------------------------------------------------------------------------------

def notebook():
    return rag.NOTEBOOK.read_text(encoding="utf-8")


def differences(text=None):
    """How the refresh notebook's code differs from cells 1 to 8 of the measurement's notebook, once the three
    cells of its own are set aside. Returns (the settings whose statement is gone or changed, the settings whose
    statement is new or changed, every other statement that differs). A setting is a plain name given a value
    at a cell's top level. Found from the two files, statement by statement, with no help from the generator."""
    mine = ast.parse("\n".join(code for label, code in W.cells(text or notebook()) if label not in refresh.OWN)).body
    theirs = ast.parse("\n".join(code for label, code in W.cells(W.notebook())
                                 if label in ("1", "2", "3", "4", "4b", "5", "6", "7", "8"))).body
    a, b = [ast.dump(n) for n in theirs], [ast.dump(n) for n in mine]
    gone, came, other = [], [], []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if tag == "equal":
            continue
        for names, nodes in ((gone, theirs[i1:i2]), (came, mine[j1:j2])):
            for node in nodes:
                if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
                    names.append(node.targets[0].id)
                else:
                    other.append(ast.dump(node)[:60])
    return sorted(gone), sorted(came), other


class SnapshotIndex(W.Index):
    """An index that holds what its last finished update read. `sync` can be refused, by the world's word."""

    def start_update(self):
        super().start_update()
        t = self.world.tables[self.table]
        self.updates[-1]["read"] = (list(t.columns), list(t.rows))

    def held(self):
        now = self.world.clock.now
        done = [u for u in self.updates if u["ready"] is not None and u["ready"] <= now
                and (u.get("fails_at") is None or u["fails_at"] > u["ready"])]
        return max(done, key=lambda u: u["ready"])["read"] if done else None

    def describe(self):
        d = super().describe()
        if d["status"]["ready"]:
            d["status"]["indexed_row_count"] = len(self.held()[1])
        return d

    def sync(self):
        code = self.world.refuse_sync.get(self.name)
        if code:
            raise W.Refused(code)
        super().sync()

    def similarity_search(self, columns, query_vector=None, query_text=None, num_results=5, filters=None,
                          query_type=None):
        held = self.held()
        if held is None:
            raise W.Refused("BAD_REQUEST")
        self.world.searches += 1
        names, rows = held
        at = {c: names.index(c) for c in set(columns) | {"chunk_id", "state", "vector"}}
        states = set(filters["state"]) if filters else None
        if query_vector is None:
            query_vector = self.world.vector_of(query_text)
        found = exact.search(query_vector, [{"chunk_id": r[at["chunk_id"]], "state": r[at["state"]]} for r in rows],
                             [r[at["vector"]] for r in rows], num_results, states)
        by_id = {r[at["chunk_id"]]: r for r in rows}
        out = list(columns) + ["score"]
        return {"manifest": {"column_count": len(out), "columns": [{"name": n} for n in out]},
                "result": {"row_count": len(found),
                           "data_array": [[by_id[cid][at[c]] for c in columns] + [score] for cid, score in found]}}


class SnapshotClient(W.Client):
    def create_delta_sync_index(self, endpoint_name, index_name, primary_key, source_table_name, pipeline_type,
                                payload_logging_enabled=None, **how):
        if index_name in self.world.indexes or source_table_name not in self.world.tables:
            raise W.Refused("RESOURCE_ALREADY_EXISTS" if index_name in self.world.indexes else "BAD_REQUEST")
        how.update(pipeline_type=pipeline_type, payload_logging_enabled=payload_logging_enabled)
        index = self.world.indexes[index_name] = SnapshotIndex(self.world, index_name, source_table_name, how)
        # The stand-in numbers a pipeline by how many indexes there are, so an index made after a deletion would
        # share another's id, and be read as that one. Here each index ever made has its own.
        self.world.ever_made += 1
        index.pipeline_id = f"0f0f{self.world.ever_made:04d}-5555-6666-7777-888888888888"
        self.world.changes.append(("index made", index_name))
        self.world.made.append((self.world.clock.now, index_name))
        index.start_update()
        return index


class SnapshotWorld(W.World):
    def __init__(self, folder, **how):
        super().__init__(folder, **how)
        self.client = SnapshotClient(self)
        self.refuse_sync = {}
        self.ever_made = 0
        self.serving = ["databricks-qwen3-embedding-0-6b"]
        self._unit = [1.0] + [0.0] * 1023

    def vector_of(self, text):
        """A state's name, as cell R asks with, gets one fixed vector: the filter does the choosing there."""
        try:
            return super().vector_of(text)
        except KeyError:
            return self._unit


class TheRefreshNotebook(unittest.TestCase):
    """The refresh notebook, against a workspace as the measurement's run left it."""

    @classmethod
    def setUpClass(cls):
        cls.old = tempfile.mkdtemp()
        for name, body in upload.build().items():
            (Path(cls.old) / name).write_bytes(body)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.old)

    def setUp(self):
        self.folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.folder)
        for name, body in built().items():
            (Path(self.folder) / name).write_bytes(body)

    def as_the_measurement_left_it(self, **how):
        """The three tables with the measurement's rows, the four indexes built over them one at a time, the
        endpoint, and the table for Genie. The volume's folder holds the nine refreshed files."""
        world = SnapshotWorld(self.old, **how)
        world.table_from_file(f"{FQ}.r1", "r1.jsonl", R1_COLUMNS)
        world.table_from_file(f"{FQ}.r2a", "r2a.jsonl", R2_COLUMNS)
        world.table_from_file(f"{FQ}.r2b", "r2b.jsonl", R2_COLUMNS)
        columns = json.loads((Path(self.old) / "claims_columns.json").read_text(encoding="utf-8"))["columns"]
        world.table_from_file(GENIE, "claims.jsonl", [c["name"] for c in columns], feed=False)
        world.endpoints["retrieval-baseline"] = "ONLINE"
        for index in INDEXES:
            world.client.create_delta_sync_index(
                endpoint_name="retrieval-baseline", index_name=f"{FQ}.{index}", primary_key="chunk_id",
                source_table_name=f"{FQ}.{index.split('_')[0]}", pipeline_type="TRIGGERED",
                payload_logging_enabled=False)
            world.clock.sleep(1000)
        world.folder = self.folder
        world.changes.clear()
        world.made.clear()
        return world

    def run_it(self, world, text=None, first="1", last="R"):
        ns, printed, stopped = W.run(world, text or notebook(), first, last)
        self.assertEqual(guard.identifier_hits(printed.replace(self.folder, "")), [])
        return ns, printed, stopped

    def syncs(self, world):
        return [name.split(".")[-1] for kind, name in world.changes if kind == "sync started"]

    # -- its text

    def test_but_for_six_named_settings_its_code_is_the_measurements_cells_1_to_8(self):
        gone, came, other = differences()
        self.assertEqual(other, [])
        self.assertEqual(gone, ["EXPECTED", "RUN_ID", "TEAR_DOWN", "WANT_ROWS"])
        self.assertEqual(came, ["EXPECTED", "REBUILD", "RUN_ID", "SYNC", "WANT_ROWS"])
        self.assertEqual(set(gone) | set(came), set(refresh.CHANGED))

    def test_control_one_changed_call_in_a_cell_taken_from_the_measurements_is_found(self):
        """Said before running: with the pipeline's type changed in the cell that makes an index, the proof
        above reports a statement that is not one of the six settings. With a setting more, it names it."""
        text = W.change(notebook(), 'pipeline_type="TRIGGERED"', 'pipeline_type="CONTINUOUS"')
        self.assertEqual(len(differences(text)[2]), 2)          # the function as it was, and as it is
        text = W.change(notebook(), "POLL = 20 ", "POLL = 1  ")
        gone, came, other = differences(text)
        self.assertEqual((gone.count("POLL"), came.count("POLL"), other), (1, 1, []))

    def test_the_measurements_notebook_is_not_changed_by_any_of_this(self):
        self.assertEqual(upload.problems(), [])

    def test_its_steps_its_hashes_and_what_it_never_reads(self):
        text = notebook()
        self.assertEqual(list(dict.fromkeys(label for label, _ in W.cells(text))), STEPS)
        manifest = json.loads(rag.MANIFEST.read_text(encoding="utf-8"))["files"]
        self.assertEqual(upload.notebook_hashes(text), {n: manifest[n]["sha256"] for n in rag_upload.FILES})
        for word in ('"message"', "error_message", "index_url", "workspaceUrl", "browserHostName", "current_user"):
            self.assertNotIn(word, text, word)
        self.assertEqual(guard.identifier_hits(text), [])
        self.assertNotIn("TEAR_DOWN", text)
        self.assertNotIn("DROP TABLE", text)
        self.assertEqual(text.count("delete_index"), 1)         # cell 5c's, and no other
        self.assertEqual(text.count("delete_endpoint"), 0)

    def test_the_generator_refuses_a_measurements_notebook_of_another_shape(self):
        for old in (refresh.ROWS_OLD, refresh.SETTINGS_OLD, refresh.LOOP, refresh.HASHES_OLD):
            with self.assertRaises(refresh.RefreshError):
                refresh.notebook(built(), W.notebook().replace(old, "pass\n"))
        with self.assertRaises(refresh.RefreshError):
            refresh.notebook(dict(reversed(list(built().items()))))

    # -- the refresh itself

    def test_the_refresh_writes_four_tables_and_syncs_four_indexes_one_at_a_time(self):
        world = self.as_the_measurement_left_it()
        ns, printed, stopped = self.run_it(world)
        self.assertIsNone(stopped, printed)
        self.assertIn("9 of 9 files match", printed)
        self.assertEqual([name for kind, name in world.changes if kind == "table written"],
                         [f"{FQ}.r1", f"{FQ}.r2a", f"{FQ}.r2b", GENIE])
        for line in ("r1: 686 rows, 686 of them whole, written", "r2a: 636 rows, 636 of them whole, written",
                     "r2b: 325 rows, 325 of them whole, written", "this run syncs the indexes of: r1, r2a, r2b",
                     "nothing deleted: REBUILD names no index", "4 of 4 column counts are as built on the Mac",
                     "r1_self: 686 rows indexed, ready after", "r2a_self: 636 rows indexed, ready after",
                     "r2b_self: 325 rows indexed, ready after", "r1_managed: 686 rows indexed, ready after",
                     "4 of 4 indexes are their tables"):
            self.assertIn(line, printed)
        self.assertEqual(printed.count("40 of 40 chunks find themselves first"), 3)
        self.assertEqual(printed.count("51 of 51 states hold exactly their table's rows"), 4)
        self.assertEqual(self.syncs(world), list(INDEXES))
        self.assertEqual(world.made, [])                                # no index was made, and none deleted
        self.assertNotIn(("index deleted", f"{FQ}.r1_self"), world.changes)
        starts = [world.indexes[f"{FQ}.{i}"].updates[-1] for i in INDEXES]
        for before, after in zip(starts, starts[1:]):
            self.assertGreaterEqual(after["start"], before["end"])     # each after the one before had ended
        self.assertTrue(all(u["failed"] is None for u in starts))
        self.assertEqual(ns["RECORD"]["index_is_its_table"], {i: {"states": 51, "not": []} for i in INDEXES})
        self.assertEqual(guard.identifier_hits(json.dumps(ns["RECORD"])), [])

        # ... and the same notebook again, from cell 1: no table is written, and every index is synced again.
        before = len(world.changes)
        ns, printed, stopped = self.run_it(world)
        self.assertIsNone(stopped, printed)
        self.assertEqual([c for c in world.changes[before:] if c[0] != "sync started"], [])
        self.assertEqual(self.syncs(world)[4:], list(INDEXES))
        self.assertEqual(printed.count("taken as built"), 4)            # the four tables; no index is
        self.assertIn("4 of 4 indexes are their tables", printed)

    def test_with_sync_emptied_a_later_run_only_checks(self):
        world = self.as_the_measurement_left_it()
        ns, printed, stopped = self.run_it(world)
        self.assertIsNone(stopped, printed)
        before = len(world.changes)
        text = W.change(notebook(), 'SYNC = ("r1", "r2a", "r2b")  ', "SYNC = ()                    ")
        ns, printed, stopped = self.run_it(world, text)
        self.assertIsNone(stopped, printed)
        self.assertEqual(world.changes[before:], [])                    # nothing written, synced, made or deleted
        self.assertIn("this run syncs the indexes of: no table", printed)
        self.assertEqual(printed.count("taken as built"), 8)            # four tables and four indexes
        self.assertIn("4 of 4 indexes are their tables", printed)

    def test_control_a_setting_that_names_another_table_stops_cell_4c(self):
        """Said before running: with `SYNC = ("r1", "claims")`, cell 4c stops, and no index is touched."""
        world = self.as_the_measurement_left_it()
        text = W.change(notebook(), 'SYNC = ("r1", "r2a", "r2b")  ', 'SYNC = ("r1", "claims")      ')
        ns, printed, stopped = self.run_it(world, text)
        self.assertEqual(str(stopped), "STOP: SYNC holds r1, r2a and r2b only")
        self.assertEqual(self.syncs(world), [])

    def test_a_run_that_stopped_after_the_tables_were_written_is_finished_by_the_next(self):
        world = self.as_the_measurement_left_it()
        ns, printed, stopped = self.run_it(world, last="4b")
        self.assertIsNone(stopped, printed)
        self.assertEqual(self.syncs(world), [])
        ns, printed, stopped = self.run_it(world)                       # a new session, from cell 1
        self.assertIsNone(stopped, printed)
        self.assertIn("r1: 686 rows, 686 of them whole, taken as built", printed)
        self.assertEqual(self.syncs(world), list(INDEXES))
        self.assertIn("4 of 4 indexes are their tables", printed)

    def test_control_without_cell_4c_that_next_run_leaves_two_indexes_stale_and_cell_r_names_them(self):
        """Said before running: with cell 4c's one line that adds SYNC's tables taken out, the second run
        finds every table right. It syncs the two window indexes all the same, since their row counts are not
        the refreshed ones. It takes r1_self and r1_managed as built, since they hold 686 rows as before, and
        they are stale. Cell 7 passes. Cell R stops and names those two: GA and NC for r1_self, where a claim
        went and one came, and for r1_managed the five states where a claim's text changed."""
        world = self.as_the_measurement_left_it()
        self.run_it(world, last="4b")
        text = W.change(notebook(), "WRITTEN.update(SYNC)\n", "")
        ns, printed, stopped = self.run_it(world, text)
        self.assertEqual(self.syncs(world), ["r2a_self", "r2b_self"])
        self.assertIn("r1_self: 686 rows indexed, taken as built", printed)
        self.assertIn("r1_managed: 686 rows indexed, taken as built", printed)
        self.assertEqual(printed.count("40 of 40 chunks find themselves first"), 3)
        self.assertIn("r1_self: 49 of 51 states hold exactly their table's rows; not: GA, NC", printed)
        self.assertIn("r1_managed: 46 of 51 states hold exactly their table's rows; not: AR, GA, KS, NC, WI", printed)
        self.assertIn("2 of 4 indexes are their tables", printed)
        self.assertEqual(str(stopped), "STOP: not its table's rows: r1_self, r1_managed")

    def test_control_cell_r_alone_tells_a_stale_index_from_a_refreshed_one(self):
        """Said before running: the tables are written and no index is synced. Cell R, run on that, stops and
        names all four indexes: GA and NC for r1_self, five states for r1_managed, NC and WI for the smaller
        windows, where a window was added in each, and NC for the larger."""
        world = self.as_the_measurement_left_it()
        ns, printed, stopped = self.run_it(world, last="5c")
        self.assertIsNone(stopped, printed)
        self.assertEqual(self.syncs(world), [])
        ns["INDEXES"] = {n: world.client.get_index(index_name=f"{FQ}.{n}_self") for n in ("r1", "r2a", "r2b")}
        ns["MANAGED"] = world.client.get_index(index_name=f"{FQ}.r1_managed")
        ns["PAUSE"] = 0.25
        out, stopped = io.StringIO(), None
        with contextlib.redirect_stdout(out):
            try:
                exec(compile(dict(W.cells(notebook()))["R"], "cell R", "exec"), ns)
            except AssertionError as e:
                stopped = e
        printed = out.getvalue()
        for line in ("r1_self: 49 of 51 states hold exactly their table's rows; not: GA, NC",
                     "r1_managed: 46 of 51 states hold exactly their table's rows; not: AR, GA, KS, NC, WI",
                     "r2a_self: 49 of 51 states hold exactly their table's rows; not: NC, WI",
                     "r2b_self: 50 of 51 states hold exactly their table's rows; not: NC",
                     "0 of 4 indexes are their tables"):
            self.assertIn(line, printed)
        self.assertEqual(str(stopped), "STOP: not its table's rows: r1_self, r2a_self, r2b_self, r1_managed")

    # -- a refused sync, and the one index made again

    def test_a_refused_sync_stops_with_the_class_only_and_rebuild_makes_that_one_index_again(self):
        world = self.as_the_measurement_left_it()
        world.refuse_sync[f"{FQ}.r1_self"] = "FAILED_PRECONDITION"
        ns, printed, stopped = self.run_it(world)
        self.assertEqual(str(stopped), "STOP: r1_self could not be synced: Refused, error class FAILED_PRECONDITION")
        self.assertNotIn(W.ADDRESS, str(stopped) + printed)
        self.assertEqual(self.syncs(world), [])
        self.assertEqual([c for c in world.changes if c[0].startswith("index")], [])   # nothing deleted, nothing made

        text = W.change(notebook(), 'REBUILD = ""  ', 'REBUILD = "r1_self"  ')
        ns, printed, stopped = self.run_it(world, text)
        self.assertIsNone(stopped, printed)
        self.assertIn("deleted index r1_self: its cell makes it again from its table. Now empty REBUILD in cell 2",
                      printed)
        self.assertEqual([c for c in world.changes if c[0].startswith("index")],
                         [("index deleted", f"{FQ}.r1_self"), ("index made", f"{FQ}.r1_self")])
        self.assertEqual(self.syncs(world), ["r2a_self", "r2b_self", "r1_managed"])
        self.assertIn("4 of 4 indexes are their tables", printed)
        updates = [world.indexes[f"{FQ}.{i}"].updates[-1] for i in INDEXES]
        for before, after in zip(updates, updates[1:]):
            self.assertGreaterEqual(after["start"], before["end"])
        made = world.indexes[f"{FQ}.r1_self"]
        self.assertEqual((made.how["payload_logging_enabled"], made.how["pipeline_type"]), (False, "TRIGGERED"))

        # ... and with REBUILD left as it was, the next run deletes nothing: once to a run id.
        world.refuse_sync.clear()                                       # the index made again syncs like any other
        before = len(world.changes)
        ns, printed, stopped = self.run_it(world, text)
        self.assertIsNone(stopped, printed)
        self.assertIn("nothing deleted: the run refresh-1 deleted r1_self once already. Empty REBUILD in cell 2",
                      printed)
        self.assertEqual([c for c in world.changes[before:] if c[0].startswith("index")], [])

    def test_control_without_the_mark_a_second_run_deletes_the_index_again(self):
        """Said before running: with the check of the mark taken out of cell 5c, the same two runs delete
        r1_self twice. So it is the mark that holds a forgotten REBUILD to one deletion."""
        text = W.change(notebook(), 'REBUILD = ""  ', 'REBUILD = "r1_self"  ')
        text = W.change(text, "elif os.path.exists(MARK):", "elif False:")
        world = self.as_the_measurement_left_it()
        for _ in range(2):
            ns, printed, stopped = self.run_it(world, text)
            self.assertIsNone(stopped, printed)
        self.assertEqual(world.changes.count(("index deleted", f"{FQ}.r1_self")), 2)

    def test_rebuild_deletes_nothing_it_was_not_asked_to_and_waits_for_a_running_update(self):
        world = self.as_the_measurement_left_it()
        ns, printed, stopped = self.run_it(world, W.change(notebook(), 'REBUILD = ""  ', 'REBUILD = "r1"       '))
        self.assertEqual(str(stopped), "STOP: REBUILD is not one of this notebook's four indexes")
        self.assertEqual([c for c in world.changes if c[0].startswith("index")], [])

        world = self.as_the_measurement_left_it()
        world.press_start(f"{FQ}.r2b_self")                             # an update is running when the run begins
        ends = world.indexes[f"{FQ}.r2b_self"].updates[-1]["end"]
        text = W.change(notebook(), 'REBUILD = ""  ', 'REBUILD = "r1_managed"  ')
        deleted_at = []
        delete = world.client.delete_index
        world.client.delete_index = lambda **how: (deleted_at.append(world.clock.now), delete(**how))
        ns, printed, stopped = self.run_it(world, text)
        self.assertIsNone(stopped, printed)
        self.assertEqual(len(deleted_at), 1)
        self.assertGreaterEqual(deleted_at[0], ends)
        self.assertEqual([name for kind, name in world.changes if kind.startswith("index")], [f"{FQ}.r1_managed"] * 2)
        self.assertIn("4 of 4 indexes are their tables", printed)

    def test_a_refused_deletion_stops_with_the_class_only_and_leaves_no_mark(self):
        world = self.as_the_measurement_left_it()

        def refuse(**how):
            raise W.Refused("PERMISSION_DENIED")
        world.client.delete_index = refuse
        text = W.change(notebook(), 'REBUILD = ""  ', 'REBUILD = "r2a_self"  ')
        ns, printed, stopped = self.run_it(world, text)
        self.assertEqual(str(stopped), "STOP: r2a_self could not be deleted: Refused, error class PERMISSION_DENIED")
        self.assertFalse((Path(self.folder) / "out" / "refresh-1" / "deleted_r2a_self").exists())


if __name__ == "__main__":
    unittest.main()
