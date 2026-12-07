// SPDX-License-Identifier: Apache-2.0
import {test,expect} from "bun:test";
import {inspectGLB,PREVIEW} from "../foundry/glb.js";
import {demoGLB} from "../foundry/demo.js";

const MIB=1024*1024;
function overlappingViews(lengths,{referenced=true}={}){
 return demoGLB((g,bin)=>{
  const out=new Uint8Array(MIB);out.set(bin);g.buffers[0].byteLength=out.length;
  for(const [i,length] of lengths.entries()){
   const view=g.bufferViews.push({buffer:0,byteOffset:0,byteLength:length})-1;
   if(referenced){
    const accessor=g.accessors.push({bufferView:view,componentType:5126,count:4,type:"VEC3"})-1;
    g.meshes[0].primitives[0].attributes["_PAD"+i]=accessor;
   }
  }
  return out;
 });
}
test("overlapping referenced views cannot amplify retained slices past aggregate cap",()=>{
 const malicious=overlappingViews(Array(64).fill(MIB));
 for(const sourceOnly of [false,true])
  expect(()=>inspectGLB(malicious,{sourceOnly})).toThrow("aggregate buffer view byte budget");
});
test("aggregate cap counts every declaration; exact boundary accepted, one byte over rejected",()=>{
 const cap=48*MIB,original=72;
 const lengths=[...Array(47).fill(MIB),MIB-original];
 const atLimit=overlappingViews(lengths),over=overlappingViews([...lengths.slice(0,-1),lengths.at(-1)+1],{referenced:false});
 expect(PREVIEW.bufferViewBytes).toBe(cap);
 for(const sourceOnly of [false,true]){
  const report=inspectGLB(atLimit,{sourceOnly});
  expect(report.bufferViewBytes).toBe(cap);expect(report.triangles).toBe(4);
  expect(()=>inspectGLB(over,{sourceOnly})).toThrow("aggregate buffer view byte budget");
 }
 expect(inspectGLB(demoGLB()).bufferViewBytes).toBe(original);
});
function packedBoundary(componentType,count,last){
 const width={5121:1,5123:2,5125:4}[componentType],posBytes=count*12,indices=[0,2,1,0,1,last,1,2,last,2,0,last];
 return demoGLB((g,bin)=>{
  const out=new Uint8Array(posBytes+indices.length*width),dst=new DataView(out.buffer);
  out.set(bin.subarray(0,36));out.set(bin.subarray(36,48),(count-1)*12);
  for(let i=0;i<indices.length;i++){
   const offset=posBytes+i*width;
   if(width===1)dst.setUint8(offset,indices[i]);else if(width===2)dst.setUint16(offset,indices[i],true);else dst.setUint32(offset,indices[i],true);
  }
  g.bufferViews[0].byteLength=posBytes;
  g.bufferViews[1].byteOffset=posBytes;g.bufferViews[1].byteLength=indices.length*width;
  g.accessors[0].count=count;g.accessors[1].componentType=componentType;g.buffers[0].byteLength=out.length;
  return out;
 });
}
test("packed in-range Uint8 and Uint16 restart sentinels rejected; adjacent usable indices retained",()=>{
 for(const [type,max] of [[5121,255],[5123,65535]]){
  const invalid=packedBoundary(type,max+1,max),valid=packedBoundary(type,max,max-1);
  for(const sourceOnly of [false,true]){
   expect(()=>inspectGLB(invalid,{sourceOnly})).toThrow("primitive restart index");
   expect(inspectGLB(valid,{sourceOnly}).triangles).toBe(4);
  }
 }
});
test("Uint32 sentinel rejected explicitly even when already out of range",()=>{
 const invalid=packedBoundary(5125,4,0xffffffff);
 for(const sourceOnly of [false,true])
  expect(()=>inspectGLB(invalid,{sourceOnly})).toThrow("primitive restart index");
 expect(inspectGLB(packedBoundary(5125,4,3)).triangles).toBe(4);
 expect(()=>inspectGLB(packedBoundary(5125,4,4))).toThrow("index out of range");
});
