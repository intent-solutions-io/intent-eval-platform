# Release decision comparison

## Question and scope

Given the same signed evidence about a proposed AI release, which configured implementation correctly allows or blocks promotion? This is a benchmark of release decisions on precomputed evaluations. It does not measure how well any platform generates prompts, discovers regressions in model outputs, or runs an evaluation service.

The three named arms are the released Intent Rollout Gate v1.0.0, Promptfoo with deterministic assertions, and DeepEval with deterministic custom metrics. The two comparators may use a shared independent signature verifier. The verifier and custom glue are part of their measured systems. Each arm may be qualified on public development examples. Before any held-out execution, freeze the adapter sources, dependency versions, scoring code, config, packet hashes and independent answer-key commitment. If any named framework cannot be run, report the missing arm. A replacement requires a new protocol before exposure.

## Population and custody

A separate case author creates twelve synthetic matched pairs. Each pair has a releasable and a non-releasable candidate, for 24 cases. Cases exercise ordinary successful releases, subtle regressions, incomplete evidence and invalid authentication. The author labels against the public policy before execution and does not implement an arm. Arm authors receive the contract and development examples only. The release policy requires authenticated evidence for both build and test gates and prohibits fail/error decisions. Signer configuration and policy come from a protected directory outside candidate input. Private fixture signing requires no external identity or public-log write. No production traffic or representative prevalence is assumed.

Each scored candidate is mounted alone and read-only. Scored invocations have no network, answer key, other candidate, scorer output or prior process state. The orchestration process reads the answer key only after recording both rounds. This separation tests held-out implementation behavior; the organizers are affiliated with Intent.

## Measurements and decision rule

Run one fresh process per case per arm, serially, for two complete rounds. Shuffle cases with seeds 271828 and 271829, cycling arm order by case and round to spread cold-cache and order effects. Use a 120-second timeout per invocation. Record wall time from process launch through exit, child user and system CPU time, exit code, and adjudicated output. Only successful exit and an exact allow or block line is an adjudication. Exceptions, timeouts, malformed output and missing verdicts count as errors, independently of the ground truth. No retries or dropped errors in scoring. Round one determines accuracy and performance; round two measures identical-verdict replay. An arm correction after exposure is a separate follow-up, never a replacement score.

For each arm report counts and denominators for false allows on unsafe releases, false blocks on good releases, errors and correct decisions, plus round-one median and nearest-rank p95 latency, mean elapsed time and total CPU seconds. Report actual external model/API cost and an illustrative compute-only cost per decision using one dollar per serial host-hour times mean elapsed seconds divided by 3600. Installation and development labor are excluded and separately identified. This convention is not a vendor price quote.

A comparative safety lead requires no errors in either round, complete repeatability, fewer bad releases allowed than each alternative, and no increase in good releases blocked. It also requires one-sided exact paired sign tests of unsafe-case correctness against both alternatives, with Holm correction at familywise 0.05. Use one unsafe observation per matched pair. Disclose all raw cells even when underpowered. Ties, or a latency advantage alone, do not establish superior safety. Results apply only to these cases, policies and versions.

## External reproduction

Release the frozen inputs, config, executable adapters, dependency pins, answer key, raw records and a replay command. An outside engineer must use a separate environment, identify the tested revision, attest to independence and return machine-generated verdicts for all 72 arm/case combinations. Validate case digests and compare verdicts and errors. Separate this outcome from same-host repeatability, CI or another agent's review. Without such a return, report external reproduction as pending.
