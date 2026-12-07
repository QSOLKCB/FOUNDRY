// SPDX-License-Identifier: Apache-2.0
import {test,expect} from "bun:test";
import {mkdtempSync,writeFileSync,readFileSync,rmSync,existsSync,mkdirSync,chmodSync} from "node:fs";
import {tmpdir} from "node:os";
import {join,resolve} from "node:path";
import {spawnSync} from "node:child_process";
import {createHash} from "node:crypto";
import {demoGLB} from "../foundry/demo.js";
const script=resolve("scripts/asset_foundry.js");
const digest=path=>createHash("sha256").update(readFileSync(path)).digest("hex");
const invoke=(args,env=process.env)=>spawnSync(process.execPath,[script,...args],{encoding:"utf8",env,timeout:15000});
test("native CLI inspect emits exact source identity and custom profile, rejects malformed input",()=>{
 const dir=mkdtempSync(join(tmpdir(),"foundry-cli-"));
 try{
  const source=join(dir,"original.glb"),profile=join(dir,"budget.json");
  writeFileSync(source,new Uint8Array(demoGLB()));
  writeFileSync(profile,JSON.stringify({triangles:3,dimension:128,images:0,bytes:8388608}));
  const result=invoke(["inspect",source,profile]);
  expect(result.status).toBe(0);const report=JSON.parse(result.stdout);
  expect(report.sha256).toBe(digest(source));expect(report.budgetIssues).toEqual(["triangles"]);expect(report.equivalence).toBe("NOT RUN");
  writeFileSync(profile,JSON.stringify({triangles:30001,dimension:128,images:0,bytes:8388608}));
  expect(invoke(["inspect",source,profile]).status).not.toBe(0);
  writeFileSync(source,"not a glb");expect(invoke(["inspect",source,"standard"]).status).not.toBe(0);
 }finally{rmSync(dir,{recursive:true,force:true});}
});
test("pending-only CLI publication with fake Blender; source intact, overwrite rejected, failure cleans staging",()=>{
 const dir=mkdtempSync(join(tmpdir(),"foundry-cli-")),bin=join(dir,"bin");
 try{
  mkdirSync(bin);const source=join(dir,"source.glb"),out=join(dir,"reduced.glb"),pending=join(dir,"reduced.pending.glb");
  writeFileSync(source,new Uint8Array(demoGLB()));const original=digest(source);
  // Test seam exercises actual subprocess and filesystem policy, NOT Blender fidelity.
  const fake=join(bin,"blender");
  writeFileSync(fake,'#!/bin/sh\nif [ "$1" = "--version" ]; then echo "Blender FAKE TEST"; exit 0; fi\nwhile [ "$1" != "--" ]; do shift; done\nshift\nif [ "$FOUNDRY_FAKE_FAIL" = "1" ]; then exit 7; fi\ncp "$1" "$2"\n');chmodSync(fake,0o755);
  const env={...process.env,PATH:bin+":"+process.env.PATH};
  const run=invoke(["optimise",source,out,"compact"],env);expect(run.status).toBe(0);
  const record=JSON.parse(readFileSync(pending+".json","utf8"));
  expect(record.format).toBe("foundry.optimisation.v1");expect(record.equivalence).toBe("NOT RUN");
  expect(existsSync(out)).toBe(false);expect(digest(source)).toBe(original);expect(digest(pending)).toBe(original);
  expect(invoke(["optimise",source,out,"compact"],env).status).not.toBe(0);
  const failed=join(dir,"failed.glb");expect(invoke(["optimise",source,failed,"compact"],{...env,FOUNDRY_FAKE_FAIL:"1"}).status).not.toBe(0);
  expect(existsSync(join(dir,"failed.pending.glb"))).toBe(false);
 }finally{rmSync(dir,{recursive:true,force:true});}
});
