#!/bin/sh
set -eu
arm=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
work=$(mktemp -d) || exit 2
trap 'rm -rf "$work"' EXIT
export HOME="$work" TMPDIR="$work" PROMPTFOO_DISABLE_TELEMETRY=1 PROMPTFOO_DISABLE_UPDATE=1 PROMPTFOO_CACHE_ENABLED=false PYTHONDONTWRITEBYTECODE=1
cd "$work"
"$arm/.venv/bin/python" "$arm/normalize.py" "$1" > evidence.json || exit 2
node "$arm/promptfoo.mjs" evidence.json 3>&1 1>&2 || exit 2
