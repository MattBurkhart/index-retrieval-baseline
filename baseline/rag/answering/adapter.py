"""Retrieval for the answering path: the index chooses the claims, and the state files give their text.

Ask retrieves a state's whole file. Here a search index over the claims, one chunk to a claim, returns the ids
of the claims nearest the question, filtered to the states the question names. What happens to those ids:

  1. Each state's file is loaded by Ask's own `retrieve`, which checks the file's SHA-256 against SOURCE.json on
     every load. So the text the model reads, and the text the check reads, come from verified files, and the
     index only chooses.
  2. Each state's file is cut down to the claims the search returned, in the file's own order, with the file's
     own `meta` and sources. Ask's check is then given these smaller files, unchanged: a sentence that cites a
     claim the model was not given is dropped as `unknown_claim`.
  3. It fails closed. An id that no file of the states asked for holds, an id given twice, or no id at all for a
     question that names a state means the index is not the index of these files: nothing is sent to a model.

A question that names no state is not searched for: there is no state file, as in Ask.
"""
from .ask import retrieve

K = 20                  # the most claims asked of the index for one question
COLUMNS = ["chunk_id"]


class StaleIndex(retrieve.RetrievalError):
    """The search returned something the verified state files don't bear out. Nothing is served."""


class Retrieved:
    """What retrieval gives: `slices` is {state code: its file, cut down to the retrieved claims}; `held` is
    {state code: how many claims the whole file holds}; `ranked` is [(claim id, score)] as the index gave them."""

    def __init__(self, slices, held, ranked):
        self.slices, self.held, self.ranked = slices, held, ranked

    def claim_ids(self):
        return [cid for d in self.slices.values() for cid in d["page"]["lines"]]


def hits_of(response):
    """[(chunk id, score)] from a search response, in rank order. The score is the column named `score`."""
    columns = [c["name"] for c in response["manifest"]["columns"]]
    if "chunk_id" not in columns or "score" not in columns:
        raise StaleIndex("a search's answer doesn't have the columns chunk_id and score")
    at, score = columns.index("chunk_id"), columns.index("score")
    return [(row[at], float(row[score])) for row in (response.get("result", {}).get("data_array") or [])]


def searcher(index, k=K):
    """A search over one index handle: (question, states) -> [(claim id, score)]. The question goes as text, the
    states as a filter, and the search is plain vector search, not hybrid."""
    def search(question, states):
        return hits_of(index.similarity_search(query_text=question, columns=COLUMNS, num_results=k,
                                               filters={"state": list(states)}))
    return search


def cut(states, ranked, slices_dir):
    """The states' verified files, cut down to the claims the search returned. Fails closed."""
    whole = retrieve.retrieve(states, slices_dir)
    index = retrieve.claim_index(whole)
    ids = [cid for cid, _ in ranked]
    if states and not ids:
        raise StaleIndex("the search returned nothing for a state the question names")
    if len(set(ids)) != len(ids):
        raise StaleIndex("the search returned a claim twice")
    if any(cid not in index for cid in ids):
        raise StaleIndex("the search returned a claim that no file of the states asked for holds")
    got = set(ids)
    slices = {code: dict(d, page=dict(d["page"], lines={cid: line for cid, line in d["page"]["lines"].items()
                                                         if cid in got}))
              for code, d in whole.items()}
    return Retrieved(slices, {code: len(d["page"]["lines"]) for code, d in whole.items()}, list(ranked))


def retrieve_for(question, states, search, slices_dir):
    """Search for one question and cut the files down. With no state there is no search and no file."""
    ranked = search(question, states) if states else []
    return cut(states, ranked, slices_dir)


def legend_meta(slices_dir):
    """The `meta` every state file carries, for the legend: the tiers, the claim kinds, the charge kinds and the
    topics. Every file is loaded and verified, and all must give the same legend."""
    source = retrieve.load_source(slices_dir)
    codes = sorted(rec["state"] for rec in source["files"].values())
    metas = [retrieve.load_slice(code, slices_dir, source)["meta"] for code in codes]
    keys = ("tiers", "kn", "ckn", "kinds", "topics")
    if any({k: m[k] for k in keys} != {k: metas[0][k] for k in keys} for m in metas):
        raise retrieve.RetrievalError("the state files don't carry one legend")
    return metas[0]
