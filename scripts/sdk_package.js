// SPDX-License-Identifier: Apache-2.0
// Local Bun authoring utility; no runtime dependency on Bun.
import {openSync,closeSync,fstatSync,readSync,writeFileSync,realpathSync,constants,mkdirSync} from "node:fs";
import {resolve,dirname,basename,sep} from "node:path";
import {fileURLToPath} from "node:url";
import {buildPackage} from "../sdk/builder.js";
import {LIMITS} from "../sdk/manifest.js";
import {admitManifest as admitLOD,admitLevel} from "../foundry/lod-policy.js";
const ROOT=realpathSync(fileURLToPath(new URL("..",import.meta.url)));
function read(path,limit){
 const fd=openSync(path,constants.O_RDONLY|constants.O_NONBLOCK);
 try{const s=fstatSync(fd);if(!s.isFile()||s.size<1||s.size>limit)throw Error("bounded regular input required");
  const out=new Uint8Array(s.size+1);let n=0;while(n<out.length){const k=readSync(fd,out,n,out.length-n,null);if(!k)break;n+=k;}if(n!==s.size)throw Error("input changed");return out.buffer.slice(0,n);
 }finally{closeSync(fd);}
}
async function main(){
 const [mode,input,output,assetId,...extra]=process.argv.slice(2);
 if(!["static","rigged","lod"].includes(mode)||!input||!output||!assetId||extra.length%2)throw Error("usage: sdk_package.js static|rigged|lod INPUT NEW-DIR ASSET-ID [RECEIPT-ROLE RECEIPT.json ...]");
 const provenance={origin:"owner-supplied local asset",author:null,licence:null,rightsStatus:"NOT REVIEWED"};
 let assets,selection=null,receipts=[],total=0;
 if(extra.length/2>(mode==="lod"?14:15))throw Error("receipt count");
 function bounded(path,limit){const bytes=read(path,Math.min(limit,LIMITS.packageBytes-total));total+=bytes.byteLength;return bytes;}
 for(let i=0;i<extra.length;i+=2)receipts.push({role:extra[i],bytes:bounded(extra[i+1],LIMITS.receipt)});
 if(mode==="lod"){
  const dir=realpathSync(input),{family}=await admitLOD(read(resolve(dir,"manifest.json"),LIMITS.manifest));
  const assessment=bounded(resolve(dir,"assessment.json"),LIMITS.receipt),parsed=JSON.parse(new TextDecoder().decode(assessment));
  if(parsed.receiptSha256!==family.assessmentSha256||parsed.profileSha256!==family.profileSha256)throw Error("LOD assessment identity mismatch");
  receipts.unshift({role:"lod-assessment",bytes:assessment});selection=family.selection;
  assets=[];
  for(const l of family.levels){const bytes=bounded(resolve(dir,l.asset),48*1024*1024);await admitLevel(bytes,l);
   if(l.index){const row=parsed.levels?.[l.index];if(row?.original?.equivalence?.receiptSha256!==l.originalReceiptSha256||row?.adjacent?.equivalence?.receiptSha256!==l.adjacentReceiptSha256)throw Error("LOD pair receipt identity mismatch");}
   assets.push({kind:"static",bytes,enterM:l.enterM,exitM:l.exitM,sampledErrorM:l.sampledErrorM,adjacentSampledErrorM:l.adjacentSampledErrorM});}
  const result=await buildPackage({assetId,assets,provenance,selection,receipts});
  for(const [i,l] of family.levels.entries())if(result.manifest.resources[i].sha256!==l.sha256)throw Error("LOD asset identity mismatch");
  return publish(output,result);
 }
 assets=[{kind:mode,bytes:bounded(input,48*1024*1024)}];
 return publish(output,await buildPackage({assetId,assets,provenance,selection,receipts}));
}
function publish(output,result){
 const dir=resolve(realpathSync(dirname(resolve(output))),basename(output));
 if(dir===ROOT||dir.startsWith(ROOT+sep))throw Error("package must remain outside checkout");
 mkdirSync(dir,{mode:0o700});
 for(const [path,bytes] of result.files)writeFileSync(resolve(dir,path),new Uint8Array(bytes),{flag:"wx",mode:0o600});
 writeFileSync(resolve(dir,"manifest.json"),new Uint8Array(result.manifestBytes),{flag:"wx",mode:0o600});
 console.log(JSON.stringify({manifestSha256:result.manifestSha256,levels:result.manifest.levels.length,disposition:result.manifest.disposition},null,2));
}
main().catch(e=>{console.error("AF-007: "+e.message);process.exitCode=1;});
