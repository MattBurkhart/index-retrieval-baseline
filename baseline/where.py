"""Which version of this repository the code is running in: the working one, or the public version cut from it.

The public version is built from the working repository by an allow-list. It leaves out everything made from
Ask's test set, every number that came out of Databricks, and the working records. A file named below marks it,
and only the export tool writes that file. Where the marker is, a check that needs a file the public version
doesn't hold says it was skipped, and why. Where it isn't, a missing file is a failure, as it always was.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MARKER = "PUBLIC_VERSION.json"
PUBLIC = (ROOT / MARKER).is_file()

# What the working repository holds and the public version never does.
PRIVATE = ("data/key", "results/frozen", "results/databricks", "results/databricks_computed",
           "results/databricks_rag", "results/databricks_rag_computed",
           "docs/build-record", "docs/showcase_paragraph.md", "data/barred_sha256.json", "CLAUDE.md")

# The public README: at the top of the public version, and in the overlay folder of the working repository.
README = ROOT / "README.md" if PUBLIC else ROOT / "public" / "overlay" / "README.md"


def skipped(what):
    """The line a check prints, or a test gives as its reason, when it can't run in the public version."""
    return f"skipped: {what} is not in the public version"


def is_private(name):
    """Whether a path, given from the repository's top with forward slashes, is one the public version leaves out."""
    return any(name == p or name.startswith(p + "/") for p in PRIVATE)


def problems(root=ROOT):
    """What is wrong with where the marker is. The marker and the private files never sit together: with the
    marker, none of them may be there; without it, all of them must be."""
    root = Path(root)
    held = [p for p in PRIVATE if (root / p).exists()]
    if (root / MARKER).is_file():
        return [f"{p} is in a folder marked as the public version" for p in held]
    return [f"{p} is missing, and nothing marks this as the public version" for p in PRIVATE if p not in held]
