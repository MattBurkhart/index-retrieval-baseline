# The data

Everything in `data/` is public government information as the State Captive Index publishes it, or is computed
from that by the code in this repository. Nothing here is made from Ask's test set.

**The data's license is set when the index is released.** Until then, the MIT license in `LICENSE` covers the
code only, and not the files in `data/`.

## Where each folder comes from

| Folder | What it is | Where it comes from |
|---|---|---|
| `data/slices/` | The index's 51 public state files, holding 686 claims | Copied byte for byte from the index's public export. `SOURCE.json` records each file's SHA-256 |
| `data/chunks/` | The same claims as chunks, cut three ways | Built from `data/slices/` by `python3 -m baseline.chunks build`. The check rebuilds them and compares, byte for byte |
| `data/vectors/` | Each chunk's vector | Made from `data/chunks/` by `baseline/embed.py` with the open model Qwen3-Embedding-0.6B, on one Mac. Kept as made. `SOURCE.json` records the model's revision and every file's SHA-256 |
| `data/public/` | Made-up public questions, their vectors, and the questions typed into Genie | Written for this repository from the public claims. They are not Ask's test set and stand for nothing about it |
| `data/upload_manifest.json` | The SHA-256 of each file built for upload | Written by `python3 -m baseline.upload build` |

## The index's export

- **The source:** the State Captive Index, <https://captiveindex.realtech.one/>.
- **The data's date:** 10 December 2026.
- **The export's SHA-256:** `2daf0432913fab5aee0b0357afc99fd3cd6f2bc7a4dcb24a9fddd840f2bfddf2`.
- **The index's commit the files were copied at:** `98419b030db8a7736acd92a6ced6f793e6d2ece5`.

`data/slices/SOURCE.json` holds all of this, with each state file's own SHA-256. A test reads every state file
against it. That record is Ask's own, copied as it is with the state files, so the tool and the checks it names
are Ask's and are not in this repository.

## The model

The vectors were made with Qwen3-Embedding-0.6B, an open model released under Apache-2.0. Its files are not in
this repository. `tools/fetch_model.py` fetches them at a pinned revision and verifies each one. `docs/sources.md`
records the model's page and license as they were read.
