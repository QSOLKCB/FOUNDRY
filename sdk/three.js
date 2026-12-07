// SPDX-License-Identifier: Apache-2.0
// Optional presentation adapter. No renderer creation, preview fitting,
// consumer simulation or physics. Three.js r180 is the existing pinned build.
import * as T from "../vendor/three/build/three.module.min.js";
import {GLTFLoader} from "../vendor/three/examples/jsm/loaders/GLTFLoader.js";
import {inspectGLB} from "../foundry/glb.js";
import {resourceScope,decodeEmbedded,attachParserOwnership} from "../foundry/preview-resources.js";
import {admitRig} from "../foundry/rig-format.js";
import {samplePose} from "../foundry/rig-pose.js";
const abort=signal=>{if(signal?.aborted)throw Error("SDK: cancelled");};
export function threeAdapter(){
 return Object.freeze({async load({bytes,descriptor,ownership,signal,maxTextureSize}){
  const scope=resourceScope();ownership.defer(()=>scope.dispose());abort(signal);
  if(descriptor.kind==="rigged"){
   // Use the existing stored-affine CPU evaluator, not a second skinning implementation.
   const rig=admitRig(bytes),initial=samplePose(rig),geometry=scope.own(new T.BufferGeometry());
   geometry.setAttribute("position",new T.BufferAttribute(new Float32Array(initial.positions),3).setUsage(T.DynamicDrawUsage));
   geometry.setIndex(new T.BufferAttribute(Uint32Array.from(rig.indices),1));
   if(initial.normals)geometry.setAttribute("normal",new T.BufferAttribute(new Float32Array(initial.normals),3).setUsage(T.DynamicDrawUsage));
   const a=rig.appearance,material=scope.own(new T.MeshStandardMaterial({color:new T.Color(...a.baseColorFactor.slice(0,3)),metalness:a.metallicFactor,roughness:a.roughnessFactor,flatShading:initial.normals===null,side:a.doubleSided?T.DoubleSide:T.FrontSide}));
   const root=new T.Mesh(geometry,material);root.frustumCulled=false;
   let disposed=false;ownership.defer(()=>{disposed=true;root.removeFromParent();});
   function setPose(clip=null,time=0){
    if(disposed)throw Error("SDK: disposed presentation");
    const p=samplePose(rig,clip,time),pos=geometry.getAttribute("position");
    pos.array.set(p.positions);pos.needsUpdate=true;
    if(p.normals){const n=geometry.getAttribute("normal");n.array.set(p.normals);n.needsUpdate=true;}
    return {bounds:p.bounds,root:p.root};
   }
   return Object.freeze({root,setPose,kind:"rigged"});
  }
  const report=inspectGLB(bytes,{maxTextureSize});let drain=async()=>{};
  try{
   const bitmaps=await decodeEmbedded(bytes,report,scope,blob=>createImageBitmap(blob,{imageOrientation:"none",premultiplyAlpha:"none",colorSpaceConversion:"none"}));
   abort(signal);
   const manager=new T.LoadingManager();manager.setURLModifier(()=>{throw Error("SDK: external resource denied");});
   const loader=new GLTFLoader(manager);
   loader.register(parser=>{
    drain=attachParserOwnership(parser,scope,bitmaps,(bitmap,mime)=>{const texture=new T.Texture(bitmap);texture.userData.mimeType=mime;texture.needsUpdate=true;return texture;});
    return {name:"FoundrySDKOwnedImages"};
   });
   const gltf=await loader.parseAsync(bytes,"");await drain();scope.own(gltf.scene);
   ownership.defer(()=>gltf.scene.removeFromParent());abort(signal);
   return Object.freeze({root:gltf.scene,kind:"static"});
  }catch(e){await drain();throw e;}
 }});
}
