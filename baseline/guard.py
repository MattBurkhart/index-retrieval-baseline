"""The scans of what this repository holds: question text, barred names, account identifiers, the frozen set's
case ids, and figures beside Databricks' name.

QUESTION TEXT. No committed file, commit message or upload file may hold a test-set question, or any 8 words
in a row of one. The scan works from data/key/question_hashes.json: SHA-256 hashes of every question's runs of
8 words, with no case ids, so it runs in a clean clone with no access to Ask. Words are runs of letters and
digits, in lower case; anything else separates them.
  - A question shorter than 8 words is hashed whole. So the scan also looks at every shorter run of words.
  - Such a hash can be guessed from a template: a short question made of a common pattern and a state's name
    could be found by trying patterns. That is one reason the hashes are kept private: the public version
    does not hold them, so this scan runs only in the working repository, before the public version is cut.
  - A run of words that the public state files or the chunk files themselves hold is the index's text, not a
    question's: a question may quote a claim's label. Such a run's hash is left out of the record when it is
    built (baseline/key.py), and the record counts how many were left out. The builder fails if that leaves a
    question with no hash at all. This was found at stop 2, when the first scan flagged the public files.
  - A run made only of numbers is never looked up: the builder of the hashes fails if a question has one. That
    lets the scan pass over files of numbers quickly.
A hit is reported by its file and its word position. The words are never printed.

BARRED NAMES. No word in any file may have a SHA-256 that is one of the five in data/barred_sha256.json, Ask's
copy of the index's list. Whole words, case-sensitive, as Ask's ask/barred.py matches them. A hit is reported
by the first 12 characters of the word's hash. The list is kept private too, since the hash of a short name can
be tested against guesses.

ACCOUNT IDENTIFIERS. No workspace address, e-mail address, token or home path, in any file. This scan needs no
private record, so it runs in the public version as well.

CASE IDS. The frozen set's cases are named by id in the working repository's key and results, and nowhere in
the public version. The prefix is built from pieces below, so that no file holds what the scan looks for.

PUBLIC TEXT. Every number that came out of Databricks is kept private, by the owner's rule, unless Databricks
gives written permission. `databricks_figure_hits` finds the passages that name Databricks or Genie and hold a
figure. It is a screen for a slip of the pen: it cannot know where a number came from. So:
  - the README, and in the working repository the showcase paragraph, may hold no such passage at all;
  - in every other Markdown file, each such passage is held to a reading by its hash, with the reason its
    figure is not Databricks' (docs/figures_read.json). A passage that is new or changed fails until it is read
    again.
"""
import hashlib
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HASHES = ROOT / "data" / "key" / "question_hashes.json"
BARRED = ROOT / "data" / "barred_sha256.json"
RUN = 8

_WORD = re.compile(r"[^\W_]+")
_BARRED_WORD = re.compile(r"\b\w+\b")
_HEX64 = re.compile(r"[0-9a-f]{64}")


class GuardError(Exception):
    """A record the scans need is missing or not whole. Nothing passes without it."""


# ---- question text --------------------------------------------------------------------------------------------

def words(text):
    return _WORD.findall(text.casefold())


def _h(run):
    return hashlib.sha256(" ".join(run).encode("utf-8")).hexdigest()


def run_hashes(question, n=RUN):
    """The hashes that stand for one question: each run of n words, or the whole question if it is shorter."""
    w = words(question)
    if not w:
        raise GuardError("a question with no words")
    runs = [w] if len(w) < n else [w[i:i + n] for i in range(len(w) - n + 1)]
    if any(all(x.isdigit() for x in run) for run in runs):
        raise GuardError("a question has a run made only of numbers; the scan's shortcut does not hold")
    return {_h(run) for run in runs}


def load_hashes(path=HASHES):
    try:
        doc = json.loads(Path(path).read_text(encoding="utf-8"))
        hashes = doc["hashes"]
        if doc["run"] != RUN or not hashes or hashes != sorted(set(hashes)) or doc["count"] != len(hashes) \
                or not all(isinstance(h, str) and _HEX64.fullmatch(h) for h in hashes):
            raise ValueError
    except (OSError, ValueError, KeyError, TypeError):
        raise GuardError("the question hashes can't be read as the record they should be") from None
    return frozenset(hashes)


def _matches(text, hashes, n=RUN):
    w = words(text)
    digit = [x.isdigit() for x in w]
    for i in range(len(w)):
        all_digits = True
        for length in range(1, min(n, len(w) - i) + 1):
            all_digits = all_digits and digit[i + length - 1]
            if not all_digits:
                h = _h(w[i:i + length])
                if h in hashes:
                    yield i, length, h


def question_hits(text, hashes, n=RUN):
    """[(word position, run length)] of every run in a text whose hash is a question's. Never the words."""
    return [(i, length) for i, length, _ in _matches(text, hashes, n)]


def hashes_found(text, hashes, n=RUN):
    """The hashes, out of `hashes`, of runs that a text holds."""
    return {h for _, _, h in _matches(text, hashes, n)}


# ---- barred names ---------------------------------------------------------------------------------------------

def load_barred(path=BARRED):
    try:
        doc = json.loads(Path(path).read_text(encoding="utf-8"))
        hashes = doc["sha256"]
        ok = (hashes and hashes == sorted(set(hashes)) and doc["count"] == len(hashes)
              and all(_HEX64.fullmatch(h) for h in hashes)
              and doc["list_sha256"] == hashlib.sha256("\n".join(hashes).encode()).hexdigest())
    except (OSError, ValueError, KeyError, TypeError):
        ok = False
    if not ok:
        raise GuardError("the barred list can't be read as the record it should be")
    return frozenset(hashes)


def barred_hits(text, hashes):
    """The barred words in a text, each as the first 12 characters of its hash, sorted. Never the word."""
    return sorted({h[:12] for h in (hashlib.sha256(w.encode("utf-8")).hexdigest()
                                    for w in set(_BARRED_WORD.findall(text))) if h in hashes})


# ---- account identifiers --------------------------------------------------------------------------------------

IDENTIFIERS = {
    "a workspace address": re.compile(
        r"\b[\w-]+\.(?:cloud\.databricks\.com|azuredatabricks\.net|gcp\.databricks\.com|databricksapps\.com)\b"),
    "an e-mail address": re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b"),
    "a token": re.compile(r"\b(?:dapi[0-9a-f]{32}|hf_[A-Za-z0-9]{30,}|gh[pousr]_[A-Za-z0-9]{30,}"
                          r"|github_pat_[A-Za-z0-9_]{30,}|sk-[A-Za-z0-9_-]{30,})"),
    # Not a web address's path: the text before it must not run on from a host or a folder.
    "a home path": re.compile(r"(?<![\w.:/-])(?:/Users/|/home/|[A-Za-z]:\\Users\\)[A-Za-z0-9._-]+"),
}


def identifier_hits(text):
    """The kinds of account identifier a text holds, sorted. Never the identifier."""
    return sorted(kind for kind, pattern in IDENTIFIERS.items() if pattern.search(text))


def scan_identifiers(root=ROOT):
    """["file: kind"] for every file that holds an account identifier. It needs no private record."""
    root = Path(root)
    return [f"{p.relative_to(root)}: {kind}" for p in files_to_scan(root) for kind in identifier_hits(read_text(p))]


# ---- the frozen set's case ids ---------------------------------------------------------------------------------

CASE_PREFIX = "A" + "Q-"                    # built from pieces: no file holds what the scan looks for
_CASE_ID = re.compile(r"(?<![A-Za-z])" + re.escape(CASE_PREFIX) + r"\d")


def case_ids(n):
    """The frozen set's n case ids, in order."""
    return [f"{CASE_PREFIX}{i:02d}" for i in range(1, n + 1)]


def case_id_hits(text):
    """How many times a text names a case of the frozen set: the prefix with a number after it."""
    return len(_CASE_ID.findall(text))


# ---- public text ----------------------------------------------------------------------------------------------

FIGURES_READ = ROOT / "docs" / "figures_read.json"
REASONS = {
    "step": "a cell's or a step's number, or the notebook's own setting",
    "section": "the number of a section or an item, in this repository's documents or in a page they cite",
    "count": "this repository's own count: of claims, chunks, questions, columns or files, or a file's size",
    "page": "a figure or a name a public page gives, or the time the page was read, set down with the page",
}
_FENCE = re.compile(r"^```.*?^```[^\n]*$", re.M | re.S)
_NOT_A_FIGURE = re.compile(
    r"`[^`\n]*`"                                                # a file's or a command's name
    r"|\b[A-Z]-[A-Z]{4}-\d+\b"                                  # the id of one of the working records
    r"|\b\d{1,2} (?:January|February|March|April|May|June|July|August|September|October|November|December) \d{4}\b"
    r"|^\s*\d+\. ", re.M)                                       # a numbered step's own number
_BLOCK_START = re.compile(r"^\s*(?:[-*] |\| |\d+\. |#+ )")


def blocks(text):
    """A Markdown text's passages: paragraphs, and each list item, table row and heading by itself. Fenced code
    is left out."""
    out, current = [], []
    for line in _FENCE.sub("", text).splitlines():
        if not line.strip() or _BLOCK_START.match(line):
            if current:
                out.append("\n".join(current))
            current = []
        if line.strip():
            current.append(line)
    if current:
        out.append("\n".join(current))
    return out


def databricks_figure_hits(text):
    """The 1-based positions of the passages that name Databricks or Genie and hold a figure. A file's name, a
    working record's id and a date are not figures."""
    return [n for n, block in enumerate(blocks(text), 1)
            if re.search(r"databricks|genie", block, re.I) and re.search(r"\d", _NOT_A_FIGURE.sub("", block))]


def figure_passages(text):
    """[(SHA-256 of the passage, the line it starts on, its first words)] for each passage that names Databricks
    or Genie and holds a figure."""
    all_blocks, out, at = blocks(text), [], 0
    lines = text.splitlines()
    for n in databricks_figure_hits(text):
        block = all_blocks[n - 1]
        first = block.splitlines()[0]
        at = next(i for i in range(at, len(lines)) if lines[i] == first)
        out.append((hashlib.sha256(block.encode("utf-8")).hexdigest(), at + 1, " ".join(block.split())[:60]))
    return out


def load_figures_read(path=FIGURES_READ):
    """{SHA-256 of a passage: its reasons}, after the record is checked. It fails closed."""
    try:
        doc = json.loads(Path(path).read_text(encoding="utf-8"))
        rows = doc["passages"]
        read = {r["sha256"]: tuple(r["reasons"]) for r in rows}
        if doc["reasons"] != REASONS or doc["count"] != len(rows) or len(read) != len(rows) \
                or not all(_HEX64.fullmatch(h) and reasons and set(reasons) <= set(REASONS)
                           for h, reasons in read.items()):
            raise ValueError
    except (OSError, ValueError, KeyError, TypeError):
        raise GuardError("the record of the figures read can't be read as the record it should be") from None
    return read


def unread_figures(texts, read):
    """(["file, line n: not read"], [hashes in the record that no file holds]) for {file name: Markdown text}."""
    new, seen = [], set()
    for name, text in sorted(texts.items()):
        for digest, line, _ in figure_passages(text):
            seen.add(digest)
            if digest not in read:
                new.append(f"{name}, line {line}: a passage that names Databricks or Genie holds a figure "
                           f"nobody has read")
    return new, sorted(set(read) - seen)


SKIP_DIRS = {".git", ".venv", "private", "models", "__pycache__", "build_public"}


def files_to_scan(root=ROOT):
    """Every file git tracks or would track, and every file in upload/, which is built to leave this Mac.
    Without git, every file outside the folders that are never committed."""
    root = Path(root)
    try:
        r = subprocess.run(["git", "-C", str(root), "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
                           capture_output=True, check=True)
        found = {root / name for name in r.stdout.decode("utf-8").split("\0") if name}
    except (OSError, subprocess.CalledProcessError):
        found = {p for p in root.rglob("*") if not SKIP_DIRS & set(p.relative_to(root).parts)}
    found |= set((root / "upload").rglob("*"))
    return sorted(p for p in found if p.is_file())


def commit_messages(root=ROOT):
    """Every commit message in the repository, joined; empty without git."""
    try:
        r = subprocess.run(["git", "-C", str(root), "log", "--all", "--format=%B"], capture_output=True, check=True)
        return r.stdout.decode("utf-8", errors="replace")
    except (OSError, subprocess.CalledProcessError):
        return ""


def read_text(path):
    return Path(path).read_bytes().decode("utf-8", errors="replace")


def scan(root=ROOT, hashes=None, barred=None):
    """{"questions": [...], "barred": [...], "identifiers": [...], "files": n}: each finding names a file and
    says what kind of thing was found, never the thing."""
    hashes = load_hashes() if hashes is None else hashes
    barred = load_barred() if barred is None else barred
    out = {"questions": [], "barred": [], "identifiers": [], "files": 0}
    texts = [(str(p.relative_to(root)), read_text(p)) for p in files_to_scan(root)]
    out["files"] = len(texts)
    texts.append(("(commit messages)", commit_messages(root)))
    for name, text in texts:
        for position, length in question_hits(text, hashes):
            out["questions"].append(f"{name}: a run of {length} words at word {position} is a test-set question's")
        for h in barred_hits(text, barred):
            out["barred"].append(f"{name}: a barred word, hash {h}")
        if name != "(commit messages)":
            for kind in identifier_hits(text):
                out["identifiers"].append(f"{name}: {kind}")
    return out
