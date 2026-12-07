// SPDX-License-Identifier: Apache-2.0
import {RIG_LIMITS,requireRig,integer,finite,vector,qnorm,worlds,inverseBind,packGLB,admitRig} from "./rig-format.js";
const f=(o,keys)=>o&&typeof o==="object"&&!Array.isArray(o)&&Object.keys(o).sort().join(",")===[...keys].sort().join(",");
export function authorRig(spec){
 requireRig(f(spec,["format","joints","positions","indices","normals","jointIndices","weights","appearance","clips"])&&spec.format==="foundry.rig-author.v1","author schema");
 const {joints,positions,indices,normals,jointIndices,weights,appearance,clips}=spec;
 requireRig(Array.isArray(joints)&&integer(joints.length,1,RIG_LIMITS.joints)&&joints.every((j,i)=>f(j,["name","parent","t","q"])&&typeof j.name==="string"&&j.name.length<=64&&(i===0?j.parent===-1:integer(j.parent,0,i-1))&&vector(j.t,3)&&vector(j.q,4,-1,1)),"author joints");
 requireRig(Array.isArray(positions)&&integer(positions.length,3,RIG_LIMITS.vertices)&&positions.every(v=>vector(v,3)),"author positions");
 // Authoring accepts only rigid JSON rotations, before Float32 encoding.
 for(const j of joints)qnorm(j.q);
 const n=positions.length;
 requireRig(Array.isArray(indices)&&integer(indices.length,3,RIG_LIMITS.triangles*3)&&indices.length%3===0&&indices.every(i=>integer(i,0,n-1)),"author indices");
 requireRig(normals===null||Array.isArray(normals)&&normals.length===n&&normals.every(v=>vector(v,3,-1,1)),"author normals");
 requireRig(Array.isArray(jointIndices)&&jointIndices.length===n&&jointIndices.every(v=>Array.isArray(v)&&v.length===4&&v.every(i=>integer(i,0,joints.length-1)))&&Array.isArray(weights)&&weights.length===n&&weights.every(v=>vector(v,4,0,1)),"author influences");
 requireRig(f(appearance,["baseColorFactor","metallicFactor","roughnessFactor","doubleSided"])&&vector(appearance.baseColorFactor,4,0,1)&&appearance.baseColorFactor[3]===1&&finite(appearance.metallicFactor,0,1)&&finite(appearance.roughnessFactor,0,1)&&typeof appearance.doubleSided==="boolean","author appearance");
 requireRig(Array.isArray(clips)&&integer(clips.length,1,RIG_LIMITS.clips),"author clips");
 let channels=0,keys=0;
 for(const c of clips){
  requireRig(f(c,["name","tracks"])&&typeof c.name==="string"&&c.name.length<=64&&Array.isArray(c.tracks)&&integer(c.tracks.length,1,RIG_LIMITS.channels),"author clip");
  for(const t of c.tracks){
   requireRig(++channels<=RIG_LIMITS.channels&&f(t,["joint","path","times","values"])&&integer(t.joint,0,joints.length-1)&&["rotation","translation"].includes(t.path)&&Array.isArray(t.times)&&integer(t.times.length,2,RIG_LIMITS.keys)&&Array.isArray(t.values)&&t.values.length===t.times.length,"author track");
   keys+=t.times.length;requireRig(keys<=RIG_LIMITS.keys&&t.times.every(v=>typeof v==="number"&&Number.isFinite(v)&&v>=0&&v<=RIG_LIMITS.duration)&&t.values.every(v=>vector(v,t.path==="rotation"?4:3)),"author keys");
   if(t.path==="rotation")for(const q of t.values)qnorm(q);
  }
 }
 const g={asset:{version:"2.0",generator:"FOUNDRY AF-005 explicit author"},scene:0,scenes:[{nodes:[0,1]}],nodes:[{mesh:0,skin:0}],meshes:[{primitives:[]}],skins:[],animations:[],buffers:[],bufferViews:[],accessors:[],materials:[{pbrMetallicRoughness:{baseColorFactor:appearance.baseColorFactor,metallicFactor:appearance.metallicFactor,roughnessFactor:appearance.roughnessFactor},doubleSided:appearance.doubleSided}]};
 const bin=[];let length=0;
 function attr(rows,type,componentType,extra={}){
  const width={SCALAR:1,VEC3:3,VEC4:4,MAT4:16}[type],size=componentType===5123?2:4;
  const bytes=new Uint8Array(rows.length*width*size),d=new DataView(bytes.buffer);
  for(let i=0;i<rows.length;i++)for(let k=0;k<width;k++){
   const v=rows[i][k],off=(i*width+k)*size;
   if(componentType===5126)d.setFloat32(off,v,true);else if(componentType===5123)d.setUint16(off,v,true);else d.setUint32(off,v,true);
  }
  const padding=(4-length%4)%4;bin.push(new Uint8Array(padding));length+=padding;
  const view=g.bufferViews.push({buffer:0,byteOffset:length,byteLength:bytes.length})-1;bin.push(bytes);length+=bytes.length;
  requireRig(length<=RIG_LIMITS.bytes,"author byte budget");
  return g.accessors.push({bufferView:view,componentType,count:rows.length,type,...extra})-1;
 }
 const lo=[Infinity,Infinity,Infinity],hi=[-Infinity,-Infinity,-Infinity];
 for(const p of positions)for(let k=0;k<3;k++){lo[k]=Math.min(lo[k],Math.fround(p[k]));hi[k]=Math.max(hi[k],Math.fround(p[k]));}
 const attributes={POSITION:attr(positions,"VEC3",5126,{min:lo,max:hi}),JOINTS_0:attr(jointIndices,"VEC4",5123),WEIGHTS_0:attr(weights,"VEC4",5126)};
 if(normals)attributes.NORMAL=attr(normals,"VEC3",5126);
 g.meshes[0].primitives.push({attributes,indices:attr(indices.map(i=>[i]),"SCALAR",5125),material:0});
 for(const j of joints)g.nodes.push({name:j.name,translation:j.t,rotation:j.q});
 for(let i=1;i<joints.length;i++){const p=g.nodes[joints[i].parent+1];(p.children??=[]).push(i+1);}
 const rest=worlds(joints.map(j=>({...j,q:qnorm(j.q)})));
 g.skins.push({joints:joints.map((_,i)=>i+1),skeleton:1,inverseBindMatrices:attr(rest.map(inverseBind),"MAT4",5126)});
 for(const c of clips){
  const a={name:c.name,samplers:[],channels:[]};
  for(const t of c.tracks){
   const input=attr(t.times.map(v=>[v]),"SCALAR",5126,{min:[Math.fround(t.times[0])],max:[Math.fround(t.times.at(-1))]});
   const output=attr(t.values,t.path==="translation"?"VEC3":"VEC4",5126);
   a.channels.push({sampler:a.samplers.push({input,output,interpolation:"LINEAR"})-1,target:{node:t.joint+1,path:t.path}});
  }
  g.animations.push(a);
 }
 const data=new Uint8Array(length);let offset=0;for(const b of bin){data.set(b,offset);offset+=b.length;}
 g.buffers.push({byteLength:length});
 const result=packGLB(g,data);admitRig(result);return result;
}
// Original two-joint strip, closed one-second clip, independent analytic midpoint.
export function hingeSpec(){
 const positions=[[-.25,0,0],[.25,0,0],[-.25,1,0],[.25,1,0],[-.25,2,0],[.25,2,0]];
 const q=Math.SQRT1_2;
 return {format:"foundry.rig-author.v1",joints:[{name:"root",parent:-1,t:[0,0,0],q:[0,0,0,1]},{name:"hinge",parent:0,t:[0,1,0],q:[0,0,0,1]}],
 positions,indices:[0,1,2,1,3,2,2,3,4,3,5,4],normals:positions.map(()=>[0,0,1]),
 jointIndices:positions.map((_,i)=>[i<4?0:1,0,0,0]),weights:positions.map(()=>[1,0,0,0]),
 appearance:{baseColorFactor:[.25,.65,.85,1],metallicFactor:0,roughnessFactor:.8,doubleSided:true},
 clips:[{name:"hinge-loop",tracks:[{joint:0,path:"translation",times:[0,.5,1],values:[[0,0,0],[.25,0,0],[0,0,0]]},{joint:1,path:"rotation",times:[0,.5,1],values:[[0,0,0,1],[0,0,q,q],[0,0,0,1]]}]}]};
}
export const hingeGLB=()=>authorRig(hingeSpec());
