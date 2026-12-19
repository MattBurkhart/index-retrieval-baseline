"""The spans of one question's trace: to MLflow, to memory, or to nowhere.

One trace to a question, made by hand. Automatic tracing of the model client is never switched on: it would
record the whole answer, the model's reasoning among it. A span holds what the pipeline gives it and no more.

  answer    CHAIN       the root: the question's id and text, what was shown, the outcome, the token counts
  scope     PARSER      the states found, the branch taken, whether the scope line applies
  retrieve  RETRIEVER   the index, the filter and k; the retrieved claims in rank order, as documents
  draft     LLM         the model and its settings, the prompt's SHA-256, the draft, the count of reasoning blocks
  contract  PARSER      parsed, or the contract's fixed code
  check     CHAIN       each sentence's result: its position, its claims, passed or withheld, and why
  render    CHAIN       what was shown

Never in a trace: a status message, an address, a pipeline's id, a token, or an error's message. An error is
given as its class's name. The pipeline lets no exception pass through an open span, since the tracing library
would then record the exception's message with the span.

The three tracers have one shape: `span(name, kind)` is a context manager that gives a span with `inputs`,
`outputs` and `attributes`; `tags` puts tags on the trace; `documents` turns retrieved claims into what a
retriever's span gives out.
"""
import contextlib

KINDS = ("CHAIN", "PARSER", "RETRIEVER", "LLM")
SPANS = (("answer", "CHAIN"), ("scope", "PARSER"), ("retrieve", "RETRIEVER"), ("draft", "LLM"),
         ("contract", "PARSER"), ("check", "CHAIN"), ("render", "CHAIN"))
TOKENS_IN, TOKENS_OUT = "gen_ai.usage.input_tokens", "gen_ai.usage.output_tokens"


class _Nothing:
    def inputs(self, value):
        pass

    def outputs(self, value):
        pass

    def attributes(self, values):
        pass


class NoTrace:
    """Traces nothing."""
    name = "none"

    @contextlib.contextmanager
    def span(self, name, kind):
        yield _Nothing()

    def tags(self, values):
        pass

    def documents(self, rows):
        return list(rows)


class _Kept:
    def __init__(self, record):
        self.record = record

    def inputs(self, value):
        self.record["inputs"] = value

    def outputs(self, value):
        self.record["outputs"] = value

    def attributes(self, values):
        self.record["attributes"].update(values)


class Recorder:
    """Keeps each trace in memory: `traces` is a list, one to a root span, each {"tags", "spans"}. For the tests,
    and for reading a path that runs with no tracing library."""
    name = "memory"

    def __init__(self):
        self.traces, self._open = [], []

    @contextlib.contextmanager
    def span(self, name, kind):
        if kind not in KINDS:
            raise ValueError("not a kind of span")
        if not self._open:
            self.traces.append({"tags": {}, "spans": []})
        record = {"name": name, "kind": kind, "parent": self._open[-1] if self._open else None,
                  "inputs": None, "outputs": None, "attributes": {}}
        self.traces[-1]["spans"].append(record)
        self._open.append(name)
        try:
            yield _Kept(record)
        finally:
            self._open.pop()

    def tags(self, values):
        self.traces[-1]["tags"].update(values)

    def documents(self, rows):
        return list(rows)


class _Live:
    def __init__(self, span):
        self.live = span

    def inputs(self, value):
        self.live.set_inputs(value)

    def outputs(self, value):
        self.live.set_outputs(value)

    def attributes(self, values):
        self.live.set_attributes(values)


class Mlflow:
    """Spans made with the tracing library the notebook imported, and hands in: the `mlflow` module, and its
    `Document` class for a retriever's results. `kinds` maps each kind's name to the library's own span type."""
    name = "mlflow"

    def __init__(self, mlflow, document, kinds=None):
        self.mlflow, self.document = mlflow, document
        self.kinds = dict(kinds or {k: k for k in KINDS})

    @contextlib.contextmanager
    def span(self, name, kind):
        with self.mlflow.start_span(name=name, span_type=self.kinds[kind]) as live:
            yield _Live(live)

    def tags(self, values):
        self.mlflow.update_current_trace(tags={k: str(v) for k, v in values.items()})

    def documents(self, rows):
        return [self.document(page_content=r["page_content"], metadata=r["metadata"], id=r["id"]) for r in rows]
