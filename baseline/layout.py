"""A claim's text: the text Ask sends its model for that claim, and the state line put in front of a chunk.

`claim_text` is this repository's own copy of `claim_text` in Ask's ask/prompt.py at commit ecaba9e. It lays out
the claim's id, kind and the question that kind answers, its tier and grade, every text field of its line, the
claims it rests on and its sources' citations. It leaves out read dates and source ids. A test proves the copy
gives the same bytes as Ask's function for all 686 claims, when the owner's clone is at hand.
"""
import json

# Keys of a line that are laid out by name, or left out. Every other key is laid out as the line has it.
_HEAD_KEYS = ("id", "kind", "t", "grade", "ns", "unpub", "src", "dep", "read")


def _strip_sources(x):
    if isinstance(x, dict):
        return {k: _strip_sources(v) for k, v in x.items() if k != "source"}
    if isinstance(x, list):
        return [_strip_sources(v) for v in x]
    return x


def _field(key, value):
    if isinstance(value, str):
        return f"{key}: {value}" if value else None
    if isinstance(value, list) and value and all(isinstance(v, str) for v in value):
        return f"{key}: " + "; ".join(value)
    if isinstance(value, (list, dict)) and value:
        return f"{key}: " + json.dumps(_strip_sources(value), ensure_ascii=False)
    return None


def claim_text(line, slice_):
    meta = slice_["meta"]
    sources = {s["id"]: s for s in slice_["page"]["sources"]}
    tier = "none" if line["t"] is None else f"{meta['tiers'][line['t']]['k']}, {meta['tiers'][line['t']]['w']}"
    out = [f"[{line['id']}] kind {line['kind']}: {meta['kn'].get(line['kind'], line['kind'])}",
           f"tier: {tier} | grade: {line['grade'] or 'none'}"]
    if line.get("ns"):
        out.append("NOT SETTLED: yes")
    if line.get("unpub"):
        out.append("rests on an unpublished source: yes")
    v = line.get("v")
    for key, value in line.items():
        if key in _HEAD_KEYS or (key != "v" and isinstance(value, str) and value == v):
            continue
        field = _field(key, value)
        if field:
            out.append(field)
    if line.get("dep"):
        out.append("rests on: " + ", ".join(line["dep"]))
    cited = []
    for sid in line.get("src") or []:
        s = sources[sid]
        told = " ".join(x for x in (s.get("cit"), f"[{s['ed']}]" if s.get("ed") else None) if x)
        if told and told not in cited:
            cited.append(told)
    if cited:
        out.append("sources: " + " | ".join(cited))
    return "\n".join(out)


def state_line(code, name):
    """The line in front of every chunk, in every arm: `Vermont (VT)`."""
    return f"{name} ({code})"


def with_state_line(code, name, body):
    return state_line(code, name) + "\n\n" + body
