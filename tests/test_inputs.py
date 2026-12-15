"""The inputs: the pinned state files, the claim layout, the chunk builders, the key and R0. Each with a control."""
import hashlib
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from baseline import ask, chunks, genie, guard, key, layout, public, r0, slices
from tests.util import NEEDS_ASK, NEEDS_KEY


class Slices(unittest.TestCase):
    def test_51_files_686_claims_every_hash_as_pinned(self):
        all_slices = slices.load_all()
        self.assertEqual(len(all_slices), 51)
        self.assertEqual(sum(len(d["page"]["lines"]) for d in all_slices.values()), 686)

    def test_control_a_changed_file_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            shutil.copytree(slices.SLICES, Path(d) / "s")
            p = Path(d) / "s" / "vermont.json"
            p.write_bytes(p.read_bytes().replace(b"Vermont", b"Vermont ", 1))
            with self.assertRaises(slices.SliceError):
                slices.load_all(Path(d) / "s")

    def test_control_a_changed_record_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            shutil.copytree(slices.SLICES, Path(d) / "s")
            p = Path(d) / "s" / "SOURCE.json"
            p.write_bytes(p.read_bytes() + b"\n")
            with self.assertRaises(slices.SliceError):
                slices.load_all(Path(d) / "s")


class ClaimLayout(unittest.TestCase):
    @NEEDS_ASK
    def test_all_686_claim_texts_are_asks_byte_for_byte(self):
        names = slices.state_names()
        ask_claim_text, ask_state_text = ask.claim_layout(lambda code: names[code])
        n = 0
        for code, d in slices.load_all().items():
            for line in d["page"]["lines"].values():
                self.assertEqual(layout.claim_text(line, d).encode(), ask_claim_text(line, d).encode(), line["id"])
                n += 1
            self.assertEqual(r0.state_text(d, names[code]), ask_state_text(d), code)
        self.assertEqual(n, 686)

    def test_asks_state_names_are_the_names_used_here(self):
        states = ask.states_module()                    # Ask's own file with the clone at hand, else the copy
        names = slices.state_names()
        self.assertEqual({c: n for c, n in names.items() if c != "DC"}, states.NAMES)
        self.assertEqual(names["DC"], "District of Columbia")
        self.assertEqual(r0.MAX_STATES, states.MAX_STATES)

    @NEEDS_ASK
    def test_control_a_changed_field_is_seen(self):
        names = slices.state_names()
        ask_claim_text, _ = ask.claim_layout(lambda code: names[code])
        d = slices.load_all()["VT"]
        line = dict(next(iter(d["page"]["lines"].values())))
        before = layout.claim_text(line, d)
        line["v"] = line["v"] + " (changed)"
        self.assertNotEqual(ask_claim_text(line, d), before)

    def test_the_state_line_is_in_front_of_every_chunk(self):
        names = slices.state_names()
        for name in chunks.FILES:
            for r in chunks.load(name):
                self.assertTrue(r["text"].startswith(f"{names[r['state']]} ({r['state']})\n\n"), r["chunk_id"])
                self.assertEqual(r["n_chars"], len(r["text"]))


class ChunkBuilders(unittest.TestCase):
    def test_the_committed_files_are_what_the_builder_gives(self):
        self.assertEqual(chunks.problems(), [])

    def test_the_counts(self):
        self.assertEqual([len(chunks.load(n)) for n in chunks.FILES], [686, 634, 324])

    def test_every_claim_is_in_exactly_one_r1_chunk(self):
        ids = [r["chunk_id"] for r in chunks.load("r1.jsonl")]
        claims = [cid for d in slices.load_all().values() for cid in d["page"]["lines"]]
        self.assertEqual(sorted(ids), sorted(claims))
        self.assertEqual(len(set(ids)), 686)

    def test_every_window_matches_the_cut_and_every_claim_is_held(self):
        all_slices = slices.load_all()
        for arm, (size, overlap) in chunks.WINDOWS.items():
            rows = chunks.load(f"{arm}.jsonl")
            for code, d in all_slices.items():
                body, spans = chunks.state_body(d)
                mine = sorted((r for r in rows if r["state"] == code), key=lambda r: r["seq"])
                self.assertEqual([r["start"] for r in mine], [i * (size - overlap) for i in range(len(mine))])
                self.assertEqual(mine[-1]["end"], len(body))
                held = set()
                for r in mine:
                    self.assertLessEqual(r["end"] - r["start"], size)
                    self.assertTrue(r["text"].endswith(body[r["start"]:r["end"]]))
                    self.assertTrue(r["claim_ids"], r["chunk_id"])
                    held.update(r["claim_ids"])
                self.assertEqual(held, set(spans), code)

    def test_no_chunk_is_over_the_indexs_limit(self):
        for name in chunks.FILES:
            self.assertLess(max(len(r["text"].encode()) for r in chunks.load(name)), chunks.MAX_TEXT_BYTES)

    def test_the_rule_for_what_a_window_holds(self):
        self.assertTrue(chunks.holds((0, 100), (50, 1050), 1000))           # exactly half of the claim
        self.assertFalse(chunks.holds((0, 100), (51, 1051), 1000))          # one character short of half
        self.assertFalse(chunks.holds((0, 100), (100, 1100), 1000))         # touching, nothing shared
        self.assertTrue(chunks.holds((0, 3000), (800, 1800), 1000))         # a long claim fills the window
        self.assertTrue(chunks.holds((500, 3500), (0, 1000), 1000))         # half of the window is the claim
        self.assertFalse(chunks.holds((501, 3501), (0, 1000), 1000))        # one character short of half

    def test_the_cut(self):
        self.assertEqual(chunks.windows(2500, 1000, 200), [(0, 1000), (800, 1800), (1600, 2500)])
        self.assertEqual(chunks.windows(1000, 1000, 200), [(0, 1000)])
        self.assertEqual(chunks.windows(1001, 1000, 200), [(0, 1000), (800, 1001)])
        self.assertEqual(chunks.windows(300, 1000, 200), [(0, 300)])

    def test_control_a_claim_held_by_no_window_stops_the_build(self):
        real = chunks.holds
        chunks.holds = lambda span, window, size: False
        try:
            with self.assertRaises(chunks.ChunkError):
                chunks.build()
        finally:
            chunks.holds = real

    def test_control_a_chunk_over_the_limit_stops_the_build(self):
        real = chunks.MAX_TEXT_BYTES
        chunks.MAX_TEXT_BYTES = 2000
        try:
            with self.assertRaises(chunks.ChunkError):
                chunks.build()
        finally:
            chunks.MAX_TEXT_BYTES = real

    def test_control_a_changed_chunk_file_is_refused_and_reported(self):
        with tempfile.TemporaryDirectory() as d:
            shutil.copytree(chunks.CHUNKS, Path(d) / "c")
            p = Path(d) / "c" / "r2a.jsonl"
            p.write_bytes(p.read_bytes().replace(b"Alaska", b"Alaska ", 1))
            with self.assertRaises(chunks.ChunkError):
                chunks.load("r2a.jsonl", Path(d) / "c")
            self.assertEqual(chunks.problems(Path(d) / "c"), ["r2a.jsonl is not what the builder gives"])


@NEEDS_KEY
class Key(unittest.TestCase):
    def setUp(self):
        self.cases = key.load_cases()
        self.found = key.load_states_found()

    def test_the_counts_the_plan_records(self):
        kinds = {}
        for c in self.cases:
            kinds[c["kind"]] = kinds.get(c["kind"], 0) + 1
        self.assertEqual(kinds, {"answer": 38, "answer_two": 6, "answer_with_advice": 2,
                                 "not_settled_or_none_found": 13, "decline": 16})
        self.assertEqual(sum(1 for c in self.cases if c["must_cite"]), 59)
        self.assertEqual(sum(len(c["must_cite"]) for c in self.cases), 66)
        self.assertTrue(all(not c["must_cite"] for c in self.cases if c["kind"] == "decline"))
        self.assertEqual(len({i for c in self.cases for g in c["must_cite"] for i in g}), 74)

    def test_every_needed_id_is_a_claim_and_the_files_hold_only_what_was_ruled(self):
        claims = {cid for d in slices.load_all().values() for cid in d["page"]["lines"]}
        self.assertLessEqual({i for c in self.cases for g in c["must_cite"] for i in g}, claims)
        self.assertTrue(all(set(c) == {"id", "kind", "must_cite"} for c in self.cases))
        self.assertEqual(sorted(self.found), [c["id"] for c in self.cases])
        codes = set(slices.load_all())
        self.assertTrue(all(isinstance(v, list) and set(v) <= codes for v in self.found.values()))

    @NEEDS_ASK
    def test_the_committed_files_are_what_asks_own_function_gives(self):
        self.assertEqual(key.problems(), [])

    @NEEDS_ASK
    def test_control_a_wrong_state_planted_in_the_record_is_caught(self):
        real = key.KEY
        with tempfile.TemporaryDirectory() as d:
            shutil.copytree(real, Path(d) / "k")
            p = Path(d) / "k" / "states_found.json"
            doc = json.loads(p.read_text(encoding="utf-8"))
            first = next(iter(doc["found"]))
            doc["found"][first] = sorted(set(doc["found"][first]) ^ {"WY"})
            p.write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8")
            key.KEY = Path(d) / "k"
            try:
                self.assertEqual(key.problems(), ["states_found.json is not what the builder gives"])
            finally:
                key.KEY = real

    @NEEDS_ASK
    def test_control_a_changed_copy_of_asks_code_is_refused_by_its_hash(self):
        wrong = dict(ask.PINNED, **{"ask/states.py": hashlib.sha256(b"a changed copy").hexdigest()})
        with self.assertRaises(ask.AskError):
            ask.states_module(wrong)
        with self.assertRaises(ask.AskError):
            ask.show("ask/retrieve.py")                 # not a pinned file


class TheCopyOfAsksStateFinder(unittest.TestCase):
    """baseline/vendor/ask_states.py: Ask's state finder, copied so that the public version can run it. Only the
    wording of two docstrings and three comments differs from the original, so the copy has its own SHA-256."""

    def texts(self):
        return ([q["question"] for q in public.load()] + [q["question"] for q in genie.load_questions()]
                + ["Washington, D.C. and Washington", "N.D.C.C. 26.1 and S.D.C.L. 58", "ok, in OK and HI", ""])

    def test_the_copy_has_its_recorded_hash_and_its_head_names_its_source(self):
        copy = ask.copied_states()
        self.assertEqual(copy.states_in("Vermont, TX and the District of Columbia"), ["DC", "TX", "VT"])
        head = ask.COPY.read_text(encoding="utf-8").split('"""', 1)[0]
        for word in ("ask/states.py", ask.COMMIT, ask.PINNED["ask/states.py"]):
            self.assertIn(word, head)
        self.assertNotEqual(ask.COPY_SHA256, ask.PINNED["ask/states.py"])

    def test_control_a_copy_with_one_changed_byte_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            changed = Path(d) / "ask_states.py"
            changed.write_bytes(ask.COPY.read_bytes().replace(b"MAX_STATES = 2", b"MAX_STATES = 3"))
            with self.assertRaises(ask.AskError):
                ask.copied_states(changed)
            with self.assertRaises(ask.AskError):
                ask.copied_states(Path(d) / "missing.py")

    def test_without_the_clone_the_reader_runs_the_copy(self):
        real = ask.at_hand
        ask.at_hand = lambda: False
        try:
            module = ask.states_module()
        finally:
            ask.at_hand = real
        self.assertEqual(module.__dict__["__builtins__"] is not None, True)
        self.assertEqual([module.states_in(t) for t in self.texts()],
                         [ask.copied_states().states_in(t) for t in self.texts()])

    def test_the_made_up_questions_states_are_what_the_copy_finds(self):
        copy = ask.copied_states()
        self.assertEqual([q["id"] for q in public.load() + genie.load_questions()
                          if copy.states_in(q["question"]) != q["states"]], [])

    @NEEDS_ASK
    def test_the_copys_code_is_the_originals(self):
        """The same tokens once comments and docstrings are taken out, the same tables, and the same answer on
        every made-up question and, in memory, on each of the 75. A failure names a case by its id only."""
        original_text = ask.show("ask/states.py").decode("utf-8")
        self.assertTrue(ask.same_code(original_text, ask.COPY.read_text(encoding="utf-8")))
        original, copy = ask.original_states(), ask.copied_states()
        for name in ("NAMES", "CODE_EXCLUDED", "DC_PATTERNS", "ALL_CODES", "MAX_STATES"):
            self.assertEqual(getattr(original, name), getattr(copy, name), name)
        self.assertEqual([t for t in self.texts() if original.scope(t) != copy.scope(t)], [])
        self.assertEqual([c["id"] for c in ask.test_set() if original.scope(c["question"]) != copy.scope(c["question"])],
                         [])

    @NEEDS_ASK
    def test_control_a_copy_with_one_pattern_changed_is_not_the_same_code(self):
        """Said before running: with one state's name changed in the copy, the tokens differ. With a comment or
        a docstring changed, they do not."""
        original_text = ask.show("ask/states.py").decode("utf-8")
        copy_text = ask.COPY.read_text(encoding="utf-8")
        self.assertFalse(ask.same_code(original_text, copy_text.replace('"VT": "Vermont"', '"VT": "Vermond"')))
        self.assertFalse(ask.same_code(original_text, copy_text.replace("MAX_STATES = 2", "MAX_STATES = 3")))
        self.assertTrue(ask.same_code(original_text, copy_text.replace("Never edited here", "Edited here")))
        self.assertTrue(ask.same_code(original_text, copy_text.replace("The codes of the states", "The states")))


class R0(unittest.TestCase):
    def setUp(self):
        self.slices = slices.load_all()

    def test_one_or_two_states_give_every_claim_of_those_states(self):
        got = r0.retrieve(["TX", "VT"], self.slices)
        want = list(self.slices["TX"]["page"]["lines"]) + list(self.slices["VT"]["page"]["lines"])
        self.assertEqual(got, want)
        self.assertEqual(r0.retrieve(["VT"], self.slices), list(self.slices["VT"]["page"]["lines"]))

    def test_no_state_or_more_than_two_gives_nothing(self):
        self.assertEqual(r0.retrieve([], self.slices), [])
        self.assertEqual(r0.retrieve(["OH", "TX", "VT"], self.slices), [])
        self.assertEqual(r0.sent_chars(["OH", "TX", "VT"], self.slices, slices.state_names()), 0)
        self.assertEqual([r0.branch(s) for s in ([], ["VT"], ["TX", "VT"], ["OH", "TX", "VT"], list("ABCD"))],
                         list(r0.BRANCHES) + [r0.BRANCHES[3]])


if __name__ == "__main__":
    unittest.main()
