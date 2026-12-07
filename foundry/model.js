// SPDX-License-Identifier: Apache-2.0
import * as T from "three";
import {GLTFLoader} from "../vendor/three/examples/jsm/loaders/GLTFLoader.js";
import {inspectGLB} from "./glb.js";
import {normaliseModel,retainOwnership} from "./model-bounds.js";
import {resourceScope,decodeEmbedded,attachParserOwnership} from "./preview-resources.js";
export {disposeModel} from "./model-bounds.js";
export async function loadLocalModel(buffer,maxTextureSize){
 const report=inspectGLB(buffer,{maxTextureSize});
 const scope=resourceScope();let drain=async()=>{};
 try{
  if(report.images.length&&typeof createImageBitmap!=="function")throw Error("ImageBitmap decoding unavailable");
  const bitmaps=await decodeEmbedded(buffer,report,scope,blob=>createImageBitmap(blob,{imageOrientation:"none",premultiplyAlpha:"none",colorSpaceConversion:"none"}));
  const manager=new T.LoadingManager();
  manager.setURLModifier(()=>{throw Error("external resource denied");});
  const loader=new GLTFLoader(manager);
  loader.register(parser=>{
   drain=attachParserOwnership(parser,scope,bitmaps,(bitmap,mime)=>{
    const texture=new T.Texture(bitmap);texture.userData.mimeType=mime;texture.needsUpdate=true;return texture;
   });
   return {name:"BlackSectorOwnedEmbeddedImages"};
  });
  const gltf=await loader.parseAsync(buffer,"");
  await drain();scope.own(gltf.scene);
  const model=normaliseModel(gltf.scene);retainOwnership(model.group,scope);return model;
 }catch(e){
  await drain();
  try{scope.dispose();}catch(cleanup){console.warn("Foundry cleanup:",cleanup);}
  throw e;
 }
}
