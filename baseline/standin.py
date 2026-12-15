"""The stand-in: a keyword retriever over the chunk files, so the whole path runs offline with no model.

It is not an arm of the measurement, and it is never run on the frozen set. It ranks chunks for the made-up
public questions by BM25, writes a results file of the usual shape, and the scorer and the tables run on it. So
a clean clone exercises every step from chunk file to table.

    python3 -m baseline.standin build     write results/standin_public/
    python3 -m baseline.standin check     compare what is committed with a fresh run; exit 1 if it differs
"""
import json
import math
import re
import sys
from pathlib import Path

from . import chunks, public, results, r0, score, slices, tables

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "results" / "standin_public"
ARMS = ("R1", "R2a", "R2b", "R3")
K1, B = 1.5, 0.75
_TOKEN = re.compile(r"[a-z0-9]+")


def tokens(text):
    return _TOKEN.findall(text.lower())


class Bm25:
    def __init__(self, rows):
        self.rows = rows
        self.docs = [tokens(r["text"]) for r in rows]
        self.mean = sum(len(d) for d in self.docs) / len(self.docs)
        self.tf, df = [], {}
        for d in self.docs:
            tf = {}
            for t in d:
                tf[t] = tf.get(t, 0) + 1
            self.tf.append(tf)
            for t in tf:
                df[t] = df.get(t, 0) + 1
        n = len(rows)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}

    def search(self, query, top=results.TOP, states=None):
        q = set(tokens(query))
        scored = []
        for r, d, tf in zip(self.rows, self.docs, self.tf):
            if states is not None and r["state"] not in states:
                continue
            s = sum(self.idf[t] * tf[t] * (K1 + 1) / (tf[t] + K1 * (1 - B + B * len(d) / self.mean))
                    for t in q if t in tf)
            if s > 0:
                scored.append((round(s, 6), r["chunk_id"]))
        scored.sort(key=lambda x: (-x[0], x[1]))
        return [(cid, s) for s, cid in scored[:top]]


def run(questions):
    """{arm: {case id: [(chunk id, score)]}} for the made-up questions."""
    out = {}
    for arm in ARMS:
        index = Bm25(chunks.load(results.ARM_CHUNKS[arm]))
        out[arm] = {}
        for q in questions:
            states = set(q["states"]) if arm == "R3" and q["states"] else None
            out[arm][q["id"]] = index.search(q["question"], states=states)
    return out


def build():
    """{file name: bytes}: the stand-in's results on the public questions, and the tables made from them."""
    questions = public.load()
    data = results.dump(run(questions))
    ranked = results.parse(data, [q["id"] for q in questions])
    all_slices, names = slices.load_all(), slices.state_names()
    scored = {"R0": score.score_r0(questions, {q["id"]: q["states"] for q in questions}, all_slices, names,
                                   chunks.load("r1.jsonl"))}
    for arm in ARMS:
        scored[arm] = score.score_arm(questions, ranked[arm], chunks.load(results.ARM_CHUNKS[arm]))
    text = tables.render(
        "The stand-in keyword retriever on the made-up public questions",
        "This is a check that the path runs, from chunk file to table, with no model and no network. It is not "
        "the measurement: the retriever is a keyword scorer, and the questions are made up from public claims. "
        "Nothing here says how vector search does, on these questions or on the frozen set.",
        questions, scored)
    return {"results.jsonl": data, "tables.md": text.encode("utf-8"),
            "scores.json": (json.dumps(scored, indent=1) + "\n").encode("utf-8")}


def problems():
    out = []
    for name, data in build().items():
        try:
            if (OUT / name).read_bytes() != data:
                out.append(f"results/standin_public/{name} is not what the code rebuilds")
        except OSError:
            out.append(f"results/standin_public/{name} is missing")
    return out


def main(argv):
    if argv[1:] == ["build"]:
        OUT.mkdir(parents=True, exist_ok=True)
        for name, data in build().items():
            (OUT / name).write_bytes(data)
        print(f"wrote {OUT.relative_to(ROOT)}")
        return 0
    if argv[1:] == ["check"]:
        bad = problems()
        print("\n".join(bad) if bad else "the stand-in's committed results are what the code rebuilds")
        return 1 if bad else 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
