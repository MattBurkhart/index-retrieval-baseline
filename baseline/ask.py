"""Ask's files, read from the owner's clone with `git show <commit>:<path>` and in no other way.

The clone's path and the pinned commit are in local.json, which is not tracked. Nothing in the clone is checked
out, pulled, fetched or changed. Every file's SHA-256 is checked before the file is used, and a mismatch stops
the work. A clean clone of this repository has no local.json: `at_hand()` is then False, and whatever needs
Ask's files says it was skipped.

One of Ask's files is also here as a copy: its state finder, in baseline/vendor/ask_states.py. Where the clone
is not at hand, as in the public version, `states_module()` runs the copy, after checking its SHA-256. The test
set is never copied: it is read from the clone or not at all.

Nothing here prints, logs or returns for printing the text of a question. An error names a path, never content.
"""
import ast
import hashlib
import io
import json
import subprocess
import tokenize
import types
from pathlib import Path

from . import guard

ROOT = Path(__file__).resolve().parent.parent
LOCAL = ROOT / "local.json"
COMMIT = "ecaba9e8aac9ca92a8665989e550b73e83098865"

# Each file's SHA-256 at that commit, as Ask's own SHA256SUMS.txt records it (stop 1, section 2).
PINNED = {
    "data/test_set_v3.json": "18f055d80392573c8d3f6c753ac1bdc3f3939590ab845778b4618117811fadbc",
    "data/test_set_v3_amendments.json": "da23af7f875330dc5abf00767398e99f9dddb4d5ae4d6477a71eb6fc3efde9c8",
    "ask/states.py": "4cc801fb5c6a87e883cf0345f4d82861fdba5c7d0265c45c9cc4f11c9e3b5660",
    "ask/prompt.py": "a57b17bbc06815a2389842d5fbe27e103e9c47ee17128ac3cc3b8fe6887b21ad",
    "data/barred_sha256.json": "f649b0d32505c9a686ec70a8a6402dfe70b5ee53a68a6c44b55000026d1bc48b",
    "data/slices/SOURCE.json": "4f1183d7bc3e2399881277c3c4ee99d49c5a5768013832ac8f830c44403ffe57",
}


# The copy of ask/states.py, and its own SHA-256. The copy differs from the original in the wording of two
# docstrings and three comments, so it can't have the original's hash; `same_code` shows what it does share.
COPY = Path(__file__).resolve().parent / "vendor" / "ask_states.py"
COPY_SHA256 = "b755d496a844735955cf4464f4ff7cfb4c77933e16fa52e7b310a1000af819e5"


class AskError(Exception):
    """A file of Ask's can't be read, or is not the pinned file."""


def at_hand():
    """Whether local.json names a clone that holds the pinned commit."""
    try:
        local = json.loads(LOCAL.read_text(encoding="utf-8"))
        if local["ask_commit"] != COMMIT:
            return False
        r = subprocess.run(["git", "-C", local["ask_clone"], "cat-file", "-e", COMMIT + "^{commit}"],
                           capture_output=True)
        return r.returncode == 0
    except (OSError, ValueError, KeyError):
        return False


def show(path, pinned=PINNED):
    """The bytes of one pinned file at the pinned commit, after its hash is checked."""
    if path not in pinned:
        raise AskError(f"{path} is not a pinned file")
    local = json.loads(LOCAL.read_text(encoding="utf-8"))
    r = subprocess.run(["git", "-C", local["ask_clone"], "show", f"{COMMIT}:{path}"], capture_output=True)
    if r.returncode != 0:
        raise AskError(f"{path} can't be read at the pinned commit")
    if hashlib.sha256(r.stdout).hexdigest() != pinned[path]:
        raise AskError(f"{path} doesn't have its pinned SHA-256")
    return r.stdout


def _run(source, name):
    module = types.ModuleType("ask_states")
    exec(compile(source, name, "exec"), module.__dict__)
    return module


def original_states(pinned=PINNED):
    """Ask's ask/states.py, run from the bytes `git show` gives. Ask's own function, not a copy. Needs the clone."""
    return _run(show("ask/states.py", pinned).decode("utf-8"), "ask/states.py")


def copied_states(path=COPY, sha256=COPY_SHA256):
    """The copy of ask/states.py, run after its SHA-256 is checked. It needs nothing but this repository."""
    try:
        data = Path(path).read_bytes()
    except OSError:
        raise AskError("the copy of Ask's state finder can't be read") from None
    if hashlib.sha256(data).hexdigest() != sha256:
        raise AskError("the copy of Ask's state finder doesn't have its recorded SHA-256")
    return _run(data.decode("utf-8"), "baseline/vendor/ask_states.py")


def states_module(pinned=PINNED):
    """Ask's state finder: `states_in`, `scope`, `MAX_STATES`, `NAMES`. The file imports only `re`.
    With the owner's clone at hand it is Ask's own file. Without it, it is the copy."""
    return original_states(pinned) if at_hand() else copied_states()


def code_tokens(source):
    """A Python source's tokens without its comments, its docstrings and its blank lines: what the file does,
    apart from what it says about itself."""
    tree = ast.parse(source)
    doc_lines = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.ClassDef, ast.AsyncFunctionDef)) and node.body:
            first = node.body[0]
            if isinstance(first, ast.Expr) and isinstance(getattr(first.value, "value", None), str):
                doc_lines.update(range(first.lineno, first.end_lineno + 1))
    out = []
    for tok in tokenize.generate_tokens(io.StringIO(source).readline):
        if tok.type in (tokenize.COMMENT, tokenize.NL) or tok.start[0] in doc_lines:
            continue
        out.append((tokenize.tok_name[tok.type], tok.string))
    return out


def same_code(original, copy):
    """Whether two sources are the same code: the same tokens once comments and docstrings are taken out."""
    return code_tokens(original) == code_tokens(copy)


def claim_layout(state_name):
    """Ask's own `claim_text` and `state_text`, taken out of ask/prompt.py by name. The rest of that file needs
    Ask's other modules and is not run. `state_name` stands in for Ask's `render.state_name`."""
    tree = ast.parse(show("ask/prompt.py").decode("utf-8"))
    wanted = {"_HEAD_KEYS", "_strip_sources", "_field", "claim_text", "state_text"}
    body = [n for n in tree.body
            if (isinstance(n, ast.FunctionDef) and n.name in wanted)
            or (isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id in wanted for t in n.targets))]
    names = {"json": json, "render": types.SimpleNamespace(state_name=state_name)}
    exec(compile(ast.Module(body=body, type_ignores=[]), "ask/prompt.py", "exec"), names)
    return names["claim_text"], names["state_text"]


def test_set():
    """The frozen set's cases, in memory only. The caller must never print a case's text fields."""
    doc = json.loads(show("data/test_set_v3.json"))
    cases = doc["cases"] if isinstance(doc, dict) else doc
    if len(cases) != 75 or [c["id"] for c in cases] != guard.case_ids(75):
        raise AskError("the test set is not the 75 cases it should be, numbered in order")
    return cases
