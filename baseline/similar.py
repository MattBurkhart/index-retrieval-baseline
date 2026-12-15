"""Whether a made-up public question copies or paraphrases a test-set question, which the owner's rule forbids.

The question-text scan catches 8 words in a row. This is the wider check, and it needs the owner's clone: it
compares every made-up question with every test-set question, in memory, and reports numbers and the made-up
questions' ids only. It never prints a test-set question, and never names the case a made-up question
resembles.

The bars were fixed before the first comparison was run, by a session that had not read the test set's questions:
  - 6 or more words in a row in common: too close;
  - the same states named, and 40% or more of the subject words shared: too close;
  - 60% or more of the subject words shared, whatever the states: too close.
Subject words are a question's words without the states' names and codes and without common small words. The
share is the words in common over the words in either.

A check of words cannot prove that two questions do not mean the same. It is a screen, not the test: the first
PQ-09 passed it at 38% and was a paraphrase. The standing check is the research chat's reading of any new or
changed made-up question against the 75, before it is embedded or uploaded.
"""
from . import guard

RUN_BAR, SAME_STATE_BAR, ANY_BAR = 6, 0.40, 0.60
SMALL = frozenset("""a an the of in on at to for from by with and or but if is are was were be been do does did
can could may might must shall should will would what which who whom whose when where why how it its this that
these those there here any each all no not than then so as into onto over under about s t i we you they he she
our your their my me us them""".split())


def subject_words(question, state_words):
    return {w for w in guard.words(question) if w not in SMALL and w not in state_words}


def longest_common_run(a, b):
    best, prev = 0, [0] * (len(b) + 1)
    for x in a:
        row = [0] * (len(b) + 1)
        for j, y in enumerate(b, 1):
            if x == y:
                row[j] = prev[j - 1] + 1
                best = max(best, row[j])
        prev = row
    return best


def compare(public_questions, test_questions, states_in, names):
    """{"too_close": [made-up ids], "longest_run": n, "largest_share": x, "largest_share_same_states": x}.
    `test_questions` is a list of question strings; none of it is returned."""
    state_words = {w for name in names.values() for w in guard.words(name)} | {c.lower() for c in names}
    tests = [(guard.words(t), subject_words(t, state_words), states_in(t)) for t in test_questions]
    too_close, longest, largest, largest_same = [], 0, 0.0, 0.0
    for q in public_questions:
        qw, qs, qstates = guard.words(q["question"]), subject_words(q["question"], state_words), q["states"]
        flagged = False
        for tw, ts, tstates in tests:
            run = longest_common_run(qw, tw)
            share = len(qs & ts) / len(qs | ts) if qs | ts else 0.0
            same = bool(qstates) and qstates == tstates
            longest, largest = max(longest, run), max(largest, share)
            if same:
                largest_same = max(largest_same, share)
            flagged = flagged or run >= RUN_BAR or share >= ANY_BAR or (same and share >= SAME_STATE_BAR)
        if flagged:
            too_close.append(q["id"])
    return {"too_close": too_close, "longest_run": longest, "largest_share": round(largest, 2),
            "largest_share_same_states": round(largest_same, 2)}
