#!/usr/bin/env node
// Independent per-row trace of the authentication and statement checks.
//
// Gate v1.1.0 reports every authentication-stage failure with one generic
// reason, so a block alone does not show which check fired. This tracer
// re-derives, without the Gate's code, the first failing check for each row:
// signature, signer, statement type, subject binding (I1, I2) and unknown
// predicate fields. Output: one JSON object per case on stdout.
"use strict";
const fs = require("node:fs");
const path = require("node:path");
const crypto = require("node:crypto");

const HERE = __dirname;
const V1 = "https://evals.intentsolutions.io/gate-result/v1";
const KNOWN = new Set([
  "gate_id", "gate_name", "gate_version", "gate_decision", "gate_reasons", "coverage",
  "policy_ref", "policy_hash", "input_hash", "evaluated_at", "runner", "commit_sha",
  "metadata", "failure_mode", "advisory_severity", "cost_record_ref",
  "replay_fidelity_level", "coverage_detail",
]);

const trusted = JSON.parse(fs.readFileSync(path.join(HERE, "config/trust.json"), "utf8")).publicKeyPem;
const untrusted = fs.readFileSync(path.join(HERE, "config/untrusted-signer.pub.pem"), "utf8");

function pae(type, bytes) {
  return Buffer.concat([
    Buffer.from(`DSSEv1 ${Buffer.byteLength(type)} ${type} ${bytes.length} `),
    bytes,
  ]);
}

function verifies(row, sig, key) {
  const env = row.dsseEnvelope;
  return crypto.verify("sha256", pae(env.payloadType, Buffer.from(env.payload, "base64")), key, Buffer.from(sig, "base64"));
}

function traceRow(row, index, rows) {
  const sigs = row.dsseEnvelope.signatures ?? [];
  if (sigs.length === 0) return "unsigned";
  const sig = sigs[0].sig;
  if (!verifies(row, sig, trusted)) {
    if (verifies(row, sig, untrusted)) return "signed-by-untrusted-key";
    const owner = rows.findIndex((other, j) => j !== index && (other.dsseEnvelope.signatures ?? []).length > 0 &&
      other.dsseEnvelope.signatures[0].sig === sig);
    if (owner >= 0) return `signature-belongs-to-row-${owner}`;
    return "signature-does-not-verify-over-payload";
  }
  const s = JSON.parse(Buffer.from(row.dsseEnvelope.payload, "base64"));
  if (s.predicateType !== V1) return "predicate-type-not-gate-result-v1";
  if (s.subject[0].name !== s.predicate.gate_id) return "subject-name-differs-from-gate_id (I1)";
  if (`sha256:${s.subject[0].digest.sha256}` !== s.predicate.input_hash) return "subject-digest-differs-from-input_hash (I2)";
  const unknown = Object.keys(s.predicate).filter((k) => !KNOWN.has(k));
  if (unknown.length) return `unknown-predicate-field:${unknown.join(",")}`;
  return "ok";
}

for (const name of fs.readdirSync(path.join(HERE, "cases")).sort()) {
  const { rows } = JSON.parse(fs.readFileSync(path.join(HERE, "cases", name, "signed-rows.json"), "utf8"));
  console.log(JSON.stringify({ id: name, rows: rows.map((r, i) => traceRow(r, i, rows)) }));
}
