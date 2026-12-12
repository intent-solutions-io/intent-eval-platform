#!/bin/sh
# Downloads the released Intent Rollout Gate v1.1.0 Action bundle, pinned by
# commit and SHA-256, into .cache/. Safe to re-run.
set -eu
root="$(cd -- "$(dirname -- "$0")" && pwd)"
mkdir -p "$root/.cache"
target="$root/.cache/gate-v1.1.0.cjs"
expected=e3e5b06daa4233b0d6a1a1d47de099a78c592e5c11ea85f12e70149305e5b6ef
verify() { printf '%s  %s\n' "$expected" "$1" | sha256sum --check --status; }
if [ -f "$target" ] && verify "$target"; then exit 0; fi
tmp="$(mktemp "$root/.cache/download.XXXXXX")"
trap 'rm -f -- "$tmp"' EXIT
curl --fail --silent --show-error --location --proto '=https' \
  'https://raw.githubusercontent.com/jeremylongshore/intent-rollout-gate/e906c098c688a630400abd3c06ae294f5ef65be1/dist/index.js' -o "$tmp"
verify "$tmp"
mv -- "$tmp" "$target"
