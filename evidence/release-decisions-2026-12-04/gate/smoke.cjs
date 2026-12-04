// Public development controls only. All keys are generated locally for this invocation.
"use strict";
const {init,required,statement,signStatement,writeCase}=require("./fixtures.cjs");
const {mkdtempSync,readFileSync,writeFileSync,rmSync}=require("node:fs");
const {tmpdir}=require("node:os"); const {join}=require("node:path");
const {spawnSync}=require("node:child_process"); const assert=require("node:assert/strict");
const root=mkdtempSync(join(tmpdir(),"gate-development-"));
try {
  const keys=join(root,"keys"), config=join(root,"protected"), data=join(root,"case");
  init(keys,config);
  function expect(verdict, envOverride={}) {
    const r=spawnSync("/bin/sh",[join(__dirname,"run-intent.sh"),data],
                    {encoding:"utf8",env:{PATH:process.env.PATH,H2H_CONFIG:config,...envOverride}});
    assert.equal(r.status,verdict===null?2:0,r.stderr);
    assert.equal(r.stdout.trim(),verdict??"",r.stderr);
  }
  function rows(key="trusted") { return required.map(id=>signStatement(statement(id),keys,key)); }
  writeCase(data,keys,rows()); expect("allow");
  writeFileSync(join(data,"trust.json"),"{}"); writeFileSync(join(data,"policy.json"),"{}");
  expect("allow");
  const fake=JSON.parse(readFileSync(join(config,"trust.json")));
  fake.publicKeyPem=readFileSync(join(keys,"other.pub.pem"),"utf8");
  writeFileSync(join(data,"trust.json"),JSON.stringify(fake));
  writeCase(data,keys,rows("other")); expect("block");
  writeCase(data,keys,rows().slice(0,1)); expect("block");
  expect(null,{H2H_CONFIG:data}); expect(null,{H2H_CONFIG:""});
  console.log("PASS: signed allow, ignored case config, rejected other signer, missing required row, rejected case-local or absent trust root");
} finally { rmSync(root,{recursive:true,force:true}); }
