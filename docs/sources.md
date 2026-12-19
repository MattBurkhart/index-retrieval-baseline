# Sources: what the public pages say

Read on 12 December 2026, between about 22:00 and 22:25 PST, in a browser with no sign-in. Only public
documentation and legal pages were opened. The console was not opened.

**How this file records a page.** Each page was read in full. What it says is set down here in this file's own
words, beside the page's address and its "last updated" date, so that each line can be checked against the page.
The pages' text is Databricks' and is not copied here, with two exceptions, each a few words whose exact form
decides something: a fragment of the acceptable use policy at S5.4, and one line of the limits page at S1.11.
Where a line matters to a ruling, read the page itself.

**Stop 3a added S1.11, S4.16 to S4.18, and S8 to S12,** read on 13 December 2026 between 15:08 and 15:13 PST,
in a browser with no sign-in. The console was not opened. For a field of an interface, **the exact quote is the
field's own name and its values, in code type, spelled as the page spells them.** What the page says about the
field is in this file's words.

**Stop 3b read no page.** It added rows to S12, and notes at S10.7 and S11.5, from the owner's rerun of 13
December 2026 as the research chat recorded it. Those are the owner's observations, not pages.

**The plan for an answering notebook added S13 to S20,** read on 16 December 2026 between 23:32 and 23:36 PST.
Each page was read as its own Markdown copy, which is the page's address with `.md` after it, fetched with no
sign-in and no cookie. The console was not opened, no request went to a workspace, and no model was called. The
same day's rows in S12 are the owner's observations, not pages.

**The answering notebook's stop 3a added S14.8, S15.7 and S21,** read on 18 December 2026 at about 12:05 PST,
each page as its Markdown copy, fetched with no sign-in and no cookie. The console was not opened and no request
went to a workspace. S21.1 quotes one more line of a page, whose exact words decide something. S14.8, S15.7 and
S21.2 are the owner's observations from his first run of the answering notebook, on 17 December 2026, as the
research chat recorded them: they are not pages, and give no figure from the run.

## S1. Free Edition limitations

`https://docs.databricks.com/aws/en/getting-started/free-edition-limitations` · last updated 16 November 2026

1. Free Edition has no service-level agreement, no support and no guaranteed reliability. Some features are limited
   or missing.
2. Every account is under a fair usage policy. An account that goes over its quota has its compute shut down for
   the rest of the day, or in extreme cases the rest of the month. Data and settings are kept. **The page gives no
   quota as a number, and links no page for the policy.**
3. Compute is serverless only. Outbound internet access is limited to a set of trusted domains, which the page
   does not list.
4. Model serving: a limit on active endpoints, no GPU endpoints, no provisioned throughput, and some models are
   not available. **The page does not name the models.**
5. AI Search: one endpoint, limited to one search unit. Direct Vector Access is not supported. The page names no
   other AI Search limit.
6. One SQL warehouse, of the smallest size. At most five concurrent job tasks.
7. Verifying an identity through LinkedIn raises some limits. It is optional.
8. Not supported: R and Scala, custom storage locations, online tables, clean rooms, legacy features and
   Knowledge Assistant. **Agent Bricks as a whole is not on the list;** the brief says it is. Only Knowledge
   Assistant, which is part of Agent Bricks, is named.
9. One workspace and one metastore. No account console and no account-level APIs. Sign-in is by e-mailed code,
   Google or Microsoft.
10. Accounts are for non-commercial use. An account inactive for a long time may be deleted.
11. **Read again on 13 December 2026, at 15:08 PST; the page still says it was last updated 16 November
    2026.** In the table of compute limits, the row for Lakeflow pipelines gives the limit as: "One active
    pipeline per pipeline type." Stop 1 did not record this row.
    - The row does not name AI Search, and no AI Search row repeats it. That an index's pipeline is a pipeline
      type of its own, counted by this row, is the first run's finding, not the page's words.
    - The page does not say what makes a pipeline active.
    - The list of unsupported features names Knowledge Assistant, and does not name Agent Bricks or Genie.

## S2. Free Edition, the sign-up page

`https://docs.databricks.com/aws/en/getting-started/free-edition` · last updated 15 November 2026

1. It describes Free Edition as a no-cost version for students, educators, hobbyists and anyone learning or
   experimenting, for personal use.
2. A new workspace comes with serverless compute and default storage.

## S3. AI Search (formerly Vector Search)

`https://docs.databricks.com/aws/en/ai-search/ai-search` · last updated 8 December 2026

1. An index is made from a source table. The index stays in step with the table when the table changes.
2. **Three ways to supply embeddings, and a fourth index kind:**
   - a Delta Sync index whose embeddings Databricks computes, from a text column, with a model you name;
   - a Delta Sync index with embeddings you computed yourself, held in a column of the source table;
   - a Direct Vector Access index, which you write to through the API. Standard endpoints only;
   - a full-text index with no embeddings, in beta, on storage-optimized endpoints only.

   **So a Delta Sync index with self-made embeddings is a different thing from Direct Vector Access.** S1.5 rules
   out only the second.
3. Search is approximate nearest neighbour, by the HNSW algorithm, on L2 distance. For cosine ranking, vectors are
   normalized before they are loaded.
4. Hybrid search joins the vector ranking and a keyword ranking (BM25 over every text column, metadata included)
   by reciprocal rank fusion. The page lists hybrid search among the supported features with no beta mark.
   Full-text keyword search on its own is marked beta.
5. Two endpoint types: standard and storage-optimized. A standard endpoint needs the source table's change data
   feed.
6. Needs a workspace with Unity Catalog and serverless compute, and the right to create a table in the schema.
7. Limits that touch this work: 50 indexes to an endpoint; 50 columns to an index; a row of at most 100 KB; an
   embedding source column of at most 32,764 bytes; query text of at most 32,764 characters; up to 10,000 results
   from a vector query and 200 from a hybrid one. The column name `_id` is reserved.
8. An index's capacity is set from the source table's size when the index is made.
9. The older name lives on in the interfaces: the REST paths, the SDK services `VectorSearchEndpoints` and
   `VectorSearchIndexes`, and the SQL function `vector_search()`. The newer Python package is
   `databricks-ai-search`, with `AISearchClient`.
10. With a preview named AI Search Quality Mode turned on, the requests and answers of queries are logged to a
    system table (see S4.6).

## S4. AI Search: creating and querying

`https://docs.databricks.com/aws/en/ai-search/create-ai-search` · last updated 6 November 2026
`https://docs.databricks.com/aws/en/ai-search/query-ai-search` · last updated 8 December 2026

1. An endpoint is made in the console (Compute, then the AI Search tab), by the Python SDK, or by the REST API.
   An index is made from the table's page in Catalog Explorer, by the SDK or by the REST API.
2. In the console's form: a name of three parts, a primary key, the embedding source (compute them, or use
   existing ones with their dimension), the endpoint, and the sync mode. Triggered sync runs when asked;
   continuous sync costs more.
3. A Databricks-hosted model is chosen by default when Databricks computes the embeddings. The page recommends
   `databricks-qwen3-embedding-0-6b`. Precomputed embeddings are a column of type array of float.
4. In a notebook the package is installed with `%pip install databricks-ai-search`, and the client generates a
   token for itself. None is made by hand.
5. A query gives text, for an index whose embeddings Databricks computes, or a vector, for one with self-made
   embeddings. It names the columns to return and the number of results. The default type is approximate nearest
   neighbour; `hybrid` and `FULL_TEXT` (beta) are the others.
6. **Query payload logging (beta).** While the AI Search Quality Mode preview is on, logging is on by default for
   a new index unless the index is made with it turned off. It writes the queries to
   `system.telemetry.otel_logs`. It can be turned off for an index in Catalog Explorer or by the SDK.
7. Filters: on a standard endpoint a filter is a mapping from a column to a value or a list of values, and a list
   matches any of them. Only indexed columns can be filtered on or returned.
8. A reranker can be added to a query. It is not part of this work.
9. To query, the caller needs to use the catalog and the schema and to select from the index.

**Read again at stop 2,** on 12 December 2026 at about 23:45 PST, for the notebook's code. The two pages carry
the same dates as above.

10. The package's client is imported as `from databricks.ai_search.client import AISearchClient`. In a notebook,
    `AISearchClient()` makes a token for itself.
11. An endpoint is made with `create_endpoint(name=…, endpoint_type="STANDARD")`.
12. A Delta Sync index is made with `create_delta_sync_index`, which takes the endpoint's name, the source
    table's name, the index's name, `pipeline_type="TRIGGERED"`, the primary key, and either
    `embedding_source_column` with `embedding_model_endpoint_name` (Databricks makes the embeddings) or
    `embedding_dimension` with `embedding_vector_column` (self-made). `columns_to_sync` limits the columns.
    `index.sync()` starts a triggered sync, and `get_index(index_name=…)` takes an index that exists.
13. Passing `payload_logging_enabled=False` when an index is made turns query logging off for it, and
    `update_index_payload_logging(index_name=…, payload_logging_enabled=False)` does so afterwards. Left out,
    logging is on while the preview is on, and off otherwise.
14. `index.similarity_search` takes `query_text` or `query_vector`, `columns`, `num_results`, an optional
    `filters` mapping, and `query_type="hybrid"` for hybrid search.
15. **Not on these pages, and so not established:** the shape of a search's response, and the calls that list
    endpoints, read an endpoint's state, read an index's state and delete an index. The notebook uses the forms
    the older client had (`list_endpoints`, `get_endpoint`, `describe`, `delete_index`, and a response with a
    `manifest` and a `result`). The first run settles whether they hold.

**Read on 13 December 2026, at 15:08 PST,** for stop 3a: the create page again (same date), and the two
reference pages it links.

16. **The Python client's reference** (`https://api-docs.databricks.com/python/ai-search/databricks.ai_search.html`,
    no date shown) lists the calls item 15 could not find: `list_endpoints()`, `get_endpoint(name)`,
    `delete_endpoint(name)`, `delete_index(endpoint_name=None, index_name=None)`, and on an index `describe()`.
    It also has `index_exists(endpoint_name=None, index_name=None)`, which answers true or false, and which the
    notebook now uses in place of catching an error.
    - **Not on the page:** what `describe()` returns, beyond that it is the index's metadata, and what
      `list_endpoints()` and `get_endpoint()` return. The first run's cells 5 and 6 ran with the shapes the
      notebook assumes (the first run's record), which is the evidence for them.
17. The same page gives `wait_until_ready(verbose, timeout, wait_for_updates)`. With `wait_for_updates` true it
    waits for pending updates and raises if the latest update failed; with it false, the page says, an index
    that can be queried may be returned even when its latest update failed. **So Databricks' own client separates
    "ready" from "its update has ended and did not fail",** as the first run found. The notebook does not call
    it: an error it raises can carry a message, and the notebook prints none.
18. On the create page: a triggered sync can be started in the console from the index's page in Catalog Explorer,
    on the Overview tab, in the Data Ingest section, with Sync now.

## S5. Free Edition terms, and its acceptable use policy

`https://www.databricks.com/legal/databricks-free-edition` · the page shows no date
`https://www.databricks.com/legal/acceptable-use-policy-fe` · the page shows no date

These are legal texts. What follows says what they appear to say; it is not a reading the owner can rely on in
place of his own. The terms' sections are numbered here by counting the page's top-level items, since the page
prints numbers only for sections 3, 9 and 10.

1. **Use must be personal and not for profit** (terms, 3.1): for one's own internal, personal, academic or
   not-for-profit purposes. The same section bars copying, distributing, displaying or publishing information
   obtained from the service.
2. **Content has no privacy** (terms, 4). The service runs in a shared environment with limited data
   protection. Databricks' staff can reach the account and any data in it. The terms tell the user to expect no
   privacy for content, and to put in only what he can afford to lose or to have seen and passed on by others.
3. **A licence over content** (terms, 6). The user grants Databricks a free, perpetual, irrevocable, worldwide
   licence for any use of his content, redistribution included. The uses named include improving services and
   training AI models. Deleting a file later does not withdraw it.
4. **Benchmark tests** (the policy's closing section). A user may run benchmark tests of the service, on the
   condition that "you will not disclose the results of such tests unless expressly permitted by us".
5. **Prohibited data** (the policy). Content must not hold proprietary or confidential information, personal
   data, account numbers or credentials, among other kinds.
6. **Inactive accounts** (the policy). An account not signed in to for more than 60 days, or with no notebook
   made within 60 days of its creation, may be suspended or ended, and its data deleted.
7. **One user** (terms, 3.3). The account holder is the only person allowed to use the account.
8. Databricks may end the service or delete content at any time, with or without notice (terms, 8).
9. No more than two Free Edition accounts for one person (the policy).

## S6. The hosted embedding models

`https://docs.databricks.com/aws/en/machine-learning/foundation-model-apis/supported-models` · last updated
11 December 2026

| Endpoint | Status on the page | Vector | Input window | Normalized |
|---|---|---|---|---|
| `databricks-qwen3-embedding-0-6b` | Public Preview | up to 1,024 | about 32,000 tokens | not said |
| `databricks-gte-large-en` | no preview mark | 1,024 | 8,192 tokens | no |
| `databricks-bge-large-en` | no preview mark | 1,024 | 512 tokens | yes |

The page does not say which of these a Free Edition account can use.

## S7. The open embedding model, read before any download (stop 2)

`https://huggingface.co/Qwen/Qwen3-Embedding-0.6B` (the model's page) and
`https://huggingface.co/api/models/Qwen/Qwen3-Embedding-0.6B?blobs=true` (the same repository's file record) ·
read on 12 December 2026 at about 23:35 PST, with no sign-in · the record gives the repository's last change as
20 April 2026, at revision `97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3`

The owner's ruling lets an open embedding model be downloaded to the Mac, out of git, once its licence, size and source
page are recorded here, and only if the licence allows this use.

1. **Source.** The repository `Qwen/Qwen3-Embedding-0.6B` on Hugging Face, published by the account `Qwen`. It is
   public and not gated: no sign-in, token or acceptance of terms is asked for.
2. **Licence: Apache-2.0.** The page's header shows it, and the model card's own licence field says the same.
   Apache-2.0 allows use, copying and changes for any purpose, commercial use included, and puts no condition on
   what a model's output is used for. **So it allows this use:** running the model on the Mac to embed public
   text, and committing the vectors.
   - The repository holds no separate licence file. The licence is stated by the card's field and the page.
   - The card's prose calls the series "proprietary". This file reads that as "the Qwen family's own", since
     the same card gives the licence as Apache-2.0. It is noted for the owner.
   - The licence of the publisher's code repository on GitHub was looked for and not established.
3. **Size.** Twelve files, about 1.21 GB in all. The weights are one file, `model.safetensors`, of 1,191,586,416
   bytes, with SHA-256 `0437e45c94563b09e13cb7a64478fc406947a93cb34a7e05870fc8dcd48e23fd`. The tokenizer's
   largest file, `tokenizer.json`, is 11,423,705 bytes, with SHA-256
   `def76fb086971c7867b829c23a26261e38d9d74e02139253b38aeb9df8b4b50a`. The record counts 595,776,512 parameters.
4. **Format.** The weights are in the safetensors format, which holds numbers and no code.
5. **What the card says of the model.** A text embedding model of 0.6 billion parameters; vectors of up to 1,024
   numbers; an input window of 32,000 tokens; made for use with the `sentence-transformers` library, version
   2.7.0 or later, and `transformers` 4.51.0 or later.
6. **Queries and documents.** The card says a query should carry a one-sentence instruction and a document
   needs none. The repository's own settings file gives the query instruction as: `Instruct: Given a web search
   query, retrieve relevant passages that answer the query`, then `Query:` and the query. The settings name
   cosine as the similarity, and the model's last step normalizes its vectors.
7. **Not established:** that this open release and Databricks' hosted `databricks-qwen3-embedding-0-6b` (S6) give
   the same vectors, and what instruction, if any, Databricks puts on a query.

## S8. An index's state: the fields the notebook reads

`https://docs.databricks.com/api/workspace/vectorsearchindexes/getindex` (the REST reference, "Get an index";
the address now leads to `https://docs.databricks.com/api/vector-search/v1/get-vector-index`) · no date shown ·
read 13 December 2026, at 15:08 PST. The object's fields were read from the page's own "View as Markdown"
copy, `https://docs.databricks.com/api/vector-search/v1/index/object.md`.

The page describes the object that `GET /api/2.0/vector-search/indexes/{name}` returns. The notebook reads it
through the Python client's `describe()` (S4.16).

| The notebook reads | Exact name and values on the page | What the page says of it |
|---|---|---|
| whether the index can be searched | `status.ready` (boolean) | Whether the index can serve queries. The page adds that this does not mean the latest update succeeded, or that every change to the source table is indexed, and points to `detailed_state` for update failures. |
| the rows indexed | `status.indexed_row_count` (int64) | The number of rows indexed. |
| the state | `status.detailed_state` (string): `PROVISIONING`, `PROVISIONING_ENDPOINT`, `PROVISIONING_INDEX`, `PROVISIONING_PIPELINE_RESOURCES`, `PROVISIONING_INITIAL_SNAPSHOT`, `ONLINE`, `ONLINE_CONTINUOUS_UPDATE`, `ONLINE_TRIGGERED_UPDATE`, `ONLINE_NO_PENDING_UPDATE`, `ONLINE_DIRECT_ACCESS`, `OFFLINE`, `OFFLINE_FAILED`, `ONLINE_PIPELINE_FAILED`, `ONLINE_UPDATING_PIPELINE_RESOURCES`, `DOWNLOADING` | The lifecycle and ingestion state. The page adds that an index that is online can still have a failed update. |
| the failure | `status.failed_status` (object), with `error_code` and `error_message` (strings) | Failure details, when there are any, for the two states `OFFLINE_FAILED` and `ONLINE_PIPELINE_FAILED`. `error_code` is the code that goes with the message, when there is one. |
| the pipeline | `delta_sync_index_spec.pipeline_id` (string) | The id of the pipeline that syncs the index. |
| not read | `status.message`, `status.index_url` | A description of the status for a person, and the index's address. The page's examples of both hold a workspace address, so the notebook reads neither. |

**What the page does not say, and the notebook assumes:**

1. **What each value of `detailed_state` means.** The page lists the fifteen names and explains none. The notebook
   takes `ONLINE_NO_PENDING_UPDATE` to mean that no update is running or waiting, and any name holding `FAILED`
   to mean failure. Both are read from the names.
2. **That `error_code` is the error class the pipeline's page shows,** such as `PIPELINE_TYPE_QUOTA_EXCEEDED`. The
   first run read that class on the pipeline's page, not in this field.
3. **Whether `detailed_state` still shows an update while Free Edition's quota counts the pipeline as active.**
   This is why the notebook also reads the pipeline (S9).

## S9. A pipeline's state

`https://docs.databricks.com/api/workspace/pipelines/get` (the REST reference, "Get a pipeline"; the address now
leads to `https://docs.databricks.com/api/pipelines/v2/get`) · no date shown · read 13 December 2026, at
15:11 PST, from the page's "View as Markdown" copy, `https://docs.databricks.com/api/pipelines/v2/get.md`.
And `https://databricks-sdk-py.readthedocs.io/en/latest/workspace/pipelines/pipelines.html` with
`https://databricks-sdk-py.readthedocs.io/en/latest/dbdataclasses/pipelines.html` (the Python SDK's reference;
"latest", no date) · read at the same time.

| The notebook reads | Exact name and values on the page | What the page says of it |
|---|---|---|
| the pipeline's state | `state` (string): `DEPLOYING`, `STARTING`, `RUNNING`, `STOPPING`, `DELETED`, `RECOVERING`, `FAILED`, `RESETTING`, `IDLE` | The pipeline state. |
| its newest update | `latest_updates` (array), each with `update_id`, `creation_time` and `state` (string): `QUEUED`, `CREATED`, `WAITING_FOR_RESOURCES`, `INITIALIZING`, `RESETTING`, `SETTING_UP_TABLES`, `RUNNING`, `STOPPING`, `COMPLETED`, `FAILED`, `CANCELED` | The status of the pipeline's latest updates, the newest first. |
| the call | `get(pipeline_id: str)`, which returns `GetPipelineResponse` | The SDK's `w.pipelines.get`. Its `state` and each update's `state` are enumerations with the names above. |

**What the pages do not say, and the notebook assumes:**

1. **That a notebook can read an AI Search index's pipeline with this call.** The first run found that index
   pipelines are not listed under Jobs & Pipelines. If the call is refused, the notebook records the error's
   type and goes by the index's state alone.
2. **Which state Free Edition's quota counts as active.** The notebook treats a pipeline as busy unless its state
   is `IDLE` and its newest update is `COMPLETED`, `FAILED` or `CANCELED`.
3. **What an update's states mean.** As at S8, the names are listed and not explained.

## S10. Where the hosted embedding models are, and how a notebook finds them

Read 13 December 2026, at 15:11 and 15:12 PST.

- `https://docs.databricks.com/aws/en/machine-learning/foundation-model-apis/supported-models` · last updated
  11 December 2026 (S6's page, read again)
- `https://docs.databricks.com/aws/en/unity-gateway/` · 30 November 2026
- `https://docs.databricks.com/aws/en/unity-gateway/quickstart` and `…/unity-gateway/concepts` · 3 December 2026
- `https://docs.databricks.com/aws/en/ai-gateway/model-services` · 3 December 2026
- `https://docs.databricks.com/aws/en/ai-gateway/govern-model-services` · 11 December 2026
- `https://docs.databricks.com/aws/en/ai-gateway/query-model-services` · 2 December 2026
- `https://docs.databricks.com/aws/en/unity-gateway/model-region-availability` · 11 December 2026
- `https://docs.databricks.com/aws/en/machine-learning/model-serving/foundation-model-overview` · 11 December 2026

1. **Each hosted embedding model has two names** on the supported-models page: a model service name and an
   endpoint name.

   | Model | Model service name | Endpoint name |
   |---|---|---|
   | Qwen3-Embedding-0.6B (Public Preview) | `system.ai.qwen3-embedding-0-6b` | `databricks-qwen3-embedding-0-6b` |
   | GTE Large (En) | `system.ai.gte-large-en` | `databricks-gte-large-en` |
   | BGE Large (En) | `system.ai.bge-large-en` | `databricks-bge-large-en` |

   The page says a model can be queried through Unity Gateway by its model service name, or through the
   pay-per-token endpoints of a workspace.
2. **A model service** is a governed endpoint registered in Unity Catalog under a three-part name. The ones
   Databricks provides are in the schema `system.ai`, need no setup, and by default every account user may
   query them.
3. **How they are found** (the model-services page): in Catalog Explorer under `system.ai`; in the Unity Gateway
   screen's Models tab; and by the Unity Catalog REST API, with a GET request to
   `/api/2.1/unity-catalog/model-services`, which returns only the model services the caller can reach.
   **So a notebook can list them.** No page read gives an SDK method for it.
4. **Whether an AI Search index with Databricks-made embeddings can use one: not established.**
   - The three AI Search pages (S3, S4) do not mention model services, `system.ai` or Unity Gateway at all.
   - The create page says the embedding model is named by a model serving endpoint, and its example uses
     `databricks-qwen3-embedding-0-6b`.
   - The Python client's reference says a service principal's token should include the `ai-gateway` scope if
     an index embeds through a Unity Catalog model service. That implies an index can. It does not say how such
     an index is made, or what name it is given.
5. **Free Edition: not established.** None of these pages names Free Edition. The first look found the three
   models on Unity Gateway's Models tab and the Serving page empty.
6. **So cell 8 is unchanged** (stop 3a's task B): the pages settle how a notebook finds the models, and do not
   settle whether an index can use one on Free Edition.
7. **The owner's rerun settled both, the other way from what stop 3a expected** (S12): the
   serving-endpoint listing returned the hosted models' endpoint names, and an index was built with the first.

## S11. Genie Agents

Read 13 December 2026, at 15:12 PST.

- `https://docs.databricks.com/aws/en/genie/` · last updated 10 December 2026
- `https://docs.databricks.com/aws/en/genie-agents/set-up` · 9 December 2026
- `https://docs.databricks.com/aws/en/genie-agents/tune-quality` · 1 December 2026
- `https://docs.databricks.com/aws/en/genie-agents/best-practices` · 11 September 2026

1. A Genie Agent is what was called a Genie Space: a chat over data registered in Unity Catalog, where a person
   asks in plain language and Genie writes SQL.
2. It needs a pro or serverless SQL warehouse, and takes up to 50 tables, views or metric views.
3. It is made from the sidebar: Genie Agents, then New, then the data sources, then Create. Genie Code then
   opens and suggests descriptions and example queries, which can be accepted or not.
4. **Genie uses only the data sources attached to the agent,** and does not query a table that is not attached,
   even where the instructions name one.
5. **Instructions.** Under Configure, the Text tab takes plain-text instructions. *(The owner's screen on 13
   December had no Text tab: the place was Configure, Instructions, General Instructions. See S12.)* The tuning page says general
   text instructions apply to every prompt, and that what matters only to some prompts belongs in an example
   query or in the table's own comments. The best-practice page puts text instructions last, after good table
   and column descriptions, SQL expressions and example SQL.
6. **Genie reads the table's column names and descriptions in Unity Catalog.** The best-practice page says to
   keep the tables few and narrow, and the descriptions precise.
7. Limits: 100 instructions to an agent, where the whole block of general instructions counts as one; 200
   knowledge store snippets.
8. Genie uses partner-powered AI features, which an account administrator turns on. The page says Genie answers
   are not deterministic.
9. **Not established:** that a Free Edition workspace offers Genie Agents, and that a Free Edition user can turn
   the partner-powered features on, since Free Edition has no account console (S1.9). The first look lists
   "Databricks Genie" among the models, which is not the same thing. The limits page does not list Genie as
   unsupported (S1.11).

## S12. What the owner's own looks have settled since stop 2

These are the owner's observations, recorded by the research chat in the working record, which is kept private.
They are not pages.

| Point | Where | What it settles |
|---|---|---|
| A Delta Sync index over self-made vectors on Free Edition | the first run's record | The notebook's indexes were built. |
| One index update at a time | the same | An index was refused with `PIPELINE_TYPE_QUOTA_EXCEEDED` while earlier updates still counted. An index reported ready before its update had ended. |
| The client's calls of S4.15 | the same | Cells 5 and 6 ran with them. |
| Where the embedding models are | the first look's record | On Unity Gateway's Models tab, in `system.ai`. The Serving page is empty. |
| Where AI Search is | the same | A tab on the Compute page. |
| Previews | the same | Not in the owner's profile menu. |
| A notebook can read an index's pipeline | the rerun's record | Cell 6 printed each index's pipeline state and its last update's state, and never "pipeline not readable". |
| The state names of a built index | the same, and the run's own record file | A built index read `ONLINE_NO_PENDING_UPDATE`, its pipeline `IDLE`, its last update `COMPLETED`. While it built, the last index read `PROVISIONING_INDEX`, then `PROVISIONING_INITIAL_SNAPSHOT` with its pipeline `RUNNING`. |
| The hosted embedding models, as a notebook lists them | the same | `serving_endpoints.list()` returned `databricks-qwen3-embedding-0-6b`, `databricks-gte-large-en` and `databricks-bge-large-en`, though the first look's Serving page was empty. |
| An index with Databricks-made embeddings on Free Edition | the same | One was built with `databricks-qwen3-embedding-0-6b`, and searched as text, with the state filter and with hybrid search. |
| Hybrid search on Free Edition | the same | Cell 9's hybrid searches ran, and no refusal was recorded. |
| The search client | the same | `databricks-ai-search` installed and ran. |
| Genie Agents on Free Edition | the same | Offered. An agent was made over the one table. |
| Where Genie's instructions go | the same | Configure, Instructions, General Instructions. The owner's screen had no "Text" tab. |
| Chat models through Unity Gateway | the owner's look of 16 December 2026 | The Models tab offers chat models by their `system.ai` names, `system.ai.gpt-oss-120b` among them, and no Claude model. A test question to that model was answered in the console. |
| Serving endpoints of the owner's own | the same | None. The hosted models are reached by name. |
| Apps | the same | "Create app" is offered. |
| The index page's warning | the same | The page of `r1_managed` warns: "Syncs fail if your sync interval exceeds the source table's delta.deletedFileRetentionDuration (default 7 days)". No documentation page read says this (S19). |

## S13. Free Edition limitations, read again

`https://docs.databricks.com/aws/en/getting-started/free-edition-limitations` · last updated 16 November 2026,
the date S1 gives · read 16 December 2026, at 23:32 PST

1. **Model serving.** The row is as S1.4 has it, with one more line: no custom models on GPU, and no batch
   inference. It gives no number of endpoints, and names no model.
2. **Apps.** The row allows up to 3 apps to an account. An app runs for up to 24 hours after it is started,
   updated or redeployed, and is then stopped automatically. It can be started again at any time.
3. **The page has no row for** Unity Gateway, model services, tokens or requests to a hosted model, MLflow or
   tracing. The only words on usage are S1.2's: a fair usage policy, a shut-down of compute for the rest of the
   day or the month, and no number.
4. **Not supported:** the list still names Knowledge Assistant, and does not name Apps, tracing or Unity Gateway.
5. Verifying an identity through LinkedIn gives limited access to AI Runtime. The page names no other limit that
   it raises.

## S14. Calling a hosted model from a notebook

Read 16 December 2026, at 23:33 PST.

- `https://docs.databricks.com/aws/en/ai-gateway/query-model-services` · last updated 2 December 2026
- `https://docs.databricks.com/aws/en/unity-gateway/quickstart` · 3 December 2026
- `https://docs.databricks.com/aws/en/machine-learning/model-serving/score-foundation-models` · 16 December 2026
- `https://docs.databricks.com/aws/en/machine-learning/model-serving/query-chat-models` · 16 December 2026
- `https://docs.databricks.com/aws/en/dev-tools/sdk-python` · 15 December 2026
- `https://docs.databricks.com/aws/en/sql/language-manual/functions/ai_query` · 15 December 2026

1. **Two unified interfaces,** both under the path `/ai-gateway/mlflow/v1`: `responses`, which the page
   recommends, and `chat/completions`. The request names the model service by its full name, such as
   `system.ai.gpt-oss-120b`.
2. **Every example on the first two pages passes a token:** a personal access token, or an OAuth token got by
   logging in with the command-line tool. This repository's rules allow neither.
3. **The package `databricks-openai`** is the page's way to use the OpenAI client. The page says it gives an
   OpenAI client whose authorization is configured automatically. It is installed in the notebook with `pip`,
   and Python is restarted. The chat page's example is `from databricks_openai import DatabricksOpenAI`, then
   `DatabricksOpenAI()` with no argument, then `client.chat.completions.create(model=…, messages=…,
   max_tokens=…)` with the model service's name. No token and no address is written.
4. **The same page's requirements say a token is needed** to send a request through the OpenAI client. The page
   does not square the two statements.
5. **What a notebook's own authentication is** (the SDK page): it relies on a temporary personal access token
   that Databricks generates in the background for its own use, and deletes after the notebook stops running.
   So "without a token" means that no person makes one, keeps one or sees one. Databricks makes a temporary one
   for itself, as it does for the search client (S4.4).
6. **`ai_query`,** the SQL function, is a second way that needs no token made by hand. It takes a `system.ai`
   model service name, and has `modelParameters`, `responseFormat` and `failOnError`. The page says only usage
   tracking applies to it: rate limits and guardrails do not.
7. **Not established:**
   - that `DatabricksOpenAI()` works in a Free Edition notebook on serverless compute;
   - that `pip` can install `databricks-openai` there, since outbound access is limited (S1.3). The search
     client's package did install (S12);
   - whether the answer's `usage` counts reasoning tokens apart.
8. **What the owner's first run showed** (17 December 2026; an observation, not a page). In a Free Edition
   notebook on serverless compute, `DatabricksOpenAI()` with no argument and no token made by hand reached the
   workspace. Called with the model service's name, `system.ai.gpt-oss-120b`, in the form item 3 describes, the
   call was answered `NotFoundError`. Called with the endpoint's name, `databricks-gpt-oss-120b` (S15.1), the
   same call went through the whole answering path.
   - **Settled:** on that workspace, with the client as the notebook installed it then, the default client
     takes the endpoint's name. The notebook now sends that name.
   - **Not settled:** why the model service's name was refused there, and whether a client pointed at Unity
     Gateway's path (item 1) would take it. Nothing here says the page's example is wrong.

## S15. GPT OSS 120B, as Databricks serves it

Read 16 December 2026, at 23:33 PST.

- `https://docs.databricks.com/aws/en/machine-learning/foundation-model-apis/supported-models` · last updated
  16 December 2026
- `https://docs.databricks.com/aws/en/machine-learning/model-serving/query-reason-models` · 16 December 2026
- `https://docs.databricks.com/aws/en/machine-learning/model-serving/structured-outputs` · 10 November 2026
- `https://docs.databricks.com/aws/en/machine-learning/foundation-model-apis/limits` · 16 December 2026

1. **Its names:** the model service `system.ai.gpt-oss-120b`, and the endpoint `databricks-gpt-oss-120b`. It
   takes text only. The page gives its context window as 128K tokens.
2. **It always reasons.** The reasoning page lists the GPT OSS models as "Reasoning only". `reasoning_effort`
   takes `"low"`, `"medium"` or `"high"`, and `"medium"` is the default. The page's example sends it with
   `max_tokens` to `chat/completions`.
3. **The answer comes as a list of blocks,** not as one string: a block of type `reasoning`, which holds a
   summary, and a block of type `text`. The answer is the text of the `text` block.
4. **Structured outputs.** A request may carry `response_format`, of type `json_schema` (with a `name`, a
   `schema` and `strict`) or `json_object`. The page's two examples use the smaller GPT OSS model.
   - Only part of JSON Schema is supported. Not supported: `pattern`, and `anyOf`, `oneOf`, `allOf`,
     `prefixItems` and `$ref`. A list of types is allowed only as one type with `"null"`.
   - A schema may hold at most 64 keys. Length and size keywords, such as `maxLength`, are not enforced.
   - The page says structured outputs add to the tokens a request uses.
5. **Limits.** The most output tokens in one answer is 25,000. The table of rate limits is for workspaces on
   the Enterprise tier, and gives this model 1,000,000 input tokens a minute, 100,000 output tokens a minute
   and 360,000 requests an hour. `max_tokens` is reserved against the output limit before a request is admitted,
   and what is not used is given back.
6. **Not established:** any limit for a Free Edition account. None of the four pages names Free Edition, and
   the limits page's table is for another tier.
7. **Which name a call takes** (an observation, not a page): on the owner's run, the default client of S14.3
   took the endpoint's name and refused the model service's name. See S14.8.

## S16. GPT OSS 120B: its own page and its licence, read before any use

`https://huggingface.co/openai/gpt-oss-120b` (the model's page), its file record at
`https://huggingface.co/api/models/openai/gpt-oss-120b`, and its files `README.md`, `LICENSE` and
`USAGE_POLICY` · read 16 December 2026, at 23:33 PST, with no sign-in · the record gives the repository's last
change as 26 August 2025, at revision `b5c939de8f754692c1647ca79fbf85e8c1e70f8a`

The owner's ruling names this model, and asks for its licence to be recorded from its own page before use.

1. **Source.** The repository `openai/gpt-oss-120b` on Hugging Face, published by the account `openai`. It is
   public and not gated.
2. **Licence: Apache-2.0.** The card's licence field says so, and the repository holds a `LICENSE` file, which
   is the Apache License, Version 2.0: 201 lines, with SHA-256
   `58d1e17ffe5109a7ae296caafcadfdbe6a7d176f0bc4ab01e12a689b0499d8bd`. Apache-2.0 allows use for any purpose,
   and puts no condition on what a model's output is used for. **So it allows this use:** asking the model, as
   Databricks hosts it, to answer from public claims.
3. **A usage policy** sits beside the licence, in the file `USAGE_POLICY`. It is one short paragraph. Its one
   condition is that whoever uses the model agrees to comply with all applicable law.
4. **What the card says of the model.**
   - It is an open-weight reasoning model of 117 billion parameters, 5.1 billion of them active.
   - It was trained on the publisher's harmony response format, and the card says it works correctly only
     with that format. A hosted interface applies the format itself.
   - Its reasoning effort is low, medium or high.
   - It gives its chain of thought, which the card says is not meant to be shown to end users.
   - The card lists structured outputs among what it can do.
5. **Not established:** that Databricks serves this release unchanged, and how it applies the format. Databricks'
   own terms for the model, if it has any beyond S5, were not looked for.

## S17. MLflow tracing

Read 16 December 2026, at 23:34 PST.

- `https://docs.databricks.com/aws/en/mlflow3/genai/tracing/overview` · last updated 8 October 2026
- `https://docs.databricks.com/aws/en/mlflow3/genai/tracing/manual-tracing` · 9 October 2026
- `https://docs.databricks.com/aws/en/mlflow3/genai/tracing/automatic-tracing` · 9 October 2026
- `https://docs.databricks.com/aws/en/mlflow3/genai/tracing/integrations/openai` · 9 October 2026
- `https://docs.databricks.com/aws/en/mlflow3/genai/tracing/trace-unity-catalog` · 16 December 2026

1. A trace records the inputs, outputs, latency and token usage of each step. It is kept in an MLflow
   experiment, and shown on the experiment's Traces tab.
2. **The package** is installed with `%pip install --upgrade "mlflow[databricks]>=3.1.0"`.
3. **By hand:** `@mlflow.trace` makes a span of a function, and takes `name`, `span_type` and `attributes`.
   `mlflow.start_span(name=…)` makes a span of a block, with `set_inputs`, `set_outputs` and `set_attributes`.
   `mlflow.update_current_trace(tags=…)` puts tags on the trace.
4. **A retrieval step** uses `SpanType.RETRIEVER`, and has to give out a list of `Document` objects, each with
   `page_content`, `metadata` and an `id`.
5. **Token counts** show in the trace's summary when `gen_ai.usage.input_tokens` and
   `gen_ai.usage.output_tokens` are set on the root span.
6. **Automatic tracing** of the OpenAI client is `mlflow.openai.autolog()`. The page says that on serverless
   compute it is not on by default, and has to be called.
7. Traces can also be stored as tables in Unity Catalog. This work does not need that.
8. **Not established:** that tracing is offered on Free Edition. None of these pages names Free Edition, and the
   limits page does not list tracing as unsupported (S13.4).

## S18. What a model call costs, and where usage is recorded

`https://docs.databricks.com/aws/en/ai-gateway/usage-tracking` · last updated 14 December 2026 · read
16 December 2026, at 23:33 PST

1. Unity Gateway records requests to model services in the system table `system.ai_gateway.usage`, with
   `input_tokens`, `output_tokens` and `total_tokens` for each, and `token_details.output_reasoning_tokens`.
2. **Who may read it:** an account admin, who sees every row. Every other user may query the view
   `system.ai_gateway_by_principal.usage`, and sees a row only with the right to manage the endpoint.
3. The page says usage tracking is a billed feature.
4. **Not established:** that a Free Edition user can read either, since Free Edition has no account console
   (S1.9); and what a call to a hosted model costs a Free Edition account, in DBUs or otherwise. No page read
   gives a price or a quota for it.

## S19. The file-retention setting, and a sync after it

Read 16 December 2026, at 23:34 PST.

- `https://docs.databricks.com/aws/en/delta/table-properties` · last updated 15 December 2026
- `https://docs.databricks.com/aws/en/delta/history` · 15 December 2026
- `https://docs.databricks.com/aws/en/delta/vacuum` · 15 December 2026
- `https://docs.databricks.com/aws/en/tables/features/change-data-feed` · 15 December 2026
- `https://docs.databricks.com/aws/en/optimizations/predictive-optimization` · 16 December 2026
- `https://docs.databricks.com/aws/en/ai-search/ai-search` · 15 December 2026, and
  `https://docs.databricks.com/aws/en/ai-search/create-ai-search` · 16 December 2026: both read again, and both
  changed since S3 and S4 were written

1. **The setting** is the table property `delta.deletedFileRetentionDuration`. It is the shortest time a data
   file that the table no longer uses is kept before it may be deleted. Its default is `interval 1 week`, and
   the page recommends that or longer.
2. **It is set by hand** with `ALTER TABLE … SET TBLPROPERTIES`. The history page's own example sets it to
   `interval 30 days`. `delta.logRetentionDuration`, which is how long a table's history is kept, defaults to
   `interval 30 days` and must not be the shorter of the two.
3. **What deletes the files:** `VACUUM`. For Unity Catalog managed tables, predictive optimization runs it
   without being asked, and is on by default.
4. **The change data feed is not permanent.** Its records can be read only inside a retention window: change
   data files follow the table's retention, and `VACUUM` deletes them. Once a version is removed, its changes
   can no longer be read.
5. **An index on a standard endpoint is updated incrementally:** a sync handles only what changed since the
   last sync, and it needs the table's change data feed (S3.5). Read with item 4, this is the likely reason a
   sync fails after the window. **That reading is this file's own.**
6. **Not on any page read:** the warning itself (S12); whether a sync with nothing to change counts as a sync
   for the window; whether a longer setting, made before the window ends, keeps an index able to sync; and
   what a refused sync reports. The two AI Search pages do not hold the words "retention" or "vacuum" at all.
7. **What the pages do give for a sync that is refused:** an index is made from its source table (S4.12), so
   an index that can no longer sync can be deleted and made again from the table as it stands.

## S20. Databricks Apps

Read 16 December 2026, at 23:35 PST.

- `https://docs.databricks.com/aws/en/dev-tools/databricks-apps/` · last updated 29 October 2026
- `https://docs.databricks.com/aws/en/dev-tools/databricks-apps/key-concepts` · 15 December 2026
- `https://docs.databricks.com/aws/en/dev-tools/databricks-apps/get-started` · 16 September 2026
- `https://docs.databricks.com/aws/en/dev-tools/databricks-apps/deploy` · 15 December 2026
- `https://docs.databricks.com/aws/en/dev-tools/databricks-apps/resources` · 12 November 2026
- `https://docs.databricks.com/aws/en/dev-tools/databricks-apps/auth` · 12 November 2026

1. An app is a web application that runs as a container on serverless compute, written with a framework such as
   Streamlit, Dash or Gradio. The overview points to the Free Edition page for its limits there (S13.2).
2. **It can be made in the console alone:** Create app, then a template or a custom app. The standard way to
   deploy is from a workspace folder that holds the app's files, by the Deploy button. The command-line tool is
   another way, and is not needed.
3. **An app's files:** its source, an `app.yaml` that gives the command to run, and a `requirements.txt` for
   its Python packages.
4. **Its identity.** Each app gets a service principal of its own, and Databricks puts that principal's OAuth
   client id and secret into the app's environment. So an app holds a credential, which a notebook does not.
5. **What it may be given:** resources chosen in the console when it is deployed. The list includes a Unity
   Gateway model service, with the right to execute, and an AI Search index, with the right to select.
6. **Its address** is made from the app's name and the workspace's id, and can't be changed afterwards.
7. **Not established:** that a Free Edition app's service principal may be granted a `system.ai` model service,
   and what an app's hours cost a Free Edition account.

## S21. Files in volumes, and how long a notebook cell may run

Read 18 December 2026, at about 12:05 PST. The Markdown copies give no "last updated" date.

- `https://docs.databricks.com/aws/en/volumes/volume-files`, its section on the limitations of working with
  files in volumes
- `https://docs.databricks.com/aws/en/compute/serverless/notebooks`, its section on overspend protection
- `https://docs.databricks.com/aws/en/spark/conf`, its table of properties for serverless notebooks and jobs
- `https://docs.databricks.com/aws/en/compute/serverless/limitations`, its job limitations

1. **A volume takes no append and no random write.** The page's words: "Direct-append or non-sequential
   (random) writes are not supported." Its workaround is to write on a local disk first and copy the result to
   the volume. The page gives no sentence on a sequential write that replaces a file; its own example of the
   Files API uploads with `overwrite=true`.
2. **What the owner's first run showed** (17 December 2026; an observation, not a page). The notebook wrote a
   line to a file in the volume with Python's `open` in append mode. While the file did not exist, the write
   made it. Once it existed, the append was refused with `OSError` and the error name `Illegal seek`. Writes
   that replace a whole file, in one sequential write, were taken on the measurement's rerun of 13 December.
   The notebook now writes every file in the volume that way, and a test fails on any append or seek in it.
3. **A default execution timeout.** The serverless notebooks page gives serverless notebooks a default
   execution timeout of two and a half hours (9,000 seconds), and says queries that run past it are canceled.
   A workspace admin can change the default, and a notebook can set `spark.databricks.execution.timeout`,
   which the page says takes precedence.
4. **What that timeout covers.** The properties page describes `spark.databricks.execution.timeout` as the
   timeout for Spark Connect queries, with its default for notebooks only. The limitations page says
   serverless jobs have no query execution timeout by default, and gives serverless compute a maximum runtime
   of seven days, under the heading of jobs.
5. **Not settled by these pages:** whether that timeout counts a Python cell that runs no Spark, such as the
   answering notebook's loop over its questions; whether a serverless notebook is detached when idle; and
   whether closing the browser's tab, or the computer sleeping, stops a cell that is running.

## What the pages establish, and what they don't

| The brief's open point (section 8) | After reading |
|---|---|
| A managed embedding model on Free Edition | **The rerun listed them and built an index with the first** (S12). The pages alone did not settle it (S10.4). |
| A Delta Sync index on Free Edition | **The first run built them** (S12). The pages alone did not settle it. |
| Quotas for the endpoint, the sync and query volume | One endpoint and one search unit (S1.5). One active pipeline to a pipeline type (S1.11). **No other number is published** (S1.2). |
| Full-text search (beta) on Free Edition | Keyword search by itself: **not established**, and not tried. **Hybrid search ran on the rerun** (S12). |
| How long the sync takes | The owner's runs recorded it. The figures came out of Databricks and are in the run records only. |
| 75 queries within fair use | **Not put to the test:** no test-set question goes to Databricks, by the owner's rule. The rerun's searches of the 38 made-up questions recorded no refusal. No number is published. |

**Not read:** the privacy notice, the master cloud services agreement, the general acceptable use policy, the
serverless limits page and the model terms. A page for the fair usage policy was looked for and not found: the
limitations page links none.

**For the answering notebook** (S13 to S20):

| The point | After reading |
|---|---|
| A notebook calls a hosted model with no token made by hand | **The pages give a way** (S14.3 and S14.6). That it works on Free Edition is not established. |
| The model's licence | **Apache-2.0,** with a short usage policy (S16). It allows this use. |
| The model's settings | Reasoning effort of three levels, an answer in blocks, and a JSON schema of a limited kind (S15). |
| Tracing on Free Edition | **Not established** (S17.8). The calls are on the pages. |
| A fair-use limit on model calls | **No number is published for Free Edition** (S13.3, S15.6). |
| A sync after the retention window | The setting and its default are on the pages. **How a sync behaves past it is not** (S19.6). |
| Apps on Free Edition | Up to 3, each stopped 24 hours after it starts (S13.2). |
| The name a call to the model takes | **The endpoint's name, on the owner's run** (S14.8). The model service's name was refused there; why is not settled. |
| Writing files in a volume | **No append and no random write** (S21.1), as the owner's run met it (S21.2). |
| How long a cell may run on serverless compute | A default timeout for queries (S21.3). Whether it counts a cell that runs no Spark is **not established** (S21.5). |

**Pages change.** Each was read once, on the date given with it. Before anything is published the owner should
look again at S1, S5 and S13.
