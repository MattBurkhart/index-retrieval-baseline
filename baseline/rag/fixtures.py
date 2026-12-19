"""The check's fixtures, and what Ask's own files make of them.

The fixtures are written here, from the public claims at the refreshed pin, one to each reason of Ask's check
and one more for each of two reasons that can fail in two ways. None comes from Ask's repository, and none from
its test set. Each has a sentence that fails for its reason alone, and its nearest twin that passes
(baseline/rag/answering/selftest.py).

    python3 -m baseline.rag.fixtures build     write fixtures.json and expected.json; needs Ask's clone
    python3 -m baseline.rag.fixtures check     the two files are what this module gives; with Ask's clone at
                                               hand, the expected results are made again from Ask's own files

expected.json is made by running Ask's ORIGINAL modules, read from the clone at the pinned commit, and never the
copies. So a copy that gives the expected results gives Ask's results.
"""
import json
import sys

from . import SLICES, vendor
from .answering import selftest

_FORM = "Vermont law allows a captive to be formed in the state"
_LONG = (_FORM + ", and the index records it" * 20)[:400] + "."          # 401 characters


def _one(fid, reason, fails, passes, states=("VT",), retrieved=None, barred_words=(), position=(0, 0)):
    return {"id": fid, "reason": reason, "states": list(states), "visitor_states": list(states),
            "retrieved": retrieved, "barred_words": list(barred_words),
            "position": {"fails": position[0], "passes": position[1]},
            "fails": {"text": fails[0], "claims": list(fails[1])},
            "passes": {"text": passes[0], "claims": list(passes[1])}}


FIXTURES = [
    _one("no_claim", "no_claim", (_FORM + ".", []), (_FORM + ".", ["VT-DOM"])),
    _one("unknown_claim", "unknown_claim", (_FORM + ".", ["VT-DOM", "VT-NOSUCH"]), (_FORM + ".", ["VT-DOM"])),
    _one("claim_not_retrieved", "unknown_claim",
         ("In Vermont the tax reaches only insurers not licensed in the state.", ["VT-HOME"]),
         ("In Vermont the tax reaches only insurers not licensed in the state.", ["VT-REACH"]),
         retrieved=["VT-DOM", "VT-REACH"]),
    _one("address", "address",
         (_FORM + ", as legislature.vermont.gov shows.", ["VT-DOM"]),
         (_FORM + ", as its statute shows.", ["VT-DOM"])),
    _one("figure", "figure",
         ("Vermont taxes premium on a fronted policy at 3%.", ["VT-FRONTED"]),
         ("Vermont taxes premium on a fronted policy at 2%.", ["VT-FRONTED"])),
    _one("not_settled", "not_settled",
         ("Virginia's tax on a direct purchase is unclear.", ["VA-DIRECTRATE"]),
         ("Virginia's tax on a direct purchase is not settled.", ["VA-DIRECTRATE"]), states=("VA",)),
    _one("two_states", "two_states",
         ("A statute sets the tax on premium under a fronted policy.", ["NH-FRONTED", "VT-FRONTED"]),
         ("A statute sets the tax on premium under a fronted policy.", ["VT-FRONTED"]), states=("NH", "VT")),
    _one("unnamed_state", "unnamed_state",
         (_FORM + ", and Texas has a law of its own.", ["VT-DOM"]),
         (_FORM + ", under a law of its own.", ["VT-DOM"])),
    _one("comparing", "comparing",
         ("New Hampshire's tax on a fronted policy is lower than Vermont's.", ["NH-FRONTED"]),
         ("New Hampshire's tax on a fronted policy is set by statute, and so is Vermont's.", ["NH-FRONTED"]),
         states=("NH", "VT")),
    _one("barred", "barred",
         (_FORM + ", as Quellmoor notes.", ["VT-DOM"]),
         (_FORM + ", as Quellmoot notes.", ["VT-DOM"]), barred_words=("Quellmoor",)),
    _one("label", "label", (_FORM + " (VT-DOM).", ["VT-DOM"]), (_FORM + ".", ["VT-DOM"])),
    _one("length_of_a_sentence", "length", (_LONG, ["VT-DOM"]), (_LONG[:399] + ".", ["VT-DOM"])),
    _one("length_of_an_answer", "length", (_FORM + ".", ["VT-DOM"]), (_FORM + ".", ["VT-DOM"]), position=(10, 9)),
    _one("reach_subject", "reach_subject",
         ("In Vermont the exemption reaches no insurer licensed in the state.", ["VT-REACH"]),
         ("In Vermont the tax reaches only insurers not licensed in the state.", ["VT-REACH"])),
]


def _json(doc):
    return (json.dumps(doc, indent=1, ensure_ascii=False) + "\n").encode("utf-8")


def fixtures():
    return {"what": "Fixtures for Ask's sentence check, written in this repository from the index's public "
                    "claims: for each reason, a sentence that fails for that reason alone and its nearest twin "
                    "that passes. None is from Ask's repository or its test set. The barred fixture's word is "
                    "made up.",
            "count": len(FIXTURES), "fixtures": FIXTURES}


def expected(clone):
    """What Ask's own files, read from a clone at the pinned commit, make of each fixture."""
    return {"what": "What Ask's own modules make of each fixture's two sentences, at the commit named: every "
                    "reason, with its detail. Made from Ask's files, not from the copies.",
            "ask_commit": vendor.COMMIT,
            "results": selftest.run(fixtures(), SLICES, vendor.original_package(clone))}


def problems(clone=None):
    out = []
    try:
        if selftest.FIXTURES.read_bytes() != _json(fixtures()):
            out.append("fixtures.json is not what the builder gives")
        held = selftest.load(selftest.EXPECTED)
    except (OSError, ValueError):
        return ["fixtures.json or expected.json can't be read"]
    if clone is not None and held != expected(clone):
        out.append("expected.json is not what Ask's own files give")
    return out + selftest.problems(SLICES)


def main(argv):
    clone = vendor.clone_at_hand()
    if argv[1:] == ["build"]:
        if clone is None:
            print("refused: the expected results are made from Ask's own files, and its clone is not at hand")
            return 1
        selftest.FIXTURES.write_bytes(_json(fixtures()))
        selftest.EXPECTED.write_bytes(_json(expected(clone)))
        bad = selftest.problems(SLICES)
        print("\n".join(bad) if bad else f"{len(FIXTURES)} fixtures written, each with Ask's result")
        return 1 if bad else 0
    if argv[1:] == ["check"]:
        bad = problems(clone)
        print("\n".join(bad) if bad else "the fixtures give Ask's results"
              + ("" if clone else "; Ask's clone is not at hand, so they were not made again from its files"))
        return 1 if bad else 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
