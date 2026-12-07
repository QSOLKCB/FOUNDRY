// SPDX-License-Identifier: Apache-2.0
import {MANIFEST_FORMAT,assert,sha256,canonical,utf8,describeAsset,validateManifest,LIMITS} from "./manifest.js";
import {receiptSubject,validateReceipt} from "./runtime.js";
// Authoring helper only. Runtime never needs this module.
export async function buildPackage({assetId,assets,provenance,selection=null,receipts=[]}){
 assert(Array.isArray(assets)&&assets.length>=1&&assets.length<=5&&Array.isArray(receipts)&&receipts.length<=15,"builder inputs");
 const resources=[],levels=[],refs=[],files=new Map();let total=0;
 async function add(path,kind,input){
  assert(input instanceof ArrayBuffer&&input.byteLength>0&&input.byteLength<=(kind==="receipt"?LIMITS.receipt:48*1024*1024),"builder resource bytes");
  total+=input.byteLength;assert(total<=LIMITS.packageBytes,"package byte budget");
  const bytes=input.slice(0),sha=await sha256(bytes);files.set(path,bytes);resources.push({path,kind,bytes:bytes.byteLength,sha256:sha});return bytes;
 }
 for(const [i,a] of assets.entries()){
  const path="level-"+i+".glb",bytes=await add(path,"glb",a.bytes),descriptor=await describeAsset(bytes,a.kind??"static");
  levels.push({index:i,path,descriptor,enterM:i?a.enterM:null,exitM:i?a.exitM:null,sampledErrorM:i?a.sampledErrorM:0,adjacentSampledErrorM:i?a.adjacentSampledErrorM:0});
 }
 for(const [i,ref] of receipts.entries()){
  const path="receipt-"+i+".json",bytes=await add(path,"receipt",ref.bytes),data=JSON.parse(new TextDecoder("utf-8",{fatal:true}).decode(bytes));
  refs.push({path,role:ref.role,format:data.format,subjectSha256:receiptSubject(data,ref.role)});
 }
 const manifest=validateManifest({format:MANIFEST_FORMAT,sdkMajor:0,assetId,sourceSha256:resources[0].sha256,units:"metres",axes:"glTF right-handed Y-up",
  provenance,resources,levels,selection,receipts:refs,disposition:"local-preview-only"});
 for(const ref of refs)validateReceipt(files.get(ref.path),ref,manifest);
 const bytes=utf8.encode(canonical(manifest));assert(bytes.byteLength<=LIMITS.manifest,"manifest byte budget");
 return {manifest,manifestBytes:bytes.buffer,manifestSha256:await sha256(bytes),files};
}
