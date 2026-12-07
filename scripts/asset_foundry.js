// SPDX-License-Identifier: Apache-2.0
// bun scripts/asset_foundry.js inspect model.glb elite
// bun scripts/asset_foundry.js optimise source.glb output.glb elite
import {openSync,closeSync,fstatSync,readSync,constants,realpathSync,mkdtempSync,rmSync,linkSync,existsSync,writeFileSync,unlinkSync} from "node:fs";
import {createHash} from "node:crypto";
import {spawnSync} from "node:child_process";
import {resolve,dirname,join,basename,sep} from "node:path";
import {fileURLToPath} from "node:url";
import {inspectGLB,admitBudget,budgetIssues,runtimeIssues,previewIssues,BUDGETS,PREVIEW} from "../foundry/glb.js";
const root=fileURLToPath(new URL("../",import.meta.url));
function bounded(path,limit){
 const fd=openSync(path,constants.O_RDONLY|constants.O_NONBLOCK|constants.O_NOFOLLOW);
 try{
  const a=fstatSync(fd,{bigint:true});
  if(!a.isFile()||a.size<1n||a.size>BigInt(limit))throw Error("not a bounded regular file");
  const bytes=new Uint8Array(Number(a.size)+1);let n=0;
  while(n<bytes.length){const k=readSync(fd,bytes,n,bytes.length-n,null);if(!k)break;n+=k;}
  const b=fstatSync(fd,{bigint:true});
  if(n!==Number(a.size)||a.size!==b.size||a.mtimeNs!==b.mtimeNs||a.ctimeNs!==b.ctimeNs)throw Error("input changed during read");
  return bytes.subarray(0,n);
 }finally{closeSync(fd);}
}
function read(path,profile,sourceOnly=true){
 const data=bounded(path,PREVIEW.bytes),buffer=data.buffer.slice(data.byteOffset,data.byteOffset+data.byteLength);
 const report={...inspectGLB(buffer,{sourceOnly}),sha256:createHash("sha256").update(data).digest("hex")};
 return {format:"foundry.asset-inspection.v1",...report,profile,previewIssues:previewIssues(report),budgetIssues:budgetIssues(report,profile.budget),runtimeIssues:runtimeIssues(report,profile.budget,null),equivalence:"NOT RUN",disposition:"local-only"};
}
function main(args){
 const [mode,input,outputOrProfile,profileArg]=args;
 const selector=mode==="inspect"?outputOrProfile:profileArg;
 if(!input||!selector||!["inspect","optimise"].includes(mode)||args.length!==(mode==="inspect"?3:4))throw Error("usage: inspect INPUT PRESET|PROFILE.json | optimise INPUT OUTPUT PRESET|PROFILE.json");
 const preset=Object.hasOwn(BUDGETS,selector);
 if(!preset&&!selector.endsWith(".json"))throw Error("unknown profile; use preset or budget JSON file");
 let definition=selector;
 if(!preset){
  definition=JSON.parse(new TextDecoder("utf-8",{fatal:true}).decode(bounded(selector,4096)));
 }
 const profile={format:"foundry.budget-profile.v1",name:preset?selector:"custom",budget:admitBudget(definition)};
 const source=resolve(input),before=read(source,profile);
 if(mode==="inspect"){console.log(JSON.stringify(before,null,2));return;}
 const output=join(realpathSync(dirname(resolve(outputOrProfile))),basename(outputOrProfile)),checkout=realpathSync(root);
 if(output===checkout||output.startsWith(checkout+sep))throw Error("private output must be outside checkout");
 if(!output.toLowerCase().endsWith(".glb")||existsSync(output)||source===output)throw Error("output must be a new .glb path");
 const pending=output.slice(0,-4)+".pending.glb",receipt=pending+".json";
 if(existsSync(pending)||existsSync(receipt))throw Error("pending candidate already exists");
 const temp=mkdtempSync(join(dirname(output),".foundry-")),candidate=join(temp,"candidate.glb"),budget=profile.budget;
 try{
  const version=spawnSync("blender",["--version"],{encoding:"utf8",timeout:10000});
  if(version.error||version.status!==0)throw Error("Blender CLI unavailable; install locally or inspect without optimisation");
  const snapshot=join(temp,"source.glb"),sourceBytes=bounded(source,PREVIEW.bytes);
  if(createHash("sha256").update(sourceBytes).digest("hex")!==before.sha256)throw Error("source changed before optimisation");
  writeFileSync(snapshot,sourceBytes,{flag:"wx"});
  const result=spawnSync("blender",["--background","--factory-startup","--disable-autoexec","--python-exit-code","1","--python",join(root,"scripts/foundry_blender.py"),"--",snapshot,candidate,String(budget.triangles),String(budget.dimension)],{stdio:["ignore","inherit","inherit"],timeout:600000});
  if(result.error||result.status!==0)throw Error("Blender optimisation failed: "+(result.error?.message??result.status));
  const after=read(candidate,profile,false);
  if(after.budgetIssues.length)throw Error("output budget rejected: "+after.budgetIssues.join(", "));
  if(read(source,profile).sha256!==before.sha256)throw Error("source changed during optimisation");
  // No equivalence is claimed. Only a clearly quarantined local candidate
  // is retained; the requested final output is never created by optimise.
  const record={format:"foundry.optimisation.v1",tool:version.stdout.split("\n")[0],settings:{backend:"blender",triangles:budget.triangles,dimension:budget.dimension,decimationMargin:.94},before,after,pending,requestedOutput:output,equivalence:"NOT RUN",disposition:"UNREVIEWED — not admitted or published; visual/geometric equivalence and redistribution review required"};
  linkSync(candidate,pending);
  try{writeFileSync(receipt,JSON.stringify(record,null,2)+"\n",{flag:"wx"});}catch(e){unlinkSync(pending);throw e;}
  console.log(JSON.stringify(record,null,2));
 }finally{rmSync(temp,{recursive:true,force:true});}
}
try{main(process.argv.slice(2));}catch(e){console.error(e.message);process.exitCode=1;}
