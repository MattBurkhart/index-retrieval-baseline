"""The scans, each with its control: question text, barred names, account identifiers, case ids, and which
version of the repository this is."""
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from baseline import ask, guard, where
from tests.util import NEEDS_ASK, NEEDS_BARRED, NEEDS_HASHES

ROOT = Path(__file__).resolve().parent.parent

MADE_UP = "which made up sentence about purple harbour ferries would nobody ever think to ask"
SHORT = "purple harbour ferries when"


class QuestionText(unittest.TestCase):
    @NEEDS_HASHES
    def test_nothing_in_this_repository_holds_a_question(self):
        found = guard.scan()
        self.assertGreater(found["files"], 60)
        self.assertEqual(found["questions"], [])

    def test_control_a_planted_sentence_is_caught(self):
        hashes = guard.run_hashes(MADE_UP)
        text = "Some words before. " + MADE_UP.upper().replace(" ", ",  ") + "! And some after."
        self.assertTrue(guard.question_hits(text, hashes))
        eight = " ".join(MADE_UP.split()[3:11])
        self.assertTrue(guard.question_hits("x y z " + eight + " w", hashes))
        seven = " ".join(MADE_UP.split()[3:10])
        self.assertEqual(guard.question_hits("x y z " + seven + " w", hashes), [])

    def test_control_a_short_question_is_hashed_whole_and_caught(self):
        hashes = guard.run_hashes(SHORT)
        self.assertEqual(len(hashes), 1)
        self.assertTrue(guard.question_hits("They asked: Purple harbour ferries, when? Nobody knew.", hashes))
        self.assertEqual(guard.question_hits("purple harbour ferries then", hashes), [])

    def test_control_a_planted_file_is_caught_by_the_whole_scan(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "notes.md").write_text("A line.\n" + MADE_UP + "\n", encoding="utf-8")
            (Path(d) / "upload").mkdir()
            (Path(d) / "upload" / "q.jsonl").write_text(json.dumps({"q": MADE_UP}), encoding="utf-8")
            found = guard.scan(Path(d), hashes=guard.run_hashes(MADE_UP), barred=frozenset())
            self.assertEqual(len(found["questions"]), 2 * (len(MADE_UP.split()) - 7))
            self.assertTrue(all("words at word" in f and "purple" not in f for f in found["questions"]))

    def test_a_run_of_numbers_alone_is_refused_when_hashing_and_passed_over_when_scanning(self):
        with self.assertRaises(guard.GuardError):
            guard.run_hashes("1 2 3 4 5 6 7 8")
        self.assertEqual(guard.question_hits("0.1 0.2 0.3 0.4 0.5 0.6", guard.run_hashes(MADE_UP)), [])

    @NEEDS_HASHES
    def test_the_record_fails_closed(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "h.json"
            doc = json.loads(guard.HASHES.read_text(encoding="utf-8"))
            for change in ({"count": 1}, {"hashes": []}, {"run": 7}, {"hashes": ["zz"]}):
                p.write_text(json.dumps(dict(doc, **change)), encoding="utf-8")
                with self.assertRaises(guard.GuardError):
                    guard.load_hashes(p)
            with self.assertRaises(guard.GuardError):
                guard.load_hashes(Path(d) / "missing.json")

    @NEEDS_HASHES
    def test_the_record_holds_no_case_id_and_no_text(self):
        doc = json.loads(guard.HASHES.read_text(encoding="utf-8"))
        self.assertEqual(set(doc), {"what", "note", "words", "left_out", "test_set_sha256", "run", "count", "hashes"})
        self.assertNotIn(guard.CASE_PREFIX, guard.HASHES.read_text(encoding="utf-8"))

    @NEEDS_ASK
    def test_control_a_real_question_planted_outside_the_repository_is_caught(self):
        """The question goes to a temporary folder outside the repository and is never printed."""
        hashes = guard.load_hashes()
        missed = []
        with tempfile.TemporaryDirectory() as d:
            for case in ask.test_set():
                p = Path(d) / "planted.txt"
                p.write_text("before\n" + case["question"] + "\nafter\n", encoding="utf-8")
                if not guard.scan(Path(d), hashes=hashes, barred=frozenset())["questions"]:
                    missed.append(case["id"])
                p.unlink()
        self.assertEqual(missed, [])                    # ids only, if it ever fails


class BarredNames(unittest.TestCase):
    @NEEDS_BARRED
    def test_the_list_is_asks_five(self):
        self.assertEqual(len(guard.load_barred()), 5)
        self.assertEqual(hashlib.sha256(guard.BARRED.read_bytes()).hexdigest(),
                         ask.PINNED["data/barred_sha256.json"])

    @NEEDS_BARRED
    def test_nothing_in_this_repository_holds_a_barred_name(self):
        self.assertEqual(guard.scan()["barred"], [])

    def test_control_a_planted_word_is_caught_by_its_hash(self):
        word = "Zyqqoxian"
        h = hashlib.sha256(word.encode()).hexdigest()
        self.assertEqual(guard.barred_hits(f"A firm named {word}, of course.", frozenset([h])), [h[:12]])
        self.assertEqual(guard.barred_hits(f"A firm named {word.lower()} or {word}s.", frozenset([h])), [])

    @NEEDS_BARRED
    def test_the_list_fails_closed(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "b.json"
            doc = json.loads(guard.BARRED.read_text(encoding="utf-8"))
            for change in ({"count": 4}, {"sha256": doc["sha256"][:4]}, {"list_sha256": "0" * 64}):
                p.write_text(json.dumps(dict(doc, **change)), encoding="utf-8")
                with self.assertRaises(guard.GuardError):
                    guard.load_barred(p)


class AccountIdentifiers(unittest.TestCase):
    def test_nothing_in_this_repository_holds_one(self):
        """This scan needs no private record, so it runs in the public version too."""
        self.assertGreater(len(guard.files_to_scan()), 60)
        self.assertEqual(guard.scan_identifiers(), [])

    def test_control_a_planted_file_is_caught_by_the_whole_scan(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "clean.md").write_text("docs.databricks.com/aws/en\n", encoding="utf-8")
            (Path(d) / "notes.md").write_text("write to someone" + "@" + "example.org\n", encoding="utf-8")
            self.assertEqual(guard.scan_identifiers(Path(d)), ["notes.md: an e-mail address"])

    def test_control_one_of_each_is_caught(self):
        # Built from pieces, so this file does not hold what it tests for.
        planted = {
            "a workspace address": "https://dbc-1a2b3c4d-5e6f." + "cloud.databricks" + ".com/browse",
            "an e-mail address": "someone" + "@" + "example.org",
            "a token": "dapi" + "0123456789abcdef" * 2,
            "a home path": "/" + "Users" + "/" + "someone/Documents",
        }
        for kind, text in planted.items():
            self.assertEqual(guard.identifier_hits("see " + text + " there"), [kind])
        self.assertEqual(guard.identifier_hits("docs.databricks.com/aws/en and huggingface.co/Qwen"), [])


class CaseIds(unittest.TestCase):
    """The frozen set's cases are named in the working repository's key, results and records, and nowhere in the
    public version."""

    def test_no_file_outside_the_private_ones_names_a_frozen_case(self):
        named = [str(p.relative_to(ROOT)) for p in guard.files_to_scan()
                 if not where.is_private(p.relative_to(ROOT).as_posix()) and guard.case_id_hits(guard.read_text(p))]
        self.assertEqual(named, [])

    def test_control_a_planted_id_is_counted_and_a_longer_word_is_not(self):
        first, second = guard.case_ids(2)
        self.assertEqual(guard.case_id_hits(f"see {first}, and {second}."), 2)
        self.assertEqual(guard.case_id_hits("F" + first + " and " + guard.CASE_PREFIX + " and PQ-01"), 0)
        self.assertEqual(len(guard.case_ids(75)), 75)


class TheVersion(unittest.TestCase):
    """The marker of the public version and the private files never sit together."""

    def test_this_is_the_working_repository_whole_or_the_public_version_clean(self):
        self.assertEqual(where.problems(), [])
        self.assertEqual(where.PUBLIC, (ROOT / where.MARKER).is_file())

    def test_control_a_marker_beside_a_private_file_and_a_missing_private_file_are_each_reported(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(len(where.problems(d)), len(where.PRIVATE))        # nothing private, and no marker
            (Path(d) / where.MARKER).write_text("{}", encoding="utf-8")
            self.assertEqual(where.problems(d), [])                             # the public version, clean
            (Path(d) / "data" / "key").mkdir(parents=True)
            self.assertEqual(where.problems(d), ["data/key is in a folder marked as the public version"])
        self.assertTrue(where.is_private("data/key/cases.json") and where.is_private("CLAUDE.md"))
        self.assertFalse(where.is_private("data/keys.json") or where.is_private("docs/runbook.md"))


if __name__ == "__main__":
    unittest.main()
