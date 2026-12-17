# Release-decision negative controls on Gate v1.2.0

Released Intent Rollout Gate v1.2.0 closes all four gaps recorded against v1.1.0
when the caller uses the production profile. A caller who passes nothing new sees
the v1.1.0 decisions on 18 of the 19 controls. The one change is the intended
loosening: a row with an unknown later predicate field now decides on its known
fields instead of blocking.

The inputs are the frozen 2026-12-12 set: the same 19 signed cases, trust
configuration and base policy. `check.py` verifies each against the digests
recorded in [`../release-decision-controls-2026-12-12/controls.json`](../release-decision-controls-2026-12-12/controls.json)
before running anything, so these are the bytes v1.1.0 was measured on.

## Profiles

| Profile | What the caller supplies |
| --- | --- |
| compatibility | The v1.1.0 invocation: the frozen policy, no new input. |
| production | The frozen policy plus `require_evaluated_dimensions: true` ([`config/policy-production.json`](config/policy-production.json)); `expected-commit-sha` and `expected-artifact-digests` for the release being decided; `require-revision-binding` and `require-artifact-binding` set to `true`. |

The release under decision in every case is commit `bbbb…bbbb` (40 characters)
and artifact `sha256:9e1755e5…6f40`, the values the passing baseline rows carry.

## Results

| Control | v1.1.0 (recorded) | v1.2.0 compatibility | v1.2.0 production |
| --- | --- | --- | --- |
| 3 `allow-*` | allow | allow | allow |
| 12 `refuse-*` | block | block | block |
| `gap-unknown-later-field` | block | **allow** | **allow** |
| `gap-wrong-revision` | allow | allow | **block** |
| `gap-wrong-artifact` | allow | allow | **block** |
| `gap-required-pass-nothing-evaluated` | allow | allow | **block** |
| `production-unbound` (baseline, both bindings required, neither supplied) | n/a | n/a | **block** |

Every allow and block above is what a release owner needs, under the rule that
a minor release changes nothing for callers who opt into nothing. `check.py`
refuses to record a result that departs from that.

The Gate's reasons for the production blocks, exactly as emitted:

- Wrong revision: `gate 'bench:ci:test' at index 1 has commit_sha cccc…cccc, not the expected release commit bbbb…bbbb (expected-commit-sha)`
- Wrong artifact: `gate 'bench:ci:test' at index 1 has subject digest e1441d1f…8aa4, not the expected artifact digest 9e1755e5…6f40 (expected-artifact-digests)`, and the same for `input_hash`
- Nothing evaluated: `required gate 'bench:ci:test' passed without evaluating any coverage dimension ('bench:ci:test')`
- Unbound: `expected-commit-sha is required by require-revision-binding, but no expected release commit was supplied`, and the same for the artifact binding

Full outputs for every control and profile are in [`results.json`](results.json).

## What this does not show

- **External callers stay exposed until they opt in.** The compatibility column
  still allows wrong-revision, wrong-artifact and nothing-evaluated evidence.
  Closing them needs the caller to pass the bindings and set the policy field.
  The defaults change only in a future major release.
- **Authentication-stage refusals still share one reason.** The seven
  signature and format refusals return `Evidence authentication or signed
  artifact format failed`; the decisions are right but the reason does not say
  which check failed.
- **First-party adoption is separate.** This directory proves the released
  Action can enforce the bindings. Whether each first-party release workflow
  passes them is tracked on the Gate and J-Rig repositories.

## Verify

From the repository root, with Node 22 and Python 3:

```sh
sh evidence/release-decision-controls-2026-12-16/setup.sh
python3 -B evidence/release-decision-controls-2026-12-16/check.py
```

`setup.sh` downloads the released Action bundle named in [`gate.json`](gate.json)
from the tagged commit and checks its SHA-256. `check.py` fails on any
difference from `results.json`. `python3 -B check.py --record` re-records, and
still refuses a result that contradicts the needs above.
