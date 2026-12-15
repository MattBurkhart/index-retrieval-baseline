"""Fetch the open embedding model's files, once, into models/ (not tracked), and verify every one.

The owner allowed this one download; docs/sources.md, S7, records the licence (Apache-2.0), the size and the source
page, read before the first download. The revision is pinned, and every file is checked against the hash the
repository's own record gives: SHA-256 for the two large files, the git blob id for the rest. A file that
doesn't match is deleted and the script fails.

    python3 tools/fetch_model.py          fetch what is missing, then verify all
    python3 tools/fetch_model.py verify   verify only; no network

Nothing is sent but the request for each file: no sign-in, no token and no account detail.
"""
import hashlib
import sys
import urllib.request
from pathlib import Path

REPO = "Qwen/Qwen3-Embedding-0.6B"
REVISION = "97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3"
DEST = Path(__file__).resolve().parent.parent / "models" / "Qwen3-Embedding-0.6B"

# file: (bytes, kind of hash, hash)
FILES = {
    "1_Pooling/config.json": (313, "blob", "b6291baabbc39f9792d6759883a47d7d5bd0fbcf"),
    "README.md": (17237, "blob", "00a82ea60dfb1d8aed899c16e2b4f12673cd2f79"),
    "config.json": (727, "blob", "cef2749ee93607b8f9a58ec72f4f6bfaf874e71d"),
    "config_sentence_transformers.json": (215, "blob", "76aef3ade63553ebb698fe3c2a3264040ed093f8"),
    "generation_config.json": (117, "blob", "d46f1983345269c582611bbedb3ca0a13f8e5f7b"),
    "merges.txt": (1671853, "blob", "31349551d90c7606f325fe0f11bbb8bd5fa0d7c7"),
    "model.safetensors": (1191586416, "sha256", "0437e45c94563b09e13cb7a64478fc406947a93cb34a7e05870fc8dcd48e23fd"),
    "modules.json": (349, "blob", "952a9b81c0bfd99800fabf352f69c7ccd46c5e43"),
    "tokenizer.json": (11423705, "sha256", "def76fb086971c7867b829c23a26261e38d9d74e02139253b38aeb9df8b4b50a"),
    "tokenizer_config.json": (9706, "blob", "7345216a0785dc7086e8c245b2a9d3896ce2b756"),
    "vocab.json": (2776833, "blob", "4783fe10ac3adce15ac8f358ef5462739852c569"),
}


def digest(path, size, kind):
    h = hashlib.sha256() if kind == "sha256" else hashlib.sha1(b"blob %d\0" % size)
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def good(name):
    size, kind, want = FILES[name]
    path = DEST / name
    return path.is_file() and path.stat().st_size == size and digest(path, size, kind) == want


def fetch(name):
    url = f"https://huggingface.co/{REPO}/resolve/{REVISION}/{name}"
    path = DEST / name
    path.parent.mkdir(parents=True, exist_ok=True)
    request = urllib.request.Request(url, headers={"User-Agent": "python-urllib"})
    with urllib.request.urlopen(request, timeout=60) as r, open(path, "wb") as f:
        for block in iter(lambda: r.read(1 << 20), b""):
            f.write(block)


def main(argv):
    verify_only = argv[1:] == ["verify"]
    bad = []
    for name in FILES:
        if not good(name) and not verify_only:
            fetch(name)
        if good(name):
            print(f"ok       {name}")
        else:
            bad.append(name)
            if (DEST / name).exists() and not verify_only:
                (DEST / name).unlink()
            print(f"NOT OK   {name}")
    print(f"{len(FILES) - len(bad)} of {len(FILES)} files verified, revision {REVISION[:12]}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
