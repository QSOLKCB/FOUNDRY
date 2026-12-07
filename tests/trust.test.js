// SPDX-License-Identifier: Apache-2.0
import {test,expect} from "bun:test";
import {inspectGLB,imageSize} from "../foundry/glb.js";
import {demoGLB} from "../foundry/demo.js";
import {spawnSync} from "node:child_process";
import {mkdtempSync,rmSync,writeFileSync,symlinkSync} from "node:fs";
import {tmpdir} from "node:os";
import {join,resolve} from "node:path";
test("static admission rejects explicit nulls, malformed names and non-rigid transform metadata",()=>{
 for(const mutate of [
  g=>g.scene=null,g=>g.nodes[0].children=null,g=>g.bufferViews[0].byteOffset=null,
  g=>g.accessors[0].byteOffset=null,g=>g.meshes[0].primitives[0].mode=null,
  g=>g.materials[0].pbrMetallicRoughness.metallicFactor=null,g=>g.materials[0].pbrMetallicRoughness.baseColorFactor=null
 ])expect(()=>inspectGLB(demoGLB(mutate))).toThrow("explicit null field");
 for(const mutate of [g=>g.nodes[0].name=7,g=>g.meshes[0].name=null,g=>g.scenes[0].name=[]])expect(()=>inspectGLB(demoGLB(mutate))).toThrow("object name");
 expect(()=>inspectGLB(demoGLB(g=>g.nodes[0].rotation=[0,0,.6,.800009]))).toThrow("non-unit node rotation");
 expect(()=>inspectGLB(demoGLB(g=>g.nodes[0].matrix=[1,0,0,1,0,1,0,0,0,0,1,0,0,0,0,1]))).toThrow("non-affine");
 expect(()=>inspectGLB(demoGLB(g=>g.accessors[1].normalized=true))).toThrow("index type");
 expect(()=>inspectGLB(demoGLB(g=>g.accessors[0].normalized=true))).toThrow("accessor normalization");
 expect(inspectGLB(demoGLB(g=>g.nodes[0].rotation=[0,0,Math.SQRT1_2,Math.SQRT1_2])).triangles).toBe(4);
 expect(inspectGLB(demoGLB(g=>g.nodes[0].rotation=[0,0,Math.fround(Math.SQRT1_2),Math.fround(Math.SQRT1_2)])).triangles).toBe(4);
 expect(()=>inspectGLB(demoGLB(g=>{g.nodes=[{children:[1],scale:[10000,10000,10000]},{mesh:0,scale:[10000,10000,10000]}];}))).toThrow("world transform bound");
});
test("header and image mutations reject without decoding",()=>{
 for(const [offset,value] of [[0,0],[4,3],[8,0xffffffff],[12,0xffffffff],[16,0],[20+new DataView(demoGLB()).getUint32(12,true),0xffffffff]]){
  const b=demoGLB();new DataView(b).setUint32(offset,value,true);expect(()=>inspectGLB(b)).toThrow("GLB:");
 }
 for(const mime of ["image/png","image/jpeg","image/webp"])expect(()=>imageSize(new Uint8Array(32),mime)).toThrow("malformed image header");
});
test("native CLI denies symlink and FIFO inputs and does not create worktree output",()=>{
 const dir=mkdtempSync(join(tmpdir(),"foundry-trust-"));
 try{
  const a=join(dir,"original.glb"),link=join(dir,"link.glb"),fifo=join(dir,"fifo.glb"),script=resolve("scripts/asset_foundry.js");
  writeFileSync(a,new Uint8Array(demoGLB()));symlinkSync(a,link);
  expect(spawnSync("mkfifo",[fifo],{timeout:2000}).status).toBe(0);
  for(const path of [link,fifo]){const r=spawnSync(process.execPath,[script,"inspect",path,"standard"],{timeout:3000});expect(r.status).toBe(1);expect(r.error).toBeUndefined();}
  const r=spawnSync(process.execPath,[script,"optimise",a,resolve("trust-forbidden.glb"),"standard"],{encoding:"utf8",timeout:3000});
  expect(r.status).toBe(1);expect(r.stderr).toContain("outside checkout");
 }finally{rmSync(dir,{recursive:true,force:true});}
});

test("nonfinite referenced attributes and malformed material factors reject",()=>{
 const normal=(value)=>demoGLB((g,bin)=>{
  const data=new Uint8Array(bin.length+48);data.set(bin);
  new Float32Array(data.buffer,bin.length,12).set([value,0,1,0,0,1,0,0,1,0,0,1]);
  g.bufferViews.push({buffer:0,byteOffset:bin.length,byteLength:48});g.buffers[0].byteLength=data.length;
  g.accessors.push({bufferView:2,componentType:5126,count:4,type:"VEC3"});g.meshes[0].primitives[0].attributes.NORMAL=2;
  return data;
 });
 expect(inspectGLB(normal(0)).triangles).toBe(4);
 expect(()=>inspectGLB(normal(NaN))).toThrow("attribute range");
 expect(()=>inspectGLB(normal(Infinity))).toThrow("attribute range");
 for(const mutate of [g=>g.materials[0].pbrMetallicRoughness.baseColorFactor=[1,1,1,2],g=>g.materials[0].pbrMetallicRoughness.metallicFactor="1",g=>g.materials[0].doubleSided=1])
  expect(()=>inspectGLB(demoGLB(mutate))).toThrow("PBR material factor");
 expect(()=>inspectGLB(demoGLB(g=>g.accessors[0].sparse=false))).toThrow("accessor bounds");
 expect(()=>inspectGLB(demoGLB(g=>g.animations={}))).toThrow("static meshes only");
});
