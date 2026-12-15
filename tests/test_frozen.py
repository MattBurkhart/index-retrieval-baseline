"""The frozen 75 scored on the Mac, the Databricks download, and what may be said in public text.
Each test's control is beside it. Most of these need a file the public version leaves out, and skip there."""
import ast
import hashlib
import json
import re
import shutil
import tempfile
import unittest
from pathlib import Path

from baseline import databricks, exact, frozen, guard, intake, key, public, results, score, upload, where
from tests.util import NEEDS_DOWNLOAD, NEEDS_FROZEN, NEEDS_KEY, NEEDS_RECORD, NEEDS_SHOWCASE

ROOT = Path(__file__).resolve().parent.parent
NEEDS_VECTORS = unittest.skipUnless(frozen.at_hand(), "skipped: the questions' vectors are not at hand (private/)")
NOWHERE = ROOT / "private" / "no-such-folder"


def made_up_private(folder, step=9):
    """A private folder of the right shape, with 75 public chunk vectors standing in for the questions'."""
    _, vectors = exact.load("r1")
    import array
    data = b"".join(array.array("f", vectors[i * step]).tobytes() for i in range(75))
    made_with = json.loads((exact.VECTORS / "SOURCE.json").read_text(encoding="utf-8"))
    doc = json.loads((key.KEY / "cases.json").read_text(encoding="utf-8"))
    record = {"model": made_with["model"], "query_prompt": made_with["query_prompt"], "rows": 75, "dim": 1024,
              "ids": [c["id"] for c in doc["cases"]], "test_set_sha256": doc["source"]["sha256"],
              "sha256": hashlib.sha256(data).hexdigest(), "libraries": {}}
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "query_vectors.f32").write_bytes(data)
    (folder / "query_vectors.json").write_text(json.dumps(record), encoding="utf-8")
    return folder, record


@NEEDS_FROZEN
class TheMeasurement(unittest.TestCase):
    def test_the_committed_scores_and_tables_are_rebuilt_from_the_committed_results(self):
        bad, _ = frozen.problems(private=NOWHERE)
        self.assertEqual(bad, [])

    @NEEDS_VECTORS
    def test_the_committed_results_are_what_the_search_gives_from_the_questions_vectors(self):
        bad, searched = frozen.problems()
        self.assertEqual((bad, searched), ([], True))

    def test_control_a_changed_number_in_a_table_is_caught(self):
        with tempfile.TemporaryDirectory() as d:
            shutil.copytree(frozen.OUT, Path(d) / "f")
            p = Path(d) / "f" / "tables.md"
            text = p.read_text(encoding="utf-8")
            row = re.search(r"\| R1 \| 5 \| (\d+) of 66", text)
            p.write_text(text.replace(row.group(0), f"| R1 | 5 | {int(row.group(1)) + 1} of 66", 1), encoding="utf-8")
            self.assertEqual(frozen.problems(Path(d) / "f", NOWHERE)[0],
                             ["results/frozen/tables.md is not what the code rebuilds"])

    def test_control_a_changed_result_is_caught_by_its_hash_and_by_the_scores(self):
        """Said before running: with the first needed claim of one case taken out of its ranking, the file no
        longer has its recorded hash, and the scores and tables no longer rebuild."""
        with tempfile.TemporaryDirectory() as d:
            shutil.copytree(frozen.OUT, Path(d) / "f")
            p = Path(d) / "f" / "results.jsonl"
            lines = p.read_text(encoding="utf-8").splitlines()
            needed = {c["id"]: {i for g in c["must_cite"] for i in g} for c in key.load_cases()}
            for n, line in enumerate(lines):
                row = json.loads(line)
                if row["arm"] == "R1" and row["hits"] and row["hits"][0][0] in needed[row["case"]]:
                    row["hits"] = row["hits"][1:]
                    lines[n] = json.dumps(row, separators=(",", ":"))
                    break
            else:
                self.fail("no case of R1 has a needed claim first")
            p.write_text("\n".join(lines) + "\n", encoding="utf-8")
            self.assertEqual(frozen.problems(Path(d) / "f", NOWHERE)[0], [
                "results/frozen/results.jsonl doesn't have the SHA-256 its record gives",
                "results/frozen/scores.json is not what the code rebuilds",
                "results/frozen/tables.md is not what the code rebuilds"])

    def test_the_results_are_the_four_arms_for_the_75_cases_with_r3_kept_to_the_states_found(self):
        cases, found = key.load_cases(), key.load_states_found()
        ranked = results.load(frozen.OUT / "results.jsonl", [c["id"] for c in cases])
        self.assertEqual(tuple(ranked), frozen.ARMS)
        for arm in ("R1", "R2a", "R2b"):
            self.assertTrue(all(len(hits) == 20 for hits in ranked[arm].values()), arm)
        for c in cases:
            states = found[c["id"]]
            if states:
                self.assertTrue(all(cid[:2] in states for cid, _ in ranked["R3"][c["id"]]), c["id"])
            else:
                self.assertEqual(ranked["R3"][c["id"]], ranked["R1"][c["id"]], c["id"])

    def test_the_denominators_are_the_keys_and_the_arms_are_the_plans(self):
        doc = json.loads((frozen.OUT / "scores.json").read_text(encoding="utf-8"))
        scored = doc["scored"]
        self.assertEqual(list(scored), ["R0", "R1", "R2a", "R2b", "R3"])
        self.assertEqual((scored["R0"]["groups"], scored["R0"]["cases"]), (66, 59))
        self.assertEqual(sum(scored["R0"]["branches"].values()), 75)
        for arm in frozen.ARMS:
            for k in ("5", "10", "20"):
                self.assertEqual((scored[arm]["at"][k]["groups"], scored[arm]["at"][k]["cases"]), (66, 59))
                self.assertEqual(len(doc["not_complete"][arm][k]), 59 - scored[arm]["at"][k]["cases_complete"])
            self.assertEqual(scored[arm]["top_score"]["no_group"]["n"], 16)
            self.assertEqual(scored[arm]["top_score"]["with_group"]["n"], 59)
            self.assertEqual(scored[arm]["top_score"]["cases_with_no_result"], 0)
        self.assertEqual(list(scored["R0"]["by_kind"]), ["answer", "not_settled_or_none_found", "answer_two",
                                                         "answer_with_advice", "the three answer kinds"])
        self.assertEqual(tuple(score.KS), (5, 10, 20))

    def test_the_record_names_the_files_the_search_was_run_from(self):
        record = json.loads((frozen.OUT / "SOURCE.json").read_text(encoding="utf-8"))
        vectors = json.loads((exact.VECTORS / "SOURCE.json").read_text(encoding="utf-8"))
        self.assertEqual(record["chunk_vectors"], {n: f["sha256"] for n, f in vectors["files"].items()})
        self.assertEqual(record["question_vectors"]["model"], vectors["model"])
        self.assertEqual(record["key"]["cases.json"], hashlib.sha256((key.KEY / "cases.json").read_bytes()).hexdigest())
        self.assertNotIn("vector\"", json.dumps(record["question_vectors"]).replace("question_vectors", ""))

    def test_made_up_vectors_go_through_the_whole_path(self):
        with tempfile.TemporaryDirectory() as d:
            private, _ = made_up_private(Path(d) / "p")
            data, record = frozen.search(private)
            files = frozen.computed(data)
            self.assertEqual(sorted(files), ["scores.json", "tables.md"])
            self.assertEqual(json.loads(frozen.source(data, record))["cases"], 75)

    def test_control_vectors_that_are_changed_or_for_other_cases_are_refused(self):
        with tempfile.TemporaryDirectory() as d:
            private, record = made_up_private(Path(d) / "p")
            data = bytearray((private / "query_vectors.f32").read_bytes())
            data[7] ^= 1
            (private / "query_vectors.f32").write_bytes(bytes(data))
            with self.assertRaises(frozen.FrozenError):
                frozen.query_vectors(private)
            for field, value in (("ids", record["ids"][::-1]), ("test_set_sha256", "0" * 64),
                                 ("query_prompt", "another instruction")):
                private, record = made_up_private(Path(d) / field)
                (private / "query_vectors.json").write_text(json.dumps(dict(record, **{field: value})))
                with self.assertRaises(frozen.FrozenError, msg=field):
                    frozen.query_vectors(private)


class NothingMadeFromAQuestionLeavesTheMac(unittest.TestCase):
    """The owner's rule: the questions' vectors are never committed and never uploaded."""

    def test_private_is_ignored_and_no_file_to_scan_is_in_it(self):
        self.assertIn("\n/private/\n", (ROOT / ".gitignore").read_text(encoding="utf-8"))
        self.assertEqual([p for p in guard.files_to_scan() if "private" in p.relative_to(ROOT).parts], [])

    def test_the_committed_vectors_are_the_chunks_and_the_made_up_questions_only(self):
        self.assertEqual(sorted(p.name for p in exact.VECTORS.iterdir()), ["SOURCE.json", "r1.f32", "r2a.f32", "r2b.f32"])
        self.assertEqual(sorted(p.name for p in public.QUESTIONS.parent.iterdir()),
                         ["genie_questions.json", "query_vectors.f32", "query_vectors.json", "questions.json"])
        record = json.loads(upload.PUBLIC_VECTORS.with_suffix(".json").read_text(encoding="utf-8"))
        self.assertEqual(record["rows"], 38)

    @NEEDS_VECTORS
    def test_no_committed_or_upload_file_holds_a_questions_vector(self):
        self.assertEqual(frozen.leaks(guard.files_to_scan()), [])

    @NEEDS_KEY
    def test_control_a_planted_vector_is_found_as_bytes_and_as_text(self):
        with tempfile.TemporaryDirectory() as d:
            private, _ = made_up_private(Path(d) / "p")
            data = (private / "query_vectors.f32").read_bytes()
            vector = exact.read_f32(data[37 * 4096:38 * 4096])[0]
            (Path(d) / "as_bytes.bin").write_bytes(b"\0" * 12 + data[:4096])
            (Path(d) / "as_upload_text.jsonl").write_bytes(upload._line({"id": "PQ-01"}, vector).encode())
            (Path(d) / "as_json.json").write_text(json.dumps({"v": vector}))
            (Path(d) / "clean.txt").write_text("no vector here")
            paths = sorted(p for p in Path(d).iterdir() if p.is_file())
            self.assertEqual([Path(p).name for p in frozen.leaks(paths, private)],
                             ["as_bytes.bin", "as_json.json", "as_upload_text.jsonl"])

    def test_only_the_macs_results_name_a_frozen_case(self):
        for p in (ROOT / "results").rglob("*"):
            if p.is_file() and p.name != ".DS_Store":
                inside = frozen.OUT in p.parents
                self.assertEqual(guard.CASE_PREFIX.encode() in p.read_bytes(), inside and p.name != "SOURCE.json",
                                 str(p.relative_to(ROOT)))

    def test_the_command_that_embeds_the_questions_prints_counts_and_error_types_only(self):
        tree = ast.parse((ROOT / "baseline" / "embed.py").read_text(encoding="utf-8"))
        fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "embed_frozen")
        shown = {ast.unparse(n.value) for n in ast.walk(fn) if isinstance(n, ast.FormattedValue)}
        self.assertEqual(shown, {"len(cases)", "MAX_TOKENS", "type(e).__name__"})
        prints = [n for n in ast.walk(fn) if isinstance(n, ast.Call) and getattr(n.func, "id", "") == "print"]
        self.assertEqual(len(prints), 1)
        self.assertIn('ROOT / "private" / "frozen"', (ROOT / "baseline" / "embed.py").read_text(encoding="utf-8"))

    def test_the_scorer_of_the_frozen_set_reads_no_question(self):
        text = (ROOT / "baseline" / "frozen.py").read_text(encoding="utf-8")
        for word in ('["question"]', "ask.", "import ask", "test_set("):
            self.assertNotIn(word, text, word)


class TheDatabricksDownload(unittest.TestCase):
    FOLDER = databricks.DOWNLOADS / "first-look"

    @NEEDS_DOWNLOAD
    def test_it_is_the_three_files_as_downloaded_and_the_hash_is_the_one_the_record_gives(self):
        self.assertEqual(sorted(p.name for p in self.FOLDER.iterdir()),
                         ["results.jsonl", "results.sha256", "run_record.json"])
        digest = hashlib.sha256((self.FOLDER / "results.jsonl").read_bytes()).hexdigest()
        rerun = (ROOT / "docs" / "build-record" / "Databricks_Rerun_and_Genie_Record_2026-12-13.md").read_text("utf-8")
        self.assertIn(digest, rerun)
        self.assertEqual((self.FOLDER / "results.sha256").read_text(encoding="utf-8").split()[0], digest)

    @NEEDS_DOWNLOAD
    def test_the_intake_takes_it_eight_arms_of_38_made_up_questions_and_no_frozen_case(self):
        ranked, record = intake.take(self.FOLDER)
        self.assertEqual(sorted(ranked), sorted(databricks.SELF + databricks.OTHERS))
        self.assertTrue(all(len(by_case) == 38 for by_case in ranked.values()))
        for p in self.FOLDER.iterdir():
            self.assertNotIn(guard.CASE_PREFIX.encode(), p.read_bytes(), p.name)
        manifest = json.loads(upload.MANIFEST.read_text(encoding="utf-8"))["files"]
        self.assertEqual(record["files"], {name: f["sha256"] for name, f in manifest.items()})
        self.assertEqual(record["errors"], [])

    @NEEDS_DOWNLOAD
    def test_what_is_computed_from_it_is_rebuilt_and_is_marked_private(self):
        self.assertEqual(databricks.problems(), [])
        for name in ("scores.json", "tables.md"):
            head = (databricks.COMPUTED / "first-look" / name).read_text(encoding="utf-8")[:400]
            self.assertIn("private to this repository", head.lower(), name)

    @NEEDS_DOWNLOAD
    def test_control_a_changed_number_in_its_tables_is_caught(self):
        real = databricks.COMPUTED
        with tempfile.TemporaryDirectory() as d:
            shutil.copytree(real, Path(d) / "c")
            p = Path(d) / "c" / "first-look" / "tables.md"
            text = p.read_text(encoding="utf-8")
            row = re.search(r"\| R1m \| 5 \| (\d+) of 40", text)
            p.write_text(text.replace(row.group(0), f"| R1m | 5 | {int(row.group(1)) - 1} of 40", 1), encoding="utf-8")
            databricks.COMPUTED = Path(d) / "c"
            try:
                self.assertEqual(databricks.problems(),
                                 ["results/databricks_computed/first-look/tables.md is not what the code rebuilds"])
            finally:
                databricks.COMPUTED = real

    def test_agreement_counts_sets_shared_chunks_and_order(self):
        a = {"PQ-01": [("VT-A", 0.9), ("VT-B", 0.8), ("VT-C", 0.7)], "PQ-02": [("TX-A", 0.9), ("TX-B", 0.8)]}
        b = {"PQ-01": [("VT-A", 0.5), ("VT-C", 0.4), ("VT-B", 0.3)], "PQ-02": [("TX-A", 0.5), ("TX-Z", 0.4)]}
        got = databricks.agreement(a, b)
        self.assertEqual(got["top_1"], {"same_set": 2, "shared": 2, "of": 2})
        self.assertEqual(got["top_5"], {"same_set": 1, "shared": 4, "of": 5})
        self.assertEqual(got["same_order_top_20"], 0)
        self.assertEqual(databricks.agreement(a, a)["same_order_top_20"], 2)

    def test_the_score_relation_tells_a_copied_score_from_a_computed_one(self):
        mine = {"PQ-01": [("VT-A", 0.8), ("VT-B", 0.7)]}
        theirs = {"PQ-01": [("VT-A", 1 / (1 + 2 - 1.6)), ("VT-B", 1 / (1 + 2 - 1.4))]}
        self.assertEqual(databricks.score_relation(theirs, mine),
                         {"hits": 2, "with_the_macs_score": 0, "largest_gap_from_formula": 0.0})
        self.assertEqual(databricks.score_relation(mine, mine)["with_the_macs_score"], 2)       # the control


class PublicText(unittest.TestCase):
    """No figure that came out of Databricks goes in any public text, by the owner's rule, and every figure the
    README and the showcase paragraph give comes from the Mac's records."""

    STRICT = [where.README] + ([] if where.PUBLIC else [ROOT / "README.md", ROOT / "docs" / "showcase_paragraph.md"])

    def markdown(self):
        """{name: text} of every Markdown file the public version holds, but the ones held to no figure at all."""
        out = {}
        for p in guard.files_to_scan():
            name = p.relative_to(ROOT).as_posix()
            if p.suffix == ".md" and not where.is_private(name) and p not in self.STRICT:
                out[name] = p.read_text(encoding="utf-8")
        return out

    def test_no_passage_of_a_readme_that_names_databricks_or_genie_holds_a_figure(self):
        for p in self.STRICT:
            self.assertEqual(guard.databricks_figure_hits(p.read_text(encoding="utf-8")), [], p.name)

    def test_every_other_passage_that_names_them_beside_a_figure_has_been_read(self):
        """Each is held by its hash to a reading, with the reason its figure is not Databricks' own. A passage
        that is new or changed fails here until it is read again, and so does a reading no passage answers to."""
        texts = self.markdown()
        self.assertGreater(len(texts), 6)
        self.assertEqual(guard.unread_figures(texts, guard.load_figures_read()), ([], []))

    def test_control_a_new_passage_a_changed_one_and_a_stale_reading_are_each_reported(self):
        texts, read = self.markdown(), guard.load_figures_read()
        name = "docs/runbook.md"
        planted = dict(texts, **{name: texts[name] + "\nOn Databricks the index was ready in 99 seconds.\n"})
        new, stale = guard.unread_figures(planted, read)
        self.assertEqual((len(new), stale), (1, []))
        self.assertTrue(new[0].startswith(name + ", line "))
        digest, _, _ = guard.figure_passages(texts[name])[0]
        new, stale = guard.unread_figures(texts, {h: r for h, r in read.items() if h != digest})
        self.assertEqual((len(new), stale), (1, []))
        self.assertEqual(guard.unread_figures(texts, dict(read, **{"0" * 64: ("step",)})), ([], ["0" * 64]))
        with tempfile.TemporaryDirectory() as d:
            doc = json.loads(guard.FIGURES_READ.read_text(encoding="utf-8"))
            for change in ({"count": 1}, {"reasons": {}}, {"passages": doc["passages"] + [dict(doc["passages"][0])]},
                           {"passages": [dict(doc["passages"][0], reasons=["because"])], "count": 1},
                           {"passages": [dict(doc["passages"][0], reasons=[])], "count": 1}):
                (Path(d) / "f.json").write_text(json.dumps(dict(doc, **change)), encoding="utf-8")
                with self.assertRaises(guard.GuardError):
                    guard.load_figures_read(Path(d) / "f.json")

    def test_control_a_planted_figure_is_caught_and_a_date_a_record_and_a_file_name_are_not(self):
        clean = ("Built on Databricks Free Edition with public data (" + "D-" + "SITE-421), on 13 December 2026.\n\n"
                 "- `results/databricks/first-look/`: the download.\n\n1. Open Databricks.\n\n"
                 "```bash\npython3 -m baseline.databricks build run-2\n```\n\nR1 met 55 of 66.\n")
        self.assertEqual(guard.databricks_figure_hits(clean), [])
        self.assertEqual(guard.databricks_figure_hits(clean + "\nOn Databricks the index was ready in 99 seconds.\n"), [5])
        self.assertEqual(guard.databricks_figure_hits(clean + "\n- Genie answered 9 of 9.\n"), [5])
        self.assertEqual(guard.databricks_figure_hits(clean + "\n| Databricks | 38 of 38 |\n"), [5])

    def readme_rows(self, text):
        rows = re.findall(r"^\| (R\w+) \| (all it retrieves|\d+) \| (\d+) of (\d+) \| (\d+) of (\d+) \| ([\d,]+) \|$",
                          text, re.M)
        return [(arm, k, int(a), int(b), int(c), int(d), int(chars.replace(",", ""))) for arm, k, a, b, c, d, chars in rows]

    def from_scores(self):
        scored = json.loads((frozen.OUT / "scores.json").read_text(encoding="utf-8"))["scored"]
        r0 = scored["R0"]
        want = [("R0", "all it retrieves", r0["groups_met"], r0["groups"], r0["cases_complete"], r0["cases"],
                 round(r0["context_chars"]["median"]))]
        for arm in frozen.ARMS:
            for k in ("5", "10", "20"):
                s = scored[arm]["at"][k]
                want.append((arm, k, s["groups_met"], s["groups"], s["cases_complete"], s["cases"],
                             round(s["context_chars"]["median"])))
        return want

    @NEEDS_FROZEN
    def test_the_readmes_table_is_the_scorers_numbers(self):
        self.assertEqual(self.readme_rows((ROOT / "README.md").read_text(encoding="utf-8")), self.from_scores())

    @NEEDS_FROZEN
    def test_control_a_readme_row_with_another_number_differs(self):
        text = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertNotEqual(self.readme_rows(text.replace("| R3 | 20 | 66 of 66 |", "| R3 | 20 | 65 of 66 |")),
                            self.from_scores())

    def figures(self, text):
        return set(re.findall(r"\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?", text.replace("Qwen3-Embedding-0.6B", "")))

    def paragraph(self):
        text = (ROOT / "docs" / "showcase_paragraph.md").read_text(encoding="utf-8")
        return text.split("## The paragraph", 1)[1].split("\n## ", 1)[0]

    def allowed(self):
        tables = (frozen.OUT / "tables.md").read_text(encoding="utf-8")
        return self.figures(tables) | {"686", "634", "324", "51", "1,000", "2,000", "200", "400"}

    @NEEDS_SHOWCASE
    def test_every_figure_in_the_showcase_paragraph_is_one_the_macs_tables_give(self):
        self.assertEqual(self.figures(self.paragraph()) - self.allowed(), set())
        self.assertIn("built and run on Databricks Free Edition with public data", self.paragraph())

    @NEEDS_SHOWCASE
    def test_control_a_figure_from_nowhere_is_not_allowed(self):
        self.assertEqual(self.figures(self.paragraph() + " It took 31,337 seconds.") - self.allowed(), {"31,337"})


if __name__ == "__main__":
    unittest.main()
