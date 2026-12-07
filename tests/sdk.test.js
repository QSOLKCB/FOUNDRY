// SPDX-License-Identifier: Apache-2.0
import {test,expect} from "bun:test";
import {buildPackage} from "../sdk/builder.js";
import {canonical,sha256,utf8,describeAsset,DEFAULT_BUDGET,admitManifest} from "../sdk/manifest.js";
import {openPackage,localResolver,dataAdapter} from "../sdk/runtime.js";
import {demoGLB} from "../foundry/demo.js";
import {hingeGLB} from "../foundry/rig-author.js";
import {initialState,step,COLLISION} from "../examples/sdk/consumer.js";
const provenance={origin:"original test fixture",author:null,licence:null,rightsStatus:"NOT REVIEWED"};
const make=(kind="static",bytes=kind==="static"?demoGLB():hingeGLB())=>buildPackage({assetId:"fixture",assets:[{kind,bytes}],provenance});
const open=(p,options={})=>openPackage(p.manifestBytes,localResolver(p.files),{expectedManifestSha256:p.manifestSha256,...options});
async function edit(p,mutate){
 const m=JSON.parse(canonical(p.manifest));mutate(m);const bytes=utf8.encode(canonical(m));
 return {manifestBytes:bytes.buffer,manifestSha256:await sha256(bytes)};
}
test("portable static and rig metadata is derived from exact embedded bytes",async()=>{
 const p=await make(),d=p.manifest.levels[0].descriptor;
 expect(d.kind).toBe("static");expect(d.metrics.triangles).toBe(4);expect(d.pivot).toEqual([0,0,0]);
 expect(d.bounds.max[1]).toBe(Math.fround(1.8));expect(d.materials[0].metallic).toBe(.55);
 expect(d.rig).toBe(null);expect(p.manifest.disposition).toBe("local-preview-only");
 const r=await make("rigged");expect(r.manifest.levels[0].descriptor.rig.joints.length).toBe(2);
 expect(r.manifest.levels[0].descriptor.rig.clips[0].duration).toBe(1);
 const q=await make();expect(q.manifestSha256).toBe(p.manifestSha256);
 const a=await open(p),h=await a.load(0,dataAdapter);
 expect(h.sha256).toBe(p.manifest.sourceSha256);expect(h.value.bytes.byteLength).toBe(d.metrics.bytes);
 await h.dispose();expect(a.active).toBe(null);await a.close();
});
test("manifest pin, schema, resource paths and native descriptor are fail closed",async()=>{
 const p=await make();
 await expect(admitManifest(p.manifestBytes,"0".repeat(64))).rejects.toThrow("pin mismatch");
 for(const mutate of [
  m=>m.format="foundry.asset-package.v2",m=>m.sdkMajor=1,m=>m.resources[0].path="../level-0.glb",
  m=>m.resources[0].path="https://example.invalid/a.glb",m=>m.disposition="approved",m=>m.provenance.rightsStatus="PASS",
  m=>m.resources.push({...m.resources[0]}),m=>m.levels[0].descriptor.materials[0].metallic=null
 ]){const x=await edit(p,mutate);await expect(admitManifest(x.manifestBytes,x.manifestSha256)).rejects.toThrow("SDK:");}
 const x=await edit(p,m=>m.levels[0].descriptor.pivot=[1,0,0]);
 await expect(openPackage(x.manifestBytes,localResolver(p.files),{expectedManifestSha256:x.manifestSha256})).rejects.toThrow("descriptor mismatch");
 const pretty=utf8.encode(JSON.stringify(p.manifest,null,2));await expect(admitManifest(pretty.buffer,await sha256(pretty))).rejects.toThrow("noncanonical");
});
test("missing, corrupt and changed resources never reach an adapter",async()=>{
 const p=await make(),bytes=p.files.get("level-0.glb");
 await expect(openPackage(p.manifestBytes,localResolver([]),{expectedManifestSha256:p.manifestSha256})).rejects.toThrow("missing resource");
 const corrupt=bytes.slice(0);new Uint8Array(corrupt)[20]^=1;
 await expect(openPackage(p.manifestBytes,localResolver([["level-0.glb",corrupt]]),{expectedManifestSha256:p.manifestSha256})).rejects.toThrow("digest mismatch");
 let reads=0,calls=0;
 const s=await openPackage(p.manifestBytes,async()=>++reads===1?bytes:corrupt,{expectedManifestSha256:p.manifestSha256});
 await expect(s.load(0,{load(){calls++;return {};}})).rejects.toThrow("digest mismatch");
 expect(calls).toBe(0);expect(s.active).toBe(null);await s.close();
});
test("consumer budget checked before decode; only one resident handle",async()=>{
 const p=await make(),s=await open(p,{budget:{...DEFAULT_BUDGET,triangles:3}});let calls=0;
 await expect(s.load(0,{load(){calls++;return {};}})).rejects.toThrow("consumer resource budget");expect(calls).toBe(0);await s.close();
 const a=await open(p),order=[],h=await a.load(0,{load({ownership}){ownership.defer(()=>order.push(1));ownership.defer(()=>order.push(2));return {};}});
 await expect(a.load(0,dataAdapter)).rejects.toThrow("busy or closed");expect(a.active).toBe(0);
 await Promise.all([h.dispose(),h.dispose()]);expect(order).toEqual([2,1]);expect(a.active).toBe(null);
 const next=await a.load(0,dataAdapter);expect(next.index).toBe(0);await a.close();expect(a.active).toBe(null);
 await expect(a.load(0,dataAdapter)).rejects.toThrow("busy or closed");
});
test("adapter failure and cancellation drain all registered resources",async()=>{
 const p=await make(),s=await open(p),order=[];
 await expect(s.load(0,{load({ownership}){ownership.defer(()=>order.push(1));ownership.defer(()=>{order.push(2);throw Error("cleanup");});throw Error("adapter");}})).rejects.toThrow("load and cleanup failed");
 expect(order).toEqual([2,1]);expect(s.active).toBe(null);
 await expect(s.load(0,dataAdapter)).rejects.toThrow("busy or closed");await s.close();
 const retry=await open(p),signal={aborted:false};let ready,release;
 const started=new Promise(r=>ready=r),wait=new Promise(r=>release=r);
 const pending=retry.load(0,{async load({ownership}){ownership.defer(()=>order.push(3));ready();await wait;return {}; }},{signal});
 await started;signal.aborted=true;release();await expect(pending).rejects.toThrow("cancelled");
 expect(order).toEqual([2,1,3]);expect(retry.active).toBe(null);await retry.close();
});
test("closing in-flight session disposes late adapter result exactly once",async()=>{
 const p=await make(),s=await open(p);let ready,release,disposals=0;
 const started=new Promise(r=>ready=r),wait=new Promise(r=>release=r);
 const pending=s.load(0,{async load({ownership}){ownership.defer(()=>disposals++);ready();await wait;return {}; }});
 await started;const close=s.close();release();
 await expect(pending).rejects.toThrow("session closed");await close;await s.close();
 expect(disposals).toBe(1);expect(s.active).toBe(null);
});
test("optional receipt files must match format and subject, never confer approval",async()=>{
 const a=demoGLB(),id=await sha256(a),bytes=utf8.encode(JSON.stringify({format:"foundry.equivalence.v1",candidate:{sha256:id},numericalDisposition:"PASS"})).buffer;
 const p=await buildPackage({assetId:"receipt-fixture",assets:[{bytes:a}],provenance,receipts:[{role:"equivalence",bytes}]});
 expect(p.manifest.receipts[0].subjectSha256).toBe(id);expect(p.manifest.disposition).toBe("local-preview-only");
 const s=await open(p);await s.close();
 await expect(openPackage(p.manifestBytes,localResolver([["level-0.glb",a]]),{expectedManifestSha256:p.manifestSha256})).rejects.toThrow("missing resource");
 await expect(buildPackage({assetId:"wrong-receipt",assets:[{bytes:a}],provenance,receipts:[{role:"promotion",bytes}]})).rejects.toThrow("receipt reference");
});
test("unsupported static transforms, malformed attributes and material defaults reject",async()=>{
 await expect(describeAsset(demoGLB(g=>g.nodes[0].scale=[1,1,1]))).rejects.toThrow("SDK:");
 await expect(describeAsset(demoGLB(g=>g.materials[0].pbrMetallicRoughness.metallicFactor=null))).rejects.toThrow("explicit null field");
 await expect(describeAsset(demoGLB(g=>g.meshes[0].name=7))).rejects.toThrow("object name");
 await expect(describeAsset(demoGLB(g=>g.nodes[0].translation=null))).rejects.toThrow("node transform");
 const d=await describeAsset(demoGLB(g=>g.nodes[0].translation=[1,2,3]));
 expect(d.pivot).toEqual([1,2,3]);expect(d.bounds.min[1]).toBe(2);
});
test("consumer simulation is independent of asset replacement and descriptor metadata",async()=>{
 let state=initialState();const p=await make(),s=await open(p),h=await s.load(0,dataAdapter);
 for(let i=0;i<300;i++)state=step(state,1);expect(state.x).toBe(COLLISION.maxX-COLLISION.radius);
 const before=JSON.stringify(state);await h.dispose();await s.close();
 const rig=await open(await make("rigged")),next=await rig.load(0,dataAdapter);
 expect(next.descriptor.kind).toBe("rigged");expect(JSON.stringify(state)).toBe(before);await rig.close();
});

test("embedded image identity, UV and material references are verified",async()=>{
 const png=Uint8Array.from([137,80,78,71,13,10,26,10,0,0,0,13,73,72,68,82,0,0,0,1,0,0,0,1,8,6,0,0,0,31,21,196,137,0,0,0,13,73,68,65,84,8,215,99,248,207,192,240,31,0,5,0,1,255,137,153,61,29,0,0,0,0,73,69,78,68,174,66,96,130]);
 const bytes=demoGLB((g,bin)=>{
  const out=new Uint8Array(bin.length+32+Math.ceil(png.length/4)*4);out.set(bin);out.set(png,bin.length+32);
  g.buffers[0].byteLength=out.length;g.bufferViews.push({buffer:0,byteOffset:bin.length,byteLength:32},{buffer:0,byteOffset:bin.length+32,byteLength:png.length});
  g.accessors.push({bufferView:2,componentType:5126,count:4,type:"VEC2"});
  g.meshes[0].primitives[0].attributes.TEXCOORD_0=2;g.images=[{bufferView:3,mimeType:"image/png"}];g.textures=[{source:0}];g.materials[0].pbrMetallicRoughness.baseColorTexture={index:0};
  return out;
 });
 const p=await make("static",bytes),d=p.manifest.levels[0].descriptor;
 expect(d.textures[0].sha256).toBe(await sha256(png));expect(d.textures[0].width).toBe(1);
 expect(d.materials[0].baseColorTexture).toBe(0);expect(d.metrics.pixels).toBe(1);
 const s=await open(p),h=await s.load(0,dataAdapter);expect(h.descriptor.textures[0].sha256).toBe(await sha256(png));await s.close();
});
test("LOD package binds both pair subjects and error/selection records without granting approval",async()=>{
 // Reduced tetrahedron retains only one triangle. This is deliberately a
 // synthetic receipt shape test, not numerical LOD qualification.
 const a=demoGLB(),b=demoGLB(g=>{g.accessors[1].count=3;});
 const da=await sha256(a),db=await sha256(b),selection={maxSurfaceErrorM:.005,minDwellFrames:4};
 const assets=[{bytes:a},{bytes:b,enterM:5,exitM:4,sampledErrorM:.001,adjacentSampledErrorM:.001}];
 const pair={equivalence:{numericalDisposition:"PASS",source:{sha256:da},candidate:{sha256:db}}};
 const assessment={format:"foundry.lod-assessment.v1",sourceSha256:da,numericalDisposition:"PASS",failedLevels:[],plan:selection,levels:[
  {index:0,sha256:da,enterM:null,exitM:null,sampledErrorM:0,adjacentSampledErrorM:0},
  {index:1,sha256:db,enterM:5,exitM:4,sampledErrorM:.001,adjacentSampledErrorM:.001,eligible:true,original:pair,adjacent:pair}
 ]};
 const build=()=>buildPackage({assetId:"lod-fixture",assets,selection,provenance,receipts:[{role:"lod-assessment",bytes:utf8.encode(JSON.stringify(assessment)).buffer}]});
 const p=await build(),s=await open(p),h=await s.load(1,dataAdapter);
 expect(h.descriptor.metrics.triangles).toBe(1);expect(p.manifest.disposition).toBe("local-preview-only");await s.close();
 assessment.levels[1].adjacent={equivalence:{...pair.equivalence,source:{sha256:db}}};
 await expect(build()).rejects.toThrow("LOD pair evidence mismatch");
 assessment.levels[1].adjacent=pair;assessment.failedLevels=[1];
 await expect(build()).rejects.toThrow("LOD assessment blocked");
 await expect(buildPackage({assetId:"missing",assets,selection,provenance})).rejects.toThrow("LOD assessment reference");
});
test("failed disposal prevents subsequent residency and local resolver rejects extra paths",async()=>{
 const p=await make(),s=await open(p);
 const h=await s.load(0,{load({ownership}){ownership.defer(()=>{throw Error("cleanup failure");});return {}; }});
 await expect(h.dispose()).rejects.toThrow("cleanup failure");
 await expect(s.load(0,dataAdapter)).rejects.toThrow("busy or closed");
 expect(()=>localResolver([["../level-0.glb",demoGLB()]])).toThrow("local resource entry");
 expect(()=>localResolver([["level-0.glb",demoGLB()],["level-0.glb",demoGLB()]])).toThrow("local resource entry");
 await s.close();
});
