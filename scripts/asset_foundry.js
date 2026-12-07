// SPDX-License-Identifier: Apache-2.0
// bun scripts/asset_foundry.js inspect model.glb elite
// bun scripts/asset_foundry.js optimise source.glb output.glb elite
import {readFileSync,statSync,mkdtempSync,rmSync,linkSync,existsSync,writeFileSync,unlinkSync} from "node:fs";
import {createHash} from "node:crypto";
import {spawnSync} from "node:child_process";
import {resolve,dirname,join} from "node:path";
import {fileURLToPath} from "node:url";
import {inspectGLB,budgetIssues,runtimeIssues,previewIssues,BUDGETS,PREVIEW} from "../foundry/glb.js";
const root=fileURLToPath(new URL("../",import.meta.url));
function read(path,category,sourceOnly=true){
 const st=statSync(path);if(!st.isFile()||st.size>PREVIEW.bytes)throw Error("not a bounded GLB file");
 const data=readFileSync(path),buffer=data.buffer.slice(data.byteOffset,data.byteOffset+data.byteLength);
 const report={...inspectGLB(buffer,{sourceOnly}),sha256:createHash("sha256").update(data).digest("hex")};
 return {...report,category,previewIssues:previewIssues(report),budgetIssues:budgetIssues(report,category),runtimeIssues:runtimeIssues(report,category,null),disposition:"local-only"};
}
function main(args){
 const [mode,input,outputOrCategory,categoryArg]=args;
 const category=mode==="inspect"?outputOrCategory:categoryArg;
 if(!input||!Object.hasOwn(BUDGETS,category)||!["inspect","optimise"].includes(mode)||args.length!==(mode==="inspect"?3:4))throw Error("usage: inspect INPUT CATEGORY | optimise INPUT OUTPUT CATEGORY");
 const source=resolve(input),before=read(source,category);
 if(mode==="inspect"){console.log(JSON.stringify(before,null,2));return;}
 const output=resolve(outputOrCategory);
 if(!output.toLowerCase().endsWith(".glb")||existsSync(output)||source===output)throw Error("output must be a new .glb path");
 const pending=output.slice(0,-4)+".pending.glb",receipt=pending+".json";
 if(existsSync(pending)||existsSync(receipt))throw Error("pending candidate already exists");
 const temp=mkdtempSync(join(dirname(output),".foundry-")),candidate=join(temp,"candidate.glb"),budget=BUDGETS[category];
 try{
  const version=spawnSync("blender",["--version"],{encoding:"utf8",timeout:10000});
  if(version.error||version.status!==0)throw Error("Blender CLI unavailable; install locally or inspect without optimisation");
  const result=spawnSync("blender",["--background","--factory-startup","--disable-autoexec","--python-exit-code","1","--python",join(root,"scripts/foundry_blender.py"),"--",source,candidate,String(budget.triangles),String(budget.dimension)],{stdio:["ignore","inherit","inherit"],timeout:600000});
  if(result.error||result.status!==0)throw Error("Blender optimisation failed: "+(result.error?.message??result.status));
  const after=read(candidate,category,false);
  if(after.budgetIssues.length)throw Error("output budget rejected: "+after.budgetIssues.join(", "));
  if(read(source,category).sha256!==before.sha256)throw Error("source changed during optimisation");
  // No equivalence is claimed. Only a clearly quarantined local candidate
  // is retained; the requested final output is never created by optimise.
  const record={format:"blacksector.optimisation.v2",tool:version.stdout.split("\n")[0],before,after,pending,requestedOutput:output,equivalence:"NOT RUN",disposition:"UNREVIEWED — not admitted or published; visual/geometric equivalence and redistribution review required"};
  linkSync(candidate,pending);
  try{writeFileSync(receipt,JSON.stringify(record,null,2)+"\n",{flag:"wx"});}catch(e){unlinkSync(pending);throw e;}
  console.log(JSON.stringify(record,null,2));
 }finally{rmSync(temp,{recursive:true,force:true});}
}
try{main(process.argv.slice(2));}catch(e){console.error(e.message);process.exitCode=1;}
