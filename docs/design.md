# The design

What was compared, how it was measured, and what was fixed before any run.

## The question

Ask the index answers a question from the State Captive Index's public claims. It retrieves without embeddings:
it finds the states a question names, and sends its model every claim of those states. The question here is how
well vector search finds the claims an answer needs, beside that, when the same claims are chunked three ways.

Only retrieval is measured. No model writes an answer in the measurement, and nothing here changes Ask. The
answering agent, built later, is described at the end of this page.

## The corpus

The index's public export: 686 claims, in 51 state files. A state holds 10 to 21 claims.

**A claim's text** is the text Ask sends its model for that claim: its id, its kind and the question that kind
answers, its tier and grade, every text field of its line, the claims it rests on, and its sources' citations.
`baseline/layout.py` lays it out, and a test in the working repository proves it gives Ask's own bytes for
every claim.

**Every chunk begins with its state's line,** such as `Vermont (VT)`. Without it a chunk would name its state
only by the two letters in an id, while a question names it in words. The line is on every chunk of every arm,
so the arms differ in where the cuts fall and not in whether the state is named.

## The arms

| Arm | Chunks | What a query does |
|---|---|---|
| **R0** | None | Ask as it is: the states Ask's own function finds in the question, and every claim of those states |
| **R1** | 686, one to a claim | Vector search over every chunk |
| **R2a** | 634 windows of 1,000 characters, overlapping by 200 | The same |
| **R2b** | 324 windows of 2,000 characters, overlapping by 400 | The same |
| **R3** | R1's chunks | The same, filtered to the states found in the question. With none found, no filter |

**R0** follows Ask exactly. Ask caps a question at two states. With more, its code declines before any model
is called, and nothing is retrieved. With none, nothing is retrieved either. The state finder is Ask's own:
`baseline/vendor/ask_states.py` is a copy of it, held to its SHA-256, and a test in the working repository
proves that the copy's code is the original's.

**R2's windows.** Each state's claim texts are joined in the file's order, with a blank line between them, and
cut into windows. Sizes are in characters, so the cut needs no tokenizer and gives the same bytes on any
machine. R2a gives about as many chunks as R1, so those two differ mainly in where the cuts fall. R2b gives
half as many, each twice as long.

**A window holds a claim** when it contains at least half of the claim's characters or, for a claim longer than
the window, when at least half of the window is that claim's text. A window retrieves the claims it holds. So a
group met by a window can rest on part of a claim's text. The builder fails if any claim is held by no window.

**R3** is the case for metadata: the same index as R1, with a filter on the state. Where more than two states
are found it filters to all of them, since the cap is Ask's rule and not the filter's.

**One query to a case and an arm,** asking for 20 results. The results at 5 and at 10 are the first 5 and 10 of
those 20.

## The vectors

One open model, Qwen3-Embedding-0.6B, run offline on one Mac. A chunk is embedded as it is. A question carries
the model's own query instruction, which was fixed in the code before any question was embedded. Each vector
has 1,024 numbers and length 1, so the dot product of two is their cosine.

The chunks' vectors are in `data/vectors/`, as the model made them. The test set's questions were embedded into
a private folder, and their vectors are in no version of this repository.

## Why the search is exact

Every chunk's score is computed for every question, and none is skipped (`baseline/exact.py`). So the ranking
is the true one for these vectors, and there is no approximate index whose misses would have to be accounted
for. With at most 686 chunks that costs nothing: the whole search runs in seconds, with Python's standard
library.

Results are ordered by score, highest first, and by chunk id where scores tie.

## The test set and its key

Ask's frozen test set has 75 cases. Its key lists, for 59 of them, the claims an answer needs: 66 groups in
all, where any one claim of a group meets it. The other 16 are cases Ask should decline, and need no claim.

The set is not in this repository, and neither is anything made from it. A test set that is published stops
being a test. What is here is `results/summary.md`: aggregates built by code from the private scores.

## The measures

Computed by code (`baseline/score.py`) from a results file, the chunk files and a key.

| Measure | What it counts |
|---|---|
| Groups met at k | The groups with one of their claims among those held by the top k chunks |
| Cases complete at k | The cases with every group met, out of the cases that have a group |
| First needed claim | The rank of the first chunk that holds any claim of any of the case's groups |
| Context size at k | The characters of the top k chunks' text, and the distinct claims they hold |
| Top score | The first result's score, for the cases that need no claim beside those that do. No bar is set |

R0 has no k. Its size is counted two ways: as the sum of its claims' texts, to set beside the chunks, and as
the text Ask sends, headings included.

`results/summary.md` gives the first two measures and the median context size. The others come close to a
single case's value, so they are kept private with the results by case.

## Fixed before any run

- The arms, the window sizes and the rule for when a window holds a claim.
- The state line on every chunk.
- The model, its query instruction, and exact search.
- The measures above, and k of 5, 10 and 20.
- **No target.** Every arm is reported however it comes out.

## Decided after the results were seen

- **In the scoring: nothing.** The measures are the plan's.
- **In the writing:** which columns the short tables carry, the caveats, and the two sentences on the finding
  in the README.
- **For the public version:** which tables `results/summary.md` holds.

## What was not measured

- **No answer, in the measurement.** Finding a claim is not the same as answering from it.
- **One model, one way.** One open model, its own query instruction, exact search, no reranker and no keyword
  search on the test set. Another model or setting could move every number.
- **A small corpus and a small test set.** One group is a small share of the 66, so a difference of one or two
  groups says little.
- **The filtered arm at its top 20 is close to R0.** A state holds 10 to 21 claims, so the top 20 of a search
  filtered to one state is nearly the whole state, which is what Ask sends now.

## The made-up questions and the stand-in

`data/public/questions.json` holds made-up public questions, written from the public claims. They are not the
test set and stand for nothing about it. They have two uses:

- **The keyword stand-in** (`baseline/standin.py`) ranks chunks for them with no model, and the scorer and the
  tables run on its results. So a clean copy of this repository exercises every step from chunk file to table.
  It is not an arm of the measurement.
- **The run on Databricks** searches with them, since nothing made from the test set is sent there.
  `docs/runbook.md` has the steps.

The answering agent asks them again, with more made-up questions written later (`data/rag/questions_new.json`)
for what the first ones don't reach. Each was read against the test set before any use. Its own stand-in is a
model: `baseline/rag/standin.py` returns drafts made by code from each question's made-up key, some built wrong
on purpose, so that every way the path can end is run with no model and no key.

## The answering agent

**What it does.** One made-up public question goes in, and one shown answer comes out, in Ask's order:

1. **The states.** Ask's own state finder finds the states the question names. With more than Ask allows, code
   declines before any search or model. With none, the model is called with no claims, as Ask does it, and may
   only decline.
2. **Retrieval.** A search over the public claims, one chunk to a claim, filtered to the states found, chooses
   the claims. Their text comes from the verified state files, so the index chooses and the files speak.
3. **The model.** A hosted open model is sent Ask's instructions, adapted in three named passages for claims
   that were retrieved and not whole state files, with the claims and the question.
4. **The contract.** The answer must be one JSON object of Ask's shape, or nothing it wrote is shown.
5. **The check.** Ask's sentence check holds each sentence to the claims it cites: it must cite a claim it was
   given, hold no address, hold no figure that its claims don't hold, and keep the check's other rules. A
   sentence that fails is withheld, with every reason that applies.
6. **What is shown** is built by code from the state files and Ask's fixed texts.

**What is Ask's, unchanged:** the state finder, the scope line, the contract, the check with the live server's
extra rule switched on, and everything shown. The copies are in `baseline/rag/answering/ask/` and
`baseline/rag/answering/prompts/`, each held to its SHA-256.

**What differs from Ask:** retrieval is a search and not the whole state; the model and how it is called; the
three passages of the instructions; and the barred check, which runs on the Mac over the downloaded answers,
since the list never goes to Databricks. A sentence the Mac's check would withhold is never used.

**What the check does not show.** It shows that a shown sentence cites a claim the model was given and keeps the
rules. It does not show that the sentence says what the claim says, or that the claim is the one the question
needs.

**The measures,** set before any run, with no target: the states found and the branch taken; the outcome; the
claims retrieved, and whether each group of the question's made-up key has one among them; the sentences
drafted, passed and withheld, with the reasons; whether a shown sentence cites each group of the key; the
claims cited beyond the key; and the tokens. Their numbers came out of Databricks and are kept private.

**What was not measured:** whether a sentence that passed is right; how the answers vary from run to run; and
the check for a claim marked not settled, which no run reached. That check and its wording are proven offline
only, by the check's fixtures.
