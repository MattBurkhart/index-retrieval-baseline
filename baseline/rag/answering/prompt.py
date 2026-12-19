"""What the model is sent, and how its answer is read.

The layout is Ask's, from its own module (ask/prompt.py): the instructions, then the legend from the state
files' own `meta`, then each state's claims as the text Ask's check reads, then the question as a JSON string
marked as the visitor's text. What differs from Ask, and why:

  the interface     chat completions, with one `system` message holding the same texts in the same order, and
                    Ask's `user` message unchanged. Ask sends its system prompt in blocks marked for a cache.
  the model         an open-weight reasoning model, as the workspace hosts it. Its name is a setting.
  the effort        `reasoning_effort`, medium.
  the format        `response_format`, a JSON schema, strict. It is Ask's schema but for `decline`, which Ask
                    types with `anyOf`: that keyword is not supported, so `decline` is a string or null. Ask's
                    contract still refuses an unknown decline. A setting sends no format at all.
  the answer        it comes as a list of blocks. The answer is the text of the `text` blocks. A `reasoning`
                    block is counted and never read, shown, checked or kept.
  a state's block   it is headed as the claims retrieved, with how many of the state's claims they are, since
                    the model is given what the search returned and not the whole file.
  no temperature    none is sent, as in Ask.

A question that names no state is sent with Ask's own block saying that no state file was retrieved.
"""
import copy
import hashlib
import json
import re
from pathlib import Path

from .ask import contract, render
from .ask import prompt as ask_prompt

PROMPTS = Path(__file__).resolve().parent / "prompts"
INSTRUCTIONS = "answer_retrieved_v1"

SETTINGS = {
    "model": "system.ai.gpt-oss-120b",      # the model service's name
    "reasoning_effort": "medium",
    "max_tokens": 8000,                     # reasoning and the answer together, as in Ask
    "structured_output": True,              # False sends no `response_format`
}
EFFORTS = ("low", "medium", "high")
BETWEEN = "\n\n"                            # between the system message's texts, which Ask sends as blocks

# Ask's schema, with `decline` typed as a string or null in place of Ask's `anyOf`.
SCHEMA = copy.deepcopy(ask_prompt.SCHEMA)
SCHEMA["properties"]["decline"] = {"type": ["string", "null"]}
RESPONSE_FORMAT = {"type": "json_schema", "json_schema": {"name": "answer", "schema": SCHEMA, "strict": True}}
NOT_SUPPORTED = ("anyOf", "oneOf", "allOf", "prefixItems", "$ref", "pattern")
MAX_SCHEMA_KEYS = 64


class PromptError(Exception):
    """The request can't be built."""


def load_instructions(name=INSTRUCTIONS, folder=PROMPTS):
    """(text, sha256) of the instructions file."""
    data = (Path(folder) / f"{name}.md").read_bytes()
    return data.decode("utf-8"), hashlib.sha256(data).hexdigest()


def check_settings(settings=None):
    s = dict(SETTINGS, **(settings or {}))
    if set(s) != set(SETTINGS):
        raise PromptError("an unknown setting")
    if not isinstance(s["model"], str) or not re.fullmatch(r"[A-Za-z0-9._-]{1,80}", s["model"]):
        raise PromptError("the model's name is not a plain name")
    if isinstance(s["max_tokens"], bool) or not isinstance(s["max_tokens"], int) or s["max_tokens"] <= 0:
        raise PromptError("max_tokens is not a positive whole number")
    if s["reasoning_effort"] not in EFFORTS or not isinstance(s["structured_output"], bool):
        raise PromptError("a setting has a value it can't take")
    return s


def schema_keys(schema=SCHEMA):
    """Every key the schema uses, at any depth, counted with repeats."""
    if isinstance(schema, dict):
        return list(schema) + [k for v in schema.values() for k in schema_keys(v)]
    if isinstance(schema, list):
        return [k for v in schema for k in schema_keys(v)]
    return []


def state_block(slice_, held):
    """One state's retrieved claims, laid out: a heading, then each claim as Ask lays a claim out."""
    page = slice_["page"]
    head = (f"CLAIMS RETRIEVED FOR: {render.state_name(page['c'])} ({page['c']})\n"
            f"Data as of {slice_['meta']['date']}. {len(page['lines'])} of the state's {held} claims. A claim's id "
            f"starts with {page['c']}-.")
    return BETWEEN.join([head] + [ask_prompt.claim_text(line, slice_) for line in page["lines"].values()])


def system_text(instructions, slices, held, legend_meta):
    """The system message: the instructions with the legend, then each state's block, in the order the states
    were found. Or Ask's one fixed block saying no state file was retrieved."""
    texts = [instructions.rstrip("\n") + "\n\n" + ask_prompt.legend(legend_meta)]
    texts += [state_block(d, held[code]) for code, d in slices.items()] or [ask_prompt.NO_STATE_BLOCK]
    return BETWEEN.join(texts)


def build_request(instructions, slices, held, question, legend_meta, settings=None):
    """The keyword arguments of one chat completion. No `temperature`, and no field that this list doesn't name."""
    s = check_settings(settings)
    request = {
        "model": s["model"],
        "messages": [{"role": "system", "content": system_text(instructions, slices, held, legend_meta)},
                     {"role": "user", "content": ask_prompt.question_text(question)}],
        "max_tokens": s["max_tokens"],
        "reasoning_effort": s["reasoning_effort"],
    }
    if s["structured_output"]:
        request["response_format"] = copy.deepcopy(RESPONSE_FORMAT)
    return request


def question_of(request):
    """The question a request carries, read back out of Ask's user message."""
    return json.loads(request["messages"][-1]["content"].split("\n\n", 1)[1])


# ---- reading the answer ---------------------------------------------------------------------------------------

def _get(x, key):
    """A field of a response, which a client may give as an object or as a dict."""
    return x.get(key) if isinstance(x, dict) else getattr(x, key, None)


def _count(x):
    return x if isinstance(x, int) and not isinstance(x, bool) and x >= 0 else None


def read(response):
    """{"text", "reasoning_blocks", "usage", "finish"} from one chat completion.

    `text` is the text of the `text` blocks, joined, or the content itself where a client gives one string.
    A `reasoning` block is counted, and nothing of it is read. `usage` holds whole numbers or None. `finish` is
    the finish reason if it is a plain lower-case word."""
    choice = (_get(response, "choices") or [None])[0]
    content = _get(_get(choice, "message"), "content")
    text, reasoning = "", 0
    if isinstance(content, str):
        text = content
    elif isinstance(content, (list, tuple)):
        parts = []
        for block in content:
            kind = _get(block, "type")
            if kind == "text" and isinstance(_get(block, "text"), str):
                parts.append(_get(block, "text"))
            elif kind == "reasoning":
                reasoning += 1
        text = "".join(parts)
    usage = _get(response, "usage")
    finish = _get(choice, "finish_reason")
    return {"text": text, "reasoning_blocks": reasoning,
            "usage": {"input": _count(_get(usage, "prompt_tokens")),
                      "output": _count(_get(usage, "completion_tokens")),
                      "reasoning": _count(_get(_get(usage, "completion_tokens_details"), "reasoning_tokens"))},
            "finish": finish if isinstance(finish, str) and re.fullmatch(r"[a-z_]{1,30}", finish) else None}


def hosted(client):
    """A model: a request in, the read answer out, through a chat-completions client the caller made."""
    def call(request):
        return read(client.chat.completions.create(**request))
    return call
