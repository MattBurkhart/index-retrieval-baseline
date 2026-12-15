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

**Pages change.** Each was read once, on the date given with it. Before anything is published the owner should
look again at S1 and S5.
