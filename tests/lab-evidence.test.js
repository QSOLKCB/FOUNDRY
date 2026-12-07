// SPDX-License-Identifier: Apache-2.0
import {test,expect} from "bun:test";
import {admitMeasurements,sha256} from "../foundry/lab-evidence.js";
import defaultProfile from "../profiles/equivalence-default.json";
const encode=s=>new TextEncoder().encode(s);
const seal=s=>sha256(encode(s));
const ids=[{sha256:"1".repeat(64),bytes:256,triangles:4},{sha256:"2".repeat(64),bytes:256,triangles:4}];
async function fixture(){
 const profile={...defaultProfile,samples:1,resolution:32,views:[[0,0]]};
 const profileText=JSON.stringify(profile);
 const checks=Object.fromEntries(["bounds","pivot","area","degeneracy","surfaceP95","surfaceMaximum","faceNormals","authoredNormals","silhouette","material","texture","surfaceColor"].map(k=>[k,{value:0,threshold:1,operator:"<=",status:"PASS"}]));
 const receipt={format:"foundry.equivalence.v1",algorithm:"foundry.af002.bvh.v2",profile,profileSha256:await seal(profileText),source:ids[0],candidate:ids[1],
  commonFrame:{scale:1,offsetM:[0,0,0],units:"metres",axes:"glTF right-handed Y-up",bounds:"referenced triangle vertices"},
  admission:[{status:"PASS"},{status:"PASS"}],bounds:[{min:[0,0,0],max:[1,1,1]},{min:[0,0,0],max:[1,1,1]}],pivotsM:[[[0,0,0]],[[0,0,0]]],
  checks,numericalDisposition:"PASS",visualReview:"NOT RUN",intendedUseReview:"NOT RUN",redistributionReview:"NOT RUN",
  directions:["sourceToCandidate","candidateToSource"].map(direction=>({direction,distanceM:{mean:0,maximum:0}})),
  silhouettes:[{yaw:0,elevation:0,union:1,intersection:1,iou:1}]};
 const receiptText=JSON.stringify(receipt),mask=btoa(String.fromCharCode(1)+"\0".repeat(127));
 return {receiptText,receiptSha256:await seal(receiptText),profileText,points:[[[0,0,0,0]],[[0,0,0,0]]],masks:[[mask,mask]]};
}
async function wrap(p){
 const payload=JSON.stringify(p);
 return encode(JSON.stringify({format:"foundry.laboratory-measurements.v1",payload,payloadSha256:await seal(payload)})).buffer;
}
test("local measurement import binds raw payload, receipt, profile and ordered asset identities",async()=>{
 const p=await fixture(),buffer=await wrap(p);
 const admitted=await admitMeasurements(buffer,ids);
 expect(admitted.receiptSha256).toBe(p.receiptSha256);
 expect(admitted.fileSha256).toBe(await sha256(buffer));
 await expect(admitMeasurements(buffer,[...ids].reverse())).rejects.toThrow("identity mismatch");
 const outer=JSON.parse(new TextDecoder().decode(buffer));outer.payload+=" ";
 await expect(admitMeasurements(encode(JSON.stringify(outer)).buffer,ids)).rejects.toThrow("payload digest mismatch");
 p.profileText+=" ";
 await expect(admitMeasurements(await wrap(p),ids)).rejects.toThrow("profile digest mismatch");
});
test("resealed malformed measurements fail internal consistency",async()=>{
 const p=await fixture();
 p.points[0][0][3]=1;
 await expect(admitMeasurements(await wrap(p),ids)).rejects.toThrow("sample statistics mismatch");
 p.points[0][0][3]=0;p.masks[0][1]=btoa("\0".repeat(128));
 await expect(admitMeasurements(await wrap(p),ids)).rejects.toThrow("silhouette statistics mismatch");
 const good=await fixture(),receipt=JSON.parse(good.receiptText);
 receipt.checks.bounds.status="FAIL";
 good.receiptText=JSON.stringify(receipt);good.receiptSha256=await seal(good.receiptText);
 await expect(admitMeasurements(await wrap(good),ids)).rejects.toThrow("check statuses");
});
