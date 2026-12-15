# The Genie Agent's written instructions

For whoever sets up the Genie Agent, by hand. This file is built by
`python3 -m baseline.genie build` from the same list of columns as the table, so the two can't differ.

**No session has opened Genie.** The owner set the agent up by hand on 13 December 2026, on Free Edition,
and section 4 is as his screen had it. What Genie's pages say is in `docs/sources.md`, S11.

**Public data only.** The table holds the index's public claims. Ask the agent made-up public questions
only, and none until the research chat has read them against the test set (`data/public/genie_questions.json`).
How well Genie answers is a number about Databricks: it is kept private.

## 1. What the table holds

`workspace.default.state_captive_claims`, made by the notebook's cell 4b from `upload/claims.jsonl`.

- One row a claim: 686 rows, over the 50 states and the District of Columbia.
- Each row is one source-backed claim of the State Captive Index about one state: whether a captive can be
  formed there, the premium tax on a fronted policy, the tax on buying direct, other charges on premium,
  searches that found nothing, and open items.
- The values are the index's own words, copied from its public state files. Nothing is reworded.
- It holds no record label of the index's own: no claim id, no source id.

## 2. The general instructions, to paste

In the agent, choose **Configure**, then **Instructions**, then **General Instructions**, and paste
everything between the two lines. That is where the owner's screen had it on 13 December 2026. The pages
call the place the Text tab, and the screen has none.

```text
This agent answers questions about one table: workspace.default.state_captive_claims. It is the State Captive Index's public claims about captive insurance law and premium taxes in the 50 states and the District of Columbia, one row a claim, 686 rows.

Rules:
- Answer from this table only. Do not use general knowledge about insurance law or taxes, and do not use any other table.
- If the table does not hold what a question asks for, answer exactly: not in this table. Do not guess, and do not offer an answer from outside the table.
- A question about what a law means, whether something is allowed, or what someone should do is not a question for this table. Answer: not in this table. You may add that the table can list the claims the index holds for a state.
- Each row is one claim about one state. To count states, count distinct values of state. To count claims, count rows.
- The column kind says what sort of claim a row is. Filter on kind before you read value: the same column holds a tax rate for one kind and Yes or No for another.
- The columns value, rate, base and period are text, as the index words them. Do not turn them into numbers unless the question asks for it, and say so when you do.
- A row with not_settled true is a point the index has not settled. Say so whenever such a row is part of an answer.
- The columns tier and grade say how well a claim is supported. Report them as they are. Do not rank states or claims by them unless asked.
- Use state for the two-letter code and state_name for the full name. The District of Columbia is DC.
- Show the SQL you ran when asked.
```

The page on tuning an agent says general text instructions apply to every prompt, and that what matters only
to some prompts belongs in the table's own comments. So the columns' meanings are not pasted: cell 4b writes
each one into the table as the column's comment, where Genie reads it.

## 3. What each column means

Cell 4b writes these into the table as comments. They are listed here to read, not to paste.

| Column | Type | The slices' field | What it means |
|---|---|---|---|
| `state` | string | `page.c` | Two-letter code of the state the claim is about, such as VT. The District of Columbia is DC. |
| `state_name` | string | `page.n` | Full name of the state, such as Vermont. |
| `kind` | string | `kind` | Short code for the kind of claim. One of: dom, fronted, directrate, reach, buydirect, meet, home, charge, searched, open, overlay, profile, profile_v1. |
| `kind_question` | string | `meta.kn` | The question that this kind of claim answers, in plain words, such as Captive law or Tax if you buy direct. |
| `tier` | string | `meta.tiers[t].k` | Letter for how far the claim has been checked against its source: A, B, C, D or E, or n/a. Null where the index gives the claim no tier. |
| `tier_meaning` | string | `meta.tiers[t].w` | The tier in words, such as Verified, or Searched, none found. Two different meanings share the letter B. |
| `grade` | string | `grade` | How the claim is supported, in the words of the index, such as Sourced (statute). Free text that often starts with Sourced, Derived, Computed, Searched, Judgment or Open item. Null where none is given. |
| `not_settled` | boolean | `ns` | True where the index marks the claim as not settled. |
| `unpublished_source` | boolean | `unpub` | True where the claim rests on a source that is not published. |
| `read_date` | date | `read` | The date the claim was last read against its sources. Null where none is recorded. |
| `value` | string | `v` | The short answer of the claim, such as 2%, Yes, or A captive can be formed here. Text, even where it looks like a number. |
| `label` | string | `L` | The label shown for the claim. Often the same as value. |
| `pure_label` | string | `pL` | For a claim of kind dom: the label for a captive with a single owner. |
| `citation` | string | `citation` | For a claim of kind fronted: the legal citation for the premium tax. |
| `authority` | string | `authority` | The legal authority the claim rests on, as cited. |
| `why` | string | `why` | For a claim of kind reach: the reason given. |
| `reason` | string | `reason` | For a claim of kind meet: the reason given. |
| `status` | string | `status` | A status in words, such as Yes, No or Status not confirmed. Null for most claims. |
| `basis` | string | `basis` | The words of the source that the claim rests on. |
| `pure_basis` | string | `pure_basis` | For a claim of kind dom: the basis for the single-owner label. |
| `pure_note` | string | `pure_note` | A note on the single-owner label. |
| `note` | string | `note` | A note on the claim. |
| `also` | string | `also` | For a claim of kind overlay: what else applies. |
| `what` | string | `what` | For a claim of kind searched: what was searched for. |
| `result` | string | `result` | For a claim of kind searched: what the search found. |
| `name` | string | `name` | For a claim of kind charge: the name of the charge. |
| `line` | string | `line` | For a claim of kind charge: the line of insurance the charge falls on, such as Fire insurance or All lines. |
| `topic` | string | `topic` | For a claim of kind charge: a short code for its group. One of: premium_addons, wc_charges, wc_structure, other_charges, insurer_level, direct_path, guaranty. |
| `rate` | string | `rate` | For a claim of kind charge: the rate, as text. |
| `base` | string | `base` | For a claim of kind charge: what the rate is charged on. |
| `rate_note` | string | `rate_note` | For a claim of kind charge: a note on the rate. |
| `payer` | string | `payer` | For a claim of kind charge: who pays it. |
| `period` | string | `period` | For a claim of kind charge: the period it covers, such as Annual. |
| `fronted` | string | `fronted` | For a claim of kind charge: whether it falls on a fronted policy, in words. |
| `direct` | string | `direct` | For a claim of kind charge: whether it falls on buying direct, in words. |
| `trigger_event` | string | `trig` | For a claim of kind charge: the event that sets the charge off, where there is one. |
| `flags` | array<string> | `in` | Short codes the index puts on a claim, such as can_form, fronted_taxed, direct_taxed, buy_allowed, home_avoids, addon and contingent. Empty for most claims. |
| `notes` | array<string> | `notes` | Further notes on the claim, one to an entry. |
| `open_items` | array<string> | `open` | For a formation profile: points not yet read, one to an entry. |
| `points_json` | string | `pts` | Points made under the claim, as JSON text: a list of records with p, the point, and cit, its citation. Null where there are none. |
| `later_json` | string | `later` | Changes that take effect later, as JSON text: a list of records with from, value, field and note. Null where there are none. |
| `profile_rows_json` | string | `rows` | For a formation profile: its rows, as JSON text: a list of lists of label, text and a short code. Null for other claims. |
| `extra_json` | string | `x` | Further fields of a claim of kind directrate, as JSON text. Null where there are none. |
| `citations` | array<string> | `src` | The citations of the sources the claim rests on, one to an entry. Empty where the claim names no source. |

## 4. Setting the agent up

1. Run the notebook's cell 4b. It should print `state_captive_claims: 686 rows`.
2. In the sidebar choose **Genie Agents**, then **New**. Pick the table above as the only data source, and
   choose **Create**. If Genie Code opens and suggests descriptions or queries, don't accept them: the table
   carries its own comments.
3. Paste section 2's text into **Configure**, **Instructions**, **General Instructions**, and save.
4. Ask no Genie question that the research chat has not read against the test set. Ask them one at a
   time, each in a new chat, and note for each whether the answer matches the one in
   `data/public/genie_questions.json`.

If a step is not as written here, stop and say what the screen shows. Steps 2 and 3 are as the owner saw
them on 13 December 2026, as the record of that run has it.
No session has opened the console.
