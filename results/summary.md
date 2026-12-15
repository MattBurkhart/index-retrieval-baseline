# The measurement, in summary

Ask's frozen test set of 75 cases, scored on one Mac. The key lists, for 59 of them, the claims an answer needs: 66 groups in all, where any one claim of a group meets it. The other 16 are cases Ask should decline, and need no claim.

Only retrieval was measured. No model wrote an answer, and no target was set beforehand. The arms and the measures are set out in `docs/design.md`.

This file is built by code, with `python3 -m baseline.summary build`, from the measurement's scores. Those name the test set's cases by id, so they are kept private. This file holds aggregates only: no case's id, and no row for a case.

Nothing here came out of Databricks.

## Groups met, by arm

Ask's own retrieval met 66 of 66 groups of needed claims. Vector search met:

| Arm | What it retrieves | Top 5 | Top 10 | Top 20 |
|---|---|---|---|---|
| **R1** | Vector search, one chunk to a claim | 55 of 66 | 61 of 66 | 64 of 66 |
| **R2a** | Vector search, the smaller windows | 54 of 66 | 57 of 66 | 61 of 66 |
| **R2b** | Vector search, the larger windows | 61 of 66 | 64 of 66 | 65 of 66 |
| **R3** | R1, filtered to the states the question names | 59 of 66 | 64 of 66 | 66 of 66 |
| **R0** | Ask as it is: every claim of the states the question names | 66 of 66 | 66 of 66 | 66 of 66 |

R0 has no top k. It retrieves a state whole, or two, so its count is the same in every column.

## Groups met and cases complete

A group is met when one of its claims is among those retrieved. A case is complete when every one of its groups is met.

| Arm | k | Groups met | Cases complete |
|---|---|---|---|
| R0 | all it retrieves | 66 of 66 | 59 of 59 |
| R1 | 5 | 55 of 66 | 50 of 59 |
| R1 | 10 | 61 of 66 | 54 of 59 |
| R1 | 20 | 64 of 66 | 57 of 59 |
| R2a | 5 | 54 of 66 | 49 of 59 |
| R2a | 10 | 57 of 66 | 52 of 59 |
| R2a | 20 | 61 of 66 | 55 of 59 |
| R2b | 5 | 61 of 66 | 54 of 59 |
| R2b | 10 | 64 of 66 | 57 of 59 |
| R2b | 20 | 65 of 66 | 58 of 59 |
| R3 | 5 | 59 of 66 | 53 of 59 |
| R3 | 10 | 64 of 66 | 57 of 59 |
| R3 | 20 | 66 of 66 | 59 of 59 |

## Context size

The median, over the cases, of what an arm retrieves: the characters of its chunks' text, and the distinct claims they hold.

| Arm | k | Median characters | Median distinct claims |
|---|---|---|---|
| R0 | all it retrieves | 10,585 | 14 |
| R1 | 5 | 4,228 | 5 |
| R1 | 10 | 8,958 | 10 |
| R1 | 20 | 18,099 | 20 |
| R2a | 5 | 5,027 | 9 |
| R2a | 10 | 9,855 | 15 |
| R2a | 20 | 19,613 | 29 |
| R2b | 5 | 9,810 | 13 |
| R2b | 10 | 19,100 | 27 |
| R2b | 20 | 38,368 | 52 |
| R3 | 5 | 4,022 | 5 |
| R3 | 10 | 7,702 | 10 |
| R3 | 20 | 11,531 | 16 |

R0's row counts the claims' text, as the other rows do. As Ask lays the state files out for its model, headings included, the median is 10,492 characters. The two are counted a little differently, so set them side by side with care.

## What this was built from

- The scores file of the working repository, made at its commit `1b61620`.
- Its SHA-256: `4847888a2c9c05500eff241632118f608b6ecc8332e766b7bc232471e735c6ac`.
- The public version can't rebuild this file, since it doesn't hold the scores. The check was run before the public version was cut, and the cut's report records it.
