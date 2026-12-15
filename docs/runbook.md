# The runbook: the public-data run on Databricks, by hand

Written for the repository's owner, who did every step here by hand, in his own browser. It is kept as he
followed it, so "you" is whoever runs it. No session signs in, drives the console or sees a token.

**Where this stands.** You have run the notebook twice, both on 13 December 2026.
- **The first run** went as far as cell 6, which waited out its limit on an index that Free Edition's pipeline
  quota had refused, while earlier updates still counted. Stop 3a fixed the notebook for that.
- **The rerun** ran the fixed notebook from its first cell to its last, with no error recorded. Its downloaded
  files are kept private, as downloaded.
- **The workspace now holds** what the notebook makes: the tables of chunks, the table for Genie, the endpoint,
  the indexes over the Mac's vectors and `r1_managed`, which Databricks embedded itself, the uploaded files in
  the volume, and the Genie Agent you made by hand.

This file was corrected at stop 3b from the rerun's record. Where a line below says what the rerun showed, it is
from that record. Everything else is as stop 3a wrote it.

**What goes up is public data only:** the index's public claims, as chunks with vectors made on the Mac and as
one table, and 38 made-up questions. Nothing made from Ask's test set is uploaded: that is the owner's rule.

**What comes back stays private.** Every number the notebook prints or writes came out of Databricks. It is
kept private unless Databricks gives written permission, and the public version of this repository holds none.

**The console's labels.** Where a label below comes from your own first run or first look, it is as you saw it.
The rest follow Databricks' pages, and may differ from what you see. No session has opened the console.

## If a cell's check fails

**Stop, and send the cell's printed line.** A check has failed when a cell prints a line starting `STOP`, when
what it prints is not what the table below says you should see, or when the cell ends in an error.

- Don't run the next cell, and don't run the failed cell again.
- Send the session the cell's number and the line it printed, copied as it is. For an error, send its last line:
  the error's name and what follows it.
- Leave out the workspace's address, your user name and anything from the address bar. If the printed line holds
  one of those, replace it with `[address]` before sending.
- Nothing is lost by stopping. Every cell can be run again later, and it takes what is already right as built.

## The rerun: the steps, as you followed them on 13 December

These are the steps of the rerun, kept as written for it, with what it showed. For a run after it, see "Running
it again later" below: everything is now built, so every cell should say `taken as built`.

The workspace was as the first run left it: three tables, three built indexes, the endpoint, and six files in
the volume. The fixed notebook took all of that as built, and made only what was new.

1. **On the Mac,** run the checks and build the files. The checks should end with `OK`, and then a line for
   each rebuild check that says a file is what the code gives.

   ```bash
   ./run_checks.sh
   ```

   ```bash
   python3 -m baseline.upload build
   ```

   This writes eight files into `upload/`. Six are byte for byte the files you uploaded on 13 December. Two are
   new: `claims.jsonl` and `claims_columns.json`.

2. **Import the notebook again.** In the Workspace browser, choose Import and pick
   `notebooks/retrieval_baseline.py`. Its cell 3 holds the eight files' hashes, and its cells 4 to 8 are the
   fixed ones. Import it under a new name, or replace the old one. Attach it to serverless compute.

3. **Upload the two new files** to the volume `files`, beside the six: `claims.jsonl` and
   `claims_columns.json`. Leave the six that are there. If you upload all eight again, nothing is harmed.

4. **Run from cell 1, one cell at a time.** Leave cell 2 as it is: `RUN_ID` stays `first-look`, since the first
   run wrote no results. What you should see, where it differs from a first run:

   | Cell | On this rerun |
   |---|---|
   | 3 | `8 of 8 files match` |
   | 4 | `r1: 686 rows, 686 of them whole, taken as built`, and the same for `r2a` (634) and `r2b` (324). No table is written. |
   | 4b | `state_captive_claims: 686 rows, 51 states, 44 columns, written, comments written`, then `4 of 4 column counts are as built on the Mac`. This table is new. |
   | 5 | `endpoint ONLINE after … seconds`, almost at once. |
   | 6 | Three lines showing each index's state, then `r1_self: 686 rows indexed, taken as built`, and the same for `r2a_self` (634) and `r2b_self` (324). No index is made and none is synced. It should take seconds. |
   | 7 to 13 | As the table of cells below. These ran for the first time on the rerun. |

   **What the rerun showed that this table did not expect:** cell 8 found hosted embedding models in its
   listing and built one more index, `r1_managed`, where this runbook had said to expect a skip. The table of
   cells below is corrected.

   - **If cell 4 says `written` for a table,** that table's rows were not the file's. The cell has written it
     again, and cell 6 then syncs its index and waits for the update to end. That is not a failure. Say so in
     your report.
   - **If cell 4 says `taken as built (same count, rows not compared (…))`,** Spark could not compare the rows
     and the cell went by the count. Carry on, and send the line.
   - **The pipeline's state is readable.** On the rerun, cell 6's state line for each index gave the index's
     state, its pipeline's state and its last update's state: `ONLINE_NO_PENDING_UPDATE`, `IDLE` and
     `COMPLETED` for a built index. That settles a point the pages left open.
   - **If cell 6 prints `pipeline not readable (…)`** all the same, the notebook can't read the index's
     pipeline this time and is going by the index's own state. It is no longer expected. Carry on, and send
     the line.
   - **If cell 6 prints `waiting for the update of … to end`,** it takes an index's update to be running, and
     starts nothing until it ends. On this rerun no update should be running. Look at that index's page: if its
     update shows Completed, the notebook is misreading the state. You can interrupt the cell, or let it stop by
     itself after 20 minutes. Either way, send the state line it printed for that index.

5. **Download the results,** as step 9 below, and tell the session, as step 10.

## A first run, from nothing

### Before you start, on the Mac

1. In the repository's folder, run the checks. They should end with `OK`, and then a line for each rebuild
   check that says a file is what the code gives.

   ```bash
   ./run_checks.sh
   ```

2. Build the files to upload. This writes eight files into `upload/`.

   ```bash
   python3 -m baseline.upload build
   ```

   | File | Size | What it is |
   |---|---|---|
   | `r1.jsonl` | about 10 MB | 686 chunks, one to a claim, each with its vector |
   | `r2a.jsonl` | about 10 MB | 634 windows of 1,000 characters, each with its vector |
   | `r2b.jsonl` | about 5 MB | 324 windows of 2,000 characters, each with its vector |
   | `public_questions.jsonl` | 5 KB | the 38 made-up questions |
   | `public_query_vectors.jsonl` | about 0.5 MB | each made-up question's vector, made on the Mac |
   | `local_exact.jsonl` | about 65 KB | exact search's top 20 on the Mac, for cell 11 to compare with |
   | `claims.jsonl` | about 0.9 MB | the 686 public claims, one row a claim, for the Genie table |
   | `claims_columns.json` | 7 KB | that table's columns: each one's name, type and meaning |

   The 38 made-up questions have been read by the research chat against the test set. The Genie questions are in no
   upload file: they are typed by hand. See "Genie" below for where they stand.

### In Databricks

3. **Look before anything is made.**
   - In the Catalog panel: the name of your catalog. The notebook assumes `workspace`. The table for Genie goes
     in `workspace.default`, which your first look found empty.
   - There is nothing to check under Previews: your profile menu has none. Each index is made with query
     logging off, and step 8 has you confirm it on the index's own page.
   - The hosted embedding models show on Unity Gateway's Models tab, and your first look found the Serving page
     empty. **Cell 8 finds them all the same.** It asks for the list of serving endpoints, and on the rerun that
     list held them (`docs/sources.md`, S12). So expect cell 8 to build an index.

4. **Import the notebook.** In the Workspace browser, choose Import, and pick the file
   `notebooks/retrieval_baseline.py` from the repository's folder. Open it and attach it to serverless compute.

5. **Run cell 1.** It is two small cells: the install, then the restart. Run both.

6. **Edit and run cell 2.** Put your catalog's name in `CATALOG` if it is not `workspace`. Leave the rest. The cell
   makes a schema named `retrieval_baseline` and a volume named `files`, and prints the folder to upload into.

7. **Upload the eight files.** In the Catalog panel, open your catalog, the schema `retrieval_baseline`, and the
   volume `files`. Choose **Upload to this volume** and pick the eight files from the repository's `upload/`
   folder. **If the panel doesn't show the schema, press its refresh arrow** (see "The Catalog panel" below).

8. **Run cells 3 to 13, one at a time.** Read what each prints before running the next. After cell 6, open one
   index's page and confirm that query payload logging shows off.

| Cell | What it does | What you should see | If you don't |
|---|---|---|---|
| 1 | Installs the search client, restarts Python. | The install finishes with no error. | Stop. Free Edition limits what a notebook can download. Report the error's name. |
| 2 | The names; makes the schema and the volume. | `schema … and volume files are there`, and the folder. | A permission error means the catalog's name is wrong, or you can't create a schema in it. |
| 3 | Checks each uploaded file's SHA-256. | `8 of 8 files match` | A line starting `STOP:` names the file. Upload it again from `upload/`. |
| 4 | Makes three tables, with the change data feed on. Keeps a table that already holds its file's rows. | `r1: 686 rows`, `r2a: 634 rows`, `r2b: 324 rows`, each "whole", each ending `written` or `taken as built`. | Stop and report. |
| 4b | Makes the table of public claims for Genie, in `workspace.default`, with each column's meaning as its comment. Keeps it if it is already right. | `state_captive_claims: 686 rows, 51 states, 44 columns`, ending `written, comments written` or `taken as built`. Then `4 of 4 column counts are as built on the Mac`. | Stop and send the line: a `STOP` here names the columns whose counts differ. |
| 5 | Makes the one endpoint, and waits. | `endpoint ONLINE after … seconds` | If it says an endpoint exists already, put its name in cell 2 and run again from cell 2. |
| 6 | Makes three indexes over the Mac's vectors, **one at a time**: it waits for each index's update to end before it starts the next. Triggered sync; logging off. | For each index, a few lines showing its state as it changes, then `r1_self: 686 rows indexed, ready after … seconds, its update ended after … seconds`, then 634 and 324. Or `taken as built`. | A line starting `STOP:` names the index, its state and the error class. See "When an index fails" below. |
| 7 | Searches 40 chunks of each index with their own vectors. | `40 of 40 chunks find themselves first`, three times. | Report the three counts. A `STOP` that names columns means a search's answer is not shaped as the notebook expects: send the line. |
| 8 | Looks for a hosted embedding model among the serving endpoints, and builds one more index, `r1_managed`, from the chunks' text with the first it finds in the order ruled. It waits its turn like any other index. | A few lines showing the index's state as it changes, then `r1_managed: 686 rows indexed, ready after … seconds, its update ended after … seconds; embeddings by databricks-qwen3-embedding-0-6b`. Once it is built: `r1_managed: 686 rows indexed, taken as built; embeddings by databricks-qwen3-embedding-0-6b`. | If it names another model, or says `no hosted embedding model is listed as a serving endpoint`, that is a result, not a failure: carry on, and send the line. A line starting `STOP:` is a failure: see "When an index fails". |
| 9 | Searches that index with the 38 questions as text: plain, filtered by state, hybrid, hybrid and filtered. | `38 of 38 questions searched`, four times. Or `skipped: there is no Databricks-made index`, if cell 8 built none. | Fewer than 38 means some searches failed. Carry on: cell 12 records which, by id. |
| 10 | Searches the Mac's-vector indexes with the questions' vectors: the three indexes, then the claim index with the state filter. | `38 of 38 questions searched`, four times. | Fewer than 38: carry on, as for cell 9. |
| 11 | Compares Databricks' ranking with exact search on the Mac. | Four lines, one to an arm, each starting `same first chunk … of 38`. | Any counts are a result, not a failure. A cell that ends in an error is a failure: stop. |
| 12 | Writes three files to the volume. | Three paths, one hash, and `errors recorded: 0`. | Report the count of errors. |
| 13 | Deletes what the notebook made, only if you set `TEAR_DOWN = True` in cell 2. | `nothing deleted: TEAR_DOWN is False` | |

9. **Download the results.** In the Catalog panel, open the volume `files`, the folder `out`, then the folder named
   for the run (`first-look`). Download `results.jsonl`, `results.sha256` and `run_record.json`. Put all three in a
   new folder in the repository: `results/databricks/first-look/`.

10. **Tell the session it is done,** with anything that did not match the table. The session checks the three
    files with `python3 -m baseline.intake results/databricks/first-look` and commits them as downloaded.

## Notes from the first run

### The Catalog panel

The panel can be stale. On the first run it showed the schema as holding no table, and didn't list it under
`workspace`, until its **refresh arrow** was pressed. Then it showed the tables and the indexes.
Press the arrow before you conclude that something the notebook made is missing.

### Where an index's state and its pipeline's error are read

1. **The index's page.** In the Catalog panel, open the schema and choose the index. The page shows the index's
   status (Online or Offline), a banner if its sync pipeline has failed, the update's status and the rows
   indexed. The toggle for query payload logging is on this page too.
2. **Data Ingest.** On the same page, the Data Ingest section names the index's pipeline, under Pipeline id.
   Choose the id to open the pipeline's own page. This is the only way in: index pipelines are not listed under
   Jobs & Pipelines.
3. **The pipeline's run and its issues.** The pipeline's page lists its runs. A failed run shows its issues, and
   the issue gives the **error class**, such as `PIPELINE_TYPE_QUOTA_EXCEEDED`. That name is what to send the
   session. Leave out the message under it if it holds an address or an id.

### When an index fails

Cell 6 now stops at once, with a line such as
`STOP: r2b_self failed: state OFFLINE_FAILED, error class PIPELINE_TYPE_QUOTA_EXCEEDED`. It doesn't wait out 45
minutes, and it prints no address and no id.

- **"Sync now" refuses an index that never built.** On the first run it answered that the index "is not ready".
  Sync now works only on an index that has built once.
- **The pipeline page's Start runs the index's update.** Open the pipeline from Data Ingest, as above, and press
  **Start**. On the first run that built the index.
- **Press Start only when no other index's update is running.** Free Edition allows one active pipeline of this
  type (`docs/sources.md`, S1.11), and an index can show Online while its update still runs. On each other
  index's page, the update's status should read Completed first.
- **Then run cell 6 again.** It takes each built index as built, and carries on from the one that failed.
- With the error class `PIPELINE_TYPE_QUOTA_EXCEEDED`, nothing is wrong with the data. Anything else: stop and
  send the line.

## Running it again later

Give `RUN_ID` a new name in cell 2 and run from cell 1. Every cell takes what is already right as built: the
tables, the table for Genie, the endpoint and the four indexes, `r1_managed` among them. The results file then
says `taken as built` where a first run gives the seconds an index took. **Keep `first-look` for the run that is
committed:** a run under the same name would overwrite its three files in the volume. If a file in `upload/` has been rebuilt since, import the notebook
again first, since its cell 3 holds the files' hashes, and upload the rebuilt file.

## Genie

The table for Genie is made by cell 4b. Setting up the agent is by hand, from `docs/genie_instructions.md`.
You did it on 13 December 2026, and what follows is as your screen had it.

- **Genie Agents is offered on Free Edition.** The pages had not settled that (`docs/sources.md`, S11 and S12).
- **Making the agent:** Genie Agents, New, the one table `workspace.default.state_captive_claims`, Create. No
  other source and no connector.
- **Where the instructions go: Configure, then Instructions, then General Instructions.** Paste section 2 of
  `docs/genie_instructions.md` there and save. There is no "Text" tab, which is what the pages and this
  runbook's earlier version said.
- Don't use "Generate with Genie", and don't use Genie's own suggested questions. Leave the mode on "Agent".
- **The Genie questions** (`data/public/genie_questions.json`) are typed by hand, one to a new chat, exactly as
  the file holds them. The research chat read all eleven against the test set on 13 December 2026, and all
  passed. You asked them the same day. A Genie
  question that is new or changed is read by the research chat first, like any made-up question.
- What Genie answered is a Databricks number, and is kept private.

## Leaving things tidy

- An account that is not signed in to for 60 days may be suspended and its data deleted (`docs/sources.md`, S5.6).
  Nothing here is lost if that happens: every file is built from the repository.
- To remove everything, set `TEAR_DOWN = True` in cell 2, run cells 1 to 5, then cell 13. Cells 3 to 5 write
  nothing when what is there is right. Cell 13 deletes the indexes, the endpoint, the three tables and the
  table for Genie. The volume and its files stay; delete the volume in the Catalog panel if you want them gone.
