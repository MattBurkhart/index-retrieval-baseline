# A retrieval baseline for Ask the index

One measurement: how well vector search finds the claims a question needs, beside the way Ask the index finds
them now, with the same claims chunked three ways.

[Ask the index](https://ask.captiveindex.realtech.one/) answers questions from the
[State Captive Index](https://captiveindex.realtech.one/), whose public export holds 686 sourced claims in 51
state files. Ask uses no embeddings. It finds the states a question names and sends every claim of those states.
Here, vector search is scored beside that on Ask's own frozen test set of 75 cases, on one Mac, with an open
embedding model. It is a measurement and not a change to Ask: nothing here is deployed, and no model writes an
answer.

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

## The video

A short narrated walkthrough: <https://www.youtube.com/watch?v=EJs7h3xqyz4>

## How it fits

```mermaid
flowchart TD
    index["State Captive Index<br/>its public export"]
    ask["Ask the index<br/>every claim of the states a question names"]
    index --> ask
    index --> chunks

    subgraph here["This repository"]
        chunks["The claims as chunks, three ways"]
        vectors["Vectors, made on a Mac<br/>with an open model"]
        exact["Exact search on the Mac,<br/>scored against Ask's test set"]
        chunks --> vectors --> exact
    end

    ask -. "its own retrieval, scored beside" .-> exact

    subgraph cloud["Databricks Free Edition: public data only"]
        delta["Delta tables"]
        search["Vector search indexes"]
        genie["A Genie agent"]
        delta --> search
        delta --> genie
    end

    vectors --> delta
```

The index's public export feeds Ask, and it feeds this repository. Here the claims are cut into chunks three
ways, an open model makes their vectors, and exact search on a Mac is scored against Ask's test set, beside
Ask's own retrieval. The same public chunks and vectors were also loaded into Databricks, as Delta tables,
vector search indexes and a Genie agent, and searched there with made-up public questions.

## What's here

| Path | What it holds |
|---|---|
| `baseline/` | The code: the chunk builders, the scorer, exact search, and the checks |
| `baseline/vendor/` | A copy of Ask's state finder, so that Ask's own retrieval can be run here |
| `data/slices/` | The index's public state files, byte for byte |
| `data/chunks/` | The three chunk files, built from the state files |
| `data/vectors/` | The chunks' vectors, as the model made them |
| `data/public/` | Made-up public questions, with their vectors, and the questions typed into Genie |
| `results/summary.md` | The measurement, in summary |
| `results/standin_public/` | A keyword stand-in run on the made-up questions. It shows the path runs, and is not the measurement |
| `notebooks/` | The notebook for Databricks, run by hand |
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

## On Databricks

The same pipeline was built and run on Databricks Free Edition with public data. The notebook is imported and
run by hand, a cell at a time: the steps are in [`docs/runbook.md`](docs/runbook.md).

## What isn't here, and why

- **The test set, and anything made from it.** A test set that is published stops being a test. So the key, the
  results by case and the questions' vectors are kept private, and what is here is the summary.
- **Databricks' own numbers.** They are kept private under its terms. No figure here came out of Databricks.
- **The working records:** the briefs, the rulings and each stop's report.
  [`docs/how-it-was-built.md`](docs/how-it-was-built.md) tells the same story in plain words.

## Limits

- **A small corpus.** There are 686 claims, and one group is a small share of the 66.
- **Retrieval only.** No model wrote an answer, so nothing here says how good an answer would be.
- **One model and one setting,** scored on one Mac.
- **Not in production.** Ask retrieves as it did before.

## Links

- The State Captive Index: <https://captiveindex.realtech.one/>
- Ask the index: <https://ask.captiveindex.realtech.one/>

## License

The code is under the MIT license: see [`LICENSE`](LICENSE). The data is covered in [`DATA.md`](DATA.md).
