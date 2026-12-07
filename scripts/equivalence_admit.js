// SPDX-License-Identifier: Apache-2.0
// Bounded immutable stdin bridge to the existing inspector. No file paths or user approvals.
import {createHash} from "node:crypto";
import {inspectGLB,PREVIEW} from "../foundry/glb.js";
try{
 const chunks=[];let size=0;
 for await(const chunk of process.stdin){size+=chunk.length;if(size>PREVIEW.bytes)throw Error("file size");chunks.push(chunk);}
 const data=Buffer.concat(chunks,size),buffer=data.buffer.slice(data.byteOffset,data.byteOffset+data.byteLength);
 console.log(JSON.stringify({...inspectGLB(buffer,{sourceOnly:true}),sha256:createHash("sha256").update(data).digest("hex"),admissionRuntime:{bun:process.versions.bun??null,node:process.versions.node??null}}));
}catch(error){console.error(String(error.message??error));process.exitCode=1;}
