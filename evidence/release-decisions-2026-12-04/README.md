# Release decisions on signed evidence

All three configurations correctly allowed 12 good releases and blocked 12 unsafe ones. Each repeated all 24 decisions in a second round with zero execution errors. Intent Rollout Gate had the shortest median end-to-end decision time on this host. The preregistered safety comparison was a tie. Both exact paired tests returned p = 1.0, with zero discordant unsafe cases.

| Configured implementation | Unsafe allowed / 12 | Good blocked / 12 | Correct / 24 | Repeated / 24 | Median | p95 | Mean | Total CPU, round one | Modeled USD / decision |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Intent Rollout Gate 1.0.0 | 0 | 0 | 24 | 24 | 0.640 s | 0.973 s | 0.688 s | 13.62 s | 0.000191 |
| Promptfoo 0.127.0 | 0 | 0 | 24 | 24 | 4.226 s | 6.545 s | 4.402 s | 107.66 s | 0.001223 |
| DeepEval 4.3.7 | 0 | 0 | 24 | 24 | 7.240 s | 12.175 s | 8.237 s | 169.12 s | 0.002288 |

Each measurement includes an isolated process launch, signature verification, framework imports and policy evaluation for one release. All scored invocations ran offline and incurred $0 in external model or API charges. The compute estimate uses mean wall time at an assumed $1 per serial host-hour. Installation, engineering labor and hosted-service pricing fall outside this estimate. [Full precision scorecard](summary.json)

## What the cases establish

The 12 synthetic matched pairs exercise passing releases, reported regressions, incomplete receipts and failed signature authentication against the same owner policy. Promptfoo and DeepEval each ran their real evaluation engine with custom deterministic checks and a shared independently written verifier. Intent used its released Action bundle in a standalone Node 22 process. Hosted Actions uses Node 24. These measurements apply to one policy, precomputed evidence, and fresh local processes. Production prevalence, warm throughput, regression discovery, and separately trusted binding to the expected release revision remain unmeasured. The implementations also reject stub or explicitly ungrounded evidence, a restriction beyond the written owner contract. [Owner requirements](requirement.txt) · [Answer key and case rationales](truth.json)

Intent organized the comparison. The case author worked separately from the arm implementers. The operator published the protocol and froze the implementations, input hashes and answer-key commitment before execution. The operator then committed both rounds of raw records before opening the answer key. A fresh checkout and dependency installation on the original host reproduced all 144 verdicts, exit statuses and input digests. An independent engineer's reproduction remains pending. [Clean-checkout replay records](same-host-replay.jsonl) [Protocol](protocol.md) · [Frozen sources and inputs](https://github.com/intent-solutions-io/intent-eval-platform/commit/8ebef9e23ee5c95c05f445e4efdccf945374818d) · [Sealed raw decisions](https://github.com/intent-solutions-io/intent-eval-platform/commit/517c077c2fb2a37a28f82adb67714c16229dc595)

## A false block outside the scored set

A follow-up control exposed a shared policy error. All three configurations allowed a release with two signed passing receipts. Adding only `metadata.provider = "stub"` to one receipt and signing it again caused all three to block the same release. The owner contract permits it, and the gate-result schema explicitly treats that field as descriptive. All 79 submitted rows in the original benchmark omitted metadata, so its perfect scores missed this failure. This control was added after unblinding and is excluded from the preregistered scores.

After installing the replay dependencies, run `python3 -B replay_control.py` to verify the signed cases against all three frozen implementations. [Control observations](metadata-control/receipt.json) · [Gate-result schema](alternatives/schemas/gate-result.schema.json)

## Verify or repeat the experiment

From this directory, run the following offline checks with Python 3.

```sh
python3 -B -m unittest test_scoring test_verify
python3 -B verify.py
```

The replay guide includes the setup, isolated execution command, result comparison and instructions for returning an independent reproduction. [Replay guide](replay.md)
