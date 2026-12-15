#!/bin/sh
# Every test and its control, then the rebuild checks. Standard library only: no model, no key, no network.
# A clean clone passes. A check that needs a file that is not at hand says it was skipped, and why: Ask's clone
# in the working repository, and in the public version the files that are kept private.
# Anything given after the script's name goes to the test runner: -v names each test as it runs.
set -e
cd "$(dirname "$0")"
python3 -m unittest discover -s tests -t . "$@"
python3 -m baseline.chunks check
python3 -m baseline.standin check
python3 -m baseline.upload check
python3 -m baseline.genie check
python3 -m baseline.frozen check
python3 -m baseline.databricks check
python3 -m baseline.key check
python3 -m baseline.summary check
