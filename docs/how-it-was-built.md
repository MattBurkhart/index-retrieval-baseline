# How it was built

This repository was built in a few days of December 2026, in steps called stops. This page says who did what,
what each stop decided, and what the working words in the code and the documents mean.

## Who did what

- **The owner** set the task, made every decision, and did by hand everything that needed an account: every step
  on Databricks, and every step on GitHub.
- **Claude Code sessions** wrote the code, the tests and the documents, from written briefs. A session works in
  the repository on the owner's Mac. Where a file says "the session", it means one of these.
- **A separate reviewer** checked each stop before the owner ruled on it. This was a separate Claude chat, which
  the files call "the research chat". It wrote the briefs, read each stop's work in a scratch copy, ran the
  checks again and recorded what it found.
- **The owner ruled** after each check. A stop's work stood only once he had ruled on it, and the next stop
  started from his ruling.

The briefs, the checks and the rulings are the working record. It is kept private, and this page tells the same
story in plain words.

## The words

| Word | What it means here |
|---|---|
| A stop | One step of the work. It ends with a commit and a report, and waits for the owner's ruling |
| A ruling | The owner's written decision on a stop's questions |
| A control | A second test beside a test, which breaks the thing on purpose and shows that the test then fails |
| The frozen set | Ask's test set, fixed before this work began and never changed by it |
| A made-up question | A question written for this repository from the public claims. It is not from the test set |
| The stand-in | A keyword search used to run the whole path with no model. It is not part of the measurement |
| The stand-in workspace | This repository's own small model of a Databricks workspace, used to test the notebook offline |
| The first look, the first run, the rerun | The owner's three sittings on Databricks, in that order |
| The working repository | The private repository the work was done in |
| The public version | This copy: an allow-listed export of the working repository, with a fresh history |
| The refresh | The index's later release of the same claims, built beside the measurement's files and never in their place |
| The stand-in model | Drafts made by code from the public claims, so the answering path runs with no model. No model wrote them |
| A decline | An answer that says why it gives none: by code, before any model, or by the model under Ask's prompt |
| The barred list | Ask's list of private firms that no shown sentence may name. It is held as hashes and kept private |

## The rules every stop kept

1. **No test-set question is written anywhere:** not in a file, a commit, a log or a message. Cases are named by
   id in the working repository, and not at all in the public version.
2. **Nothing made from the test set goes to Databricks.** The test set is scored on the owner's Mac. Databricks
   gets public data and made-up questions.
3. **Every number that came out of Databricks is kept private,** unless Databricks gives written permission.
4. **No session signs in anywhere or sees a token.** The owner does every step that needs an account.
5. **Every number comes from a record,** built by code. None is typed.
6. **Every test has a control.** A check that can't fail proves nothing, so each one is shown to fail when it
   should.
7. **The barred names never go to Databricks.** They are checked on the Mac, over the downloaded answers, before
   any answer is used.

## The stops

### Stop 1: the plan

The session read the brief, verified the inputs and wrote a plan. Nothing was built.

- **The arms** were designed: Ask as it is, vector search over three chunkings, and one of them filtered by state.
- **The measures were fixed,** before anything was run, and no target was set.
- **The owner ruled** that the test set would be scored on his Mac, with exact search over vectors from an open
  model, and that Databricks would get public data only.

### Stop 2: the build

- The index's public state files were copied in, byte for byte, and the three chunk files were built from them.
- The chunks were embedded on the Mac with the open model.
- The made-up public questions were written, with a key of their own.
- The scans were written: for question text, for the barred names, and for account identifiers.
- The notebook and the runbook were written for the owner to follow by hand.

**One fix.** A made-up question passed both automatic screens, and the reviewer still read it as a paraphrase of
a test-set question. It was replaced. Since then the standing check on any new or changed made-up question is a
reading by the reviewer, and the screens are only screens.

### The first run on Databricks

The owner imported the notebook and ran it a cell at a time. It stopped partway. Free Edition had refused an
index while earlier updates still counted against its quota, and the notebook waited on an index that was never
going to build.

### Stop 3a: the notebook's fixes

- The notebook now makes one index at a time, and waits for each update to end before starting the next.
- It stops at once when an index fails, and names the error's class.
- It takes whatever is already built as built, so a run can be picked up where it stopped.
- A table of the public claims was added for Genie, with instructions and made-up questions for it.
- The stand-in workspace was written, so the notebook's cells could be tested offline. A passing test there
  shows what the notebook does against the stand-in. What Databricks does was settled only by the owner's run.

### The rerun

The owner ran the fixed notebook from its first cell to its last, with no error recorded, and set up the Genie
agent by hand. He downloaded the results. They are kept private.

### Stop 3b: the measurement

- The test set's questions were embedded on the Mac, into a private folder. Their vectors were never committed
  and never uploaded.
- Exact search ran over the chunks' vectors, for every arm and case.
- The scorer built the tables. `results/summary.md` is built from its scores.
- The owner ruled on the wording of the summary. One sentence was left out: it said the filtered arm was the
  only vector arm to reach every needed claim. The count was right, but the top results of a search filtered to
  one state are close to the whole state, which is what Ask sends now. The sentence read as more than it is.

### The public version

- **Stop 1** listed every file: in, out, or in after cleaning, each with its reason.
- **Stop 2** built the export tool. It copies only the allow-listed files, refuses if any rule finds a hit,
  and runs every check inside the copy.
- **Stop 3** made this repository from that copy, with a fresh history.

The working repository's own record labels were taken out of every file that came across. Where a comment used
to cite a ruling by its label, it now states the rule in plain words.

### The answering agent

The second part asked a different question: can an agent on Databricks answer from the index's claims and be
held to Ask's own check? It went by stops too.

- **The plan.** The session read the pages on calling a hosted model, on tracing and on files in volumes, and
  recorded them in `docs/sources.md`. The measures were set before any run, with no target.
- **The refresh.** The index's later release of its claims was taken as Ask pins it, and chunked and embedded
  the same way as before, in `data/rag/`. The measurement's files were left as they were, since they are the
  record of what was measured.
- **The copies of Ask's prompt and check.** Ask's modules and instructions were copied by code, each held to its
  hash, so the check the agent runs is Ask's own. Fixtures written from the public claims show each reason of
  the check failing on its own, beside a twin that passes.
- **More made-up questions,** for what the first ones don't reach: advice, an instruction, a type of captive the
  index doesn't cover, and two states compared. The reviewer read each against the test set before any use.
  Some were dropped. No public question is written from a claim marked not settled, so the check for that mark
  is proven offline only, by its fixtures, and no run tested it.
- **The stand-in model,** so the whole path runs with no network and no key.
- **The first run,** by the owner. It taught two things. A volume refuses an append to a file that is already
  there, so every file in it is now written whole, in one write. And the hosted model is called by its
  endpoint's name.
- **The second run.** The owner downloaded its answers. The barred names were checked on the Mac, and the
  measures were computed there and kept private. They caught a sentence that was true to the claim it cited and
  still answered a neighboring question.
- **This version** added the agent's code, data and tests, cut from the working repository the same way, by the
  same rules.

## How a stop was checked

1. **The session ran every test and every control,** and reported each result, with what was not established.
2. **The reviewer checked the stop in a scratch copy:** it ran the checks again, read the changes, and compared
   every hash the report gave.
3. **The owner ruled** on the report's questions.

A session's report always had a list of what was not established. For Databricks in particular, the public
pages left several points open, and only the owner's own runs settled them. `docs/sources.md` records which.

## What no session did

- Sign in to Databricks or GitHub, or see a token.
- Push a commit.
- Write a test-set question's text to a file, a log or a message.
- Send anything made from the test set to Databricks.
- Send the barred list anywhere.
- Call the answering model. Only the owner's runs on Databricks did.
- Change Ask.
