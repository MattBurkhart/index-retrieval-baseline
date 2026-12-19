"""The check's fixtures, run before any model is called.

Each fixture is one reason of Ask's check, with two sentences written here from public claims:

  fails    a sentence that the check drops for that reason and for no other;
  passes   its nearest twin, which the check lets through.

fixtures.json holds them. expected.json holds what Ask's own files make of each sentence, reasons and detail,
and was written on the Mac with Ask's files at hand. `run` gives the same for the copies here, and `problems`
compares the two: so wherever this folder is unpacked, one call shows that the check it holds gives Ask's
results.

No fixture comes from Ask's repository, and none from its test set. The barred fixture uses a made-up word,
hashed when the fixture runs, and no barred name or hash is in either file.
"""
import hashlib
import json
from pathlib import Path

from . import adapter
from . import ask as ask_copies

HERE = Path(__file__).resolve().parent
FIXTURES, EXPECTED = HERE / "fixtures.json", HERE / "expected.json"


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _modules(ask):
    """The check, the retrieval and the wordings of an `ask` package: the copies here unless another is given."""
    if ask is None:
        from .ask import checks, retrieve, wording
        return checks, retrieve, wording
    return ask.checks, ask.retrieve, ask.wording


def run(fixtures, slices_dir, ask=None):
    """{fixture id: {"fails": {reason: detail}, "passes": {reason: detail}}} from the `ask` package given, or
    from the copies here. The detail is as the check gives it, made plain for JSON."""
    checks, retrieve, wording = _modules(ask)
    wordings = wording.load((Path(ask.__file__).resolve().parent if ask else Path(ask_copies.__file__).parent)
                            / "wordings.json")
    out = {}
    for f in fixtures["fixtures"]:
        if f["retrieved"] is None:
            slices = retrieve.retrieve(f["states"], slices_dir)
        else:
            slices = adapter.cut(f["states"], [(cid, 0.0) for cid in f["retrieved"]], slices_dir).slices
        barred = frozenset(hashlib.sha256(w.encode("utf-8")).hexdigest() for w in f["barred_words"])
        ctx = checks.Context(slices, f["visitor_states"], barred, wordings)
        out[f["id"]] = {
            which: json.loads(json.dumps(checks.check_sentence(f[which], f["position"][which], ctx,
                                                               checks.LIVE_ONLY)))
            for which in ("fails", "passes")}
    return out


def problems(slices_dir, fixtures=None, expected=None, ask=None):
    """What is wrong; an empty list if every fixture gives the expected result, each failing sentence fails for
    its own reason alone, and each twin passes."""
    fixtures = load(FIXTURES) if fixtures is None else fixtures
    expected = load(EXPECTED) if expected is None else expected
    got, out = run(fixtures, slices_dir, ask), []
    if set(got) != set(expected["results"]):
        out.append("the fixtures and the expected results don't name the same fixtures")
    for f in fixtures["fixtures"]:
        mine = got[f["id"]]
        if list(mine["fails"]) != [f["reason"]]:
            out.append(f"{f['id']}: the failing sentence doesn't fail for {f['reason']} alone")
        if mine["passes"]:
            out.append(f"{f['id']}: the twin doesn't pass")
        if mine != expected["results"].get(f["id"]):
            out.append(f"{f['id']}: not the expected result")
    return out
