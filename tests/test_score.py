"""The scorer counts a miss as a miss, and the results reader fails closed. Each with its control."""
import unittest

from baseline import chunks, results, score
from tests.util import made_up_cases

R1 = chunks.load("r1.jsonl")
OTHERS = [r["chunk_id"] for r in R1 if r["state"] == "WY"]


def ranking(*needed_at, n=20):
    """A ranking of n chunks of another state, with the named chunks at the 1-based ranks given."""
    ids = OTHERS[:n]
    for rank, cid in needed_at:
        ids[rank - 1] = cid
    return [(cid, 1.0 - i / 100) for i, cid in enumerate(ids)]


class Scorer(unittest.TestCase):
    def setUp(self):
        self.cases = made_up_cases()
        self.ranked = {"PQ-01": ranking((6, "AK-DOM")), "PQ-02": ranking((2, "AL-MEET")),
                       "PQ-03": ranking((1, "AK-DOM")), "PQ-04": ranking()}

    def test_a_needed_claim_at_rank_6_is_missed_at_5_and_met_at_10(self):
        s = score.score_arm(self.cases[:1], {"PQ-01": self.ranked["PQ-01"]}, R1)
        self.assertEqual([s["at"][k]["groups_met"] for k in score.KS], [0, 1, 1])
        self.assertEqual([s["at"][k]["cases_complete"] for k in score.KS], [0, 1, 1])
        self.assertEqual(s["first_needed"]["within_5"], 0)
        self.assertEqual(s["first_needed"]["within_10"], 1)
        self.assertEqual(s["first_needed"]["median_of_found"], 6)

    def test_a_group_of_two_ids_is_met_by_either(self):
        for cid in ("AL-DOM", "AL-MEET"):
            s = score.score_arm(self.cases[1:2], {"PQ-02": ranking((3, cid))}, R1)
            self.assertEqual(s["at"][5]["groups_met"], 1)

    def test_a_case_with_one_of_two_groups_missed_is_not_complete(self):
        s = score.score_arm(self.cases[2:3], {"PQ-03": self.ranked["PQ-03"]}, R1)
        self.assertEqual((s["at"][20]["groups"], s["at"][20]["groups_met"], s["at"][20]["cases_complete"]), (2, 1, 0))

    def test_an_empty_ranking_misses_everything(self):
        s = score.score_arm(self.cases[:3], {c["id"]: [] for c in self.cases[:3]}, R1)
        self.assertEqual(s["at"][20]["groups_met"], 0)
        self.assertEqual(s["first_needed"]["not_in_20"], 3)
        self.assertEqual(s["top_score"]["cases_with_no_result"], 3)

    def test_a_case_with_no_group_adds_to_no_denominator(self):
        s = score.score_arm(self.cases, self.ranked, R1)
        self.assertEqual((s["at"][20]["cases"], s["at"][20]["groups"]), (3, 4))
        self.assertEqual(s["first_needed"]["cases"], 3)
        self.assertEqual(s["top_score"]["no_group"]["n"], 1)
        self.assertEqual(s["top_score"]["with_group"]["n"], 3)

    def test_a_window_retrieves_the_claims_it_holds(self):
        rows = chunks.load("r2a.jsonl")
        window = next(r for r in rows if "AK-DOM" in r["claim_ids"])
        other = [r["chunk_id"] for r in rows if r["state"] == "WY"][:4]
        ranked = {"PQ-01": [(c, 1.0) for c in other] + [(window["chunk_id"], 0.5)]}
        s = score.score_arm(self.cases[:1], ranked, rows)
        self.assertEqual(s["at"][5]["groups_met"], 1)
        self.assertEqual(s["at"][5]["context_chars"]["max"], sum(
            r["n_chars"] for r in rows if r["chunk_id"] in other + [window["chunk_id"]]))

    def test_context_size_counts_distinct_claims(self):
        s = score.score_arm(self.cases, self.ranked, R1)
        self.assertEqual(s["at"][5]["context_claims"], {"min": 5, "median": 5, "mean": 5.0, "max": 5})

    def test_the_scorer_refuses_results_for_other_cases_or_unknown_chunks(self):
        with self.assertRaises(score.ScoreError):
            score.score_arm(self.cases, {"PQ-01": []}, R1)
        with self.assertRaises(score.ScoreError):
            score.score_arm(self.cases[:1], {"PQ-01": [("ZZ-NOPE", 1.0)]}, R1)


class ResultsFailClosed(unittest.TestCase):
    def setUp(self):
        self.ids = ["PQ-01", "PQ-02"]
        self.good = {"R1": {"PQ-01": [("AK-DOM", 0.9), ("AL-DOM", 0.8)], "PQ-02": [("AL-DOM", 0.7)]}}

    def test_a_whole_file_is_read_back_as_written(self):
        self.assertEqual(results.parse(results.dump(self.good), self.ids), self.good)

    def test_control_a_missing_case(self):
        with self.assertRaises(results.ResultsError):
            results.parse(results.dump({"R1": {"PQ-01": self.good["R1"]["PQ-01"]}}), self.ids)

    def test_control_an_unknown_chunk_id(self):
        with self.assertRaises(results.ResultsError):
            results.parse(results.dump({"R1": dict(self.good["R1"], **{"PQ-02": [("AK-NOSUCH", 0.5)]})}), self.ids)

    def test_control_a_window_id_in_a_claim_arm(self):
        with self.assertRaises(results.ResultsError):
            results.parse(results.dump({"R1": dict(self.good["R1"], **{"PQ-02": [("AK-a-01", 0.5)]})}), self.ids)

    def test_control_scores_out_of_order(self):
        with self.assertRaises(results.ResultsError):
            results.parse(results.dump({"R1": dict(self.good["R1"], **{
                "PQ-01": [("AK-DOM", 0.1), ("AL-DOM", 0.8)]})}), self.ids)

    def test_control_a_string_that_is_not_an_id(self):
        lines = results.dump(self.good).decode().splitlines()
        for bad in (lines[0].replace('"AK-DOM"', '"what is the tax in Alaska"'),
                    lines[0].replace('"PQ-01"', '"a question, not an id"'),
                    lines[0].replace('"R1"', '"an arm that is not one"'),
                    lines[0][:-1] + ',"note":"text"}',
                    lines[0].replace("0.9", '"0.9"')):
            with self.assertRaises(results.ResultsError):
                results.parse(("\n".join([bad] + lines[1:]) + "\n").encode(), self.ids)

    def test_control_a_case_given_twice_and_too_many_results(self):
        lines = results.dump(self.good).decode().splitlines()
        with self.assertRaises(results.ResultsError):
            results.parse(("\n".join(lines + [lines[0]]) + "\n").encode(), self.ids)
        many = [(r["chunk_id"], 0.5) for r in R1[:21]]
        with self.assertRaises(results.ResultsError):
            results.check({"R1": {"PQ-01": many, "PQ-02": []}}, self.ids)


if __name__ == "__main__":
    unittest.main()
