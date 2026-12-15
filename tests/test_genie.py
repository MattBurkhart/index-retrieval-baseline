"""The table of public claims for Genie, its instructions and its made-up questions."""
import copy
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from baseline import ask, genie, guard, key, similar, slices, upload
from tests.util import NEEDS_ASK, NEEDS_HASHES, NEEDS_KEY, NEEDS_RECORD

ROOT = Path(__file__).resolve().parent.parent

# The first 16 characters of the SHA-256 of each Genie question's text, as the research chat read it against the
# 75 on 13 December 2026. Changed only after a new reading.
AS_READ = {"GQ-01": "8a60d5e8a7e16dd7", "GQ-02": "bd94c520ae765f08", "GQ-03": "7d15d2ceabd1799f",
           "GQ-04": "4c498b4d14fa8880", "GQ-05": "7c0f6da976976801", "GQ-06": "689a57828abc3c53",
           "GQ-07": "6c410b3659d3f41a", "GQ-08": "118409b69549e748", "GQ-09": "e98b1b8b86bae190",
           "GQ-10": "e7e6c6e8341ff72c", "GQ-11": "1c949fe741cca5b8"}


class TheTable(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.slices = slices.load_all()
        cls.rows = genie.rows(cls.slices)
        cls.claims = [(code, cid, line) for code, s in cls.slices.items() for cid, line in s["page"]["lines"].items()]

    def test_it_has_one_row_a_claim_in_the_slices_order(self):
        self.assertEqual(len(self.rows), 686)
        self.assertEqual(len(self.rows), len(self.claims))
        self.assertEqual([r["state"] for r in self.rows], [code for code, _, _ in self.claims])
        self.assertEqual(len({r["state"] for r in self.rows}), 51)
        self.assertTrue(all(tuple(r) == tuple(genie.NAMES) for r in self.rows))

    def test_every_field_of_a_claim_is_a_column_or_one_of_the_three_labels_left_out(self):
        seen = {k for _, _, line in self.claims for k in line}
        self.assertEqual(seen - genie.known_fields(), set())
        laid_out = {key_ for _, _, key_, _ in genie.COLUMNS}
        self.assertEqual({k for k in seen if k not in laid_out} - {"id", "dep", "src", "t"}, set())

    def test_the_values_are_the_slices_own(self):
        """Text and lists are copied unchanged. An empty text or list in a slice is a null or an empty list."""
        text = {name: k for name, _, k, _ in genie.COLUMNS if k in genie._SCALARS.values()}
        lists = {name: k for name, _, k, _ in genie.COLUMNS if k in genie._LISTS.values()}
        self.assertEqual((len(text), len(lists)), (len(genie._SCALARS), len(genie._LISTS)))
        for row, (_, _, line) in zip(self.rows, self.claims):
            for name, k in text.items():
                self.assertEqual(row[name], line.get(k) or None)
            for name, k in lists.items():
                self.assertEqual(row[name], line.get(k) or [])
            self.assertEqual((row["kind"], row["grade"], row["read_date"]), (line["kind"], line["grade"], line["read"]))
            self.assertEqual((row["not_settled"], row["unpublished_source"]), (bool(line["ns"]), bool(line["unpub"])))

    def test_the_tier_and_the_citations_are_read_from_the_slices_own_lists(self):
        for row, (code, _, line) in zip(self.rows, self.claims):
            s = self.slices[code]
            tier = None if line["t"] is None else s["meta"]["tiers"][line["t"]]
            self.assertEqual((row["tier"], row["tier_meaning"]), (tier and tier["k"], tier and tier["w"]))
            cits = {src["id"]: src.get("cit") for src in s["page"]["sources"]}
            self.assertEqual(len(row["citations"]), len({cits[i] for i in line.get("src") or [] if cits[i]}))
            self.assertTrue(all(any(c.startswith(cits[i]) for i in line["src"] if cits[i]) for c in row["citations"]))

    def test_it_holds_no_record_label(self):
        ids = {cid for _, cid, _ in self.claims}
        sources = {src["id"] for s in self.slices.values() for src in s["page"]["sources"]}
        data = genie.rows_file(self.rows).decode("utf-8")
        self.assertEqual([r for r in self.rows if genie.labels_in(r, ids)], [])
        self.assertEqual([i for i in sources if i in data], [])                    # no source's id, anywhere
        whole = {v for r in self.rows for v in genie._strings([json.loads(x) if n.endswith("_json") and x else x
                                                               for n, x in r.items()])}
        self.assertEqual(whole & ids, set())                                       # no claim's id as a value
        self.assertNotIn('"id"', data)
        self.assertNotIn('"dep"', data)
        self.assertNotIn("-SITE-", data)

    def test_control_a_planted_label_is_caught_and_stops_the_build(self):
        ids = {cid for _, cid, _ in self.claims}
        source = next(iter(self.slices.values()))["page"]["sources"][0]["id"]
        clean = dict(self.rows[0])
        self.assertEqual(genie.labels_in(clean, ids), [])
        self.assertEqual(genie.labels_in(dict(clean, note="AK-DOM"), ids), ["AK-DOM"])
        self.assertEqual(genie.labels_in(dict(clean, note=f"see {source} for it"), ids), [source])
        record = "Q" + "-SITE-" + "421"                 # a working record's id, built from pieces
        self.assertEqual(genie.labels_in(dict(clean, notes=["ruled in " + record]), ids), [record])
        self.assertEqual(genie.labels_in(dict(clean, later_json=json.dumps([{"w": source}])), ids), [source])
        planted = copy.deepcopy(self.slices)
        first = next(iter(planted["AK"]["page"]["lines"].values()))
        first["note"] = "AL-DOM"
        with self.assertRaises(genie.GenieError):
            genie.rows(planted)

    def test_control_a_claim_with_a_field_the_table_does_not_lay_out_stops_the_build(self):
        planted = copy.deepcopy(self.slices)
        next(iter(planted["AK"]["page"]["lines"].values()))["brand_new_field"] = "x"
        with self.assertRaises(genie.GenieError):
            genie.rows(planted)

    def test_the_upload_files_are_the_table_and_its_columns(self):
        files = upload.build()
        self.assertEqual([json.loads(line) for line in files["claims.jsonl"].decode("utf-8").splitlines()], self.rows)
        columns = json.loads(files["claims_columns.json"])
        self.assertEqual((columns["schema"], columns["table"]), ("default", "state_captive_claims"))
        self.assertEqual([c["name"] for c in columns["columns"]], list(genie.NAMES))
        self.assertEqual({c["type"] for c in columns["columns"]}, {"string", "boolean", "date", "array<string>"})
        self.assertTrue(all(c["comment"] and "'" not in c["comment"] for c in columns["columns"]))
        self.assertNotIn("'", columns["comment"])
        self.assertEqual(columns["checks"], {"not_settled = true": 10, "read_date IS NOT NULL": 557,
                                             "value IS NOT NULL": sum(r["value"] is not None for r in self.rows),
                                             "size(citations) > 0": sum(bool(r["citations"]) for r in self.rows)})
        self.assertTrue(all(n > 0 for n in columns["checks"].values()))           # so a column read as null shows
        manifest = json.loads(upload.MANIFEST.read_text(encoding="utf-8"))["files"]
        self.assertEqual(manifest["claims.jsonl"]["rows"], 686)

    @NEEDS_KEY
    def test_nothing_made_from_the_test_set_is_in_it(self):
        data = genie.rows_file(self.rows) + genie.columns_file()
        self.assertEqual(guard.question_hits(data.decode("utf-8"), guard.load_hashes()), [])
        self.assertFalse(any(c["id"].encode() in data for c in key.load_cases()))
        self.assertEqual(guard.barred_hits(data.decode("utf-8"), guard.load_barred()), [])


class TheInstructions(unittest.TestCase):
    def setUp(self):
        self.text = genie.INSTRUCTIONS.read_text(encoding="utf-8")

    def test_the_file_is_what_the_builder_gives(self):
        self.assertEqual(genie.problems(), [])

    def test_it_covers_what_the_ruling_lists(self):
        for words in ("## 1. What the table holds", "## 3. What each column means", "Answer from this table only",
                      "answer exactly: not in this table", "One row a claim: 686 rows"):
            self.assertIn(words, self.text)
        for name in genie.NAMES:
            self.assertIn(f"| `{name}` |", self.text)

    def test_control_a_changed_file_is_caught(self):
        real = genie.INSTRUCTIONS
        with tempfile.TemporaryDirectory() as d:
            genie.INSTRUCTIONS = Path(d) / "i.md"
            try:
                genie.INSTRUCTIONS.write_text(self.text.replace("686 rows", "687 rows", 1), encoding="utf-8")
                self.assertEqual(genie.problems(), ["docs/genie_instructions.md is not what the builder gives"])
            finally:
                genie.INSTRUCTIONS = real


class TheGenieQuestions(unittest.TestCase):
    def setUp(self):
        self.questions = genie.load_questions()

    def test_they_are_about_ten_structured_and_one_the_table_cannot_answer(self):
        kinds = [q["kind"] for q in self.questions]
        self.assertEqual(len(kinds), 11)
        self.assertEqual(kinds.count("not_in_table"), 1)
        self.assertEqual(set(kinds), set(genie.GENIE_KINDS))

    def test_every_answer_is_what_its_query_gives_on_the_table(self):
        self.assertEqual(genie.question_problems(), [])
        self.assertTrue(all(q["answer"]["rows"] for q in self.questions if q["sql"]))

    def test_control_a_changed_answer_and_a_changed_row_are_each_caught(self):
        real = genie.QUESTIONS
        doc = json.loads(real.read_text(encoding="utf-8"))
        doc["questions"][0]["answer"]["rows"][0][1] += 1
        with tempfile.TemporaryDirectory() as d:
            genie.QUESTIONS = Path(d) / "q.json"
            try:
                genie.QUESTIONS.write_text(json.dumps(doc), encoding="utf-8")
                self.assertEqual(genie.question_problems(),
                                 ["GQ-01: its answer is not what its query gives on the table"])
            finally:
                genie.QUESTIONS = real
        db = genie.database(genie.rows()[:-1])                                     # the table less one row
        first = self.questions[0]
        self.assertNotEqual(genie.answer(db, first["sql"]), first["answer"])
        db.close()

    def test_the_queries_only_read_the_one_table(self):
        for q in self.questions:
            if q["sql"]:
                self.assertTrue(q["sql"].startswith("SELECT "), q["id"])
                self.assertIn(f"FROM {genie.TABLE}", q["sql"], q["id"])
                for word in (";", "INSERT", "UPDATE", "DELETE", "DROP", "CREATE", "ALTER", "workspace."):
                    self.assertNotIn(word, q["sql"], q["id"])

    @NEEDS_HASHES
    def test_none_holds_a_test_set_questions_words(self):
        text = genie.QUESTIONS.read_text(encoding="utf-8")
        self.assertEqual(guard.question_hits(text, guard.load_hashes()), [])

    def test_the_eleven_are_the_ones_the_research_chat_read_and_none_is_uploaded_or_embedded(self):
        """The research chat read all eleven against the 75 on 13 December 2026, and all passed. The reading was
        of these questions as they stood that day, so this test holds each one's text to that reading. A
        question that is new or changed fails it, and is read again before the hashes above are changed."""
        doc = json.loads(genie.QUESTIONS.read_text(encoding="utf-8"))
        self.assertTrue(doc["status"].startswith("READ by the research chat against the test set on 13 December 2026"))
        self.assertEqual({q["id"]: hashlib.sha256(q["question"].encode("utf-8")).hexdigest()[:16]
                          for q in self.questions}, AS_READ)
        changed = hashlib.sha256((self.questions[0]["question"] + " ").encode("utf-8")).hexdigest()[:16]
        self.assertNotEqual(changed, AS_READ["GQ-01"])                 # the control: a changed question differs
        files = upload.build()
        self.assertFalse(any("genie_questions" in name for name in files))
        for q in self.questions:
            self.assertFalse(any(q["question"].encode("utf-8") in data or q["id"].encode() in data
                                 for data in files.values()), q["id"])
        self.assertNotIn("GQ-", upload.NOTEBOOK.read_text(encoding="utf-8"))

    @NEEDS_RECORD
    def test_the_record_of_that_reading_says_all_eleven_pass(self):
        check = ROOT / "docs" / "build-record" / "Retrieval_Baseline_Stop3a_Check_2026-12-13.md"
        self.assertIn("All eleven pass.", check.read_text(encoding="utf-8"))

    def test_their_states_are_what_asks_own_function_finds(self):
        states_in = ask.states_module().states_in       # Ask's own file with the clone at hand, else the copy
        self.assertEqual([q["id"] for q in self.questions if states_in(q["question"]) != q["states"]], [])

    @NEEDS_ASK
    def test_none_is_too_close_to_a_test_set_question(self):
        """Numbers and made-up ids only. The bars are the 38's (baseline/similar.py). They are a screen."""
        found = similar.compare(self.questions, [c["question"] for c in ask.test_set()],
                                ask.states_module().states_in, slices.state_names())
        self.assertEqual(found["too_close"], [])


if __name__ == "__main__":
    unittest.main()
