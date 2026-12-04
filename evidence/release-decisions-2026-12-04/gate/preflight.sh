#!/bin/sh
set -eu
arm=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
node -v
python3 --version
(cd "$arm" && sha256sum -c arm-files.sha256)
printf '%s  %s\n' '4a9328d9af1a2cfc4e65127ad5efc44544277619b67934e6f740342a32bd9f92' "$arm/.cache/gate-v1.0.0.cjs" | sha256sum -c -
node "$arm/smoke.cjs"
