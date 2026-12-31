#!/bin/sh
# Set up an isolated environment, then run the lab.
#   ./run.sh                        move the sample apps
#   ./run.sh --scenario NAME        plant a fault first
#   ./run.sh --gateway agentgateway use the second gateway
#   ./run.sh recheck                move them, change the gateway, then check again
#   ./run.sh retire-model           find who depends on a model, and test its replacement
#   ./run.sh compare                compare models on real questions
#   ./run.sh test                   run every test
set -e
cd "$(dirname "$0")"

python=""
for name in python3.13 python3.12 python3.11 python3; do
    if command -v "$name" >/dev/null 2>&1 &&
        "$name" -c 'import sys; sys.exit(not (3, 11) <= sys.version_info[:2] <= (3, 13))'; then
        python=$name
        break
    fi
done

# The marker is written last, so an interrupted or outdated install is done again.
if ! cmp -s requirements.txt .venv/installed.txt; then
    if [ -z "$python" ]; then
        echo "GateProven needs Python 3.11, 3.12 or 3.13. Install one of them and try again." >&2
        exit 1
    fi
    echo "Setting up with $python. The first time downloads about 150 packages."
    rm -rf .venv
    "$python" -m venv .venv
    .venv/bin/python -m pip install --quiet --disable-pip-version-check --require-hashes -r requirements.txt
    cp requirements.txt .venv/installed.txt
fi

command=lab.demo
case "$1" in
    compare) command=lab.compare; shift ;;
    retire-model) command=lab.retire_model; shift ;;
    recheck) shift; set -- --then leaky-fallback "$@" ;;
    test) command=pytest; shift ;;
esac
exec .venv/bin/python -m "$command" "$@"
