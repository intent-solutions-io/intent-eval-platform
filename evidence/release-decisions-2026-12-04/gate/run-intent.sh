#!/bin/sh
set -eu
arm_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
exec python3 "$arm_dir/arm.py" "$@"
