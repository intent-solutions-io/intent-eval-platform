#!/bin/sh
set -eu
root="$(cd -- "$(dirname -- "$0")" && pwd)"
mkdir -p "$root/.cache"
target="$root/.cache/gate-v1.0.0.cjs"
expected=4a9328d9af1a2cfc4e65127ad5efc44544277619b67934e6f740342a32bd9f92
verify() { printf '%s  %s\n' "$expected" "$1" | sha256sum --check --status; }
if [ -f "$target" ] && verify "$target"; then exit 0; fi
tmp="$(mktemp "$root/.cache/download.XXXXXX")"
trap 'rm -f -- "$tmp"' EXIT
curl --fail --silent --show-error --location --proto '=https' \
  'https://raw.githubusercontent.com/jeremylongshore/intent-rollout-gate/cd711f9096781655166f9867dc83784063758ca5/dist/index.js' -o "$tmp"
verify "$tmp"
mv -- "$tmp" "$target"
