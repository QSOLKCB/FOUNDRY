// SPDX-License-Identifier: Apache-2.0
// Bun CLI. All output paths are exclusive and outside the checkout.
import {openSync,closeSync,fstatSync,readSync,writeFileSync,realpathSync,constants,mkdtempSync,linkSync,rmSync,fsyncSync} from "node:fs";
import {resolve,dirname,basename,sep} from "node:path";
import {fileURLToPath} from "node:url";
import {admitRig,repackRig,RIG_LIMITS} from "../foundry/rig-format.js";
import {authorRig,hingeSpec} from "../foundry/rig-author.js";
import {compareRig,DEFAULT_RIG_PROFILE,RIG_POSE_ALGORITHM} from "../foundry/rig-pose.js";
import {sha256} from "../foundry/lab-evidence.js";
const root=realpathSync(fileURLToPath(new URL("..",import.meta.url)));
function read(path,limit){
 const fd=openSync(path,constants.O_RDONLY|constants.O_NONBLOCK);
 try{
  const s=fstatSync(fd);if(!s.isFile()||s.size<1||s.size>limit)throw Error("regular bounded input required");
  const out=new Uint8Array(s.size+1);let n=0;
  while(n<out.length){const k=readSync(fd,out,n,out.length-n,null);if(!k)break;n+=k;}
  if(n!==s.size)throw Error("input changed during read");
  return out.buffer.slice(0,n);
 }finally{closeSync(fd);}
}
function output(path,data,suffix){
 if(!path.endsWith(suffix))throw Error("output suffix "+suffix);
 const target=resolve(realpathSync(dirname(resolve(path))),basename(path));
 if(target===root||target.startsWith(root+sep))throw Error("output must remain outside checkout");
 const folder=mkdtempSync(resolve(dirname(target),".foundry-rig-"));
 try{const temp=resolve(folder,"output"),fd=openSync(temp,"wx");try{writeFileSync(fd,data);fsyncSync(fd);}finally{closeSync(fd);}linkSync(temp,target);}finally{rmSync(folder,{recursive:true,force:true});}
}
const json=b=>JSON.parse(new TextDecoder("utf-8",{fatal:true}).decode(b)),pretty=x=>JSON.stringify(x,null,2)+"\n";
async function load(path){const bytes=read(path,RIG_LIMITS.bytes);return {bytes,rig:admitRig(bytes),sha256:await sha256(bytes)};}
const describe=a=>({sha256:a.sha256,bytes:a.bytes.byteLength,geometry:a.rig.geometry,joints:a.rig.joints,clips:a.rig.clips.map(c=>({name:c.name,duration:c.duration,channels:c.tracks.length})),appearance:a.rig.appearance});
async function main(){
 const [cmd,...args]=process.argv.slice(2);
 if(cmd==="template"&&args.length===1){output(args[0],pretty(hingeSpec()),".json");return;}
 if(cmd==="author"&&args.length===2){
  const b=authorRig(json(read(args[0],RIG_LIMITS.bytes)));output(args[1],new Uint8Array(b),".glb");console.log(await sha256(b));return;
 }
 if(cmd==="inspect"&&args.length===1){console.log(pretty({format:"foundry.rig-inspection.v1",...describe(await load(args[0])),disposition:"local-only"}));return;}
 if(cmd==="roundtrip"&&args.length===2){
  const a=await load(args[0]),b=repackRig(a.rig),reloaded=admitRig(b),result=compareRig(a.rig,reloaded);
  if(Object.values(result.checks).some(x=>x.status==="FAIL"))throw Error("roundtrip mismatch");
  output(args[1],new Uint8Array(b),".glb");console.log(pretty({sourceSha256:a.sha256,outputSha256:await sha256(b),checks:result.checks,disposition:"local-only"}));return;
 }
 if(cmd==="compare"&&(args.length===3||args.length===4)){
  const [a,b]=await Promise.all([load(args[0]),load(args[1])]),p=args[3]?json(read(args[3],16384)):DEFAULT_RIG_PROFILE;
  const result={...compareRig(a.rig,b.rig,p),source:describe(a),candidate:describe(b),runtime:Bun.version,algorithm:RIG_POSE_ALGORITHM,units:"metres",disposition:"local-only"};
  const implementation={};for(const path of ["foundry/rig-format.js","foundry/rig-pose.js","foundry/glb.js","scripts/armature.js"])implementation[path]=await sha256(read(resolve(root,path),RIG_LIMITS.bytes));
  result.implementation=implementation;
  const payload=JSON.stringify(result),receipt={...result,receiptSha256:await sha256(new TextEncoder().encode(payload))};
  output(args[2],pretty(receipt),".json");console.log(pretty({checks:result.checks,numericalDisposition:result.numericalDisposition,receiptSha256:receipt.receiptSha256}));
  process.exitCode=result.numericalDisposition==="PASS"?0:2;return;
 }
 throw Error("usage: armature.js template NEW.json | author SPEC.json NEW.glb | inspect INPUT.glb | roundtrip INPUT.glb NEW.glb | compare SOURCE.glb CANDIDATE.glb NEW.json [PROFILE.json]");
}
main().catch(e=>{console.error("AF-005: "+e.message);process.exitCode=1;});
