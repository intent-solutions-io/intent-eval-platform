# Release-decision negative controls on Gate v1.1.0

Released Intent Rollout Gate v1.1.0 handled all 19 controls as recorded. It allowed the 3 allow controls and blocked the 12 refuse controls. The other 4 controls are gaps, where the Gate's current answer differs from what a release owner needs. Each gap is tracked. An independent tracer confirms that every refused row failed the check its mutation targets, and no other.

| Class | Count | Gate v1.1.0 result |
| --- | ---: | --- |
| Allow | 3 | allowed |
| Refuse | 12 | blocked |
| Gap | 4 | 3 allowed, 1 blocked, each against what is needed |

## Controls

Every case starts from the same signed baseline, a passing build row and a passing test row, and changes one thing. The policy requires `bench:ci:build` and `bench:ci:test` and forbids `fail` and `error`. It also lists `bench:ci:notes` as a gate whose metadata is descriptive.

| Control | What changed | Gate v1.1.0 | Independent trace of the changed row |
| --- | --- | --- | --- |
| allow-baseline | Nothing | allow | ok |
| allow-optional-advisory | Optional lint row, advisory with warn severity | allow | ok |
| allow-descriptive-metadata | Optional notes row with `metadata.provider=stub`; the gate is listed as descriptive | allow | ok |
| refuse-tampered-payload | Test payload edited after signing | block | signature does not verify |
| refuse-untrusted-signer | Test row signed by a key the trust configuration does not admit | block | signed by the untrusted key |
| refuse-swapped-signature | Test row carries the build row's signature | block | signature belongs to row 0 |
| refuse-unsigned-row | Test envelope has no signatures | block | unsigned |
| refuse-subject-name-mismatch | Subject name differs from `gate_id`, then signed | block | I1 fails |
| refuse-input-hash-mismatch | `input_hash` differs from the subject digest, then signed | block | I2 fails |
| refuse-missing-required | Test row absent | block | ok (the policy refuses) |
| refuse-required-error | Test row reports `error` | block | ok (the policy refuses) |
| refuse-required-fail | Test row reports `fail` | block | ok (the policy refuses) |
| refuse-required-advisory | Test row reports `advisory` | block | ok (the policy refuses) |
| refuse-stub-metadata-on-required | Test row has `metadata.provider=stub` and is not descriptive | block | ok (the policy refuses) |
| refuse-wrong-predicate-type | Predicate URI is not gate-result v1 | block | wrong predicate type |
| gap-unknown-later-field | Test row adds a field a later minor revision might define | block | unknown field |
| gap-wrong-revision | Test row names another `commit_sha` | allow | ok |
| gap-wrong-artifact | Test row describes other artifact bytes, consistently signed | allow | ok |
| gap-required-pass-nothing-evaluated | Test row passes with nothing evaluated | allow | ok |

[Full manifest with exact reasons and input digests](controls.json)

## Gaps

- **Unknown later field.** The Gate blocks it. DR-064 says a v1 consumer must ignore later optional fields, so the release owner needs it allowed. Core now ships reader schemas for this (intent-eval-core#142). The Gate starts allowing such rows once it adopts them.
- **Wrong revision and wrong artifact.** The Gate allows both. It binds each row's subject to its own predicate, but never to the release being decided. A valid, passing row from another revision can therefore allow this release (intent-rollout-gate#126).
- **Pass with nothing evaluated.** The Gate allows it. A required gate counts as satisfied whenever its decision is `pass`, and coverage is not read. Whether that is acceptable is an owner decision (j-rig-skill-binary-eval#507).

## Traceability

The Gate's reasons trace the policy-stage refusals exactly. For example: `required gate 'bench:ci:test' present but not passing ('bench:ci:test'=advisory)`.

The authentication-stage refusals are different. All seven, from the tampered payload through the wrong predicate type, return one generic reason: `Evidence authentication or signed artifact format failed`. The decisions are right, but the Gate's output alone cannot show why. [`trace.cjs`](trace.cjs) therefore re-derives the first failing check for each row without the Gate's code (intent-rollout-gate#127).

## How the cases were made

[`make_controls.cjs`](make_controls.cjs) reuses the December 4 fixture module. It generates two synthetic P-256 keys in a temporary directory and deletes that directory before exiting.

- `config/trust.json` holds the trusted public key.
- `config/untrusted-signer.pub.pem` holds the other public key. It is kept only so the tracer can name that signer, and is never admitted.

No private key exists anywhere. Re-running the generator produces new keys and signatures, so the committed cases are the frozen record.

## Verify

Run from the umbrella root with Node 22 and Python 3. The setup downloads the checksum-pinned Gate v1.1.0 bundle, built from commit `e906c09`.

```sh
sh evidence/release-decision-controls-2026-12-12/setup.sh
python3 -B evidence/release-decision-controls-2026-12-12/check.py
```

The check fails on any drift. That includes a changed bundle, policy, trust key or case, any difference in decision, verification status or reasons, and any difference in the per-row trace. When a gap is fixed, the check fails until a new dated directory records the new behaviour.
