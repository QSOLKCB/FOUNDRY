// SPDX-License-Identifier: Apache-2.0
import {test,expect} from "bun:test";
import {inspectGLB} from "../foundry/glb.js";
import {demoGLB} from "../foundry/demo.js";

test("POSITION bounds must match actual Float32 extrema in both admission modes",()=>{
 // Decimal JSON bounds round to the binary Float32 values.
 expect(inspectGLB(demoGLB()).triangles).toBe(4);
 for(const change of [
  g=>{g.accessors[0].min=[100,100,100];g.accessors[0].max=[100,100,100];},
  g=>{g.accessors[0].max[1]=1.7;},
  g=>{g.accessors[0].min[0]=-1;},
  g=>{delete g.accessors[0].min;},
  g=>{g.accessors[0].max=[.35,1.8];},
  g=>{g.accessors[0].max[1]="1.8";},
  g=>{g.accessors[0].min[1]=null;},
  g=>{g.accessors[0].min[0]=1;},
  (g,b)=>{new DataView(b.buffer,b.byteOffset,b.byteLength).setFloat32(36,2,true);}
 ]){
  const buffer=demoGLB(change);
  for(const sourceOnly of [false,true])
   expect(()=>inspectGLB(buffer,{sourceOnly})).toThrow("POSITION bounds disagree with data");
 }
});
function indexFixture(componentType,strided){
 const width={5121:1,5123:2,5125:4}[componentType],step=strided?4:width;
 return demoGLB((g,bin)=>{
  const v=g.bufferViews[1],a=g.accessors[1],out=new Uint8Array(v.byteOffset+12*step);
  out.set(bin.subarray(0,v.byteOffset));
  const src=new DataView(bin.buffer,bin.byteOffset,bin.byteLength),dst=new DataView(out.buffer);
  for(let i=0;i<12;i++){
   const n=src.getUint16(v.byteOffset+i*2,true),o=v.byteOffset+i*step;
   if(width===1)dst.setUint8(o,n);else if(width===2)dst.setUint16(o,n,true);else dst.setUint32(o,n,true);
  }
  v.byteLength=12*step;if(strided)v.byteStride=step;
  a.componentType=componentType;g.buffers[0].byteLength=out.length;return out;
 });
}
test("packed indices supported; all declared index strides rejected including equal-width stride",()=>{
 for(const type of [5121,5123,5125]){
  expect(inspectGLB(indexFixture(type,false)).triangles).toBe(4);
  for(const sourceOnly of [false,true])
   expect(()=>inspectGLB(indexFixture(type,true),{sourceOnly})).toThrow("strided index accessor");
 }
});
test("valid interleaved POSITION with nonzero accessor offset remains admitted",()=>{
 const buffer=demoGLB((g,bin)=>{
  const out=new Uint8Array(64+24),src=new DataView(bin.buffer,bin.byteOffset,bin.byteLength),dst=new DataView(out.buffer);
  for(let i=0;i<4;i++){dst.setUint32(i*16,0xffffffff,true);for(let k=0;k<3;k++)dst.setFloat32(i*16+4+k*4,src.getFloat32(i*12+k*4,true),true);}
  out.set(bin.subarray(48),64);
  g.bufferViews[0].byteLength=64;g.bufferViews[0].byteStride=16;
  g.bufferViews[1].byteOffset=64;g.accessors[0].byteOffset=4;g.buffers[0].byteLength=out.length;return out;
 });
 expect(inspectGLB(buffer).triangles).toBe(4);
});
