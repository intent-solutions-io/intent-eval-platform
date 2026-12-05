# Release-owner policy on Gate v1.0.0

The December 4 release owner accepts authenticated, passing build and test receipts and permits descriptive metadata. Gate v1.0.0 also checks provider and ground-truth markers by default. On the signed development control that difference blocks an otherwise valid release. The explicit policy in this directory disables those two additional checks for this owner. These switches apply to every gate in the bundle. Use this policy only when the owner accepts that interpretation for every submitted row, including optional jobs. Mixed bundles that use provider markers to reject placeholder evaluations need those protections.

Run from the umbrella root with Node 22 and Python 3. The setup downloads the checksum-pinned release bundle. Decision checks then run locally using only the signed cases and synthetic public verification keys.

```sh
sh evidence/release-decisions-2026-12-04/gate/setup.sh
python3 -B evidence/metadata-policy-compatibility/check.py
```

The test exercises the baseline and metadata variant under both policies, then compares every original case against its frozen expected verdict under the explicit policy. It covers the original signature, completeness and forbidden-decision failures. The historical three-way comparison used the original configuration. [Historical results](../release-decisions-2026-12-04/README.md) · [Explicit owner policy](policy.json)
