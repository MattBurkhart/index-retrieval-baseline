"""R0: Ask as it is. The states Ask's `states_in` finds, and every claim of those states.

Ask's `scope` (ask/states.py) caps a question at two states. With more, code declines before any model, and
nothing is retrieved. With none, nothing is retrieved either: the model is called with no state file. R0 follows
that exactly, as the owner ruled.

The states found come from a committed record, made by Ask's own function (baseline/key.py for the frozen set).
This module holds no copy of `states_in`.
"""
from . import layout

MAX_STATES = 2          # Ask's MAX_STATES at ecaba9e. baseline/key.py records Ask's own value; a test compares.
BRANCHES = ("no state found", "one state", "two states", "more than two states")


def branch(states):
    return BRANCHES[min(len(states), 3)]


def retrieve(states, all_slices):
    """The claim ids R0 retrieves for a question that names `states`, in Ask's order: state by state as found,
    each state's claims in its file's order. Nothing with no state, or with more than MAX_STATES."""
    if not 1 <= len(states) <= MAX_STATES:
        return []
    return [cid for code in states for cid in all_slices[code]["page"]["lines"]]


def state_text(slice_, name):
    """One state file as Ask lays it out for its model: a heading, then every claim (ask/prompt.py, `state_text`).
    This repository's own copy; a test compares it with Ask's, when the owner's clone is at hand."""
    page = slice_["page"]
    head = (f"STATE FILE: {name} ({page['c']})\n"
            f"Data as of {slice_['meta']['date']}. {len(page['lines'])} claims. A claim's id starts with "
            f"{page['c']}-.")
    return head + "\n\n" + "\n\n".join(layout.claim_text(line, slice_) for line in page["lines"].values())


def sent_chars(states, all_slices, names):
    """The characters of the state files Ask sends for these states: headings and claims, not the instructions
    or the legend, which are the same for every question."""
    if not 1 <= len(states) <= MAX_STATES:
        return 0
    return sum(len(state_text(all_slices[code], names[code])) for code in states)
