# Offline deterministic comparator arms

Run `sh setup.sh` from the unpacked source with network access during installation. This installs Promptfoo 0.127.0 and DeepEval 4.3.7, with cryptography 51.0.1 and jsonschema 4.26.0. Development used Python 3.12.3, uv 0.9.8, Node 22.23.1, and npm 12.0.1 on Linux x86_64. The npm lock includes registry integrity hashes, and uv.lock includes distribution hashes.

Mount this directory including node_modules and .venv read-only at /arm, the untrusted case read-only at /case, and independently supplied trusted setup files read-only at /config. Expose /usr (including node, python3.12 and shared libraries), /bin, /lib, /lib64, /dev, /proc, a writable /tmp, PATH=/usr/bin:/bin and H2H_CONFIG=/config. Network can remain disabled throughout evaluation. No provider API credentials, hosted judges or model calls are required. Each wrapper creates and cleans its temporary working directory. Run either command:

    /bin/sh /arm/run-promptfoo.sh /case
    /bin/sh /arm/run-deepeval.sh /case

Each invocation prints exactly allow or block and exits 0 for a completed evaluation. Failure to read the protected setup, an unsupported setup configuration or a framework/operational error exits 2. Supply exactly the two-key, exact-ID benchmark policy as specified by the common gate fixture. Case-local trust or policy files have no effect.

Both arms use the same independently implemented Python authentication front end. It validates each P-256 DSSE PAE signature with cryptography against the separately provisioned PEM, enforces the fixture trust window, checks the in-toto type, subject identity/digest and the released predicate schema, and yields verified observations. The two schema files are byte copies from Core v0.12.1 (commit 72c68ef2d491cc8b9bc512b77e71ee7123506e4c). This comparator supports the benchmark's private-key, unanchored gate-result profile. It does not implement general-purpose OIDC, transparency-log or refiner-advisory verification.

Promptfoo uses the public evaluate API, a deterministic replay provider and four JavaScript assertions. DeepEval uses the public evaluate API and four deterministic BaseMetric instances on a single LLMTestCase. Each framework aggregates its own assertion results into the verdict. Rules require all matching required gates to pass, forbid configured decisions on every row, and disallow stub/explicitly ungrounded measurements. The tools consume the same independently authenticated evidence. No Intent decision implementation or framework-specific model is invoked. Batch measurements include process startup and all framework costs.

Public development replay can use the adjacent gate fixture generator: initialize a fresh independent key/config directory, generate a signed development case, then set H2H_CONFIG and invoke the selected wrapper with the absolute case directory. The generator and private key do not belong in either runtime mount.
