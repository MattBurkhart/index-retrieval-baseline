"""The measures (docs/design.md). Fixed before any run; nothing is added after a result is seen without
being labelled so. Every number comes from a results file, the chunk files and a key.

A case is {"id", "kind", "must_cite"}: must_cite is a list of groups, a group is a list of claim ids, and any one
id meets its group. A chunk retrieves the claims it holds: its own claim, or a window's claims.

  groups met at k       the groups with one of their ids among the claims held by the top k chunks
  cases complete at k   the cases with every group met, out of the cases that have a group
  first needed claim    the rank of the first chunk that holds any id of any of the case's groups
  context size at k     the characters of the top k chunks' text, and the distinct claims they hold
  top score             the first result's score, for the cases with no group (the frozen set's decline cases)
                        beside the cases with one. No bar is set.

There is no target. Shares are given with their counts.
"""
import statistics

KS = (5, 10, 20)


class ScoreError(Exception):
    """The inputs to the scorer do not fit together. Nothing is scored."""


def four(values):
    """Minimum, median, mean and maximum."""
    if not values:
        return None
    return {"min": min(values), "median": statistics.median(values),
            "mean": round(statistics.fmean(values), 1), "max": max(values)}


def five(values):
    """Minimum, lower quartile, median, upper quartile and maximum."""
    if not values:
        return None
    if len(values) == 1:
        q1 = q3 = values[0]
    else:
        q1, _, q3 = statistics.quantiles(values, n=4, method="inclusive")
    return {"n": len(values), "min": round(min(values), 6), "q1": round(q1, 6),
            "median": round(statistics.median(values), 6), "q3": round(q3, 6), "max": round(max(values), 6)}


def _met(groups, claims):
    return [any(i in claims for i in g) for g in groups]


def _tally(cases, met_of):
    """Groups met and cases complete over some cases, given each case's list of met-or-not."""
    with_group = [c for c in cases if c["must_cite"]]
    return {"cases": len(with_group), "groups": sum(len(c["must_cite"]) for c in with_group),
            "groups_met": sum(sum(met_of[c["id"]]) for c in with_group),
            "cases_complete": sum(all(met_of[c["id"]]) for c in with_group)}


def _by_kind(cases, met_of, together):
    kinds = []
    for c in cases:
        if c["must_cite"] and c["kind"] not in kinds:
            kinds.append(c["kind"])
    out = {k: _tally([c for c in cases if c["kind"] == k], met_of) for k in kinds}
    for label, members in (together or {}).items():
        if any(k in kinds for k in members):
            out[label] = _tally([c for c in cases if c["kind"] in members], met_of)
    return out


def score_arm(cases, ranked, rows, together=None):
    """The measures for one arm. `ranked` is {case id: [(chunk id, score)]}; `rows` is the arm's chunk rows."""
    from . import chunks
    held = {r["chunk_id"]: chunks.claims_held(r) for r in rows}
    n_chars = {r["chunk_id"]: r["n_chars"] for r in rows}
    if set(ranked) != {c["id"] for c in cases}:
        raise ScoreError("the results are not for exactly these cases")
    if any(cid not in held for hits in ranked.values() for cid, _ in hits):
        raise ScoreError("a result names a chunk that is not in the arm's chunk file")
    out = {"at": {}, "by_kind": {}}
    for k in KS:
        met_of, chars, claims = {}, [], []
        for c in cases:
            top = [cid for cid, _ in ranked[c["id"]][:k]]
            got = {i for cid in top for i in held[cid]}
            met_of[c["id"]] = _met(c["must_cite"], got)
            chars.append(sum(n_chars[cid] for cid in top))
            claims.append(len(got))
        out["at"][k] = dict(_tally(cases, met_of), context_chars=four(chars), context_claims=four(claims))
        out["by_kind"][k] = _by_kind(cases, met_of, together)
    ranks = []
    for c in cases:
        if not c["must_cite"]:
            continue
        needed = {i for g in c["must_cite"] for i in g}
        ranks.append(next((n for n, (cid, _) in enumerate(ranked[c["id"]], 1) if needed & set(held[cid])), None))
    found = [r for r in ranks if r is not None]
    out["first_needed"] = {
        "cases": len(ranks), "at_1": sum(r == 1 for r in found), "within_3": sum(r <= 3 for r in found),
        "within_5": sum(r <= 5 for r in found), "within_10": sum(r <= 10 for r in found),
        "within_20": sum(r <= 20 for r in found), "not_in_20": len(ranks) - len(found),
        "median_of_found": statistics.median(found) if found else None}
    tops = {c["id"]: ranked[c["id"]][0][1] for c in cases if ranked[c["id"]]}
    out["top_score"] = {
        "no_group": five([tops[c["id"]] for c in cases if not c["must_cite"] and c["id"] in tops]),
        "with_group": five([tops[c["id"]] for c in cases if c["must_cite"] and c["id"] in tops]),
        "cases_with_no_result": len(cases) - len(tops)}
    return out


def score_r0(cases, states_found, all_slices, names, r1_rows, together=None):
    """The measures for R0, which has no k. Characters are counted two ways: as the sum of its claims' chunks,
    to compare with the other arms, and as the state files Ask sends, headings included."""
    from . import r0
    n_chars = {r["chunk_id"]: r["n_chars"] for r in r1_rows}
    if set(states_found) != {c["id"] for c in cases}:
        raise ScoreError("the states-found record is not for exactly these cases")
    met_of, claims, chars, sent, branches = {}, [], [], [], {b: 0 for b in r0.BRANCHES}
    for c in cases:
        states = states_found[c["id"]]
        got = r0.retrieve(states, all_slices)
        met_of[c["id"]] = _met(c["must_cite"], set(got))
        claims.append(len(got))
        chars.append(sum(n_chars[i] for i in got))
        sent.append(r0.sent_chars(states, all_slices, names))
        branches[r0.branch(states)] += 1
    return dict(_tally(cases, met_of), branches=branches, context_claims=four(claims), context_chars=four(chars),
                sent_chars=four(sent), by_kind=_by_kind(cases, met_of, together))
