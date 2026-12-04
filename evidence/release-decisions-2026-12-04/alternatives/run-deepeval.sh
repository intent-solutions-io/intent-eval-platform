#!/bin/sh
set -eu
arm=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
work=$(mktemp -d) || exit 2
trap 'rm -rf "$work"' EXIT
export HOME="$work" TMPDIR="$work" DEEPEVAL_TELEMETRY_OPT_OUT=YES DEEPEVAL_NO_INSPECT_PROMPT=1 CONFIDENT_TRACE_ENVIRONMENT=testing PYTHONDONTWRITEBYTECODE=1
cd "$work"
"$arm/.venv/bin/python" "$arm/normalize.py" "$1" > evidence.json || exit 2
"$arm/.venv/bin/python" "$arm/deep_eval.py" evidence.json 3>&1 1>&2 || exit 2
