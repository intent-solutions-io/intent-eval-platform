#!/bin/sh
# Downloads the released Intent Rollout Gate Action bundle named in gate.json,
# pinned by commit and SHA-256, into .cache/. Safe to re-run.
set -eu
root="$(cd -- "$(dirname -- "$0")" && pwd)"
field() { sed -n "s/^ *\"$1\": *\"\\([^\"]*\\)\".*/\\1/p" "$root/gate.json"; }
tag="$(field tag)"
commit="$(field commit)"
expected="$(field dist_sha256)"
mkdir -p "$root/.cache"
target="$root/.cache/gate-$tag.cjs"
verify() { printf '%s  %s\n' "$expected" "$1" | sha256sum --check --status; }
if [ -f "$target" ] && verify "$target"; then exit 0; fi
tmp="$(mktemp "$root/.cache/download.XXXXXX")"
trap 'rm -f -- "$tmp"' EXIT
curl --fail --silent --show-error --location --proto '=https' \
  "https://raw.githubusercontent.com/jeremylongshore/intent-rollout-gate/$commit/dist/index.js" -o "$tmp"
verify "$tmp"
mv -- "$tmp" "$target"
