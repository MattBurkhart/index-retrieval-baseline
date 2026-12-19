"""The whole path for one question, in Ask's order (ask/pipeline.py), with a span to each step.

    question -> states -> retrieve -> model -> contract -> check -> what is shown

What is Ask's, unchanged: the state finder and the scope line; the contract; the sentence check, with the live
server's extra check switched on; and everything that is shown, which code builds from the state files and the
fixed texts. What differs is retrieval, which is a search (adapter.py), and the model call (prompt.py).

Scope, as Ask has it:
  more states than Ask allows   code declines, before any search and any model;
  no state                      the model is called with no claims, under the same instructions. It may only
                                decline. Any sentence it writes is dropped, since there is no claim to cite, and
                                the fixed no-state text is shown;
  one or two states             the model is called with the claims retrieved for those states.

Everything fails closed. If retrieval can't be verified, the model raises, or its answer breaks the contract,
nothing the model wrote is shown: the fixed "can't answer that reliably" text is, or the no-state text.

**The barred check.** Ask's check has one reason that needs the barred list, and that list never goes to
Databricks. An Agent made with `barred=None` runs every reason but that one, and says so in `reasons_run`. On
the Mac the same path is run again over the downloaded results with the list, before any answer is used.

What `answer` returns holds Ask's five fields (`states`, `model_called`, `shown`, `dropped`, `failure`) and, for
the record: the outcome, the retrieved claims with their scores, the draft, the count of reasoning blocks, the
token counts, each sentence's check result and an error's class. The questions are public and made up, so the
draft and the dropped sentences are kept; Ask keeps neither.
"""
import hashlib
import re

from . import adapter, prompt, tracing
from .ask import checks, contract, render, retrieve, scope, states, wording
from .ask import prompt as ask_prompt

OUTCOMES = ("answered", "declined_by_code", "declined_by_model", "nothing_passed", "failed")
BARRED_REASON = "barred"


class Agent:
    """What every question is answered with: the verified state files' folder, the instructions, Ask's fixed
    texts and wordings, the settings, and the barred hashes or None."""

    def __init__(self, slices_dir, settings=None, barred=None, k=adapter.K, index_name="r1_managed"):
        self.slices_dir = slices_dir
        self.instructions, self.instructions_sha256 = prompt.load_instructions()
        self.texts = render.load_texts()
        self.wordings = wording.load()
        self.settings = prompt.check_settings(settings)
        self.legend_meta = adapter.legend_meta(slices_dir)
        self.barred = barred
        self.k, self.index_name = k, index_name
        self.extra = checks.LIVE_ONLY
        self.reasons_run = [r for r in checks.REASONS + checks.LIVE_ONLY
                            if r != BARRED_REASON or barred is not None]


def class_name(error):
    """An error's class, as a plain name. Never its message, which can hold an address."""
    name = type(error).__name__
    return name if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,79}", name) else "Error"


def _sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _blank(found):
    return {"states": found, "model_called": False, "shown": None, "dropped": [], "failure": None,
            "outcome": None, "error": None, "scope_line": False, "retrieved": [], "held": {}, "draft": None,
            "reasoning_blocks": None, "finish": None, "usage": {"input": None, "output": None, "reasoning": None},
            "drafted": 0, "passed": 0, "withheld": 0, "checks": []}


def answer(agent, question, search, model, tracer=None, qid=None, tags=None):
    """Run one question. `search` is (question, states) -> [(claim id, score)]; `model` is a request -> the read
    answer (prompt.read). `tags` are put on the trace with the outcome."""
    tracer = tracer or tracing.NoTrace()
    with tracer.span("answer", "CHAIN") as root:
        root.inputs({"question_id": qid, "question": question})
        result = _answer(agent, question, search, model, tracer)
        root.outputs({"outcome": result["outcome"], "failure": result["failure"], "shown": result["shown"]})
        usage = result["usage"]
        root.attributes({name: n for name, n in ((tracing.TOKENS_IN, usage["input"]),
                                                 (tracing.TOKENS_OUT, usage["output"])) if n is not None})
        tracer.tags(dict(tags or {}, question_id=qid, outcome=result["outcome"],
                         instructions_sha256=agent.instructions_sha256))
    return result


def _answer(agent, question, search, model, tracer):
    texts = agent.texts
    with tracer.span("scope", "PARSER") as span:
        found, decline = states.scope(question)
        scope_line = scope.line(question, texts)        # the fixed scope line, or None: code decides, never a model
        span.inputs({"question": question})
        span.outputs({"states": found, "declined_by_code": decline, "scope_line": scope_line is not None})
    result = _blank(found)
    result["scope_line"] = scope_line is not None

    def nothing(slices):
        """The fixed text when nothing can be shown."""
        if not found:
            return render.render_decline("no_state", [], {}, texts, scope_line)
        return render.render_cant_answer(found, slices, texts, scope_line)

    def done(outcome, shown):
        with tracer.span("render", "CHAIN") as span:
            span.outputs(shown)
        result["outcome"], result["shown"] = outcome, shown
        return result

    # code declines more states than Ask allows, before any search and any model
    if decline:
        return done("declined_by_code", render.render_decline(decline, [], {}, texts, scope_line))

    got = None
    with tracer.span("retrieve", "RETRIEVER") as span:
        span.inputs({"index": agent.index_name, "query": question, "filters": {"state": found},
                     "num_results": agent.k})
        try:
            got = adapter.retrieve_for(question, found, search, agent.slices_dir)
        except Exception as e:              # fail closed; the error's message is not kept: it can hold an address
            result["error"] = class_name(e)
            span.outputs([])
            span.attributes({"error": result["error"]})
        else:
            index = retrieve.claim_index(got.slices)
            result["retrieved"] = [[cid, round(score, 6)] for cid, score in got.ranked]
            result["held"] = dict(got.held)
            span.outputs(tracer.documents([
                {"page_content": ask_prompt.claim_text(index[cid][1], got.slices[index[cid][0]]),
                 "metadata": {"state": index[cid][0], "rank": rank, "score": round(score, 6)}, "id": cid}
                for rank, (cid, score) in enumerate(got.ranked, 1)]))
    if got is None:
        result["failure"] = "retrieval"
        return done("failed", nothing({}))
    slices = got.slices

    request = prompt.build_request(agent.instructions, slices, got.held, question, agent.legend_meta, agent.settings)
    system = request["messages"][0]["content"]
    result["model_called"] = True
    reply = None
    with tracer.span("draft", "LLM") as span:
        span.inputs(dict(agent.settings, instructions_sha256=agent.instructions_sha256,
                         system_sha256=_sha(system), system_chars=len(system),
                         claims_given=len(result["retrieved"])))
        try:
            reply = model(request)
            raw = reply["text"]
        except Exception as e:              # fail closed, and keep the class only
            reply = None
            result["error"] = class_name(e)
            span.outputs({"draft": None})
            span.attributes({"error": result["error"]})
        else:
            result.update(draft=raw, reasoning_blocks=reply["reasoning_blocks"], finish=reply["finish"],
                          usage=dict(reply["usage"]))
            span.outputs({"draft": raw, "reasoning_blocks": reply["reasoning_blocks"], "finish": reply["finish"]})
            span.attributes({name: n for name, n in ((tracing.TOKENS_IN, reply["usage"]["input"]),
                                                     (tracing.TOKENS_OUT, reply["usage"]["output"]),
                                                     ("reasoning_tokens", reply["usage"]["reasoning"]))
                             if n is not None})
    if reply is None:
        result["failure"] = "model_error"
        return done("failed", nothing(slices))

    parsed = None
    with tracer.span("contract", "PARSER") as span:
        try:
            parsed = contract.parse(raw)
        except contract.ContractError as e:
            result["failure"] = f"contract:{e}"         # the contract's own fixed code, never the model's words
            span.outputs({"parsed": False, "code": str(e)})
        else:
            result["drafted"] = len(parsed["sentences"])
            span.outputs({"parsed": True, "decline": parsed["decline"], "sentences": len(parsed["sentences"]),
                          "advice_line": parsed["advice_line"]})
    if parsed is None:
        return done("failed", nothing(slices))

    if parsed["decline"]:
        return done("declined_by_model", render.render_decline(parsed["decline"], found, slices, texts, scope_line))

    with tracer.span("check", "CHAIN") as span:
        ctx = checks.Context(slices, found, agent.barred if agent.barred is not None else frozenset(),
                             agent.wordings)
        shown, dropped = checks.check_answer(parsed["sentences"], ctx, agent.extra)
        rows = sorted([{"position": s["position"], "claims": s["claims"], "passed": True, "reasons": [],
                        "detail": {}} for s in shown]
                      + [{"position": d["position"], "claims": d["claims"], "passed": False,
                          "reasons": d["reasons"], "detail": d["detail"]} for d in dropped],
                      key=lambda row: row["position"])
        span.inputs({"sentences": len(parsed["sentences"]), "reasons_run": agent.reasons_run})
        span.outputs(rows)
    result.update(dropped=dropped, checks=rows, passed=len(shown), withheld=len(dropped))
    # With no state file, check 1 drops every sentence: it cites nothing, or a claim no file holds.
    if shown and found:
        return done("answered", render.render_answer(shown, parsed["advice_line"], found, slices, texts, scope_line))
    return done("nothing_passed", nothing(slices))


# What one line of the results file holds, beside the question's id. The question's text is not among them: a
# line names its question by id. `dropped` is left out too: `checks` and the draft give the same.
RECORDED = ("states", "outcome", "failure", "error", "model_called", "scope_line", "retrieved", "held", "draft",
            "reasoning_blocks", "finish", "usage", "drafted", "passed", "withheld", "checks", "shown")


def record(qid, result):
    """One question's line for the results file."""
    return dict({"id": qid}, **{key: result[key] for key in RECORDED})


def errored(qid, error):
    """The line for a question whose run stopped on an error nothing above caught: its class, and nothing shown."""
    blank = _blank([])
    blank.update(outcome="failed", failure="error", error=class_name(error))
    return record(qid, blank)


def results_file(lines):
    """The results file's bytes: one line to a question, in the order given."""
    import json
    return "".join(json.dumps(line, ensure_ascii=False, separators=(",", ":")) + "\n" for line in lines).encode("utf-8")
