// SPDX-License-Identifier: Apache-2.0
// Catalogue input bridge. Static source admission is intentionally broader
// than runtime admission; skeletal assets use AF-005's bounded subset.
import {createHash} from "node:crypto";
import {inspectGLB,PREVIEW} from "../foundry/glb.js";
import {admitRig} from "../foundry/rig-format.js";
try{
 const kind=process.argv[2];
 if(!["static","rigged"].includes(kind))throw Error("asset kind");
 let size=0;const chunks=[];
 for await(const chunk of process.stdin){size+=chunk.length;if(size>PREVIEW.bytes)throw Error("byte budget");chunks.push(chunk);}
 const raw=Buffer.concat(chunks,size),bytes=raw.buffer.slice(raw.byteOffset,raw.byteOffset+raw.byteLength);
 const rig=kind==="rigged"?admitRig(bytes):null,report=rig?rig.geometry:inspectGLB(bytes,{sourceOnly:true});
 const len=new DataView(bytes).getUint32(12,true),g=JSON.parse(new TextDecoder().decode(new Uint8Array(bytes,20,len)));
 const metrics={triangles:report.triangles,vertices:report.vertices,bytes:report.bytes,primitives:report.primitives,bufferViewBytes:report.bufferViewBytes,
  dimension:Math.max(0,...report.images.map(i=>Math.max(i.width,i.height))),images:report.images.length,decodedBytes:report.rgbaBytes,
  textureBytes:report.estimatedTextureBytes,materials:(g.materials??[]).length,textures:(g.textures??[]).length};
 console.log(JSON.stringify({format:"foundry.catalogue-inspection.v1",sha256:createHash("sha256").update(raw).digest("hex"),kind,metrics,pixels:report.pixels,texturePixels:report.texturePixels,
  rig:rig?{joints:rig.joints.length,clips:rig.clips.map(c=>({name:c.name,duration:c.duration}))}:null,runtime:{bun:process.versions.bun??null}}));
}catch(e){console.error(String(e.message??e));process.exitCode=1;}
