"""The path from chunk file to table: the made-up questions, exact search, the stand-in, the upload files, the
notebook and the intake. What must not leave the Mac is in tests/test_frozen.py."""
import hashlib
import json
import re
import shutil
import tempfile
import unittest
from pathlib import Path

from baseline import ask, chunks, exact, guard, intake, key, public, results, similar, slices, standin, upload
from tests.util import NEEDS_ASK, NEEDS_HASHES, NEEDS_KEY

ROOT = Path(__file__).resolve().parent.parent


class PublicQuestions(unittest.TestCase):
    def setUp(self):
        self.claims = {cid for d in slices.load_all().values() for cid in d["page"]["lines"]}
        self.questions = public.load(claim_ids=self.claims)

    def test_they_are_whole_and_their_kinds_fit_their_states(self):
        self.assertEqual(len(self.questions), 38)
        want = {"one_state": 1, "two_states": 2, "three_states": 3, "no_state_named": 0}
        for q in self.questions:
            if q["kind"] in want:
                self.assertEqual(len(q["states"]), want[q["kind"]], q["id"])

    @NEEDS_KEY
    def test_none_is_written_from_a_claim_the_test_set_needs(self):
        needed = {i for c in key.load_cases() for g in c["must_cite"] for i in g}
        mine = {i for q in self.questions for g in q["must_cite"] for i in g}
        self.assertEqual(mine & needed, set())

    @NEEDS_HASHES
    def test_none_holds_a_test_set_questions_words(self):
        text = public.QUESTIONS.read_text(encoding="utf-8")
        self.assertEqual(guard.question_hits(text, guard.load_hashes()), [])

    def test_their_states_are_what_asks_own_function_finds(self):
        states_in = ask.states_module().states_in       # Ask's own file with the clone at hand, else the copy
        self.assertEqual([q["id"] for q in self.questions if states_in(q["question"]) != q["states"]], [])

    @NEEDS_ASK
    def test_none_is_too_close_to_a_test_set_question(self):
        """Numbers and made-up ids only. The bars are in baseline/similar.py, fixed before the first run."""
        found = similar.compare(self.questions, [c["question"] for c in ask.test_set()],
                                ask.states_module().states_in, slices.state_names())
        self.assertEqual(found["too_close"], [])

    def test_control_a_copy_and_a_near_copy_are_too_close(self):
        names = slices.state_names()

        def states_in(text):
            return sorted(c for c, n in names.items() if n in text)
        made_up_test_set = ["What made-up levy does Vermont put on purple harbour ferries each spring?"]
        for text in (made_up_test_set[0],                                                       # a copy
                     "Each spring, what levy does Vermont put on purple harbour ferries?",      # the same, moved
                     "Which made-up levy would Ohio put on purple harbour ferries each autumn?"):  # another state
            q = [{"id": "PQ-01", "question": text, "states": states_in(text)}]
            self.assertEqual(similar.compare(q, made_up_test_set, states_in, names)["too_close"], ["PQ-01"], text)
        far = [{"id": "PQ-01", "question": "Does Vermont license canal pilots?", "states": ["VT"]}]
        self.assertEqual(similar.compare(far, made_up_test_set, states_in, names)["too_close"], [])

    def test_control_a_question_with_a_claim_the_index_lacks_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            doc = json.loads(public.QUESTIONS.read_text(encoding="utf-8"))
            doc["questions"][0]["must_cite"] = [["AK-NOSUCH"]]
            p = Path(d) / "q.json"
            p.write_text(json.dumps(doc), encoding="utf-8")
            with self.assertRaises(public.PublicError):
                public.load(p, claim_ids=self.claims)


class ExactSearch(unittest.TestCase):
    def test_order_ties_and_the_state_filter(self):
        rows = [{"chunk_id": c, "state": s} for c, s in (("VT-B", "VT"), ("VT-A", "VT"), ("TX-A", "TX"))]
        vectors = [[1.0, 0.0], [1.0, 0.0], [0.6, 0.8]]
        self.assertEqual(exact.search([1.0, 0.0], rows, vectors), [("VT-A", 1.0), ("VT-B", 1.0), ("TX-A", 0.6)])
        self.assertEqual(exact.search([0.0, 1.0], rows, vectors, top=1), [("TX-A", 0.8)])
        self.assertEqual(exact.search([1.0, 0.0], rows, vectors, states={"TX"}), [("TX-A", 0.6)])

    def test_the_committed_vectors_are_one_to_a_chunk_of_length_1_and_as_recorded(self):
        record = json.loads((exact.VECTORS / "SOURCE.json").read_text(encoding="utf-8"))
        self.assertEqual(record["model"]["revision"], "97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3")
        for name, want in (("r1", 686), ("r2a", 634), ("r2b", 324)):
            rows, vectors = exact.load(name)
            self.assertEqual((len(rows), len(vectors), len(vectors[0])), (want, want, 1024))
            self.assertEqual(record["files"][f"{name}.f32"]["rows_nearest_to_themselves"], want)
            for v in vectors[::50]:
                self.assertAlmostEqual(sum(x * x for x in v), 1.0, places=4)

    def test_a_chunk_is_nearest_to_itself_and_the_filter_keeps_to_its_state(self):
        """Public data only: chunks stand in for queries. No question is embedded at stop 2."""
        rows, vectors = exact.load("r1")
        for i in range(0, len(rows), 49):
            self.assertEqual(exact.search(vectors[i], rows, vectors, top=1)[0][0], rows[i]["chunk_id"])
        queries = {"PQ-01": vectors[0], "PQ-02": vectors[300]}
        found = {"PQ-01": [rows[0]["state"]], "PQ-02": []}
        ranked = exact.run(queries, found)
        results.check(ranked, ["PQ-01", "PQ-02"])
        self.assertEqual(sorted(ranked), ["R1", "R2a", "R2b", "R3"])
        self.assertTrue(all(cid.startswith(rows[0]["state"] + "-") for cid, _ in ranked["R3"]["PQ-01"]))
        self.assertEqual(ranked["R3"]["PQ-02"], ranked["R1"]["PQ-02"])          # no state found: no filter
        self.assertEqual(len(ranked["R2b"]["PQ-01"]), 20)

    def test_control_a_changed_vector_file_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            shutil.copytree(exact.VECTORS, Path(d) / "v")
            p = Path(d) / "v" / "r2b.f32"
            data = bytearray(p.read_bytes())
            data[5] ^= 1
            p.write_bytes(bytes(data))
            with self.assertRaises(exact.VectorError):
                exact.load("r2b", Path(d) / "v")

    def test_control_vectors_made_from_another_chunk_file_are_refused(self):
        with tempfile.TemporaryDirectory() as d:
            shutil.copytree(exact.VECTORS, Path(d) / "v")
            p = Path(d) / "v" / "SOURCE.json"
            doc = json.loads(p.read_text(encoding="utf-8"))
            doc["files"]["r1.f32"]["chunk_file_sha256"] = "0" * 64
            p.write_text(json.dumps(doc), encoding="utf-8")
            with self.assertRaises(exact.VectorError):
                exact.load("r1", Path(d) / "v")


class Rebuild(unittest.TestCase):
    def test_the_stand_ins_committed_results_and_tables_are_rebuilt_byte_for_byte(self):
        self.assertEqual(standin.problems(), [])

    def test_control_a_changed_number_in_a_committed_table_is_caught(self):
        real = standin.OUT
        with tempfile.TemporaryDirectory() as d:
            shutil.copytree(real, Path(d) / "s")
            p = Path(d) / "s" / "tables.md"
            text = p.read_text(encoding="utf-8")
            row = re.search(r"\| R1 \| 5 \| (\d+) of 40", text)
            p.write_text(text.replace(row.group(0), f"| R1 | 5 | {int(row.group(1)) + 1} of 40", 1), encoding="utf-8")
            standin.OUT = Path(d) / "s"
            try:
                self.assertEqual(standin.problems(), ["results/standin_public/tables.md is not what the code rebuilds"])
            finally:
                standin.OUT = real

    def test_the_stand_in_is_run_on_made_up_questions_only(self):
        data = (standin.OUT / "results.jsonl").read_bytes()
        self.assertNotIn(guard.CASE_PREFIX.encode(), data)
        results.parse(data, [q["id"] for q in public.load()])

    def test_the_upload_manifest_and_the_notebooks_hashes_are_rebuilt(self):
        self.assertEqual(upload.problems(), [])

    def test_control_a_notebook_with_another_hash_is_caught(self):
        text = upload.NOTEBOOK.read_text(encoding="utf-8")
        stamped = upload.notebook_hashes(text)
        manifest = json.loads(upload.MANIFEST.read_text(encoding="utf-8"))["files"]
        self.assertEqual({n: h for n, h in stamped.items() if h}, {n: f["sha256"] for n, f in manifest.items()})
        changed = text.replace(stamped["r1.jsonl"], "0" * 64)
        self.assertNotEqual(upload.stamp(changed, upload.build()), changed)


class UploadHoldsPublicDataOnly(unittest.TestCase):
    def test_the_upload_files_are_the_chunks_with_vectors_and_the_made_up_questions(self):
        files = upload.build()
        self.assertEqual(sorted(files), ["claims.jsonl", "claims_columns.json", "local_exact.jsonl",
                                         "public_query_vectors.jsonl", "public_questions.jsonl",
                                         "r1.jsonl", "r2a.jsonl", "r2b.jsonl"])                 # the last six are stop 2's
        ids = [q["id"] for q in public.load()]
        self.assertEqual(sorted(results.parse(files["local_exact.jsonl"], ids)), ["R1", "R2a", "R2b", "R3"])
        up = [json.loads(line) for line in files["public_query_vectors.jsonl"].decode("utf-8").splitlines()]
        self.assertEqual([(r["id"], len(r["vector"])) for r in up], [(i, 1024) for i in ids])
        for name in chunks.FILES:
            rows = chunks.load(name)
            up = [json.loads(line) for line in files[name].decode("utf-8").splitlines()]
            self.assertEqual([{k: v for k, v in r.items() if k != "vector"} for r in up], rows)
            self.assertTrue(all(len(r["vector"]) == 1024 for r in up[::40]))
        _, vectors = exact.load("r1")
        first = json.loads(files["r1.jsonl"].decode("utf-8").splitlines()[0])["vector"]
        import array
        self.assertEqual(array.array("f", first).tolist(), vectors[0])              # reads back to the same float32
        qs = [json.loads(line) for line in files["public_questions.jsonl"].decode("utf-8").splitlines()]
        self.assertTrue(all(set(q) == {"id", "question", "states"} and q["id"].startswith("PQ-") for q in qs))

    @NEEDS_KEY
    def test_nothing_made_from_the_test_set_is_in_them(self):
        hashes = guard.load_hashes()
        needed_cases = [c["id"].encode() for c in key.load_cases()]
        for name, data in upload.build().items():
            self.assertFalse(any(cid in data for cid in needed_cases), name)
            self.assertNotIn(b"must_cite", data)
            self.assertEqual(guard.question_hits(data.decode("utf-8"), hashes), [], name)


class QuestionVectors(unittest.TestCase):
    def test_control_a_changed_question_without_new_vectors_is_refused(self):
        real = public.QUESTIONS
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "questions.json"
            p.write_bytes(real.read_bytes().replace(b"Minnesota", b"Minnesota ", 1))
            public.QUESTIONS = p
            try:
                with self.assertRaises(exact.VectorError):
                    upload.public_query_vectors()
            finally:
                public.QUESTIONS = real

    def test_control_a_changed_vector_file_is_refused(self):
        real = upload.PUBLIC_VECTORS
        with tempfile.TemporaryDirectory() as d:
            shutil.copy(real, Path(d) / real.name)
            shutil.copy(real.with_suffix(".json"), Path(d) / "query_vectors.json")
            data = bytearray((Path(d) / real.name).read_bytes())
            data[9] ^= 1
            (Path(d) / real.name).write_bytes(bytes(data))
            upload.PUBLIC_VECTORS = Path(d) / real.name
            try:
                with self.assertRaises(exact.VectorError):
                    upload.public_query_vectors()
            finally:
                upload.PUBLIC_VECTORS = real


class Notebook(unittest.TestCase):
    def setUp(self):
        self.text = upload.NOTEBOOK.read_text(encoding="utf-8")

    def test_it_is_python_and_a_databricks_notebook(self):
        compile(self.text, "notebook", "exec")
        self.assertTrue(self.text.startswith("# Databricks notebook source\n"))

    def test_it_names_no_case_reads_no_key_and_makes_no_token_by_hand(self):
        for word in (guard.CASE_PREFIX, "must_cite", "states_found", "dbutils.secrets", "getContext", "apiToken", "api_token",
                     "personal_access_token"):
            self.assertNotIn(word, self.text, word)

    def test_every_index_is_made_with_query_logging_off_and_triggered_sync(self):
        """One place makes every index, with a second form for a client that doesn't take the argument, which
        then turns logging off after. tests/test_notebook.py reads what the stand-in's indexes were made with."""
        self.assertEqual(self.text.count("create_delta_sync_index("), 2)
        self.assertEqual(self.text.count("payload_logging_enabled=False"), 2)
        self.assertEqual(self.text.count('pipeline_type="TRIGGERED"'), 1)
        self.assertNotIn("payload_logging_enabled=True", self.text)
        self.assertNotIn("CONTINUOUS", self.text)
        self.assertNotIn("create_direct_access_index", self.text)

    def test_the_hosted_models_are_tried_in_the_order_ruled(self):
        self.assertIn('ORDER = ["databricks-qwen3-embedding-0-6b", "databricks-gte-large-en", '
                      '"databricks-bge-large-en"]', self.text)


class Intake(unittest.TestCase):
    def folder(self, d, lines, record):
        data = ("\n".join(lines) + "\n").encode()
        (Path(d) / "results.jsonl").write_bytes(data)
        (Path(d) / "results.sha256").write_text(hashlib.sha256(data).hexdigest() + "  results.jsonl\n")
        (Path(d) / "run_record.json").write_text(json.dumps(record))
        return d

    def lines(self):
        return results.dump({"R1m": {q["id"]: [("AK-DOM", 0.5)] for q in public.load()}}).decode().splitlines()

    def test_a_whole_download_is_taken(self):
        with tempfile.TemporaryDirectory() as d:
            ranked, record = intake.take(self.folder(d, self.lines(), {"run_id": "x"}))
            self.assertEqual(len(ranked["R1m"]), 38)

    def test_control_text_a_frozen_case_a_wrong_hash_and_an_identifier_are_each_refused(self):
        good = self.lines()
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(results.ResultsError):
                intake.take(self.folder(d, [good[0].replace('"AK-DOM"', '"some words of text"')] + good[1:], {}))
            with self.assertRaises(intake.IntakeError):
                intake.take(self.folder(d, [good[0].replace("PQ-01", guard.case_ids(1)[0])] + good[1:], {}))
            self.folder(d, good, {})
            (Path(d) / "results.sha256").write_text("0" * 64 + "  results.jsonl\n")
            with self.assertRaises(intake.IntakeError):
                intake.take(d)
            with self.assertRaises(intake.IntakeError):
                intake.take(self.folder(d, good, {"host": "dbc-12345678-9abc." + "cloud.databricks" + ".com"}))


class TheMadeUpQuestionsVectors(unittest.TestCase):
    """Until stop 3b this was `WhatStopTwoHasNotDone`: no test-set question embedded, no result naming a frozen
    case, nothing from Databricks. The owner's word for stop 3b changed all three, and tests/test_frozen.py now
    holds what stands in their place: the questions' vectors stay in private/, only results/frozen/ names a
    frozen case, and the download is the three files as downloaded."""

    def test_the_committed_question_vectors_are_the_38_made_up_ones(self):
        record = json.loads(upload.PUBLIC_VECTORS.with_suffix(".json").read_text(encoding="utf-8"))
        self.assertEqual(record["rows"], 38)
        self.assertEqual(record["questions_sha256"], hashlib.sha256(public.QUESTIONS.read_bytes()).hexdigest())
        self.assertEqual(sorted(upload.public_query_vectors()), [q["id"] for q in public.load()])


if __name__ == "__main__":
    unittest.main()
