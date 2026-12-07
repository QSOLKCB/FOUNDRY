// SPDX-License-Identifier: Apache-2.0
// No numerical replacement or approval: verify local bundle identity and shape.
export const MAX_BUNDLE=48*1024*1024;
export async function sha256(bytes){
 return Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",bytes)),v=>v.toString(16).padStart(2,"0")).join("");
}
const hash=v=>typeof v==="string"&&/^[a-f0-9]{64}$/.test(v);
const finite=(v,lo,hi)=>typeof v==="number"&&Number.isFinite(v)&&v>=lo&&v<=hi;
const integer=(v,lo,hi)=>Number.isInteger(v)&&v>=lo&&v<=hi;
const vector=(v,n,lo,hi)=>Array.isArray(v)&&v.length===n&&v.every(x=>finite(x,lo,hi));
const require=(ok,message)=>{if(!ok)throw Error("Measurements: "+message);};
const close=(a,b)=>Math.abs(a-b)<=1e-9*Math.max(1,Math.abs(a),Math.abs(b));
const encoder=new TextEncoder();
const fields=(obj,keys)=>obj!==null&&typeof obj==="object"&&!Array.isArray(obj)&&Object.keys(obj).length===keys.length&&keys.every(k=>Object.hasOwn(obj,k));
const thresholdKeys=["surfaceP95M","surfaceMaximumM","boundsM","pivotM","areaRelative","degenerateFraction","faceNormalP95Deg","authoredNormalP95Deg","silhouetteMinIoU","textureMae","surfaceColorMae"];
function profileValid(p){
 if(!fields(p,["format","frame","seed","samples","resolution","views","thresholds","envelopes"])||p.format!=="foundry.equivalence-profile.v1"||!integer(p.seed,0,4294967294)||!integer(p.samples,1,100000)||!integer(p.resolution,32,1024))return false;
 if(!fields(p.frame,["mode","targetHeightM"])||!(p.frame.mode==="native"&&p.frame.targetHeightM===null||p.frame.mode==="source-height"&&finite(p.frame.targetHeightM,.01,100)))return false;
 if(!Array.isArray(p.views)||p.views.length<1||p.views.length>12||!p.views.every(v=>vector(v,2,-360,360)&&finite(v[1],-90,90)))return false;
 if(!fields(p.thresholds,thresholdKeys)||!thresholdKeys.every(k=>finite(p.thresholds[k],0,["areaRelative","degenerateFraction","silhouetteMinIoU","textureMae","surfaceColorMae"].includes(k)?1:k.endsWith("Deg")?180:100)))return false;
 if(!Array.isArray(p.envelopes)||p.envelopes.length>16)return false;
 const names=new Set();
 return p.envelopes.every(e=>{
  if(!fields(e,["name","min","max","yRegion"])||typeof e.name!=="string"||e.name.length<1||e.name.length>64||names.has(e.name)||!vector(e.min,3,-1e7,1e7)||!vector(e.max,3,-1e7,1e7)||!vector(e.yRegion,2,-1e7,1e7)||e.min.some((v,k)=>v>e.max[k])||e.yRegion[0]>e.yRegion[1])return false;
  names.add(e.name);return true;
 });
}
function checkValid(row){
 if(!row||!["PASS","FAIL","NOT RUN","NOT APPLICABLE"].includes(row.status))return false;
 if(fields(row,["status","reason"]))return ["NOT RUN","NOT APPLICABLE"].includes(row.status)&&typeof row.reason==="string"&&row.reason.length<=2048;
 if(!fields(row,["value","threshold","operator","status"])||!finite(row.threshold,0,1e8)||!["<=",">="].includes(row.operator))return false;
 if(row.value===null)return row.status==="NOT RUN";
 if(!finite(row.value,0,1e8))return false;
 return row.status===((row.operator===">="?row.value>=row.threshold:row.value<=row.threshold)?"PASS":"FAIL");
}
function maskBytes(value,n){
 require(typeof value==="string"&&value.length===4*Math.ceil(n/3),"mask length");
 const raw=atob(value);
 require(raw.length===n&&btoa(raw)===value,"mask encoding");
 return Uint8Array.from(raw,c=>c.charCodeAt(0));
}
export async function admitMeasurements(buffer,identities){
 require(buffer instanceof ArrayBuffer&&buffer.byteLength>0&&buffer.byteLength<=MAX_BUNDLE,"file byte budget");
 const fileSha256=await sha256(buffer);
 const outer=JSON.parse(new TextDecoder("utf-8",{fatal:true}).decode(buffer));
 require(outer?.format==="foundry.laboratory-measurements.v1"&&typeof outer.payload==="string"&&hash(outer.payloadSha256),"bundle format");
 require(await sha256(encoder.encode(outer.payload))===outer.payloadSha256,"payload digest mismatch");
 const p=JSON.parse(outer.payload);
 require(typeof p?.receiptText==="string"&&hash(p.receiptSha256),"receipt format");
 require(await sha256(encoder.encode(p.receiptText))===p.receiptSha256,"receipt digest mismatch");
 const receipt=JSON.parse(p.receiptText),profile=receipt.profile,frame=receipt.commonFrame;
 require(receipt.format==="foundry.equivalence.v1"&&receipt.algorithm==="foundry.af002.bvh.v2"&&hash(receipt.profileSha256),"unsupported receipt");
 require(Array.isArray(identities)&&identities.length===2,"selected pair required");
 for(const [i,asset] of [receipt.source,receipt.candidate].entries()){
  const selected=identities[i];
  require(hash(asset?.sha256)&&asset.sha256===selected.sha256&&asset.bytes===selected.bytes&&asset.triangles===selected.triangles,"selected asset identity mismatch");
 }
 require(receipt.admission?.length===2&&receipt.admission.every(x=>x.status==="PASS"),"missing numerical admission");
 require(receipt.visualReview==="NOT RUN"&&receipt.intendedUseReview==="NOT RUN"&&receipt.redistributionReview==="NOT RUN","unexpected review state");
 require(profileValid(profile),"profile limits");
 require(typeof p.profileText==="string"&&p.profileText.length<=16384&&await sha256(encoder.encode(p.profileText))===receipt.profileSha256&&JSON.stringify(JSON.parse(p.profileText))===JSON.stringify(profile),"profile digest mismatch");
 require(fields(frame,["units","axes","scale","offsetM","bounds"])&&frame.bounds==="referenced triangle vertices"&&frame.units==="metres"&&frame.axes==="glTF right-handed Y-up"&&finite(frame.scale,1e-12,1e8)&&vector(frame.offsetM,3,-1e15,1e15),"common frame");
 require(Array.isArray(receipt.bounds)&&receipt.bounds.length===2&&receipt.bounds.every(b=>vector(b.min,3,-1e7,1e7)&&vector(b.max,3,-1e7,1e7)&&b.min.every((v,k)=>v<=b.max[k])),"measured bounds");
 require(Array.isArray(receipt.pivotsM)&&receipt.pivotsM.length===2&&receipt.pivotsM.every(a=>Array.isArray(a)&&a.length<=128&&a.every(v=>vector(v,3,-1e15,1e15))),"pivot limits");
 const checks=receipt.checks;
 const checkNames=["bounds","pivot","area","degeneracy","surfaceP95","surfaceMaximum","faceNormals","authoredNormals","silhouette","material","texture","surfaceColor"];
 require(fields(checks,checkNames)&&checkNames.every(k=>checkValid(checks[k])),"check statuses");
 const disposition=Object.values(checks).some(x=>x.status==="FAIL")?"FAIL":Object.values(checks).some(x=>x.status==="NOT RUN")?"NOT RUN":"PASS";
 require(receipt.numericalDisposition===disposition,"inconsistent disposition");
 require(Array.isArray(p.points)&&p.points.length===2&&Array.isArray(receipt.directions)&&receipt.directions.length===2,"sample directions");
 for(let i=0;i<2;i++){
  const rows=p.points[i],direction=receipt.directions[i],bounds=receipt.bounds[i];
  require(direction.direction===["sourceToCandidate","candidateToSource"][i]&&Array.isArray(rows)&&rows.length===profile.samples,"sample count");
  let maximum=0,sum=0;
  for(const row of rows){
   require(vector(row,4,-1e8,1e8)&&row[3]>=0&&row.slice(0,3).every((v,k)=>v>=bounds.min[k]-1e-6&&v<=bounds.max[k]+1e-6),"sample range");
   maximum=Math.max(maximum,row[3]);sum+=row[3];
  }
  require(finite(direction.distanceM?.maximum,0,1e8)&&finite(direction.distanceM?.mean,0,1e8)&&close(maximum,direction.distanceM.maximum)&&close(sum/rows.length,direction.distanceM.mean),"sample statistics mismatch");
 }
 const resolution=profile.resolution,n=resolution*resolution,bytes=Math.ceil(n/8);
 require(Array.isArray(p.masks)&&p.masks.length===profile.views.length&&receipt.silhouettes?.length===p.masks.length,"silhouette count");
 const masks=p.masks.map((pair,i)=>{
  const row=receipt.silhouettes[i],view=profile.views[i];
  require(fields(row,["yaw","elevation","union","intersection","iou"])&&vector(view,2,-360,360)&&finite(view[1],-90,90)&&row.yaw===view[0]&&row.elevation===view[1]&&Array.isArray(pair)&&pair.length===2,"silhouette view");
  const [a,b]=pair.map(x=>maskBytes(x,bytes));
  let union=0,intersection=0;
  for(let j=0;j<n;j++){const x=(a[j>>3]>>(j&7))&1,y=(b[j>>3]>>(j&7))&1;union+=x|y;intersection+=x&y;}
  require(row.union===union&&row.intersection===intersection&&(union?finite(row.iou,0,1)&&close(row.iou,intersection/union):row.iou===null),"silhouette statistics mismatch");
  return [a,b];
 });
 return {receipt,receiptSha256:p.receiptSha256,fileSha256,payloadSha256:outer.payloadSha256,points:p.points,masks};
}
export function silhouettePixels(pair,size){
 const output=new Uint8ClampedArray(size*size*4);
 for(let y=0;y<size;y++)for(let x=0;x<size;x++){
  const i=y*size+x,a=(pair[0][i>>3]>>(i&7))&1,b=(pair[1][i>>3]>>(i&7))&1;
  // Numerical raster coordinates increase upward; canvas rows go downward.
  output.set(a&&b?[220,225,229,255]:a?[66,190,245,255]:b?[255,151,72,255]:[23,37,46,255],((size-1-y)*size+x)*4);
 }
 return output;
}
