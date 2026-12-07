// SPDX-License-Identifier: Apache-2.0
// Original static tetrahedron fixture; no imported art.
export function demoGLB(change=()=>{}){
 const positions=new Float32Array([-.35,0,-.25,.35,0,-.25,0,0,.35,0,1.8,0]);
 const indices=new Uint16Array([0,2,1,0,1,3,1,2,3,2,0,3]);
 let bin=new Uint8Array(positions.byteLength+indices.byteLength);
 bin.set(new Uint8Array(positions.buffer));bin.set(new Uint8Array(indices.buffer),positions.byteLength);
 const g={asset:{version:"2.0",generator:"BlackSector original fixture"},scene:0,scenes:[{nodes:[0]}],nodes:[{mesh:0}],meshes:[{primitives:[{attributes:{POSITION:0},indices:1,material:0}]}],materials:[{pbrMetallicRoughness:{baseColorFactor:[.3,.55,.65,1],metallicFactor:.55,roughnessFactor:.5}}],buffers:[{byteLength:bin.length}],bufferViews:[{buffer:0,byteOffset:0,byteLength:positions.byteLength},{buffer:0,byteOffset:positions.byteLength,byteLength:indices.byteLength}],accessors:[{bufferView:0,componentType:5126,count:4,type:"VEC3",min:[-.35,0,-.25],max:[.35,1.8,.35]},{bufferView:1,componentType:5123,count:12,type:"SCALAR"}]};
 const replacement=change(g,bin);if(replacement instanceof Uint8Array)bin=replacement;
 const json=new TextEncoder().encode(JSON.stringify(g)),n=(json.length+3)&~3,buffer=new ArrayBuffer(28+n+bin.length),d=new DataView(buffer),out=new Uint8Array(buffer);
 for(const [o,v] of [[0,0x46546c67],[4,2],[8,buffer.byteLength],[12,n],[16,0x4e4f534a],[20+n,bin.length],[24+n,0x004e4942]])d.setUint32(o,v,true);
 out.fill(32,20,20+n);out.set(json,20);out.set(bin,28+n);return buffer;
}
