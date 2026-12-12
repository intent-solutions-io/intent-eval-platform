#!/usr/bin/env node
// Builds the signed negative-control cases once. No network.
//
// Reuses the frozen December 4 fixture module for statement shape and DSSE
// signing. Both synthetic P-256 keys are generated in a temporary directory
// that is deleted before exit, so only the public key in config/trust.json
// survives. Re-running needs an empty cases/ and config/ and produces new
// signatures and a new public key; the committed cases are the frozen record.
"use strict";
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const crypto = require("node:crypto");
const fx = require("../release-decisions-2026-12-04/gate/fixtures.cjs");

const HERE = __dirname;
const CASES = path.join(HERE, "cases");
const CONFIG = path.join(HERE, "config");
const sha = (text) => crypto.createHash("sha256").update(text).digest("hex");

const POLICY = {
  required_gates: ["bench:ci:build", "bench:ci:test"],
  forbid_decisions: ["fail", "error"],
  descriptive_metadata_gates: ["bench:ci:notes"],
};

function row(gateId, edit = () => {}) {
  const s = fx.statement(gateId);
  edit(s);
  return s;
}

function build(keyDir) {
  const sign = (s, who = "trusted") => fx.signStatement(s, keyDir, who);
  const good = () => [sign(row("bench:ci:build")), sign(row("bench:ci:test"))];
  const withTest = (edit, who) => [sign(row("bench:ci:build")), sign(row("bench:ci:test", edit), who)];

  const cases = {};
  cases["allow-baseline"] = good();
  cases["allow-optional-advisory"] = [
    ...good(),
    sign(row("bench:ci:lint", (s) => {
      s.predicate.gate_decision = "advisory";
      s.predicate.advisory_severity = "warn";
      s.predicate.gate_reasons = ["two style warnings"];
    })),
  ];
  cases["allow-descriptive-metadata"] = [
    ...good(),
    sign(row("bench:ci:notes", (s) => { s.predicate.metadata = { provider: "stub" }; })),
  ];

  const tampered = good();
  const payload = JSON.parse(Buffer.from(tampered[1].dsseEnvelope.payload, "base64"));
  payload.predicate.gate_reasons = ["edited after signing"];
  tampered[1].dsseEnvelope.payload = Buffer.from(JSON.stringify(payload)).toString("base64");
  cases["refuse-tampered-payload"] = tampered;

  cases["refuse-untrusted-signer"] = withTest(() => {}, "other");

  const swapped = good();
  swapped[1].dsseEnvelope.signatures = swapped[0].dsseEnvelope.signatures;
  cases["refuse-swapped-signature"] = swapped;

  const unsigned = good();
  unsigned[1].dsseEnvelope.signatures = [];
  cases["refuse-unsigned-row"] = unsigned;

  cases["refuse-subject-name-mismatch"] = withTest((s) => { s.subject[0].name = "bench:ci:other"; });
  cases["refuse-input-hash-mismatch"] = withTest((s) => { s.predicate.input_hash = "sha256:" + sha("other bytes"); });
  cases["refuse-missing-required"] = [sign(row("bench:ci:build"))];
  cases["refuse-required-error"] = withTest((s) => {
    s.predicate.gate_decision = "error";
    s.predicate.gate_reasons = ["runner lost its workspace"];
  });
  cases["refuse-required-fail"] = withTest((s) => {
    s.predicate.gate_decision = "fail";
    s.predicate.gate_reasons = ["3 tests failed"];
  });
  cases["refuse-required-advisory"] = withTest((s) => {
    s.predicate.gate_decision = "advisory";
    s.predicate.advisory_severity = "warn";
    s.predicate.gate_reasons = ["flaky suite quarantined"];
  });
  cases["refuse-stub-metadata-on-required"] = withTest((s) => { s.predicate.metadata = { provider: "stub" }; });
  cases["refuse-wrong-predicate-type"] = withTest((s) => {
    s.predicateType = "https://evals.intentsolutions.io/gate-result/v9";
  });
  cases["gap-unknown-later-field"] = withTest((s) => { s.predicate.future_minor_field = { trials: 5 }; });
  cases["gap-wrong-revision"] = withTest((s) => { s.predicate.commit_sha = "c".repeat(40); });
  cases["gap-wrong-artifact"] = withTest((s) => {
    const other = sha("a different artifact");
    s.subject[0].digest.sha256 = other;
    s.predicate.input_hash = "sha256:" + other;
  });
  cases["gap-required-pass-nothing-evaluated"] = withTest((s) => {
    s.predicate.coverage = { dimensions_evaluated: [], dimensions_skipped: ["static"] };
  });
  return cases;
}

function main() {
  for (const dir of [CASES, CONFIG]) {
    if (fs.existsSync(dir) && fs.readdirSync(dir).length) throw Error(`${dir} must be empty`);
  }
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "controls-keys-"));
  const keyDir = path.join(tmp, "keys");
  const scratchConfig = path.join(tmp, "config");
  try {
    fx.init(keyDir, scratchConfig);
    fs.mkdirSync(CONFIG, { recursive: true });
    fs.copyFileSync(path.join(scratchConfig, "trust.json"), path.join(CONFIG, "trust.json"));
    // Public key of the deliberately untrusted signer. Not admitted by trust.json;
    // kept only so trace.cjs can name the signer of the untrusted-signer control.
    fs.copyFileSync(path.join(keyDir, "other.pub.pem"), path.join(CONFIG, "untrusted-signer.pub.pem"));
    fs.writeFileSync(path.join(CONFIG, "policy.json"), JSON.stringify(POLICY, null, 2) + "\n");
    for (const [name, rows] of Object.entries(build(keyDir))) fx.writeCase(path.join(CASES, name), keyDir, rows);
  } finally {
    fs.rmSync(tmp, { recursive: true, force: true });
  }
}

if (require.main === module) main();
