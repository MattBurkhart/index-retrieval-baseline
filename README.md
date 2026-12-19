# A retrieval baseline for Ask the index

One measurement: how well vector search finds the claims a question needs, beside the way Ask the index finds
them now, with the same claims chunked three ways.

[Ask the index](https://ask.captiveindex.realtech.one/) answers questions from the
[State Captive Index](https://captiveindex.realtech.one/), whose public export holds 686 sourced claims in 51
state files. Ask uses no embeddings. It finds the states a question names and sends every claim of those states.
Here, vector search is scored beside that on Ask's own frozen test set of 75 cases, on one Mac, with an open
embedding model. It is a measurement and not a change to Ask, and nothing here is deployed.

A second part came later: an agent on Databricks that answers made-up public questions from a later release of
the same claims, under Ask's prompt and Ask's check. It is described under "On Databricks", below. Neither part
changes Ask.

## The finding

The test set's key lists 66 groups of claims that an answer needs, over 59 of the cases. Any one claim of a
group meets it.

<!-- the finding: stamped from results/summary.md by baseline/summary.py, never typed -->
Ask's own retrieval met 66 of 66 groups of needed claims. Vector search met:

| Arm | What it retrieves | Top 5 | Top 10 | Top 20 |
|---|---|---|---|---|
| **R1** | Vector search, one chunk to a claim | 55 of 66 | 61 of 66 | 64 of 66 |
| **R2a** | Vector search, the smaller windows | 54 of 66 | 57 of 66 | 61 of 66 |
| **R2b** | Vector search, the larger windows | 61 of 66 | 64 of 66 | 65 of 66 |
| **R3** | R1, filtered to the states the question names | 59 of 66 | 64 of 66 | 66 of 66 |
| **R0** | Ask as it is: every claim of the states the question names | 66 of 66 | 66 of 66 | 66 of 66 |

R0 has no top k. It retrieves a state whole, or two, so its count is the same in every column.
<!-- the end of the finding -->

At 686 claims, the simpler design holds: Ask's retrieval, with no embeddings, met every group of needed claims,
and no vector search met more. Filtered search reached every group only at its top 20, which is close to sending
the whole state, since a state here holds 10 to 21 claims.

The full tables are in [`results/summary.md`](results/summary.md), and the arms and measures are set out in
[`docs/design.md`](docs/design.md).

## The videos

Two short narrated walkthroughs:

- **The retrieval measurement:** <https://www.youtube.com/watch?v=EJs7h3xqyz4>
- **The answering agent:** <https://www.youtube.com/watch?v=n-yVeofq_fs>

## How it fits

```mermaid
flowchart TD
    index["State Captive Index<br/>its public export"]
    ask["Ask the index<br/>every claim of the states a question names"]
    index --> ask
    index --> chunks
    index -- "a later release" --> claims

    subgraph here["This repository"]
        chunks["The claims as chunks, three ways"]
        vectors["Vectors, made on a Mac<br/>with an open model"]
        exact["Exact search on the Mac,<br/>scored against Ask's test set"]
        barred["The barred names,<br/>checked on the Mac"]
        chunks --> vectors --> exact
    end

    ask -. "its own retrieval, scored beside" .-> exact
    ask -. "its prompt and its check, copied" .-> agent

    subgraph cloud["Databricks Free Edition: public data only"]
        delta["Delta tables"]
        search["Vector search indexes"]
        genie["A Genie agent"]
        delta --> search
        delta --> genie
        claims["The public claims, as one table"]
        aisearch["An AI Search index"]
        agent["The answering notebook"]
        model["An open model<br/>that Databricks serves"]
        volume["A volume:<br/>the answers and their checks"]
        claims --> aisearch --> agent
        agent <--> model
        agent --> volume
    end

    vectors --> delta
    volume -. "downloaded" .-> barred
```

The index's public export feeds Ask, and it feeds this repository. Here the claims are cut into chunks three
ways, an open model makes their vectors, and exact search on a Mac is scored against Ask's test set, beside
Ask's own retrieval. The same public chunks and vectors were also loaded into Databricks, as Delta tables,
vector search indexes and a Genie agent, and searched there with made-up public questions.

Later, the index's next release of the same claims went to Databricks as one table, with an AI Search index
that embeds the text itself. A notebook answers made-up public questions from it: it finds the states a
question names, searches for those states' claims, sends them to a hosted model under Ask's prompt, and holds
the draft to Ask's check. The answers come back to the Mac, where the barred names are checked before any
answer is used.

## What's here

| Path | What it holds |
|---|---|
| `baseline/` | The code: the chunk builders, the scorer, exact search, and the checks |
| `baseline/vendor/` | A copy of Ask's state finder, so that Ask's own retrieval can be run here |
| `baseline/rag/` | The answering agent's side: the refreshed claims' builders, the makers of its notebooks, a stand-in model, and the Mac's check of a run |
| `baseline/rag/answering/` | The answering path the notebook runs, with copies of Ask's check and instructions in `ask/` and `prompts/` |
| `data/slices/` | The index's public state files, byte for byte |
| `data/chunks/` | The three chunk files, built from the state files |
| `data/vectors/` | The chunks' vectors, as the model made them |
| `data/public/` | Made-up public questions, with their vectors, and the questions typed into Genie |
| `data/rag/` | The index's later release of the state files, with their chunks and vectors, more made-up questions, and the stand-in model's drafts |
| `results/summary.md` | The measurement, in summary |
| `results/standin_public/` | A keyword stand-in run on the made-up questions. It shows the path runs, and is not the measurement |
| `notebooks/` | The notebooks for Databricks, each run by hand: the measurement's, the refresh of the claims, and the answering agent's |
| `docs/` | The design, how it was built, the runbook, the pages read, and Genie's instructions |
| `tests/` | The tests. Each has a control that must fail |
| `tools/` | The script that fetches the model's files and verifies them |
| `PUBLIC_CUT_REPORT.md` | The export's own report: every file here with its SHA-256, every check, and the tests that skip here |
| `PUBLIC_VERSION.json` | Marks this as the public version, so that a check needing a private file says it was skipped |

## Run it

Python's standard library is enough for the checks. They need no key, no model and no network.

```bash
./run_checks.sh
```

Some checks need a file that is kept private. Each of those says it was skipped, and why.

The keyword stand-in runs the whole path, from chunk file to table, with no model:

```bash
python3 -m baseline.standin build
```

The embedding step needs a virtual environment in `.venv/` with the packages of `requirements-embed.txt`, and
the model's files, which `python3 tools/fetch_model.py` fetches once and verifies. Then:

```bash
.venv/bin/python -m baseline.embed chunks
```

The committed vectors are the ones this Mac made, and the results were made from them. Another machine may not
give the same bytes.

The answering path runs offline too, with a stand-in model and a stand-in search. The stand-in's drafts were
made by code from the public claims, and no model wrote them:

```bash
python3 -m baseline.rag.standin run
```

## On Databricks

The same pipeline was built and run on Databricks Free Edition with public data. The notebook is imported and
run by hand, a cell at a time: the steps are in [`docs/runbook.md`](docs/runbook.md).

**A grounded answering agent on Databricks.** I then built an agent on Databricks Free Edition that answers
made-up public questions from the index's own claims, under Ask's prompt and Ask's sentence check. A
serverless notebook, run by hand, finds the states a question names, searches an AI Search index over the
public claims for those states' claims, and sends them with the question to an open model that Databricks
serves. Ask's own check, copied from its code, then holds every sentence of the draft to the claim it cites,
and withholds one that fails; the single part of the check that never goes to Databricks, the list of barred
names, runs on my Mac over the downloaded answers before any answer is shown. Each step is traced with MLflow,
and the answers and their checks are written whole to a Unity Catalog volume. Every sentence is held to its
source, but whether it is the right source is what the measures check, and they caught an answer that was
true to its claim and still answered a neighboring question. Databricks' numbers stay private under its
terms, so no figure from the run is given here.

Its two notebooks, [`notebooks/rag_refresh.py`](notebooks/rag_refresh.py) and
[`notebooks/rag_agent.py`](notebooks/rag_agent.py), are made by code and run by hand. Each cell prints a check
that a person can read.

## What isn't here, and why

- **The test set, and anything made from it.** A test set that is published stops being a test. So the key, the
  results by case and the questions' vectors are kept private, and what is here is the summary.
- **Databricks' own numbers.** They are kept private under its terms. No figure here came out of Databricks.
  That holds for the answering agent too: its runs' answers, their checks, its traces and its measures are kept
  private. The code that takes a run in and checks it is here, and what a run gave is not.
- **The list of barred names.** Ask's check withholds a sentence that names a private firm on that list. The
  list is held as hashes, kept private, and never went to Databricks. Here the check fails closed without it,
  and the tests use a made-up word in its place.
- **The working records:** the briefs, the rulings, each stop's report and the agent's runbooks.
  [`docs/how-it-was-built.md`](docs/how-it-was-built.md) tells the same story in plain words.

## Limits

- **A small corpus.** There are 686 claims, and one group is a small share of the 66.
- **The measurement is of retrieval only.** No model wrote an answer in it, so it says nothing of how good an
  answer would be.
- **The agent's answers are not measured here.** Its measures came out of Databricks, so none is given. A
  sentence that passes Ask's check cites a claim the model was given and keeps the check's other rules. The
  check does not show that the claim is the one the question needs.
- **The agent's questions are made up,** from the public claims. They say nothing of how it would do on Ask's
  test set, which never goes to Databricks.
- **One model and one setting,** scored on one Mac. The agent used one hosted model, one way.
- **Not in production.** Ask retrieves and answers as it did before.

## Links

- The State Captive Index: <https://captiveindex.realtech.one/>
- Ask the index: <https://ask.captiveindex.realtech.one/>

## License

The code is under the MIT license: see [`LICENSE`](LICENSE). The data is covered in [`DATA.md`](DATA.md).
