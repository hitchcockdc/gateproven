#!/bin/sh
# Set up an isolated environment, then run the lab. Pass --scenario to choose one.
set -e
cd "$(dirname "$0")"
if [ ! -x .venv/bin/litellm ]; then
    python3 -m venv .venv
    .venv/bin/pip install --quiet --require-hashes -r requirements.txt
fi
exec .venv/bin/python -m lab.demo "$@"
