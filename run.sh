#!/bin/sh
# Set up an isolated environment, then run the lab. Pass --scenario to choose one,
# or "compare" to compare models instead.
set -e
cd "$(dirname "$0")"
if [ ! -x .venv/bin/litellm ]; then
    python3 -m venv .venv
    .venv/bin/pip install --quiet --require-hashes -r requirements.txt
fi
if [ "$1" = compare ]; then
    shift
    exec .venv/bin/python -m lab.compare "$@"
fi
exec .venv/bin/python -m lab.demo "$@"
