"""What the tests share. Standard library only."""
import unittest

from baseline import ask, where

NEEDS_ASK = unittest.skipUnless(ask.at_hand(), "skipped: Ask's clone is not at hand (no local.json)")


def needs(what):
    """A test that needs a file the public version leaves out. There it skips and says why. In the working
    repository it runs, and a missing file is a failure."""
    return unittest.skipIf(where.PUBLIC, where.skipped(what))


NEEDS_KEY = needs("the test set's key (data/key/)")
NEEDS_HASHES = needs("the record of the questions' word runs (data/key/)")
NEEDS_BARRED = needs("the barred list (data/barred_sha256.json)")
NEEDS_FROZEN = needs("the measurement's results by case (results/frozen/)")
NEEDS_DOWNLOAD = needs("the Databricks download (results/databricks/)")
NEEDS_RECORD = needs("the working record (docs/build-record/)")
NEEDS_SHOWCASE = needs("the showcase paragraph (docs/showcase_paragraph.md)")


def made_up_cases():
    """A tiny key over R1's chunks, for the scorer's tests. The ids are real claims; the cases are made up."""
    return [
        {"id": "PQ-01", "kind": "one", "must_cite": [["AK-DOM"]]},
        {"id": "PQ-02", "kind": "one", "must_cite": [["AL-DOM", "AL-MEET"]]},
        {"id": "PQ-03", "kind": "two", "must_cite": [["AK-DOM"], ["AL-DOM"]]},
        {"id": "PQ-04", "kind": "none", "must_cite": []},
    ]
