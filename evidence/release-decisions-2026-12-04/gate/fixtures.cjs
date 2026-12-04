#!/usr/bin/env node
// Fixture construction only. No network, external dependencies or scored cases.
"use strict";
const fs = require("node:fs");
const path = require("node:path");
const crypto = require("node:crypto");
const type = "application/vnd.in-toto+json";
const required = ["bench:ci:build", "bench:ci:test"];
const policy = { required_gates: required, forbid_decisions: ["fail", "error"] };
const hint = "h2h-synthetic-key";
const writeJson = (file, object) => fs.writeFileSync(file, JSON.stringify(object, null, 2) + "\n");
function init(keyDir, configDir) {
  if (!keyDir || !configDir || path.resolve(keyDir) === path.resolve(configDir))
    throw Error("supply separate fresh key and protected config directories");
  // Refuse to overwrite any key or policy during replay.
  for (const dir of [keyDir, configDir]) {
    if (fs.existsSync(dir) && fs.readdirSync(dir).length) throw Error("setup directory must be empty");
  }
  for (const dir of [keyDir, configDir]) fs.mkdirSync(dir, {recursive:true, mode:0o700});
  for (const label of ["trusted","other"]) {
    const kp = crypto.generateKeyPairSync("ec", {namedCurve:"prime256v1"});
    const pem = kp.publicKey.export({format:"pem", type:"spki"});
    fs.writeFileSync(path.join(keyDir, label + ".pem"), kp.privateKey.export({format:"pem", type:"pkcs8"}), {mode:0o600,flag:"wx"});
    fs.writeFileSync(path.join(keyDir, label + ".pub.pem"), pem, {flag:"wx"});
    if (label === "trusted") writeJson(path.join(configDir,"trust.json"), {
      kind:"key",keyHint:hint,publicKeyPem:pem,status:"active",
      notBefore:"2020-01-01T00:00:00Z",notAfter:"2099-01-01T00:00:00Z",requireInclusion:false,
    });
  }
  writeJson(path.join(configDir,"policy.json"), policy);
}
function statement(gateId, decision="pass") {
  const digest = crypto.createHash("sha256").update("development artifact bytes").digest("hex");
  const hash = crypto.createHash("sha256").update("benchmark gate policy").digest("hex");
  return {
    _type:"https://in-toto.io/Statement/v1", subject:[{name:gateId,digest:{sha256:digest}}],
    predicateType:"https://evals.intentsolutions.io/gate-result/v1",
    predicate:{gate_id:gateId,gate_name:gateId.split(":").pop(),gate_version:"1.0.0",
      gate_decision:decision,gate_reasons:[],coverage:{dimensions_evaluated:["static"],dimensions_skipped:[]},
      policy_ref:"sha256:"+hash+":tests/TESTING.md",policy_hash:"sha256:"+hash,input_hash:"sha256:"+digest,
      evaluated_at:"2026-06-10T12:00:00Z",runner:"github-actions@1.0.0",commit_sha:"b".repeat(40)},
  };
}
function signStatement(statementOrPayloadBuffer, keyDir, which="trusted", options={}) {
  if (!["trusted","other"].includes(which)) throw Error("unknown synthetic signer");
  const bytes = Buffer.isBuffer(statementOrPayloadBuffer) ? statementOrPayloadBuffer : Buffer.from(JSON.stringify(statementOrPayloadBuffer));
  const payloadType = options.payloadType ?? type;
  const keyHint = options.keyHint ?? hint;
  const pae = Buffer.concat([Buffer.from("DSSEv1 "+Buffer.byteLength(payloadType)+" "+payloadType+" "+bytes.length+" "),bytes]);
  const sig = crypto.sign("sha256",pae,fs.readFileSync(path.join(keyDir,which+".pem"))).toString("base64");
  return {mediaType:"application/vnd.dev.sigstore.bundle.v0.3+json",
    verificationMaterial:{publicKey:{hint:keyHint},timestampVerificationData:{}},
    dsseEnvelope:{payload:bytes.toString("base64"),payloadType,signatures:[{keyid:options.keyid ?? keyHint,sig}]}};
}
function writeCase(caseDir, keyDir, rows) {
  fs.mkdirSync(caseDir,{recursive:true});
  writeJson(path.join(caseDir,"signed-rows.json"),{format:"sigstore-dsse-rows/v1",rows});
}
module.exports={init,statement,signStatement,writeCase,required,policy};
if (require.main===module) {
  const [op,...args]=process.argv.slice(2);
  if (op==="init" && args.length===2) init(...args);
  else if (op==="dev" && args.length===2) writeCase(args[1],args[0],required.map(id=>signStatement(statement(id),args[0])));
  else { console.error("usage: node fixtures.cjs init KEYDIR CONFIGDIR | dev KEYDIR CASEDIR");process.exitCode=2; }
}
