"""The copies of Ask's prompt and check, made from Ask's own files by file and hash.

The answering notebook holds a drafted answer to Ask's check. So the check has to be Ask's, and it has to run
where the notebook runs, with no clone of Ask at hand. This module makes the copies, into
baseline/rag/answering/, and says what each one is:

  ask/<name>.py           ten of Ask's modules. The code is Ask's, token for token. Only comments and docstrings
                          are reworded, where the original cites Ask's working records by their ids or speaks of
                          its test set. Each copy starts with a header that names its original and its hash.
  ask/states.py           the copy of Ask's state finder this repository already holds, byte for byte
                          (baseline/vendor/ask_states.py).
  ask/wordings.json       Ask's wordings, without the one line that names the test set's file (an owner's ruling).
  ask/texts.json          Ask's fixed texts, without the notes that cite the rulings.
  prompts/answer_v3.md    Ask's live instructions, byte for byte.
  prompts/answer_retrieved_v1.md
                          the same instructions with three passages changed, for a model that is given retrieved
                          claims and not whole state files. The three are INSTRUCTION_CHANGES, and nothing else
                          differs: a test holds the two files to that.

Ask's files are read at the commit this repository pins (baseline/ask.py), with
`git --no-optional-locks show <commit>:<path>`, and only the files named in READABLE: `show` refuses any other
path before git runs, so it can never be asked for the test set. Each file's SHA-256 is checked before it is used.

Never edit a copy. A change to Ask's file is made in Ask; the pin moves; and the copies are made again:

    python3 -m baseline.rag.vendor make <a clone of Ask>    write the copies, and print each one's SHA-256
    python3 -m baseline.rag.vendor check                    each copy has its recorded SHA-256; with Ask's clone
                                                            at hand, each is also what `make` gives
"""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

from .. import ask

ROOT = Path(__file__).resolve().parent.parent.parent
PACKAGE = Path(__file__).resolve().parent / "answering"
COMMIT = ask.COMMIT

# Ask's files at that commit, each with its SHA-256 (the plan's section 5.1, from Ask's own SHA256SUMS.txt).
ORIGINALS = {
    "ask/barred.py": "2c662f4b1742d53a0794f95401dae0de27dbc131492df55da019322a2a7b44be",
    "ask/checks.py": "133d9b2651c0d7523586e4daba580d56fdb01af73463e21a93e398d7b208c16c",
    "ask/contract.py": "575f31363b4fb19f2c7a05e314cfb83ee2de2e194697680f68c4359faa250118",
    "ask/figures.py": "e7e0264afe42a4c3f5348a3f39fbaedb8f2342a5aae198db0ea42383990a69d5",
    "ask/pipeline.py": "02cf4483c68c0c84f31e4bf22b1c616f53efa65202200cefd676cc3e0cd4d7bc",
    "ask/prompt.py": "a57b17bbc06815a2389842d5fbe27e103e9c47ee17128ac3cc3b8fe6887b21ad",
    "ask/render.py": "579b3d4c83896681c600e55d5f1268b519ec6c4a2b0deafea45902b9ec5e329f",
    "ask/retrieve.py": "7e176910778abd8b3a201c8c5bfca41ca236fa1fa82f77ec2adfb4efa3dfd0dc",
    "ask/scope.py": "89069c329bc0b4548a40321468b8582edfd5116c23d02e673898243379940c44",
    "ask/wording.py": "4ab3027c1050e449d16ed03ced4d9afd21d9de627a6750cdf09d62b5ee8a8990",
    "ask/wordings.json": "747a772ed87c9ae1116fc64d0d630fa560cf9017f09a61f61cde97be22f81ee7",
    "ask/texts.json": "2301c1e843261f4cad6447d729772cbaf771d035e52fe8a47b0bb5da08342c26",
    "prompts/answer_v3.md": "001670672c78b369aca1e319e7e8082b30d15deac8a2bc6f123cd3e94db32a97",
}
CODE = tuple(p for p in ORIGINALS if p.endswith(".py"))
STATES = "ask/states.py"                    # the copy this repository already holds, under the package's name
READABLE = dict(ORIGINALS, **{STATES: ask.PINNED[STATES]})      # every file of Ask's this module may ask git for
ADAPTED = "prompts/answer_retrieved_v1.md"

# Each copy's own SHA-256, as `make` gave it. A test holds every file to its line here.
COPIES = {
    "ask/barred.py": "d43ff1baa8f6c27704f59e64c0d07eac3f1573c2d75944f5e0e94cab290fea26",
    "ask/checks.py": "6692225e8fd7d64c67ae60f0474d001258e87168a0ae1331ddd730f6b9b76496",
    "ask/contract.py": "ff8ea7f30cb993ca7e302645dc590db6eff1d2c63fcbed1ef50245e07c71f404",
    "ask/figures.py": "6669889905c72b05c0925c8ea21810161bf57b6ef3feec5ad79e9c743c7a623e",
    "ask/pipeline.py": "4b3a09c0f2ee1739db52404679e3472965af35bf93aee6bdae0379da1c3a7470",
    "ask/prompt.py": "86410c996fc80fd7c1dd33355a345ab1a755c0bbe7e4489d60b406b32e7bbcdf",
    "ask/render.py": "e1309199b104b2494d90db7fe607464ed72a1e0e1fbb7e0dcd27243e14f1c154",
    "ask/retrieve.py": "cfd74748d4f90d75e91d481a59b707a508e75a3984f87d6ebf3f42e395ed2e32",
    "ask/scope.py": "c933e7457e3d6d711671a7c52aca048d033af1d27d2ff855b507f2e4c517c8e5",
    "ask/states.py": "b755d496a844735955cf4464f4ff7cfb4c77933e16fa52e7b310a1000af819e5",
    "ask/texts.json": "8d6d61775b4f12b3c6cee4fdebaa5c07e0846cf511b21aadca8f9db134076ff6",
    "ask/wording.py": "300c593a7dcfcd45328620456c9170b70c648df15e2901b15583282452310650",
    "ask/wordings.json": "6ab6d01f2630eb61d90b599fe7c3171775a530e4c4f7d00eeda2e8433ed6388b",
    "prompts/answer_retrieved_v1.md": "28a959d3649e93fb401111026163e63bb29a4a8d284f1e5d15dc9e0b55e35fe8",
    "prompts/answer_v3.md": "001670672c78b369aca1e319e7e8082b30d15deac8a2bc6f123cd3e94db32a97",
}

# What is reworded in each module: (Ask's words, the copy's words), in a file of its own. It quotes Ask's own
# comments, with the ids of Ask's working records, so it stays in the working repository and is not in the public
# version. It is read only to make the copies, which needs Ask's clone in any case.
REWORDINGS = Path(__file__).resolve().parent / "vendor_rewordings.json"


def rewordings():
    """{path: [(Ask's words, the copy's words)]}, from REWORDINGS. Where it is not at hand, the copies can't be
    made again, and `check` still holds each one to its recorded SHA-256."""
    try:
        doc = json.loads(REWORDINGS.read_text(encoding="utf-8"))["reworded"]
    except (OSError, ValueError, KeyError):
        raise VendorError(f"the table of rewordings ({REWORDINGS.name}) can't be read: it is not in the public "
                          f"version")
    return {path: [tuple(pair) for pair in pairs] for path, pairs in doc.items()}


# The notes Ask's texts.json keeps beside its texts, which cite the rulings. The copy holds the texts only.
NOTE_KEYS = ("status", "from")
# The line of Ask's wordings.json that names the test set's file. It never leaves this Mac, and is not copied.
FROM_KEY = "_from"

# What the adapted instructions change in Ask's, and nothing else (the plan's section 4, rows 8, 10 and 12;
# row 11 is not made, since the owner ruled that a question with no state reaches the model as in Ask).
INSTRUCTION_CHANGES = (
    ("the title",
     "# Ask the index: instructions for the model (version 3)",
     "# Ask the index: instructions for the model (version 3, for retrieved claims: version 1)"),
    ("what the model is given",
     "2. No state file, one state file, or two. A state file lists every claim the index holds for that state. "
     "A claim starts",
     "2. No state file, or the claims retrieved for one state or for two. A state's block lists the claims "
     "retrieved from its file for this question. The index may hold other claims for that state, which you were "
     "not given. A claim starts"),
    ("the fourth decline",
     "Use it also when a state is named and no claim in its file bears on the question.",
     "Use it also when a state is named and no claim given bears on the question."),
)


class VendorError(Exception):
    """A file of Ask's is not the pinned file, or a passage to reword is not where it should be."""


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def clone_at_hand():
    """The owner's clone of Ask, if local.json names one that holds the pinned commit. None otherwise."""
    if not ask.at_hand():
        return None
    return json.loads(ask.LOCAL.read_text(encoding="utf-8"))["ask_clone"]


def show(clone, path):
    """One of Ask's files at the pinned commit, after its hash is checked. Only a path in READABLE."""
    if path not in READABLE:
        raise VendorError(f"{path} is not a file this module reads")
    r = subprocess.run(["git", "--no-optional-locks", "-C", str(clone), "show", f"{COMMIT}:{path}"],
                       capture_output=True)
    if r.returncode != 0:
        raise VendorError(f"{path} can't be read at the pinned commit")
    if _sha(r.stdout) != READABLE[path]:
        raise VendorError(f"{path} doesn't have its pinned SHA-256")
    return r.stdout


def header(path):
    return (f"# A COPY of one of Ask's files, kept here so that the answering notebook runs Ask's own code.\n"
            f"#\n"
            f"#   source     {path}, in the repository ask-the-index\n"
            f"#   commit     {COMMIT}\n"
            f"#   SHA-256    {ORIGINALS[path]}  (the original's)\n"
            f"#\n"
            f"# What was changed: the wording of comments and docstrings, where the original cites the working "
            f"records\n# by their ids. No code was changed. baseline/rag/vendor.py makes this copy from Ask's "
            f"file and holds the\n# copy's own SHA-256, and a test proves the two files are the same code.\n"
            f"#\n"
            f"# Never edited here. A change to Ask's file is made in Ask, and the copy is made again.\n\n")


def reworded(path, source):
    """Ask's module with its comments and docstrings reworded, under the copy's header."""
    for old, new in rewordings()[path]:
        if source.count(old) != 1:
            raise VendorError(f"{path}: a passage to reword is not there exactly once")
        source = source.replace(old, new)
    if not ask.same_code(source, header(path) + source):
        raise VendorError(f"{path}: the header changed the code")
    return header(path) + source


def without_notes(x):
    """Ask's fixed texts without the notes that cite rulings, at any depth."""
    if isinstance(x, dict):
        return {k: without_notes(v) for k, v in x.items() if k not in NOTE_KEYS}
    return x


def _json(doc):
    return (json.dumps(doc, indent=1, ensure_ascii=False) + "\n").encode("utf-8")


def adapted(instructions):
    """Ask's instructions with the three passages of INSTRUCTION_CHANGES changed."""
    for name, old, new in INSTRUCTION_CHANGES:
        if instructions.count(old) != 1:
            raise VendorError(f"the instructions don't hold the passage for {name} exactly once")
        instructions = instructions.replace(old, new)
    return instructions


def make(read):
    """{path under the package: bytes} of every copy. `read(path)` gives one of Ask's files, verified."""
    out = {}
    for path in CODE:
        source = read(path).decode("utf-8")
        copy = reworded(path, source)
        if not ask.same_code(source, copy):
            raise VendorError(f"{path}: the copy is not the original's code")
        out[path] = copy.encode("utf-8")
    out[STATES] = ask.COPY.read_bytes()
    if _sha(out[STATES]) != ask.COPY_SHA256:
        raise VendorError("the copy of Ask's state finder doesn't have its recorded SHA-256")
    wordings = json.loads(read("ask/wordings.json"))
    out["ask/wordings.json"] = _json({k: v for k, v in wordings.items() if k != FROM_KEY})
    out["ask/texts.json"] = _json(without_notes(json.loads(read("ask/texts.json"))))
    out["prompts/answer_v3.md"] = read("prompts/answer_v3.md")
    out[ADAPTED] = adapted(out["prompts/answer_v3.md"].decode("utf-8")).encode("utf-8")
    return dict(sorted(out.items()))


_LOADED = {}


def load_package(files, name):
    """Import {path: bytes} as a package of its own, from a folder made for it. For running Ask's own files beside
    the copies: `files` are Ask's, under `ask/`, and what comes back is the package `ask`."""
    import atexit
    import importlib
    import importlib.util
    import shutil
    import tempfile
    if name in _LOADED:
        return _LOADED[name]
    folder = Path(tempfile.mkdtemp(prefix="ask-originals-"))
    atexit.register(shutil.rmtree, folder, ignore_errors=True)
    home = folder / name
    home.mkdir()
    (home / "__init__.py").write_bytes(b"")
    for path, body in files.items():
        (home / Path(path).name).write_bytes(body)
    spec = importlib.util.spec_from_file_location(name, home / "__init__.py", submodule_search_locations=[str(home)])
    package = importlib.util.module_from_spec(spec)
    sys.modules[name] = package
    spec.loader.exec_module(package)
    for path in files:
        if path.endswith(".py"):
            importlib.import_module(f"{name}.{Path(path).stem}")
    _LOADED[name] = package
    return package


def original_package(clone):
    """Ask's own modules and data files, at the pinned commit, as a package: not the copies. It needs a clone."""
    files = {path: show(clone, path) for path in ORIGINALS if path.startswith("ask/")}
    files[STATES] = show(clone, STATES)
    return load_package(files, "ask_originals")


def problems(clone=None):
    """What is wrong with the committed copies; an empty list if nothing is. With a clone of Ask, each copy is
    also compared with what `make` gives from Ask's files."""
    out = []
    held = {}
    for path, want in COPIES.items():
        try:
            held[path] = (PACKAGE / path).read_bytes()
        except OSError:
            out.append(f"{path}: the copy is missing")
            continue
        if _sha(held[path]) != want:
            out.append(f"{path}: the copy doesn't have its recorded SHA-256")
    if clone is not None:
        made = make(lambda path: show(clone, path))
        if set(made) != set(COPIES):
            out.append("the copies recorded are not the ones the maker gives")
        out += [f"{path}: the copy is not what the maker gives from Ask's file"
                for path, body in made.items() if held.get(path) != body]
    return out


def main(argv):
    if len(argv) == 3 and argv[1] == "make":
        made = make(lambda path: show(argv[2], path))
        for path, body in made.items():
            (PACKAGE / path).parent.mkdir(parents=True, exist_ok=True)
            (PACKAGE / path).write_bytes(body)
            print(f'    "{path}": "{_sha(body)}",')
        return 0
    if argv[1:] == ["check"]:
        clone = clone_at_hand()
        bad = problems(clone)
        print("\n".join(bad) if bad else "the copies of Ask's files are the recorded ones"
              + (", and what the maker gives from Ask's files" if clone else "; Ask's clone is not at hand"))
        return 1 if bad else 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
