#!/usr/bin/env bash
# Wire CI secrets from the SOPS-encrypted secrets.ci.sops.yaml into GitHub
# Actions secrets. Idempotent — re-run any time a value rotates. Each value is
# decrypted in memory and piped to gh on stdin; nothing is written to disk in
# plaintext and no value is printed.
#
#   bash scripts/wire-ci-secrets.sh            # UMBRELLA_DISPATCH_TOKEN -> the five source repos
#   bash scripts/wire-ci-secrets.sh brain      # advisory Brain lane settings -> the umbrella's
#                                              # brain-advisory environment (main branch only)
#
# Requires: sops + the IEP age key (~/.config/sops/age/keys.txt), gh (authenticated
# with admin on the target repos).
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SOPS_FILE="${HERE}/secrets.ci.sops.yaml"
SECRET_NAME="UMBRELLA_DISPATCH_TOKEN"
PLACEHOLDER="github_pat_REPLACE_ME"
MODE="${1:-dispatch}"

# Source repos whose release.yml notify-umbrella-changelog job consumes the secret.
REPOS=(
  jeremylongshore/intent-eval-core
  jeremylongshore/intent-eval-lab
  jeremylongshore/intent-audit-harness
  jeremylongshore/j-rig-skill-binary-eval
  jeremylongshore/intent-rollout-gate
)

# The advisory Brain lane (.github/workflows/brain-advisory.yml) runs in the umbrella only.
# Its secrets go to an environment, not to the repository, and only when that
# environment admits the main branch and nothing else: a run from any other
# branch then cannot read them.
UMBRELLA_REPO="intent-solutions-io/intent-eval-platform"
BRAIN_ENVIRONMENT="brain-advisory"
BRAIN_REQUIRED=(TEAMKB_API_URL TEAMKB_API_TOKEN TEAMKB_TENANT_ID)
# Private-network reach for hosted runners. Wired only when both are present.
BRAIN_NETWORK=(TS_OIDC_CLIENT_ID TS_AUDIENCE)

if [[ ! -f "$SOPS_FILE" ]]; then
  echo "ERROR: $SOPS_FILE not found." >&2
  echo "  Create it:  cp secrets.example.yaml secrets.ci.sops.yaml && sops secrets.ci.sops.yaml" >&2
  exit 1
fi

# One value, decrypted in memory. Empty when the key is absent.
read_secret() {
  sops --decrypt --extract "[\"$1\"]" "$SOPS_FILE" 2>/dev/null || true
}

is_real() {
  [[ -n "$1" && "$1" != *REPLACE_ME* ]]
}

wire_dispatch() {
  local token repo
  # Extract just the one value, decrypted in memory.
  token="$(sops --decrypt --extract "[\"${SECRET_NAME}\"]" "$SOPS_FILE")"

  if [[ -z "${token:-}" || "$token" == "$PLACEHOLDER" ]]; then
    echo "ERROR: ${SECRET_NAME} is empty or still the placeholder in $SOPS_FILE." >&2
    exit 1
  fi

  echo "Wiring ${SECRET_NAME} into ${#REPOS[@]} repos…"
  for repo in "${REPOS[@]}"; do
    printf '%s' "$token" | gh secret set "$SECRET_NAME" --repo "$repo"
    echo "  ✓ ${repo}"
  done
  unset token

  echo
  echo "Done. Verify (shows name + updated_at only, never the value):"
  echo "  gh secret list --repo ${REPOS[0]} | grep ${SECRET_NAME}"
}

require_main_only_environment() {
  local branches
  branches="$(gh api "repos/${UMBRELLA_REPO}/environments/${BRAIN_ENVIRONMENT}/deployment-branch-policies" \
    --jq '[.branch_policies[].name] | join(",")' 2>/dev/null || true)"
  if [[ "$branches" != "main" ]]; then
    echo "ERROR: the ${BRAIN_ENVIRONMENT} environment of ${UMBRELLA_REPO} must admit the main branch and nothing else." >&2
    echo "  Create it and add the single branch policy 'main' first. Nothing was wired." >&2
    exit 1
  fi
}

wire_brain() {
  local name value present=0
  # Check every required value first, so a half-filled file wires nothing.
  for name in "${BRAIN_REQUIRED[@]}"; do
    value="$(read_secret "$name")"
    if ! is_real "$value"; then
      echo "ERROR: ${name} is missing or still a placeholder in $SOPS_FILE. Nothing was wired." >&2
      exit 1
    fi
  done
  for name in "${BRAIN_NETWORK[@]}"; do
    value="$(read_secret "$name")"
    if is_real "$value"; then present=$((present + 1)); fi
  done
  if [[ "$present" -ne 0 && "$present" -ne "${#BRAIN_NETWORK[@]}" ]]; then
    echo "ERROR: set both of ${BRAIN_NETWORK[*]} or neither. Nothing was wired." >&2
    exit 1
  fi

  require_main_only_environment

  echo "Wiring the advisory Brain lane into ${UMBRELLA_REPO} (environment ${BRAIN_ENVIRONMENT})…"
  for name in "${BRAIN_REQUIRED[@]}"; do
    read_secret "$name" | tr -d '\n' | gh secret set "$name" --repo "$UMBRELLA_REPO" --env "$BRAIN_ENVIRONMENT"
    echo "  ✓ ${name}"
  done
  if [[ "$present" -eq "${#BRAIN_NETWORK[@]}" ]]; then
    for name in "${BRAIN_NETWORK[@]}"; do
      read_secret "$name" | tr -d '\n' | gh secret set "$name" --repo "$UMBRELLA_REPO" --env "$BRAIN_ENVIRONMENT"
      echo "  ✓ ${name}"
    done
  else
    echo "  – ${BRAIN_NETWORK[*]} not set: hosted runners will not join the private network."
  fi
  unset value

  echo
  echo "Done. Verify (shows name + updated_at only, never the value):"
  echo "  gh secret list --repo ${UMBRELLA_REPO} --env ${BRAIN_ENVIRONMENT}"
}

case "$MODE" in
  dispatch) wire_dispatch ;;
  brain) wire_brain ;;
  *)
    echo "usage: bash scripts/wire-ci-secrets.sh [dispatch|brain]" >&2
    exit 2
    ;;
esac
