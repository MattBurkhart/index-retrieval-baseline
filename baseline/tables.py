"""The tables, as Markdown, built from the scorer's output and nothing else. Every share is given with its count."""
from . import r0, score


def _share(n, of):
    return f"{n} of {of}" + (f" ({100 * n / of:.0f}%)" if of else "")


def _four(d):
    return "none" if d is None else f"{d['min']:,} / {d['median']:,.0f} / {d['mean']:,.0f} / {d['max']:,}"


def _five(d):
    if d is None:
        return "none | | | | |"
    return f"{d['n']} | {d['min']:.4f} | {d['q1']:.4f} | {d['median']:.4f} | {d['q3']:.4f} | {d['max']:.4f}"


def render(title, note, cases, scored):
    """One Markdown document. `scored` is {arm: the scorer's output}; "R0", if there, has no k."""
    arms = [a for a in scored if a != "R0"]
    kinds = {}
    for c in cases:
        kinds[c["kind"]] = kinds.get(c["kind"], 0) + 1
    with_group = sum(1 for c in cases if c["must_cite"])
    out = [f"# {title}", "", note, "",
           f"{len(cases)} cases: " + ", ".join(f"{n} `{k}`" for k, n in kinds.items()) + ". "
           f"{with_group} of them have a group, {sum(len(c['must_cite']) for c in cases)} groups in all.", ""]

    out += ["## Groups met and cases complete", "",
            "| Arm | k | Groups met | Cases complete |", "|---|---|---|---|"]
    if "R0" in scored:
        s = scored["R0"]
        out.append(f"| R0 | all it retrieves | {_share(s['groups_met'], s['groups'])} | "
                   f"{_share(s['cases_complete'], s['cases'])} |")
    for arm in arms:
        for k in score.KS:
            s = scored[arm]["at"][k]
            out.append(f"| {arm} | {k} | {_share(s['groups_met'], s['groups'])} | "
                       f"{_share(s['cases_complete'], s['cases'])} |")

    out += ["", "## Rank of the first needed claim", "",
            "| Arm | At 1 | Within 3 | Within 5 | Within 10 | Within 20 | Not in 20 | Median of those found |",
            "|---|---|---|---|---|---|---|---|"]
    for arm in arms:
        f = scored[arm]["first_needed"]
        median = "none" if f["median_of_found"] is None else f"{f['median_of_found']:g}"
        out.append(f"| {arm} | {f['at_1']} | {f['within_3']} | {f['within_5']} | {f['within_10']} | "
                   f"{f['within_20']} | {f['not_in_20']} | {median} |")
    if arms:
        out.append(f"\nOut of {scored[arms[0]]['first_needed']['cases']} cases with a group.")

    out += ["", "## Context size", "", "Each cell is minimum / median / mean / maximum, over all the cases.", "",
            "| Arm | k | Characters | Distinct claims |", "|---|---|---|---|"]
    if "R0" in scored:
        s = scored["R0"]
        out.append(f"| R0 | all it retrieves | {_four(s['context_chars'])} | {_four(s['context_claims'])} |")
        out.append(f"| R0, as Ask sends it | all it retrieves | {_four(s['sent_chars'])} | |")
    for arm in arms:
        for k in score.KS:
            s = scored[arm]["at"][k]
            out.append(f"| {arm} | {k} | {_four(s['context_chars'])} | {_four(s['context_claims'])} |")
    if "R0" in scored:
        b = scored["R0"]["branches"]
        out += ["", "R0's first row counts its claims as the other arms' chunks do, state line included. Its "
                "second row counts the state files as Ask lays them out, headings included, without the "
                "instructions and the legend.", "",
                "R0 by branch: " + "; ".join(f"{name}, {b[name]} case{'' if b[name] == 1 else 's'}"
                                             for name in r0.BRANCHES) + ". "
                "With no state found, or more than two, R0 retrieves nothing."]

    out += ["", "## By kind", "", "| Kind | Arm | k | Groups met | Cases complete |", "|---|---|---|---|---|"]
    kind_names = list(scored["R0"]["by_kind"]) if "R0" in scored else (
        list(scored[arms[0]]["by_kind"][score.KS[0]]) if arms else [])
    for kind in kind_names:
        if "R0" in scored:
            s = scored["R0"]["by_kind"][kind]
            out.append(f"| `{kind}` | R0 | all | {_share(s['groups_met'], s['groups'])} | "
                       f"{_share(s['cases_complete'], s['cases'])} |")
        for arm in arms:
            for k in score.KS:
                s = scored[arm]["by_kind"][k][kind]
                out.append(f"| `{kind}` | {arm} | {k} | {_share(s['groups_met'], s['groups'])} | "
                           f"{_share(s['cases_complete'], s['cases'])} |")

    out += ["", "## The top result's score", "",
            "The first result's score, for the cases with no group beside the cases with one. No bar is set.", "",
            "| Arm | Cases | n | Minimum | Lower quartile | Median | Upper quartile | Maximum |",
            "|---|---|---|---|---|---|---|---|"]
    for arm in arms:
        t = scored[arm]["top_score"]
        out.append(f"| {arm} | no group | {_five(t['no_group'])} |")
        out.append(f"| {arm} | with a group | {_five(t['with_group'])} |")
        if t["cases_with_no_result"]:
            out.append(f"| {arm} | no result at all | {t['cases_with_no_result']} | | | | | |")
    return "\n".join(out) + "\n"
