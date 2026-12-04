#!/bin/sh
set -eu
cd "$(dirname "$0")"
uv sync --frozen --python 3.12
npm ci --no-fund --no-audit
