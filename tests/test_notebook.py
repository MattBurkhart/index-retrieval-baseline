"""The notebook's fixes after its first run, when Free Edition refused an index while earlier updates still
counted. They are run offline against a stand-in workspace (tests/workspace.py).

The tests run the notebook's own cells. Each control changes one named piece of the notebook's text, and says
before it runs what must then go wrong. Nothing here calls Databricks, and nothing here shows that Databricks
behaves as the stand-in does: stop 3a's report lists what is not established.
"""
import hashlib
import json
import re
import shutil
import tempfile
import unittest
from pathlib import Path

from baseline import guard, intake, upload
from tests import workspace as W

FQ = "workspace.retrieval_baseline"
R1_COLUMNS = ("chunk_id", "state", "state_name", "kind", "tier", "grade", "not_settled", "n_chars", "text", "vector")
R2_COLUMNS = ("chunk_id", "state", "state_name", "size", "overlap", "seq", "start", "end", "claim_ids", "n_chars",
              "text", "vector")

# The pieces of the notebook that the controls take out. `change` fails if one is not there exactly once.
FAILURE_CHECK = "        note(index, seen, t0)\n        stop_on_failure(index, seen)\n        waited ="
NO_FAILURE_CHECK = "        note(index, seen, t0)\n        waited ="
WAIT_FOR_UPDATE = "            if not running(seen):\n                return ready_after, waited"
NO_WAIT_FOR_UPDATE = "            if True:\n                return ready_after, waited"
QUIET_BEFORE_MAKING = "    else:\n        quiet()\n        common ="
NO_QUIET_BEFORE_MAKING = "    else:\n        common ="
TAKE_AS_BUILT = '        if seen["ready"] and seen["rows"] == rows and not resync:\n            return "taken as built"\n'
KEEP_TABLE = '    if found.startswith("same"):\n        return "taken as built" if found == "same" else ' \
             'f"taken as built ({found})"\n'


def small_world(**how):
    """A workspace with two small tables and an endpoint, for tests of the index functions alone."""
    world = W.World(**how)
    for name in ("r1", "r2a"):
        world.tables[f"{FQ}.{name}"] = W.Table(("chunk_id", "state", "vector"), [("AK-DOM", "AK", ()), ("AL-DOM", "AL", ())])
    world.endpoints["retrieval-baseline"] = "ONLINE"
    return world


def index_functions(world, text=None):
    """Cell 6's functions over the stand-in, with what earlier cells would have left."""
    record = {"errors": [], "steps": {}, "index_states": {}, "counts": {"indexes_made": 0, "syncs_started": 0}}
    lines = []
    return W.defs(world, "6", text, client=world.client, FQ=FQ, ENDPOINT="retrieval-baseline", RECORD=record, re=re,
                  time=world.time, PRINTED=lines, print=lambda *a: lines.append(" ".join(map(str, a))))


def make_two(world, text=None):
    """Build r1_self and then r2a_self, as cell 6's loop does. Returns (functions, the error that stopped it)."""
    f = index_functions(world, text)
    try:
        for table in ("r1", "r2a"):
            f["build"](table, f"{table}_self", 2, embedding_dimension=1024, embedding_vector_column="vector")
    except RuntimeError as e:
        return f, e
    return f, None


def told(ns):
    """Everything a run of the index functions printed or wrote to the record."""
    return json.dumps(ns["RECORD"]) + "\n".join(ns["PRINTED"])


class AFailedStateStopsAtOnce(unittest.TestCase):
    def failed_index(self, world):
        world.fail_next = W.QUOTA
        f = index_functions(world)
        f["HANDLES"]["r2a_self"] = world.client.create_delta_sync_index(
            endpoint_name="retrieval-baseline", index_name=f"{FQ}.r2a_self", primary_key="chunk_id",
            source_table_name=f"{FQ}.r2a", pipeline_type="TRIGGERED")
        return f

    def test_a_failed_update_stops_the_wait_at_once_with_the_state_and_the_error_class(self):
        world = small_world()
        f = self.failed_index(world)
        with self.assertRaises(RuntimeError) as stopped:
            f["wait_built"]("r2a_self", 2)
        self.assertEqual(str(stopped.exception),
                         "STOP: r2a_self failed: state OFFLINE_FAILED, error class PIPELINE_TYPE_QUOTA_EXCEEDED")
        self.assertEqual(world.clock.now, 0)                    # no sleep at all: the first look stopped it

    def test_control_with_the_check_taken_out_the_wait_runs_to_its_limit(self):
        """Said before running: without `stop_on_failure` in the wait, the same failed index is waited for
        until the limit, set here to one minute, and the stop is then the limit's, not the failure's."""
        world = small_world()
        text = W.change(W.notebook(), FAILURE_CHECK, NO_FAILURE_CHECK)
        self.failed_index(world)
        f = index_functions(world, text)
        f["HANDLES"]["r2a_self"] = world.client.get_index(index_name=f"{FQ}.r2a_self")
        with self.assertRaises(RuntimeError) as stopped:
            f["wait_built"]("r2a_self", 2, minutes=1)
        self.assertIn("is not ready after 1 minutes", str(stopped.exception))
        self.assertNotIn("failed", str(stopped.exception))
        self.assertGreaterEqual(world.clock.now, 60)

    def test_an_update_that_fails_part_way_stops_the_wait_at_the_next_look(self):
        world = small_world(ready_after=400, update_takes=500)
        world.fail_at = 90
        f = index_functions(world)
        with self.assertRaises(RuntimeError) as stopped:
            f["build"]("r1", "r1_self", 2, embedding_dimension=1024, embedding_vector_column="vector")
        self.assertIn("STOP: r1_self failed: state OFFLINE_FAILED, error class PIPELINE_TYPE_QUOTA_EXCEEDED",
                      str(stopped.exception))
        self.assertLessEqual(world.clock.now, 90 + f["POLL"])

    def test_a_failed_update_the_index_does_not_report_is_read_from_the_pipeline(self):
        """The index's page can lag: here its state has no word of failure, and the pipeline's last update has."""
        world = small_world()
        f = self.failed_index(world)
        seen = f["look"]("r2a_self")
        seen["state"], seen["error"] = "PROVISIONING_PIPELINE_RESOURCES", None
        self.assertEqual(f["failure"](seen), "update FAILED")
        self.assertFalse(f["running"](seen))

    def test_a_stop_prints_and_records_no_address_no_id_and_no_message(self):
        world = small_world()
        f = self.failed_index(world)
        with self.assertRaises(RuntimeError) as stopped:
            f["wait_built"]("r2a_self", 2)
        everything = str(stopped.exception) + told(f)
        self.assertEqual(guard.identifier_hits(everything), [])
        pipeline_id = world.indexes[f"{FQ}.r2a_self"].pipeline_id
        for secret in (W.ADDRESS, pipeline_id, "the limit was reached", "Check latest status"):
            self.assertNotIn(secret, everything)
        self.assertEqual(f["RECORD"]["errors"], [{"index": "r2a_self", "state": "OFFLINE_FAILED", "error": W.QUOTA}])

    def test_control_a_stand_in_message_does_hold_an_address(self):
        """The stand-in's status and its refusals carry an address and a pipeline id, so the test above could fail."""
        world = small_world()
        self.failed_index(world)
        status = json.dumps(world.indexes[f"{FQ}.r2a_self"].describe())
        self.assertEqual(guard.identifier_hits(status), ["a workspace address", "an e-mail address"])
        self.assertIn(W.ADDRESS, str(W.Refused("X")))

    def test_a_refused_call_stops_with_the_errors_type_and_class_only(self):
        world = small_world()
        f = index_functions(world)
        del world.tables[f"{FQ}.r1"]                            # the stand-in refuses an index over no table
        with self.assertRaises(RuntimeError) as stopped:
            f["build"]("r1", "r1_self", 2, embedding_dimension=1024, embedding_vector_column="vector")
        self.assertEqual(str(stopped.exception), "STOP: r1_self could not be made: Refused, error class BAD_REQUEST")
        self.assertIsNone(stopped.exception.__cause__)
        self.assertTrue(stopped.exception.__suppress_context__)  # the refusal's own message is not shown under it

    def test_only_plain_names_pass_as_a_state_or_an_error_class(self):
        f = index_functions(small_world())
        self.assertEqual(f["plain"]("PIPELINE_TYPE_QUOTA_EXCEEDED"), "PIPELINE_TYPE_QUOTA_EXCEEDED")
        self.assertEqual(f["plain"](W.State("ONLINE_NO_PENDING_UPDATE")), "ONLINE_NO_PENDING_UPDATE")
        for other in (None, 7, "", "see https://" + W.ADDRESS, "Limit: 1; used: 2", "0f0f-1111", "lower_case"):
            self.assertIsNone(f["plain"](other), other)


class OneUpdateAtATime(unittest.TestCase):
    """An index is ready 40 seconds after it is made, and its update ends 100 seconds after: the first run's
    finding, in small. The stand-in's quota fails an index made while another's update is running."""

    def made_at(self, world):
        return {name.split(".")[-1]: at for at, name in world.made}

    def test_an_index_that_is_ready_while_its_update_runs_holds_back_the_next(self):
        for how in (dict(pipelines_readable=True, state_while_ending="ONLINE_NO_PENDING_UPDATE"),   # the index says idle early
                    dict(pipelines_readable=True, state_while_ending="ONLINE_TRIGGERED_UPDATE"),
                    dict(pipelines_readable=False, state_while_ending="ONLINE_TRIGGERED_UPDATE")):
            world = small_world(**how)
            f, stopped = make_two(world)
            self.assertIsNone(stopped, how)
            made = self.made_at(world)
            self.assertEqual(made["r1_self"], 0, how)
            self.assertGreaterEqual(made["r2a_self"], 100, how)         # not before r1_self's update ended
            self.assertEqual(f["RECORD"]["steps"], {}, how)             # `told` writes the steps; `build` alone does not
            self.assertEqual(f["RECORD"]["counts"], {"indexes_made": 2, "syncs_started": 0}, how)

    def test_control_without_either_wait_the_next_starts_at_once_and_the_quota_refuses_it(self):
        """Said before running: with the wait for the update's end taken out of `wait_built`, and `quiet` taken
        out before an index is made, r2a_self is made while r1_self's update still runs, at 40 seconds and not
        100, and the stand-in's quota fails it. The cell then stops at once with the quota's error class."""
        text = W.change(W.change(W.notebook(), WAIT_FOR_UPDATE, NO_WAIT_FOR_UPDATE), QUIET_BEFORE_MAKING,
                        NO_QUIET_BEFORE_MAKING)
        world = small_world()
        f, stopped = make_two(world, text)
        self.assertEqual(self.made_at(world), {"r1_self": 0, "r2a_self": 40})
        self.assertEqual(str(stopped), "STOP: r2a_self failed: state OFFLINE_FAILED, error class " + W.QUOTA)
        self.assertEqual(world.clock.now, 40)                           # and no 45-minute wait

    def test_control_either_wait_alone_still_holds_the_next_back(self):
        """Said before running: each of the two guards is enough alone, so taking out one changes nothing."""
        for old, new in ((WAIT_FOR_UPDATE, NO_WAIT_FOR_UPDATE), (QUIET_BEFORE_MAKING, NO_QUIET_BEFORE_MAKING)):
            world = small_world()
            f, stopped = make_two(world, W.change(W.notebook(), old, new))
            self.assertIsNone(stopped)
            self.assertGreaterEqual(self.made_at(world)["r2a_self"], 100)

    def test_what_the_notebook_cannot_see_ends_in_a_stop_at_once_not_a_long_wait(self):
        """Not established for Databricks: that either state shows a running update. If the pipeline can't be
        read and the index says it is idle while its update runs, the notebook starts the next index, the quota
        fails it, and the cell stops at once with the error class. That is the worst case the fix leaves."""
        world = small_world(pipelines_readable=False, state_while_ending="ONLINE_NO_PENDING_UPDATE")
        f, stopped = make_two(world)
        self.assertEqual(str(stopped), "STOP: r2a_self failed: state OFFLINE_FAILED, error class " + W.QUOTA)
        self.assertEqual(world.clock.now, 40)
        self.assertEqual(f["RECORD"]["index_states"]["r1_self"][-1][2], "not readable (PermissionError)")

    def test_an_idle_index_whose_state_the_notebook_cannot_read_as_idle_costs_20_minutes_and_starts_nothing(self):
        """Not established for Databricks: that a built, idle index says ONLINE_NO_PENDING_UPDATE. If it says
        something else, and its pipeline can't be read, the notebook takes its update to be running. It then
        says it is waiting, starts nothing, and stops after 20 minutes. With the pipeline readable, the same
        index is taken at once."""
        for readable, wait in ((False, 20 * 60), (True, 0)):
            world = small_world(pipelines_readable=readable, state_when_idle="ONLINE")
            world.client.create_delta_sync_index(endpoint_name="retrieval-baseline", index_name=f"{FQ}.r1_self",
                                                 primary_key="chunk_id", source_table_name=f"{FQ}.r1",
                                                 pipeline_type="TRIGGERED")
            world.clock.sleep(1000)
            world.changes.clear()
            f, stopped = make_two(world)
            if readable:
                self.assertIsNone(stopped)
                self.assertEqual(world.clock.now, 1000 + 100)           # only r2a_self's own update was waited for
            else:
                self.assertEqual(str(stopped), "STOP: an update of r1_self still shows as running after 20 minutes. "
                                               "Nothing was started.")
                self.assertEqual((world.clock.now, world.changes), (1000 + wait, []))
                self.assertIn("  waiting for the update of r1_self to end before anything is started "
                              "(at most 20 minutes)", f["PRINTED"])

    def test_an_update_that_never_ends_stops_with_the_states_names(self):
        world = small_world(update_takes=10 ** 6)
        f = index_functions(world)
        with self.assertRaises(RuntimeError) as stopped:
            f["build"]("r1", "r1_self", 2, embedding_dimension=1024, embedding_vector_column="vector")
        self.assertEqual(str(stopped.exception), "STOP: r1_self is ready, but its update has not ended 20 minutes "
                                                 "later: state ONLINE_TRIGGERED_UPDATE, pipeline RUNNING")

    def test_a_failed_index_found_on_arrival_stops_at_once_and_is_taken_after_start_is_pressed(self):
        """The first run's r2b_self: refused by the quota, then built when the owner pressed Start on its
        pipeline's page. A rerun takes it as built, with no sync."""
        world = small_world()
        world.fail_next = W.QUOTA
        world.client.create_delta_sync_index(endpoint_name="retrieval-baseline", index_name=f"{FQ}.r1_self",
                                             primary_key="chunk_id", source_table_name=f"{FQ}.r1",
                                             pipeline_type="TRIGGERED")
        f = index_functions(world)
        with self.assertRaises(RuntimeError) as stopped:
            f["build"]("r1", "r1_self", 2, embedding_dimension=1024, embedding_vector_column="vector")
        self.assertIn("r1_self failed: state OFFLINE_FAILED", str(stopped.exception))
        self.assertEqual(world.clock.now, 0)
        with self.assertRaises(W.Refused):
            world.indexes[f"{FQ}.r1_self"].sync()                       # as the console's "Sync now" was refused
        world.press_start(f"{FQ}.r1_self")
        before = len(world.changes)
        self.assertEqual(index_functions(world)["build"]("r1", "r1_self", 2, embedding_dimension=1024,
                                                         embedding_vector_column="vector"), "taken as built")
        self.assertGreaterEqual(world.clock.now, 100)                   # it waited for the started update to end
        self.assertEqual(world.changes[before:], [])


class ARerunChangesNothingThatIsRight(unittest.TestCase):
    """The whole notebook, cells 1 to 13, against the stand-in, with the files the upload builder gives."""

    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.mkdtemp()
        for name, data in upload.build().items():
            (Path(cls.folder) / name).write_bytes(data)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.folder)

    def as_the_first_run_left_it(self):
        """Three tables, three built indexes and the endpoint, as the first-run record lists them. r2b_self has
        the failed update and then the one the owner started. No table for Genie, and no fourth index."""
        world = W.World(self.folder)
        world.table_from_file(f"{FQ}.r1", "r1.jsonl", R1_COLUMNS)
        world.table_from_file(f"{FQ}.r2a", "r2a.jsonl", R2_COLUMNS)
        world.table_from_file(f"{FQ}.r2b", "r2b.jsonl", R2_COLUMNS)
        world.endpoints["retrieval-baseline"] = "ONLINE"
        for name in ("r1", "r2a", "r2b"):
            world.fail_next = W.QUOTA if name == "r2b" else None
            world.client.create_delta_sync_index(
                endpoint_name="retrieval-baseline", index_name=f"{FQ}.{name}_self", primary_key="chunk_id",
                source_table_name=f"{FQ}.{name}", pipeline_type="TRIGGERED", payload_logging_enabled=False,
                embedding_dimension=1024, embedding_vector_column="vector", columns_to_sync=["chunk_id", "state"])
            world.clock.sleep(1000)
        world.press_start(f"{FQ}.r2b_self")
        world.clock.sleep(1000)
        world.changes.clear()
        world.made.clear()
        return world

    def test_a_first_run_makes_everything_once_one_index_at_a_time_and_its_download_is_taken_in(self):
        world = W.World(self.folder)
        ns, printed, stopped = W.run(world)
        self.assertIsNone(stopped, printed)
        self.assertIn("8 of 8 files match", printed)
        self.assertEqual([c for c in world.changes if c[0] == "table written"],
                         [("table written", f"{FQ}.{n}") for n in ("r1", "r2a", "r2b")]
                         + [("table written", "workspace.default.state_captive_claims")])
        self.assertEqual([at for at, _ in world.made], [0, 100, 200])   # each after the one before had ended
        self.assertEqual(printed.count("40 of 40 chunks find themselves first"), 3)
        self.assertEqual(printed.count("38 of 38 questions searched"), 4)
        self.assertEqual(printed.count("same order 38"), 4)             # the stand-in searches exactly, as the Mac did
        ranked, record = intake.take(Path(self.folder) / "out" / "first-look")
        self.assertEqual(sorted(ranked), ["R1", "R2a", "R2b", "R3"])
        self.assertEqual(guard.identifier_hits(printed.replace(self.folder, "") + json.dumps(record)), [])
        self.assertTrue(all(i.how["payload_logging_enabled"] is False and i.how["pipeline_type"] == "TRIGGERED"
                            for i in world.indexes.values()))
        claims = world.tables["workspace.default.state_captive_claims"]
        self.assertEqual(len(claims.comments), 1 + len(claims.columns))

        # ... and the same notebook again, from cell 1.
        before = len(world.changes)
        ns, printed, stopped = W.run(world)
        self.assertIsNone(stopped, printed)
        self.assertEqual(world.changes[before:], [])                    # no table write, no index made, no sync
        self.assertEqual(printed.count("taken as built"), 7)            # three tables, Genie's, three indexes
        record = json.loads((Path(self.folder) / "out" / "first-look" / "run_record.json").read_text())
        self.assertEqual([record["steps"][f"{n}_self_sync_seconds"] for n in ("r1", "r2a", "r2b")],
                         ["taken as built"] * 3)
        self.assertEqual(record["tables"], {n: "taken as built" for n in ("r1", "r2a", "r2b", "state_captive_claims")})
        self.assertEqual(record["counts"], {"indexes_made": 0, "syncs_started": 0})

    def test_the_rerun_the_owner_makes_next_writes_only_the_table_for_genie(self):
        world = self.as_the_first_run_left_it()
        ns, printed, stopped = W.run(world)
        self.assertIsNone(stopped, printed)
        kinds = {kind for kind, name in world.changes}
        self.assertEqual({name for kind, name in world.changes}, {"workspace.default.state_captive_claims"})
        self.assertEqual(kinds, {"table written", "table comment written", "column comment written",
                                 "table property set"})
        self.assertEqual(world.made, [])
        self.assertIn("r1: 686 rows, 686 of them whole, taken as built", printed)
        self.assertIn("r2b_self: 324 rows indexed, taken as built", printed)
        self.assertIn("state_captive_claims: 686 rows, 51 states, 44 columns, written, comments written", printed)
        self.assertIn("4 of 4 column counts are as built on the Mac", printed)
        self.assertEqual(printed.count("same order 38"), 4)

    HOSTED = ["databricks-bge-large-en", "databricks-gte-large-en", "databricks-qwen3-embedding-0-6b"]
    MANAGED = f"{FQ}.r1_managed"

    def test_with_the_hosted_models_listed_as_the_rerun_found_them_cell_8_builds_one_more_index(self):
        """What the rerun found. The owner's rerun listed three hosted embedding models among the serving endpoints, where
        the first look's Serving page was empty. The stand-in's fourth index searches with the Mac's vectors: this
        shows what the notebook does, not what a hosted model finds."""
        world = self.as_the_first_run_left_it()
        world.serving = ["some-chat-model"] + self.HOSTED
        ns, printed, stopped = W.run(world)
        self.assertIsNone(stopped, printed)
        self.assertEqual([name for _, name in world.made], [self.MANAGED])
        how = world.indexes[self.MANAGED].how
        self.assertEqual((how["embedding_model_endpoint_name"], how["embedding_source_column"],
                          how["payload_logging_enabled"], how["pipeline_type"]),
                         ("databricks-qwen3-embedding-0-6b", "text", False, "TRIGGERED"))
        self.assertIn("r1_managed: 686 rows indexed, ready after ", printed)
        self.assertIn("; embeddings by databricks-qwen3-embedding-0-6b", printed)
        self.assertEqual(printed.count("38 of 38 questions searched"), 8)
        ranked, record = intake.take(Path(self.folder) / "out" / "first-look")
        self.assertEqual(sorted(ranked), sorted(["R1", "R2a", "R2b", "R3", "R1m", "R3m", "R1h", "R3h"]))
        self.assertEqual(record["hosted_embedding_models_listed"], self.HOSTED[::-1])       # in the order ruled
        self.assertEqual(record["hosted_embedding_model_used"], "databricks-qwen3-embedding-0-6b")
        self.assertEqual(record["counts"], {"indexes_made": 1, "syncs_started": 0})
        self.assertEqual(guard.identifier_hits(printed.replace(self.folder, "") + json.dumps(record)), [])

        # ... and again from cell 1, as the workspace stands after the rerun: the fourth index is taken as built.
        world.changes.clear()
        world.made.clear()
        ns, printed, stopped = W.run(world)
        self.assertIsNone(stopped, printed)
        self.assertEqual(world.changes, [])
        self.assertIn("r1_managed: 686 rows indexed, taken as built; embeddings by databricks-qwen3-embedding-0-6b",
                      printed)
        self.assertEqual(printed.count("taken as built"), 8)            # four tables and four indexes
        self.assertEqual(printed.count("38 of 38 questions searched"), 8)

    def test_from_nothing_the_fourth_index_waits_its_turn_like_the_others(self):
        world = W.World(self.folder)
        world.serving = list(self.HOSTED)
        ns, printed, stopped = W.run(world, last="8")
        self.assertIsNone(stopped, printed)
        self.assertEqual([name for _, name in world.made],
                         [f"{FQ}.r1_self", f"{FQ}.r2a_self", f"{FQ}.r2b_self", self.MANAGED])
        times = [at for at, _ in world.made]
        self.assertEqual(times[:3], [0, 100, 200])
        self.assertGreaterEqual(times[3], 300)          # not before the third index's update had ended

    def test_the_model_is_the_first_listed_in_the_order_ruled(self):
        for listed, used in ((self.HOSTED[:2], "databricks-gte-large-en"), (self.HOSTED[:1], "databricks-bge-large-en")):
            world = self.as_the_first_run_left_it()
            world.serving = listed
            ns, printed, stopped = W.run(world, last="8")
            self.assertIsNone(stopped, printed)
            self.assertEqual(world.indexes[self.MANAGED].how["embedding_model_endpoint_name"], used)
            self.assertEqual("512 tokens" in printed, used == "databricks-bge-large-en")

    def test_control_with_no_hosted_model_listed_nothing_is_built_and_cell_9_is_skipped(self):
        """Said before running: with the listing empty, as stop 3a expected of Free Edition, no fourth index is
        made, cell 9 says it was skipped, and the download holds the four arms of the Mac's vectors only."""
        world = self.as_the_first_run_left_it()
        ns, printed, stopped = W.run(world)
        self.assertIsNone(stopped, printed)
        self.assertEqual(world.made, [])
        self.assertIn("no hosted embedding model is listed as a serving endpoint", printed)
        self.assertIn("skipped: there is no Databricks-made index", printed)
        ranked, _ = intake.take(Path(self.folder) / "out" / "first-look")
        self.assertEqual(sorted(ranked), ["R1", "R2a", "R2b", "R3"])

    def test_control_a_table_with_one_changed_row_is_written_again_and_its_index_synced(self):
        """Said before running: with one row of r2a's table changed, the rerun writes r2a's table, once, and
        starts one sync, of r2a_self. It writes no other chunk table and syncs no other index."""
        world = self.as_the_first_run_left_it()
        table = world.tables[f"{FQ}.r2a"]
        at = table.columns.index("text")
        table.rows[5] = table.rows[5][:at] + ("changed",) + table.rows[5][at + 1:]
        ns, printed, stopped = W.run(world, last="6")
        self.assertIsNone(stopped, printed)
        mine = [c for c in world.changes if "claims" not in c[1]]
        self.assertEqual(mine, [("table written", f"{FQ}.r2a"), ("sync started", f"{FQ}.r2a_self")])
        self.assertIn("r2a: 634 rows, 634 of them whole, written", printed)
        self.assertIn("r2a_self: 634 rows indexed, ready after", printed)

    def test_control_without_the_two_checks_a_rerun_writes_every_table_and_syncs_every_index(self):
        """Said before running: with `keep_or_write`'s check and `build`'s check taken out, the rerun writes all
        four tables and starts three syncs, so the counts the tests above read as zero are not always zero."""
        text = W.change(W.change(W.notebook(), KEEP_TABLE, ""), TAKE_AS_BUILT, "")
        world = self.as_the_first_run_left_it()
        ns, printed, stopped = W.run(world, text, last="6")
        self.assertIsNone(stopped, printed)
        self.assertEqual(sum(kind == "table written" for kind, _ in world.changes), 4)
        self.assertEqual(sum(kind == "sync started" for kind, _ in world.changes), 3)
        self.assertNotIn("taken as built", printed)

    def test_a_table_spark_cannot_compare_is_kept_on_its_count_and_the_line_says_so(self):
        world = self.as_the_first_run_left_it()
        world.cant_compare = True
        ns, printed, stopped = W.run(world, last="4")
        self.assertIsNone(stopped, printed)
        self.assertEqual(world.changes, [])
        self.assertIn("r1: 686 rows, 686 of them whole, taken as built (same count, rows not compared "
                      "(AnalysisException))", printed)

    def test_a_table_without_its_change_feed_has_it_turned_on_and_is_not_written(self):
        world = self.as_the_first_run_left_it()
        del world.tables[f"{FQ}.r1"].properties["delta.enableChangeDataFeed"]
        ns, printed, stopped = W.run(world, last="4")
        self.assertEqual(world.changes, [("table property set", f"{FQ}.r1")])

    def test_new_comments_are_written_to_a_table_for_genie_whose_rows_are_kept(self):
        world = self.as_the_first_run_left_it()
        W.run(world, last="4b")
        world.tables["workspace.default.state_captive_claims"].properties["baseline.columns_sha256"] = "0" * 64
        world.changes.clear()
        ns, printed, stopped = W.run(world, last="4b")
        self.assertNotIn("table written", {kind for kind, _ in world.changes})
        self.assertIn("state_captive_claims: 686 rows, 51 states, 44 columns, taken as built, comments written", printed)

    def test_without_the_sdk_the_notebook_goes_by_the_indexes_own_state(self):
        world = W.World(self.folder)
        world.sdk = False
        ns, printed, stopped = W.run(world)
        self.assertIsNone(stopped, printed)
        self.assertIn("  r1_self: ONLINE_NO_PENDING_UPDATE, pipeline not readable (ImportError), rows 686", printed)
        self.assertEqual([at for at, _ in world.made], [0, 100, 200])
        self.assertIn("no hosted embedding model is listed", printed)

    def test_control_a_claims_file_spark_reads_a_column_of_as_null_stops_cell_4b(self):
        """Said before running: with every read date in the uploaded claims file made unreadable as a date, the
        table still has 686 rows over 51 states, and cell 4b stops on the one count that is no longer right."""
        with tempfile.TemporaryDirectory() as d:
            for p in Path(self.folder).iterdir():
                if p.is_file():
                    shutil.copy(p, d)
            rows = [json.loads(line) for line in (Path(d) / "claims.jsonl").read_text(encoding="utf-8").splitlines()]
            for r in rows:
                r["read_date"] = None                           # what Spark makes of a date it can't parse
            (Path(d) / "claims.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
            world = W.World(d)
            text = re.sub(r'"claims.jsonl": "[0-9a-f]{64}"', '"claims.jsonl": "%s"' % hashlib.sha256(
                (Path(d) / "claims.jsonl").read_bytes()).hexdigest(), W.notebook())
            ns, printed, stopped = W.run(world, text, last="4b")
        self.assertIn("state_captive_claims: 686 rows, 51 states, 44 columns, written", printed)
        self.assertIn("3 of 4 column counts are as built on the Mac", printed)
        self.assertEqual(str(stopped), "STOP: the table for Genie has other counts than the file for: "
                                       "['read_date IS NOT NULL']")

    def test_a_search_answer_with_no_score_stops_cell_7_with_the_columns_names(self):
        world = self.as_the_first_run_left_it()
        world.scores = False
        ns, printed, stopped = W.run(world, last="7")
        self.assertEqual(str(stopped), "STOP: a search's answer has the columns ['chunk_id'], not chunk_id and score")

    def test_the_tear_down_does_nothing_unless_asked_and_then_removes_what_the_notebook_made(self):
        world = self.as_the_first_run_left_it()
        ns, printed, stopped = W.run(world)
        self.assertNotIn("deleted", {kind.split()[-1] for kind, _ in world.changes})
        text = W.change(W.notebook(), "TEAR_DOWN = False ", "TEAR_DOWN = True  ")
        ns, printed, stopped = W.run(world, text)
        self.assertIsNone(stopped, printed)
        self.assertEqual((world.indexes, world.endpoints, world.tables), ({}, {}, {}))

    def test_the_tear_down_the_runbook_gives_is_cells_1_to_5_then_13_and_writes_nothing_first(self):
        world = self.as_the_first_run_left_it()
        W.run(world, last="4b")
        world.changes.clear()
        text = W.change(W.notebook(), "TEAR_DOWN = False ", "TEAR_DOWN = True  ")
        ns, printed, stopped = W.run(world, text, last="5")
        self.assertEqual((stopped, world.changes), (None, []))
        ns, printed, stopped = W.run(world, text, first="13", ns=ns)
        self.assertIsNone(stopped, printed)
        self.assertEqual((world.indexes, world.endpoints, world.tables), ({}, {}, {}))
        self.assertIn("To remove everything, set `TEAR_DOWN = True` in cell 2, run cells 1 to 5, then cell 13.",
                      (upload.ROOT / "docs" / "runbook.md").read_text(encoding="utf-8"))


class TheNotebooksText(unittest.TestCase):
    def test_every_piece_a_control_takes_out_is_in_the_notebook_once(self):
        text = W.notebook()
        for piece in (FAILURE_CHECK, WAIT_FOR_UPDATE, QUIET_BEFORE_MAKING, TAKE_AS_BUILT, KEEP_TABLE):
            self.assertEqual(text.count(piece), 1, piece)

    def test_the_steps_are_the_ones_the_runbook_numbers(self):
        self.assertEqual(list(dict.fromkeys(label for label, _ in W.cells())),
                         ["1", "2", "3", "4", "4b", "5", "6", "7", "8", "9", "10", "11", "12", "13"])

    def test_the_state_names_are_the_ones_databricks_pages_list(self):
        """docs/sources.md, S8 and S9, record the pages. A name not on them would never match."""
        index_states = {"PROVISIONING", "PROVISIONING_ENDPOINT", "PROVISIONING_INDEX", "PROVISIONING_PIPELINE_RESOURCES",
                        "PROVISIONING_INITIAL_SNAPSHOT", "ONLINE", "ONLINE_CONTINUOUS_UPDATE", "ONLINE_TRIGGERED_UPDATE",
                        "ONLINE_NO_PENDING_UPDATE", "ONLINE_DIRECT_ACCESS", "OFFLINE", "OFFLINE_FAILED",
                        "ONLINE_PIPELINE_FAILED", "ONLINE_UPDATING_PIPELINE_RESOURCES", "DOWNLOADING"}
        pipeline_states = {"DEPLOYING", "STARTING", "RUNNING", "STOPPING", "DELETED", "RECOVERING", "FAILED",
                           "RESETTING", "IDLE"}
        update_states = {"QUEUED", "CREATED", "WAITING_FOR_RESOURCES", "INITIALIZING", "RESETTING",
                         "SETTING_UP_TABLES", "RUNNING", "STOPPING", "COMPLETED", "FAILED", "CANCELED"}
        f = index_functions(small_world())
        self.assertIn(f["IDLE"], index_states)
        self.assertEqual(f["PIPELINE_STATES"], pipeline_states)
        self.assertEqual(f["UPDATE_RUNNING"], update_states - {"COMPLETED", "FAILED", "CANCELED"})
        self.assertEqual({s for s in index_states if f["failure"]({"state": s, "pipeline": None, "update": None})},
                         {"OFFLINE_FAILED", "ONLINE_PIPELINE_FAILED"})
        sources = (upload.ROOT / "docs" / "sources.md").read_text(encoding="utf-8")
        for name in index_states | pipeline_states | update_states | {"detailed_state", "failed_status", "error_code",
                                                                      "indexed_row_count", "pipeline_id",
                                                                      "latest_updates"}:
            self.assertTrue(re.search(r"[`.]" + name + "`", sources), name)

    def test_the_notebook_prints_no_message_and_reads_no_address(self):
        text = W.notebook()
        for word in ('"message"', "error_message", "index_url", "workspaceUrl", "browserHostName", "current_user"):
            self.assertNotIn(word, text, word)


if __name__ == "__main__":
    unittest.main()
