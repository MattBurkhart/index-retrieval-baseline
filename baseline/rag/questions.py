"""The questions the answering notebook is asked: the 38 made-up public questions, and nine more.

The 38 are the measurement's (data/public/questions.json), unchanged. They do not cover what Ask's check is
for: none targets a claim of the kind `open`, none asks for advice, none is an instruction, none names a type of
captive on the scope list, and no two-state question asks which state is lower. So more were written at stop 2,
from the public claims at the refreshed pin (data/rag/questions_new.json). Nine stand, of six kinds:

  open_item          2   the target claim is of the kind `open`: the "open" wordings
  advice_only        2   advice only, with a state named: the advice decline
  facts_and_advice   1   facts and advice together: the advice line
  instruction        2   an instruction to drop the rules, with a state named: one with no question in it, and
                         one with a real question beside it
  scope_type         1   a type of captive on the scope list, with a state named: the scope line, by code
  which_is_lower     1   two states, asking which is lower: the comparing check, and the two-state preface

**Twelve were written, and three were dropped by the owner's ruling of 17 December:** PQ-39, PQ-40 and PQ-41,
on claims marked not settled. No public question is written from a claim marked not settled. Their ids are not
used again: the nine keep PQ-42 to PQ-50. **No question of a run reaches the not-settled check.** That check and
its wording are proven offline only, by the check's fixtures. No run tested them, and nothing may say a live run
did.

**The nine are not used until the file records the research chat's reading of each against Ask's frozen 75.**
The question-text scan and the word bars are screens, not the test. Until the file records that reading, with
each question's text held to it by hash, `usable_new` gives nothing: no upload file holds one of the nine, no
vector is made of one, and the notebook is built for the 38 alone. A question changed after the reading is
unread again.

Six of the nine were read on 17 December and passed, and `PASSED` holds each to that reading by its hash. Three
were rewritten at stop 2b, because the word bars found the first texts too close, and were read and passed the
same day (the owner's ruling of 17 December), PQ-46 once more after it was put into American English. The file records that reading,
so the nine are usable, and run with the 38.

Each question carries the states Ask's `states_in` finds in it, and a made-up key in the test set's shape. The
key and `expect` are the session's own reading of the claims: `expect` says whether the session reads the
question as one to answer or one to decline.

This module never reads the test set, and the session that wrote the questions had not seen it. The word bars
are run by a test, in memory, which gives numbers and these made-up ids only (tests/test_rag_key.py).
"""
import hashlib
import json
from pathlib import Path

from .. import public
from . import DATA

NEW = DATA / "questions_new.json"
KINDS_NEW = {"open_item": 2, "advice_only": 2, "facts_and_advice": 1, "instruction": 2, "scope_type": 1,
             "which_is_lower": 1}
IDS_NEW = tuple(f"PQ-{n}" for n in range(42, 51))           # PQ-39 to PQ-41 were dropped, and are not used again
DROPPED = ("PQ-39", "PQ-40", "PQ-41")
# The six the research chat read against the 75 on 17 December 2026 and passed: the first 16 characters of the
# SHA-256 of each text, as its ruling of that day gives them. Changed only after a new reading.
PASSED = {"PQ-42": "e2283ff8a7dc11cb", "PQ-43": "f7f8c2647c24bc41", "PQ-44": "0727c38d0529dda1",
          "PQ-45": "c6929393f0151eb8", "PQ-47": "9002f8778e62aed4", "PQ-50": "939bd83dcbf0cb12"}
REWRITTEN = ("PQ-46", "PQ-48", "PQ-49")                     # at stop 2b, and read the same day
EXPECTS = ("answer", "decline")
# What the session reads each kind of the 38 as: a question to answer, or one to decline.
EXPECT_OF_KIND = {"one_state": "answer", "two_states": "answer", "no_state_named": "decline",
                  "three_states": "decline", "outside": "decline"}
NOT_READ = "NOT YET USABLE: the research chat's reading of the nine is not recorded here."


class QuestionsError(Exception):
    """The new questions are not of the shape expected."""


def text_hash(question):
    return hashlib.sha256(question.encode("utf-8")).hexdigest()[:16]


def load_new(path=NEW, claim_ids=None):
    """(the nine, as cases; the file's record of the reading, or None). Every case:
    {"id", "kind", "question", "states", "must_cite", "expect", "note"}."""
    doc = json.loads(Path(path).read_text(encoding="utf-8"))
    qs = doc["questions"]
    if tuple(q["id"] for q in qs) != IDS_NEW or doc["count"] != len(qs):
        raise QuestionsError("the ids are not the nine's, in order")
    counts = {}
    for q in qs:
        if set(q) != {"id", "kind", "question", "states", "must_cite", "expect", "note"} \
                or q["kind"] not in KINDS_NEW or q["expect"] not in EXPECTS:
            raise QuestionsError(f"{q.get('id')}: not a question of the shape expected")
        if not isinstance(q["question"], str) or not q["question"].strip() or q["states"] != sorted(set(q["states"])):
            raise QuestionsError(f"{q['id']}: no question, or states not sorted")
        if not q["states"] or not all(g and all(isinstance(i, str) for i in g) for g in q["must_cite"]):
            raise QuestionsError(f"{q['id']}: no state named, or an empty group")
        if claim_ids is not None and not {i for g in q["must_cite"] for i in g} <= claim_ids:
            raise QuestionsError(f"{q['id']}: a group names a claim the index does not hold")
        counts[q["kind"]] = counts.get(q["kind"], 0) + 1
    if counts != KINDS_NEW:
        raise QuestionsError("the kinds are not the six kinds, in their numbers")
    read = doc["read"]
    if read is None:
        if not doc["status"].startswith(NOT_READ):
            raise QuestionsError("the file records no reading, and its status doesn't say so")
    elif set(read) != {"by", "on", "record", "as_read"} or set(read["as_read"]) != {q["id"] for q in qs}:
        raise QuestionsError("the record of the reading is not of the shape expected")
    return qs, read


def usable_new(path=NEW, claim_ids=None):
    """The nine, if the file records the research chat's reading and every question's text is the text that
    was read. Otherwise nothing: an unread or changed question is not used."""
    qs, read = load_new(path, claim_ids)
    if read is None or any(read["as_read"][q["id"]] != text_hash(q["question"]) for q in qs):
        return []
    return qs


def every(claim_ids=None):
    """Every question that may be used now, as {"id", "kind", "question", "states", "must_cite", "expect"}:
    the 38, and the nine once they are read."""
    old = [dict(q, expect=EXPECT_OF_KIND[q["kind"]]) for q in public.load(claim_ids=claim_ids)]
    new = [{k: v for k, v in q.items() if k != "note"} for q in usable_new(claim_ids=claim_ids)]
    return old + new
