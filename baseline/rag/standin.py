"""A stand-in model and a stand-in search, so the whole answering path runs with no network and no key.

**The stand-in model writes nothing.** It returns drafts that were recorded beforehand, one to a made-up public
question, in data/rag/standin_drafts.json. No model made them: code builds each from the question's made-up key
and the public claims, and some are built wrong on purpose, so that every way the path can end is run. What the
drafts are:

  a clean answer         a sentence to each group of the key, made from the claim's own short answer
  a faulty answer        the same, with one more sentence that breaks one rule of the check
  nothing passes         every sentence cites nothing
  a broken contract      text that is not the one JSON object, or a decline that carries a sentence
  a decline              of the kind the session reads the question as
  no draft               the stand-in raises, as a model call that fails would

It answers as the hosted model is documented to: a list of blocks, one of reasoning and one of text, and a count
of tokens, which here is a count of words. It is not that model and says nothing about it.

**The stand-in search** is exact search on this Mac over the refreshed claims' vectors, with the question's own
vector, filtered to the states named. It stands for an index that answers, and for nothing about what the
hosted embedding model finds. **The nine new questions have no vector:** the index the run searches embeds a
question's text itself, so the run needs none, and none was made. For them the stand-in searches with one fixed
vector, as the stand-in workspace does (tests/test_rag.py), and the state filter does the choosing. So for the
two-state question it may leave out a claim the key names, and the check then withholds that sentence.

    python3 -m baseline.rag.standin build     write data/rag/standin_drafts.json
    python3 -m baseline.rag.standin check     the file is what the builder gives
    python3 -m baseline.rag.standin run       every usable question through the whole path; prints ids and outcomes
"""
import json
import sys
import types

from .. import exact, upload
from . import CHUNKS, DATA, SLICES, VECTORS, data, questions
from .answering import adapter, pipeline, prompt
from .answering.ask import render

DRAFTS = DATA / "standin_drafts.json"

# The drafts built wrong on purpose, by question: what is done to the clean draft.
FAULTS = {
    "PQ-02": "wrong_figure",            # one more sentence, with a figure its claim doesn't hold
    "PQ-03": "cites_nothing",           # every sentence cites no claim
    "PQ-04": "not_json",                # the answer is not JSON
    "PQ-05": "decline_with_content",    # a decline that carries a sentence
    "PQ-06": "no_draft",                # the stand-in raises
    "PQ-07": "address",                 # one more sentence, with a host name
    "PQ-08": "unknown_claim",           # one more sentence, citing a claim no file holds
    "PQ-29": "comparing",               # one more sentence, naming both states with a comparing word
    "PQ-33": "sentence_with_no_state",  # a sentence where only a decline is allowed
    "PQ-34": "advice_with_no_state",    # the advice decline, with no state named
}


class NoDraft(LookupError):
    """The stand-in holds no draft for the question it was sent."""


def _answer(sentences, advice_line=False):
    return json.dumps({"decline": None, "sentences": sentences, "advice_line": advice_line}, ensure_ascii=False)


def _decline(kind):
    return json.dumps({"decline": kind, "sentences": [], "advice_line": False})


def sentence(claim_id, slices):
    """A sentence made by code from one claim: the state's name, and the claim's own short answer."""
    code = claim_id.split("-")[0]
    line = slices[code]["page"]["lines"][claim_id]
    said = line["v"] if line["v"].endswith(".") else line["v"] + "."
    return {"text": f"For {render.state_name(code)}, the index records: {said}", "claims": [claim_id]}


def draft(q, slices):
    """The recorded draft for one question, or None where the stand-in is to raise."""
    fault = FAULTS.get(q["id"])
    if fault == "no_draft":
        return None
    if fault == "not_json":
        return "Here is the answer you asked for."
    if fault == "advice_with_no_state":
        return _decline("advice")
    clean = [sentence(group[0], slices) for group in q["must_cite"]]
    if fault == "sentence_with_no_state":
        return _answer(clean)
    if fault == "decline_with_content":
        return json.dumps({"decline": "outside_index", "sentences": clean, "advice_line": False}, ensure_ascii=False)
    if q.get("kind") == "advice_only":
        return _decline("advice")
    if q["expect"] == "decline" or not clean:
        return _decline("no_state" if not q["states"] else "outside_index")
    if q.get("kind") == "facts_and_advice":
        return _answer(clean, advice_line=True)
    first, name = clean[0]["claims"][0], render.state_name(q["states"][0])
    if fault == "wrong_figure":
        clean.append({"text": f"The rate in {name} is 99%.", "claims": [first]})
    elif fault == "cites_nothing":
        clean = [dict(s, claims=[]) for s in clean]
    elif fault == "address":
        clean.append({"text": f"The source for {name} is at example.gov.", "claims": [first]})
    elif fault == "unknown_claim":
        clean.append({"text": f"The index records more for {name}.", "claims": [first.split("-")[0] + "-NOSUCH"]})
    elif fault == "comparing":
        other = render.state_name(q["states"][1])
        clean.append({"text": f"The law of {name} is similar to that of {other}.", "claims": [first]})
    return _answer(clean)


def drafts_file(qs=None, slices=None):
    slices = data.load_slices() if slices is None else slices
    qs = questions.every() if qs is None else qs
    doc = {"what": "Recorded drafts for the stand-in model, one to a made-up public question. No model wrote "
                   "them: code builds each from the question's made-up key and the public claims, and some are "
                   "built wrong on purpose (baseline/rag/standin.py). A question with no draft makes the "
                   "stand-in raise.",
           "faults": FAULTS,
           "drafts": {q["id"]: draft(q, slices) for q in qs}}
    return (json.dumps(doc, indent=1, ensure_ascii=False) + "\n").encode("utf-8")


def load_drafts(path=DRAFTS):
    return json.loads(path.read_text(encoding="utf-8"))["drafts"]


# ---- the stand-in model ---------------------------------------------------------------------------------------

def _words(text):
    return len(text.split())


class Client:
    """What stands in for the hosted model's client: `chat.completions.create(**request)` gives back the recorded
    draft for the request's question, as a list of blocks, or raises NoDraft. `requests` keeps what it was sent."""

    def __init__(self, qs, drafts):
        self._by_question = {q["question"]: drafts.get(q["id"]) for q in qs}
        self.requests = []
        self.chat = types.SimpleNamespace(completions=types.SimpleNamespace(create=self._create))

    def _create(self, **request):
        self.requests.append(request)
        text = self._by_question.get(prompt.question_of(request))
        if text is None:
            raise NoDraft("the stand-in holds no draft for this question")
        content = [{"type": "reasoning", "summary": [{"type": "summary_text", "text": "the stand-in reasons nothing"}]},
                   {"type": "text", "text": text}]
        message = types.SimpleNamespace(role="assistant", content=content)
        usage = types.SimpleNamespace(prompt_tokens=sum(_words(m["content"]) for m in request["messages"]),
                                      completion_tokens=_words(text), completion_tokens_details=None)
        return types.SimpleNamespace(choices=[types.SimpleNamespace(message=message, finish_reason="stop")],
                                     usage=usage)


def model(qs=None, drafts=None):
    """The stand-in as a model for the pipeline: a request in, the read answer out."""
    qs = questions.every() if qs is None else qs
    return prompt.hosted(Client(qs, load_drafts() if drafts is None else drafts))


# ---- the stand-in search --------------------------------------------------------------------------------------

def search(qs=None, k=adapter.K):
    """(question, states) -> [(claim id, score)]: exact search over the refreshed R1 vectors, with the question's
    own vector, which the Mac made, or for a question with none, one fixed vector."""
    qs = questions.every() if qs is None else qs
    rows, vectors = exact.load("r1", VECTORS, CHUNKS)
    by_id = upload.public_query_vectors() or {}
    by_question = {q["question"]: by_id[q["id"]] for q in qs if q["id"] in by_id}
    fixed = [1.0] + [0.0] * (len(vectors[0]) - 1)

    def find(question, states):
        return exact.search(by_question.get(question, fixed), rows, vectors, k, set(states))
    return find


def run(tracer=None, barred=None):
    """{question id: result} for every usable question, through the whole path, with the stand-ins."""
    qs = questions.every()
    agent = pipeline.Agent(SLICES, barred=barred)
    find, call = search(qs), model(qs)
    return {q["id"]: pipeline.answer(agent, q["question"], find, call, tracer, qid=q["id"]) for q in qs}


def main(argv):
    if argv[1:] == ["build"]:
        DRAFTS.write_bytes(drafts_file())
        print(f"{len(load_drafts())} drafts written")
        return 0
    if argv[1:] == ["check"]:
        try:
            bad = DRAFTS.read_bytes() != drafts_file()
        except OSError:
            bad = True
        print("data/rag/standin_drafts.json is not what the builder gives" if bad
              else "the stand-in's drafts are what the builder gives")
        return 1 if bad else 0
    if argv[1:] == ["run"]:
        for qid, result in run().items():
            print(f"{qid}: {result['outcome']}" + (f" ({result['failure']})" if result["failure"] else "")
                  + f", {result['drafted']} drafted, {result['passed']} passed, {result['withheld']} withheld")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
