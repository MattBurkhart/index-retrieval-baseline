"""The measurement in summary, and the public README: every number in either comes from the results by code.
Each test's control is beside it. The scores name the test set's cases, so the tests that read them skip in the
public version."""
import hashlib
import json
import re
import tempfile
import unittest
from pathlib import Path

from baseline import guard, summary, where
from tests.util import NEEDS_FROZEN

ROOT = Path(__file__).resolve().parent.parent
ADDRESSES = ("https://captiveindex.realtech.one/", "https://ask.captiveindex.realtech.one/",
             "https://www.youtube.com/watch?v=ERn1p1t-12E", "https://www.youtube.com/watch?v=0Yks0w10D3c")
AGENT_VIDEO = ADDRESSES[3]


def address_problems(text):
    """What is wrong with the README's web addresses: each ruled one is there, no placeholder, and no other."""
    found = set(re.findall(r"https?://[^\s)>]+", text))
    bad = [f"it lacks {a}" for a in ADDRESSES if a not in found]
    bad += ["it holds the placeholder VIDEO_URL"] if "VIDEO_URL" in text else []
    return bad + [f"it holds {a}, which is not ruled" for a in sorted(found - set(ADDRESSES))]


class TheSummary(unittest.TestCase):
    def setUp(self):
        self.text = summary.OUT.read_text(encoding="utf-8")

    @NEEDS_FROZEN
    def test_it_is_what_the_code_rebuilds_from_the_scores(self):
        self.assertEqual(summary.problems(), [])
        self.assertIn(hashlib.sha256(summary.SCORES.read_bytes()).hexdigest(), self.text)

    @NEEDS_FROZEN
    def test_control_a_summary_with_one_count_changed_fails_the_rebuild(self):
        with tempfile.TemporaryDirectory() as d:
            changed = Path(d) / "summary.md"
            changed.write_text(self.text.replace("| R1 | 5 | 55 of 66 |", "| R1 | 5 | 56 of 66 |"), encoding="utf-8")
            self.assertNotEqual(changed.read_text(encoding="utf-8"), self.text)
            self.assertEqual(summary.problems(out=changed), ["results/summary.md is not what the code rebuilds"])
            self.assertEqual(summary.problems(out=Path(d) / "missing.md"),
                             ["results/summary.md or the README is missing, or holds no finding"])

    @NEEDS_FROZEN
    def test_control_a_case_id_in_a_field_it_reads_is_refused_and_one_anywhere_else_changes_nothing(self):
        """Said before running: the builder writes numbers only, from the fields it names. So a case's id where
        a count should be stops the build, and ids planted everywhere else give the same bytes."""
        data = summary.SCORES.read_bytes()
        case = guard.case_ids(1)[0]
        doc = json.loads(data)
        doc["not_complete"] = {"planted": [case] * 3}
        doc["scored"]["R1"]["planted"] = case
        doc["scored"]["R0"]["branches_by_case"] = {case: 1}
        elsewhere = summary.render(json.dumps(doc).encode("utf-8")).decode("utf-8")
        self.assertEqual(elsewhere.replace(hashlib.sha256(json.dumps(doc).encode("utf-8")).hexdigest(),
                                           hashlib.sha256(data).hexdigest()), self.text)
        for planted in (case, "66", True, None, [66]):
            doc = json.loads(data)
            doc["scored"]["R0"]["groups_met"] = planted
            with self.assertRaises(summary.SummaryError, msg=repr(planted)):
                summary.render(json.dumps(doc).encode("utf-8"))
        doc = json.loads(data)
        del doc["scored"]["R3"]["at"]["20"]
        with self.assertRaises(summary.SummaryError):
            summary.render(json.dumps(doc).encode("utf-8"))

    def test_it_names_no_case_and_holds_no_row_for_one(self):
        self.assertEqual(guard.case_id_hits(self.text), 0)
        rows = [line for line in self.text.splitlines() if line.startswith("| ") and not line.startswith("| Arm")]
        self.assertEqual(len(rows), 5 + 13 + 13)
        self.assertEqual({re.match(r"\| \**(R\w+)\** \|", r).group(1) for r in rows}, {"R0", "R1", "R2a", "R2b", "R3"})
        for word in ("minimum", "maximum", "by kind", "top score"):
            self.assertNotIn(word, self.text.lower())

    def test_no_passage_of_it_that_names_databricks_holds_a_figure(self):
        self.assertIn("Databricks", self.text)
        self.assertEqual(guard.databricks_figure_hits(self.text), [])

    def test_it_says_what_it_was_built_from(self):
        self.assertRegex(self.text, r"made at its commit `[0-9a-f]{7}`")
        self.assertRegex(self.text, r"Its SHA-256: `[0-9a-f]{64}`")


class TheReadme(unittest.TestCase):
    """The public README. In the working repository it is public/overlay/README.md."""

    def setUp(self):
        self.text = where.README.read_text(encoding="utf-8")

    def nowhere(self, text):
        """The figures of a README that the committed data doesn't give: not the summary, not the state files."""
        return summary.figures_from_nowhere(text, summary.OUT.read_text(encoding="utf-8"))

    def test_its_finding_is_the_summarys_by_code(self):
        self.assertEqual(summary.problems(scores=None), [])
        self.assertEqual(self.text.count("| **R"), 5)                  # the one table, and it is inside the marks
        self.assertEqual(summary.finding_in_readme(self.text).count("| **R"), 5)

    def test_control_a_row_with_one_count_changed_and_a_missing_mark_are_each_caught(self):
        with tempfile.TemporaryDirectory() as d:
            changed = Path(d) / "README.md"
            changed.write_text(self.text.replace("| 59 of 66 | 64 of 66 | 66 of 66 |", "| 59 of 66 | 65 of 66 | 66 of 66 |"),
                               encoding="utf-8")
            self.assertNotEqual(changed.read_text(encoding="utf-8"), self.text)
            self.assertEqual(summary.problems(scores=None, readme=changed),
                             ["the README's finding is not the one results/summary.md gives"])
            changed.write_text(self.text.replace(summary.END, ""), encoding="utf-8")
            self.assertEqual(summary.problems(scores=None, readme=changed),
                             ["results/summary.md or the README is missing, or holds no finding"])
        stamped = summary.stamp(self.text.replace("| 59 of 66 |", "| 9 of 66 |"), summary.OUT.read_text(encoding="utf-8"))
        self.assertEqual(stamped, self.text)                            # stamping puts the summary's rows back

    def test_every_figure_in_it_is_one_the_committed_data_gives(self):
        self.assertGreater(len(summary.figures(self.text)), 15)
        self.assertEqual(summary.data_counts(), {"51", "686", "10", "21"})
        self.assertEqual(self.nowhere(self.text), set())

    def test_control_a_figure_from_nowhere_is_not_allowed(self):
        planted = self.text + "\nIt ran in 31,337 seconds, 12.5 times faster.\n"
        self.assertEqual(self.nowhere(planted), {"31,337", "12.5"})
        self.assertEqual(self.nowhere(self.text + "\nSee `v1.2` and https://example.org/a/123.\n"), set())
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "README.md").write_text(planted, encoding="utf-8")
            self.assertEqual(summary.problems(scores=None, readme=Path(d) / "README.md"),
                             ["the README holds a figure that neither results/summary.md nor the state files give"])

    @NEEDS_FROZEN
    def test_the_two_sentences_on_the_finding_say_what_the_scores_say(self):
        """The words are the owner's to rule. This holds them to the counts: Ask's retrieval met every group, no
        vector search met more, and the filtered search met every group at its top 20 and not before."""
        scored = json.loads(summary.SCORES.read_text(encoding="utf-8"))["scored"]
        met = {(arm, k): scored[arm]["at"][k]["groups_met"] for arm in summary.ARMS for k in summary.KS}
        groups = scored["R0"]["groups"]
        self.assertEqual(scored["R0"]["groups_met"], groups)
        self.assertEqual([key for key, n in met.items() if n >= groups], [("R3", "20")])
        text = " ".join(self.text.split())
        self.assertIn("At 686 claims, the simpler design holds", text)
        self.assertIn("Filtered search reached every group only at its top 20, which is close to sending the whole "
                      "state", text)

    def test_it_gives_the_four_public_addresses_and_no_placeholder(self):
        self.assertEqual(address_problems(self.text), [])

    def test_control_with_the_answering_videos_address_taken_out_it_fails_for_that_alone(self):
        """Said before running: the README with the answering video's address taken out lacks that address, and
        nothing else is wrong."""
        self.assertEqual(self.text.count(AGENT_VIDEO), 1)
        self.assertEqual(address_problems(self.text.replace(AGENT_VIDEO, "")), [f"it lacks {AGENT_VIDEO}"])

    def test_every_file_it_links_to_is_in_the_public_version(self):
        """Read here against the overlay and the repository; the export tool reads the cut's own README again."""
        for target in re.findall(r"\]\(([^)]+)\)", self.text):
            if target.startswith("http"):
                continue
            self.assertFalse(where.is_private(target), target)
            self.assertTrue((ROOT / target).is_file() or (where.README.parent / target).is_file(), target)


if __name__ == "__main__":
    unittest.main()
