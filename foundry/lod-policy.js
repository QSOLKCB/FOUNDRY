// SPDX-License-Identifier: Apache-2.0
// Static LOD preview policy; no approval or collision authority.
import {inspectGLB,PREVIEW} from "./glb.js";
import {sha256} from "./lab-evidence.js";
export const MAX_MANIFEST=2*1024*1024;
const MIB=1024*1024;
const limits={triangles:PREVIEW.triangles,vertices:PREVIEW.vertices,dimension:PREVIEW.dimension,images:PREVIEW.images,bytes:PREVIEW.bytes,decodedBytes:64*MIB,textureBytes:89478486,materials:128,primitives:128,textures:32,bufferViewBytes:PREVIEW.bufferViewBytes};
const reduced={...limits,triangles:30000,dimension:2048,images:4,bytes:8*MIB};
const keys=Object.keys(limits),hash=x=>typeof x==="string"&&/^[a-f0-9]{64}$/.test(x);
const finite=(x,a,b)=>typeof x==="number"&&Number.isFinite(x)&&x>=a&&x<=b;
const int=(x,a,b)=>Number.isSafeInteger(x)&&x>=a&&x<=b;
const fields=(o,k)=>o&&typeof o==="object"&&!Array.isArray(o)&&Object.keys(o).length===k.length&&k.every(x=>Object.hasOwn(o,x));
const require=(ok,msg)=>{if(!ok)throw Error("LOD: "+msg);};
const vector=x=>Array.isArray(x)&&x.length===3&&x.every(v=>finite(v,-1e7,1e7));
export function validateFamily(m){
 require(fields(m,["format","sourceSha256","assessmentSha256","profileSha256","levels","sourceBounds","selection","residency","texturePolicy","disposition"])&&m.format==="foundry.lod-family.v1"&&hash(m.sourceSha256)&&hash(m.assessmentSha256)&&hash(m.profileSha256),"family schema");
 require(m.residency==="single"&&m.texturePolicy==="independent embedded textures; no shared GPU ownership"&&m.disposition==="local-preview-only","residency/approval policy");
 require(fields(m.selection,["maxSurfaceErrorM","minDwellFrames"])&&finite(m.selection.maxSurfaceErrorM,0,100)&&int(m.selection.minDwellFrames,1,120),"selection profile");
 const b=m.sourceBounds;
 require(fields(b,["min","max","dimensions"])&&vector(b.min)&&vector(b.max)&&Array.isArray(b.dimensions)&&b.dimensions.length===3&&b.min.every((v,k)=>b.max[k]>=v&&finite(b.dimensions[k],0,2e7)&&Math.abs(b.dimensions[k]-(b.max[k]-v))<=1e-8*Math.max(1,b.dimensions[k]))&&Math.max(...b.dimensions)>=1e-6,"source bounds");
 require(Array.isArray(m.levels)&&m.levels.length>=2&&m.levels.length<=5,"level count");
 const seen=new Set();
 for(const [i,l] of m.levels.entries()){
  const common=["index","sha256","metrics","asset","sampledErrorM","adjacentSampledErrorM","enterM","exitM"];
  require(fields(l,i?[...common,"originalReceiptSha256","adjacentReceiptSha256"]:common)&&l.index===i&&l.asset==="level-"+i+".glb"&&hash(l.sha256)&&!seen.has(l.sha256),"level identity/path");
  seen.add(l.sha256);
  require(fields(l.metrics,keys)&&keys.every(k=>int(l.metrics[k],["triangles","vertices","bytes","primitives","bufferViewBytes"].includes(k)?1:0,(i?reduced:limits)[k])),"level resource limits");
  require(finite(l.sampledErrorM,0,m.selection.maxSurfaceErrorM)&&finite(l.adjacentSampledErrorM,0,m.selection.maxSurfaceErrorM),"sampled error limit");
  if(!i){require(l.sha256===m.sourceSha256&&l.enterM===null&&l.exitM===null&&l.sampledErrorM===0&&l.adjacentSampledErrorM===0,"source identity");continue;}
  const p=m.levels[i-1];
  require(hash(l.originalReceiptSha256)&&hash(l.adjacentReceiptSha256)&&finite(l.enterM,.001,1e6)&&finite(l.exitM,.001,1e6)&&l.exitM<l.enterM&&(i===1||l.exitM>p.enterM),"transition bands/receipts");
  require(l.metrics.triangles<p.metrics.triangles&&keys.every(k=>l.metrics[k]<=p.metrics[k]),"nonmonotonic level metrics");
 }
 return m;
}
export async function admitManifest(buffer){
 require(buffer instanceof ArrayBuffer&&buffer.byteLength>0&&buffer.byteLength<=MAX_MANIFEST,"manifest bytes");
 const outer=JSON.parse(new TextDecoder("utf-8",{fatal:true}).decode(buffer));
 require(fields(outer,["format","payload","payloadSha256"])&&outer.format==="foundry.lod-manifest.v1"&&typeof outer.payload==="string"&&hash(outer.payloadSha256),"manifest envelope");
 require(await sha256(new TextEncoder().encode(outer.payload))===outer.payloadSha256,"manifest digest");
 return {family:validateFamily(JSON.parse(outer.payload)),manifestSha256:await sha256(buffer),payloadSha256:outer.payloadSha256};
}
export function initialSelection(){return {level:0,dwell:0};}
// Each call is one successful rendered frame. At most one adjacent step.
// A stricter interactive error ceiling can force a return toward LOD0;
// it cannot override the sealed manifest's permitted error ceiling.
export function selectLOD(family,state,distanceM,ceiling=family.selection.maxSurfaceErrorM){
 require(finite(distanceM,0,1e6)&&finite(ceiling,0,family.selection.maxSurfaceErrorM)&&state&&int(state.level,0,family.levels.length-1)&&int(state.dwell,0,120),"selection input");
 const current=family.levels[state.level],next=family.levels[state.level+1],dwell=Math.min(120,state.dwell+1);
 const allowed=l=>l.sampledErrorM<=ceiling&&l.adjacentSampledErrorM<=ceiling;
 // Tightening the error ceiling can invalidate a whole prefix. Return to
 // the original immediately rather than transiently selecting a forbidden
 // intermediate level. Normal distance-driven switches are adjacent/dwelled.
 if(state.level>0&&family.levels.slice(1,state.level+1).some(l=>!allowed(l)))return {level:0,dwell:0};
 if(dwell<family.selection.minDwellFrames)return {level:state.level,dwell};
 if(state.level>0&&distanceM<=current.exitM)return {level:state.level-1,dwell:0};
 if(next&&distanceM>=next.enterM&&allowed(next))return {level:state.level+1,dwell:0};
 return {level:state.level,dwell};
}
export function assetMetrics(buffer,report){
 // The same static inspector already admitted the complete immutable bytes.
 const len=new DataView(buffer).getUint32(12,true),g=JSON.parse(new TextDecoder().decode(new Uint8Array(buffer,20,len)));
 return {triangles:report.triangles,vertices:report.vertices,dimension:Math.max(0,...report.images.map(i=>Math.max(i.width,i.height))),images:report.images.length,bytes:report.bytes,decodedBytes:report.rgbaBytes,textureBytes:report.estimatedTextureBytes,materials:(g.materials??[]).length,primitives:report.primitives,textures:(g.textures??[]).length,bufferViewBytes:report.bufferViewBytes};
}
export async function admitLevel(buffer,level,maxTextureSize=PREVIEW.dimension){
 require(buffer instanceof ArrayBuffer&&buffer.byteLength===level.metrics.bytes,"asset size mismatch");
 const report=inspectGLB(buffer,{maxTextureSize}),metrics=assetMetrics(buffer,report);
 require(await sha256(buffer)===level.sha256,"asset digest mismatch");
 require(keys.every(k=>metrics[k]===level.metrics[k]),"asset resource mismatch");
 return report;
}
export function pixelDifference(a,b){
 require(a instanceof Uint8Array&&b instanceof Uint8Array&&a.length===b.length&&a.length>0&&a.length%4===0&&a.length<=4*2097152,"pixel comparison budget");
 let sum=0,changed=0;
 for(let i=0;i<a.length;i+=4){
  const d=Math.abs(a[i]-b[i])+Math.abs(a[i+1]-b[i+1])+Math.abs(a[i+2]-b[i+2]);sum+=d;if(d)changed++;
 }
 return {rgbMae:sum/(a.length/4*3*255),changedFraction:changed/(a.length/4),pixels:a.length/4};
}
