// SPDX-License-Identifier: Apache-2.0
import {test,expect} from "bun:test";
import {validateFamily,initialSelection,selectLOD,pixelDifference,admitManifest,admitLevel,assetMetrics} from "../foundry/lod-policy.js";
import {inspectGLB} from "../foundry/glb.js";
import {demoGLB} from "../foundry/demo.js";
import {sha256} from "../foundry/lab-evidence.js";
const metrics=(triangles,bytes=1000)=>({triangles,vertices:triangles+1,dimension:0,images:0,bytes,decodedBytes:0,textureBytes:0,materials:1,primitives:1,textures:0,bufferViewBytes:256});
const hash=n=>String(n).repeat(64);
function family(){
 return {format:"foundry.lod-family.v1",sourceSha256:hash(1),assessmentSha256:hash(9),profileSha256:hash(8),sourceBounds:{min:[0,0,0],max:[1,1,0],dimensions:[1,1,0]},
 levels:[{index:0,sha256:hash(1),metrics:metrics(100),asset:"level-0.glb",sampledErrorM:0,adjacentSampledErrorM:0,enterM:null,exitM:null},
  {index:1,sha256:hash(2),metrics:metrics(50,900),asset:"level-1.glb",sampledErrorM:.001,adjacentSampledErrorM:.0015,enterM:5,exitM:4,originalReceiptSha256:hash(3),adjacentReceiptSha256:hash(3)},
  {index:2,sha256:hash(4),metrics:metrics(25,800),asset:"level-2.glb",sampledErrorM:.002,adjacentSampledErrorM:.003,enterM:12,exitM:10,originalReceiptSha256:hash(5),adjacentReceiptSha256:hash(6)}],
 selection:{maxSurfaceErrorM:.005,minDwellFrames:3},residency:"single",texturePolicy:"independent embedded textures; no shared GPU ownership",disposition:"local-preview-only"};
}
test("manifest rejects malformed order, resource amplification, duplicate identities and paths",()=>{
 expect(validateFamily(family()).levels.length).toBe(3);
 for(const mutate of [
  f=>f.levels[2].enterM=5,f=>f.levels[2].exitM=5,f=>f.levels[1].metrics.triangles=100,
  f=>f.levels[1].metrics.bytes=1001,f=>f.levels[1].metrics.textures=1,
  f=>f.levels[1].sha256=f.sourceSha256,f=>f.levels[1].asset="../source.glb",
  f=>f.levels[2].adjacentSampledErrorM=.006,f=>f.levels[2].originalReceiptSha256="bad",
  f=>f.disposition="approved",f=>f.sourceBounds.dimensions=[1,2,0],f=>f.selection.minDwellFrames=0,
  f=>f.levels[1].metrics.vertices=NaN,f=>f.levels[1].metrics.bytes=true
 ]){const f=family();mutate(f);expect(()=>validateFamily(f)).toThrow("LOD:");}
});
test("distance bands, dwell and hysteresis prevent oscillation and skip-free normal switching",()=>{
 const f=family();let s=initialSelection();
 const step=d=>{s=selectLOD(f,s,d);return s.level;};
 expect([step(20),step(20),step(20),step(20),step(20),step(20)]).toEqual([0,0,1,1,1,2]);
 for(let i=0;i<40;i++)expect(step(i%2?11:12.1)).toBe(2);
 expect(step(10)).toBe(1);
 for(let i=0;i<40;i++)expect(step(i%2?4.5:5.1)).toBe(1);
 expect(step(4)).toBe(0);
 const sequence=[3,5,5,5,12,12,12,11,10,10,4,4,4];
 const replay=()=>{let s=initialSelection();return sequence.map(d=>(s=selectLOD(f,s,d)).level);};
 expect(replay()).toEqual(replay());
});
test("interactive stricter error cap blocks original or adjacent disagreement and forces safe fallback",()=>{
 const f=family();let s={level:0,dwell:120};
 expect(selectLOD(f,s,100,.001).level).toBe(0); // adjacent error exceeds ceiling
 expect(selectLOD(f,s,100,.0015).level).toBe(1);
 expect(selectLOD(f,{level:1,dwell:120},100,.002).level).toBe(1);
 expect(selectLOD(f,{level:2,dwell:0},100,0).level).toBe(0);
 expect(()=>selectLOD(f,s,NaN)).toThrow("selection input");
 expect(()=>selectLOD(f,s,2,.1)).toThrow("selection input");
});
test("manifest seal, exact local asset digest and actual metrics are independently verified",async()=>{
 const f=family(),payload=JSON.stringify(f),payloadSha256=await sha256(new TextEncoder().encode(payload));
 const outer={format:"foundry.lod-manifest.v1",payload,payloadSha256};
 const wrap=x=>new TextEncoder().encode(JSON.stringify(x)).buffer;
 expect((await admitManifest(wrap(outer))).family.sourceSha256).toBe(f.sourceSha256);
 await expect(admitManifest(wrap({...outer,payload:payload+" "}))).rejects.toThrow("manifest digest");
 const buffer=demoGLB(),level={metrics:assetMetrics(buffer,inspectGLB(buffer)),sha256:await sha256(buffer)};
 expect((await admitLevel(buffer,level)).triangles).toBe(4);
 await expect(admitLevel(buffer,{...level,sha256:hash(9)})).rejects.toThrow("asset digest mismatch");
 await expect(admitLevel(buffer,{...level,metrics:{...level.metrics,triangles:3}})).rejects.toThrow("asset resource mismatch");
});
test("transition RGB metric is exact on synthetic pixels and rejects inconsistent buffers",()=>{
 const a=Uint8Array.of(255,0,0,255,0,0,0,255),b=Uint8Array.of(0,0,0,255,0,0,0,0);
 expect(pixelDifference(a,a)).toEqual({rgbMae:0,changedFraction:0,pixels:2});
 expect(pixelDifference(a,b)).toEqual({rgbMae:1/6,changedFraction:.5,pixels:2});
 expect(()=>pixelDifference(a,b.slice(0,4))).toThrow("pixel comparison budget");
});
