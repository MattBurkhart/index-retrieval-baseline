"""A shown answer as plain text, for a person to read in the notebook.

It prints what Ask's renderer built, and nothing the model wrote that the check withheld:

  - an answer: the scope line if there is one, the two-state preface, then each sentence that passed, with each
    cited claim's tier, its place on the state's page and its sources, all from the state file; then the advice
    line, the data's date, the state pages and the legal line;
  - a decline, or the fixed "can't answer" text: the fixed text, the scope line after it, the state pages, and
    the legal line.

One line is this notebook's own and not Ask's: the count of sentences withheld. Ask's page gives a count too,
in its own words, and names no check; neither does this.
"""
from .ask import render

RULE = "-" * 78


def withheld_line(n):
    return f"[{n} sentence{'' if n == 1 else 's'} the model wrote {'was' if n == 1 else 'were'} withheld by the checks.]"


def _claim(view, words):
    tier = f"{view['tier']['letter']}, {view['tier']['word']}" if view["tier"] else "no tier"
    out = [f"    [{tier}] {view['anchor']}"]
    out += [f"        {render.source_line(s, words)}" for s in view["sources"]]
    return out


def text(result, texts):
    """The shown answer of one result (pipeline.answer), as lines of plain text joined by newlines."""
    shown, words, out = result["shown"], texts["index_page"], []
    if shown["outcome"] == "answered":
        if shown["scope_line"]:
            out += [shown["scope_line"], ""]
        if shown["preface"]:
            out += [shown["preface"], ""]
        for sentence in shown["sentences"]:
            out.append(sentence["text"])
            for view in sentence["claims"]:
                out += _claim(view, words)
            out.append("")
        if shown["advice_line"]:
            out += [shown["advice_line"], ""]
        if result["withheld"]:
            out += [withheld_line(result["withheld"]), ""]
        out.append(f"The index's data as of {shown['data_date']}.")
    else:
        out.append(shown["text"])
        if shown["link"]:
            out.append(f"    {shown['link']['words']}: {shown['link']['url']}")
        if shown["scope_line"]:
            out += ["", shown["scope_line"]]
        if result["withheld"]:
            out += ["", withheld_line(result["withheld"])]
    pages = [f"{p['name']}'s page: {p['url']}" for p in shown["state_pages"] if p.get("url")]
    if pages:
        out += [""] + pages
    out += ["", shown["legal_line"]]
    return "\n".join(out)


def card(qid, question, result, texts):
    """One question and its shown answer, between two rules."""
    return "\n".join([RULE, f"{qid}  {question}", RULE, text(result, texts), ""])
