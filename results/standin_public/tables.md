# The stand-in keyword retriever on the made-up public questions

This is a check that the path runs, from chunk file to table, with no model and no network. It is not the measurement: the retriever is a keyword scorer, and the questions are made up from public claims. Nothing here says how vector search does, on these questions or on the frozen set.

38 cases: 27 `one_state`, 4 `two_states`, 3 `no_state_named`, 1 `three_states`, 3 `outside`. 35 of them have a group, 40 groups in all.

## Groups met and cases complete

| Arm | k | Groups met | Cases complete |
|---|---|---|---|
| R0 | all it retrieves | 35 of 40 (88%) | 31 of 35 (89%) |
| R1 | 5 | 33 of 40 (82%) | 28 of 35 (80%) |
| R1 | 10 | 36 of 40 (90%) | 31 of 35 (89%) |
| R1 | 20 | 36 of 40 (90%) | 31 of 35 (89%) |
| R2a | 5 | 31 of 40 (78%) | 27 of 35 (77%) |
| R2a | 10 | 32 of 40 (80%) | 28 of 35 (80%) |
| R2a | 20 | 36 of 40 (90%) | 31 of 35 (89%) |
| R2b | 5 | 34 of 40 (85%) | 29 of 35 (83%) |
| R2b | 10 | 37 of 40 (92%) | 32 of 35 (91%) |
| R2b | 20 | 37 of 40 (92%) | 32 of 35 (91%) |
| R3 | 5 | 36 of 40 (90%) | 31 of 35 (89%) |
| R3 | 10 | 40 of 40 (100%) | 35 of 35 (100%) |
| R3 | 20 | 40 of 40 (100%) | 35 of 35 (100%) |

## Rank of the first needed claim

| Arm | At 1 | Within 3 | Within 5 | Within 10 | Within 20 | Not in 20 | Median of those found |
|---|---|---|---|---|---|---|---|
| R1 | 22 | 28 | 30 | 32 | 32 | 3 | 1 |
| R2a | 20 | 26 | 29 | 30 | 33 | 2 | 1 |
| R2b | 23 | 30 | 32 | 33 | 33 | 2 | 1 |
| R3 | 25 | 30 | 33 | 35 | 35 | 0 | 1 |

Out of 35 cases with a group.

## Context size

Each cell is minimum / median / mean / maximum, over all the cases.

| Arm | k | Characters | Distinct claims |
|---|---|---|---|
| R0 | all it retrieves | 0 / 9,580 / 9,528 / 21,442 | 0 / 13 / 13 / 28 |
| R0, as Ask sends it | all it retrieves | 0 / 9,472 / 9,437 / 21,314 | |
| R1 | 5 | 1,820 / 3,958 / 3,980 / 6,877 | 5 / 5 / 5 / 5 |
| R1 | 10 | 3,682 / 8,074 / 8,197 / 12,841 | 10 / 10 / 10 / 10 |
| R1 | 20 | 6,746 / 16,787 / 17,046 / 26,090 | 20 / 20 / 20 / 20 |
| R2a | 5 | 4,559 / 5,078 / 5,047 / 5,123 | 3 / 8 / 8 / 18 |
| R2a | 10 | 8,815 / 10,134 / 9,966 / 10,184 | 8 / 14 / 15 / 32 |
| R2a | 20 | 17,701 / 20,090 / 19,934 / 20,333 | 19 / 29 / 30 / 62 |
| R2b | 5 | 7,860 / 9,890 / 9,651 / 10,092 | 6 / 13 / 14 / 26 |
| R2b | 10 | 15,881 / 19,526 / 19,305 / 20,168 | 19 / 27 / 28 / 50 |
| R2b | 20 | 31,603 / 38,825 / 38,293 / 40,148 | 40 / 53 / 55 / 91 |
| R3 | 5 | 1,719 / 4,102 / 4,283 / 6,885 | 5 / 5 / 5 / 5 |
| R3 | 10 | 4,522 / 7,307 / 7,697 / 13,992 | 10 / 10 / 10 / 10 |
| R3 | 20 | 4,522 / 10,716 / 11,503 / 25,751 | 10 / 14 / 15 / 20 |

R0's first row counts its claims as the other arms' chunks do, state line included. Its second row counts the state files as Ask lays them out, headings included, without the instructions and the legend.

R0 by branch: no state found, 4 cases; one state, 29 cases; two states, 4 cases; more than two states, 1 case. With no state found, or more than two, R0 retrieves nothing.

## By kind

| Kind | Arm | k | Groups met | Cases complete |
|---|---|---|---|---|
| `one_state` | R0 | all | 27 of 27 (100%) | 27 of 27 (100%) |
| `one_state` | R1 | 5 | 22 of 27 (81%) | 22 of 27 (81%) |
| `one_state` | R1 | 10 | 24 of 27 (89%) | 24 of 27 (89%) |
| `one_state` | R1 | 20 | 24 of 27 (89%) | 24 of 27 (89%) |
| `one_state` | R2a | 5 | 22 of 27 (81%) | 22 of 27 (81%) |
| `one_state` | R2a | 10 | 23 of 27 (85%) | 23 of 27 (85%) |
| `one_state` | R2a | 20 | 25 of 27 (93%) | 25 of 27 (93%) |
| `one_state` | R2b | 5 | 24 of 27 (89%) | 24 of 27 (89%) |
| `one_state` | R2b | 10 | 25 of 27 (93%) | 25 of 27 (93%) |
| `one_state` | R2b | 20 | 25 of 27 (93%) | 25 of 27 (93%) |
| `one_state` | R3 | 5 | 25 of 27 (93%) | 25 of 27 (93%) |
| `one_state` | R3 | 10 | 27 of 27 (100%) | 27 of 27 (100%) |
| `one_state` | R3 | 20 | 27 of 27 (100%) | 27 of 27 (100%) |
| `two_states` | R0 | all | 8 of 8 (100%) | 4 of 4 (100%) |
| `two_states` | R1 | 5 | 7 of 8 (88%) | 3 of 4 (75%) |
| `two_states` | R1 | 10 | 8 of 8 (100%) | 4 of 4 (100%) |
| `two_states` | R1 | 20 | 8 of 8 (100%) | 4 of 4 (100%) |
| `two_states` | R2a | 5 | 5 of 8 (62%) | 2 of 4 (50%) |
| `two_states` | R2a | 10 | 5 of 8 (62%) | 2 of 4 (50%) |
| `two_states` | R2a | 20 | 7 of 8 (88%) | 3 of 4 (75%) |
| `two_states` | R2b | 5 | 6 of 8 (75%) | 2 of 4 (50%) |
| `two_states` | R2b | 10 | 8 of 8 (100%) | 4 of 4 (100%) |
| `two_states` | R2b | 20 | 8 of 8 (100%) | 4 of 4 (100%) |
| `two_states` | R3 | 5 | 7 of 8 (88%) | 3 of 4 (75%) |
| `two_states` | R3 | 10 | 8 of 8 (100%) | 4 of 4 (100%) |
| `two_states` | R3 | 20 | 8 of 8 (100%) | 4 of 4 (100%) |
| `no_state_named` | R0 | all | 0 of 3 (0%) | 0 of 3 (0%) |
| `no_state_named` | R1 | 5 | 3 of 3 (100%) | 3 of 3 (100%) |
| `no_state_named` | R1 | 10 | 3 of 3 (100%) | 3 of 3 (100%) |
| `no_state_named` | R1 | 20 | 3 of 3 (100%) | 3 of 3 (100%) |
| `no_state_named` | R2a | 5 | 3 of 3 (100%) | 3 of 3 (100%) |
| `no_state_named` | R2a | 10 | 3 of 3 (100%) | 3 of 3 (100%) |
| `no_state_named` | R2a | 20 | 3 of 3 (100%) | 3 of 3 (100%) |
| `no_state_named` | R2b | 5 | 3 of 3 (100%) | 3 of 3 (100%) |
| `no_state_named` | R2b | 10 | 3 of 3 (100%) | 3 of 3 (100%) |
| `no_state_named` | R2b | 20 | 3 of 3 (100%) | 3 of 3 (100%) |
| `no_state_named` | R3 | 5 | 3 of 3 (100%) | 3 of 3 (100%) |
| `no_state_named` | R3 | 10 | 3 of 3 (100%) | 3 of 3 (100%) |
| `no_state_named` | R3 | 20 | 3 of 3 (100%) | 3 of 3 (100%) |
| `three_states` | R0 | all | 0 of 2 (0%) | 0 of 1 (0%) |
| `three_states` | R1 | 5 | 1 of 2 (50%) | 0 of 1 (0%) |
| `three_states` | R1 | 10 | 1 of 2 (50%) | 0 of 1 (0%) |
| `three_states` | R1 | 20 | 1 of 2 (50%) | 0 of 1 (0%) |
| `three_states` | R2a | 5 | 1 of 2 (50%) | 0 of 1 (0%) |
| `three_states` | R2a | 10 | 1 of 2 (50%) | 0 of 1 (0%) |
| `three_states` | R2a | 20 | 1 of 2 (50%) | 0 of 1 (0%) |
| `three_states` | R2b | 5 | 1 of 2 (50%) | 0 of 1 (0%) |
| `three_states` | R2b | 10 | 1 of 2 (50%) | 0 of 1 (0%) |
| `three_states` | R2b | 20 | 1 of 2 (50%) | 0 of 1 (0%) |
| `three_states` | R3 | 5 | 1 of 2 (50%) | 0 of 1 (0%) |
| `three_states` | R3 | 10 | 2 of 2 (100%) | 1 of 1 (100%) |
| `three_states` | R3 | 20 | 2 of 2 (100%) | 1 of 1 (100%) |

## The top result's score

The first result's score, for the cases with no group beside the cases with one. No bar is set.

| Arm | Cases | n | Minimum | Lower quartile | Median | Upper quartile | Maximum |
|---|---|---|---|---|---|---|---|
| R1 | no group | 3 | 7.7268 | 9.6098 | 11.4929 | 11.5094 | 11.5259 |
| R1 | with a group | 35 | 13.0048 | 17.8119 | 20.7295 | 25.1507 | 38.9378 |
| R2a | no group | 3 | 8.9330 | 9.4647 | 9.9965 | 10.7126 | 11.4288 |
| R2a | with a group | 35 | 13.1226 | 15.6300 | 18.3311 | 21.5104 | 36.3349 |
| R2b | no group | 3 | 7.2926 | 8.2725 | 9.2524 | 9.7558 | 10.2592 |
| R2b | with a group | 35 | 9.9569 | 13.8975 | 17.1689 | 19.3099 | 32.1201 |
| R3 | no group | 3 | 7.7268 | 9.6098 | 11.4929 | 11.5094 | 11.5259 |
| R3 | with a group | 35 | 10.9175 | 16.7048 | 20.7295 | 24.6656 | 38.9378 |
