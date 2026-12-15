"""The index's public state files, as Ask pins them, copied here byte for byte.

Every file's SHA-256 is checked against data/slices/SOURCE.json before it is used, and SOURCE.json's own hash is
checked against the value below. Anything that doesn't match fails closed: nothing is loaded.
"""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SLICES = ROOT / "data" / "slices"

# data/slices/SOURCE.json at Ask's commit ecaba9e, as Ask's own SHA256SUMS.txt records it.
SOURCE_SHA256 = "4f1183d7bc3e2399881277c3c4ee99d49c5a5768013832ac8f830c44403ffe57"


class SliceError(Exception):
    """A state file is missing, changed or not the file SOURCE.json records."""


def load_source(slices_dir=SLICES, pinned=SOURCE_SHA256):
    """SOURCE.json, parsed, after its hash is checked. `pinned=None` skips that check, for a test's own folder."""
    try:
        data = (Path(slices_dir) / "SOURCE.json").read_bytes()
    except OSError:
        raise SliceError("SOURCE.json can't be read") from None
    if pinned is not None and hashlib.sha256(data).hexdigest() != pinned:
        raise SliceError("SOURCE.json doesn't have the pinned SHA-256")
    return json.loads(data)


def load_all(slices_dir=SLICES, pinned=SOURCE_SHA256):
    """{state code: state file}, sorted by code, every file verified."""
    source = load_source(slices_dir, pinned)
    out = {}
    for name, rec in source["files"].items():
        try:
            data = (Path(slices_dir) / name).read_bytes()
        except OSError:
            raise SliceError(f"{name} can't be read") from None
        if hashlib.sha256(data).hexdigest() != rec["sha256"]:
            raise SliceError(f"{name} doesn't have the SHA-256 that SOURCE.json records")
        d = json.loads(data)
        code = rec["state"]
        if d["page"]["c"] != code or len(d["page"]["lines"]) != rec["claims"]:
            raise SliceError(f"{name} is not the file SOURCE.json describes")
        for cid, line in d["page"]["lines"].items():
            if line["id"] != cid or cid.split("-")[0] != code:
                raise SliceError(f"{name} holds a claim that isn't {code}'s")
        if code in out:
            raise SliceError(f"two files for {code}")
        out[code] = d
    return dict(sorted(out.items()))


def state_names(slices_dir=SLICES, pinned=SOURCE_SHA256):
    """{state code: name}, from SOURCE.json."""
    return {rec["state"]: rec["name"] for rec in load_source(slices_dir, pinned)["files"].values()}
