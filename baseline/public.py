"""The made-up public questions.

They were written by the session at stop 2 from the public claims, for two uses: the stand-in's offline check
of the path, and the searches the owner runs by hand on Databricks. They are not Ask's test set and stand for
nothing about it.

  - Each is written from claims that no test-set case needs. That alone does not keep a question from asking
    what a test-set question asks, since the index can hold more than one claim on a point: the first PQ-09 did,
    and was replaced.
  - None may copy or paraphrase a test-set question. The question-text scan reads this file like any other, and
    a second test compares each one with every test-set question, when the owner's clone is at hand, and prints
    numbers only. Both are screens.
  - **The standing check is a reading by the research chat against the 75,** for any made-up question that is
    new or changed, before it is embedded or uploaded.
  - Each carries the states Ask's `states_in` finds in it, and a made-up key in the test set's shape: groups of
    claim ids, any one of which meets its group. The key is the session's own reading of the claims.

Kinds: `one_state`, `two_states`, `no_state_named`, `three_states` (which R0 does not retrieve for), and
`outside` (a question the index holds nothing for, with no group).
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
QUESTIONS = ROOT / "data" / "public" / "questions.json"
KINDS = ("one_state", "two_states", "no_state_named", "three_states", "outside")
_ID = re.compile(r"PQ-\d{2}")


class PublicError(Exception):
    """The made-up questions are not of the shape expected."""


def load(path=QUESTIONS, claim_ids=None):
    """The questions, as cases: {"id", "kind", "question", "states", "must_cite"}."""
    doc = json.loads(Path(path).read_text(encoding="utf-8"))
    qs = doc["questions"]
    if [q["id"] for q in qs] != [f"PQ-{i:02d}" for i in range(1, len(qs) + 1)] or doc["count"] != len(qs):
        raise PublicError("the ids are not PQ-01 onwards, in order")
    for q in qs:
        if set(q) != {"id", "kind", "question", "states", "must_cite"} or q["kind"] not in KINDS:
            raise PublicError(f"{q.get('id')}: not a question of the shape expected")
        if not isinstance(q["question"], str) or not q["question"].strip() or q["states"] != sorted(set(q["states"])):
            raise PublicError(f"{q['id']}: no question, or states not sorted")
        if (q["kind"] == "outside") != (not q["must_cite"]):
            raise PublicError(f"{q['id']}: only an `outside` question has no group")
        if not all(g and all(isinstance(i, str) for i in g) for g in q["must_cite"]):
            raise PublicError(f"{q['id']}: an empty group")
        if claim_ids is not None and not {i for g in q["must_cite"] for i in g} <= claim_ids:
            raise PublicError(f"{q['id']}: a group names a claim the index does not hold")
    return qs
