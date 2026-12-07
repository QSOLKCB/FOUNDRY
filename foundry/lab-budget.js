// SPDX-License-Identifier: Apache-2.0
import {PREVIEW} from "./glb.js";
// Keep the combined simultaneous estimates within a single AF-001 preview cap.
export function combinedBudget(reports){
 if(!Array.isArray(reports)||reports.length!==2)throw Error("two admitted reports required");
 const limits={bytes:PREVIEW.bytes,bufferViewBytes:PREVIEW.bufferViewBytes,triangles:PREVIEW.triangles,vertices:PREVIEW.vertices,nodes:PREVIEW.nodes,primitives:PREVIEW.primitives,images:PREVIEW.images,pixels:PREVIEW.pixels,texturePixels:PREVIEW.texturePixels};
 const totals={},issues=[];
 for(const [key,limit] of Object.entries(limits)){
  const values=reports.map(r=>key==="images"?r.images.length:r[key]);
  if(values.some(v=>!Number.isSafeInteger(v)||v<0))throw Error("invalid resource accounting: "+key);
  totals[key]=values[0]+values[1];if(totals[key]>limit)issues.push(key);
 }
 return {totals,limits,issues,mode:issues.length?"sequential":"simultaneous"};
}
// One transform from both raw bounds; never independently fit the pair.
export function commonDisplay(bounds){
 if(!Array.isArray(bounds)||bounds.length!==2)throw Error("two bounds required");
 const lo=[0,1,2].map(k=>Math.min(...bounds.map(b=>b.min[k])));
 const hi=[0,1,2].map(k=>Math.max(...bounds.map(b=>b.max[k])));
 const span=Math.max(...hi.map((v,k)=>v-lo[k]));
 if(![...lo,...hi].every(v=>Number.isFinite(v)&&Math.abs(v)<=1e7)||!Number.isFinite(span)||span<1e-6)throw Error("invalid common bounds");
 const scale=2/span,offset=lo.map((v,k)=>-(v+hi[k])/2*scale);
 return {scale,offset,rawMin:lo,rawMax:hi};
}
export function measuredToDisplay(point,frame,display){
 return point.slice(0,3).map((v,k)=>(v-frame.offsetM[k])/frame.scale*display.scale+display.offset[k]);
}
