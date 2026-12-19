"""The answering path: one made-up public question in, one shown answer out, held to Ask's own check.

    question -> states -> retrieve -> model -> contract -> check -> what is shown

This folder is what the answering notebook runs. It is uploaded as one bundle, unpacked on the notebook's own
disk and imported from there, so the notebook and this Mac run the same bytes. It needs the standard library and
nothing else: the notebook hands it the search index, the model client and the tracing library, and the tests
hand it stand-ins.

  ask/          copies of Ask's own modules and data, made from Ask's files by baseline/rag/vendor.py. Never
                edited here.
  prompts/      Ask's live instructions, byte for byte, and the same instructions with three passages changed
                for a model that is given retrieved claims.
  adapter.py    retrieval: the index chooses claims, and the verified state files give their text.
  prompt.py     what the model is sent, and how its answer is read.
  pipeline.py   the whole path for one question, in Ask's order, with a span to each step.
  tracing.py    the spans: to MLflow, to memory, or to nowhere.
  show.py       a shown answer as plain text, for a person to read.
  selftest.py   the check's fixtures, run before any model is called.
  fixtures.json, expected.json
                the fixtures, written here from public claims, and what Ask's own files make of them.

Public data only. Nothing here is made from Ask's test set, and nothing here reads it. The barred list is not
here and never goes to Databricks: the barred check runs on this Mac, over the downloaded results.
"""
VERSION = "1"
