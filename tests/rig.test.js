// SPDX-License-Identifier: Apache-2.0
import {test,expect} from "bun:test";
import {admitRig,repackRig,packGLB} from "../foundry/rig-format.js";
import {authorRig,hingeSpec,hingeGLB} from "../foundry/rig-author.js";
import {samplePose,compareRig,DEFAULT_RIG_PROFILE} from "../foundry/rig-pose.js";
import {inspectGLB} from "../foundry/glb.js";
const fixture=()=>admitRig(hingeGLB());
const corrupt=change=>{const r=fixture(),g=r.sourceJSON,bin=r.sourceBIN.slice();change(g,new DataView(bin.buffer));return packGLB(g,bin);};
const at=(g,id)=>{const a=g.accessors[id];return (g.bufferViews[a.bufferView].byteOffset??0)+(a.byteOffset??0);};
test("static gate unchanged; skeletal admission, rest and analytic hinge/root motion",()=>{
 const bytes=hingeGLB(),r=admitRig(bytes);
 expect(()=>inspectGLB(bytes)).toThrow("static meshes only");
 expect(r.geometry.triangles).toBe(4);
 expect(r.geometry.vertices).toBe(6);
 expect([...samplePose(r).positions]).toEqual(r.positions.flat());
 const pose=samplePose(r,"hinge-loop",.5,"ideal");
 expect(pose.root).toEqual([.25,0,0]);
 const expected=[0,0,0,.5,0,0,0,1,0,.5,1,0,-.75,.75,0,-.75,1.25,0];
 for(const [i,v] of pose.positions.entries())expect(v).toBeCloseTo(expected[i],12);
 expect([...samplePose(r,"hinge-loop",1).positions]).toEqual([...samplePose(r,"hinge-loop",0).positions]);
});
test("mixed skin weights and quaternion interpolation use analytic midpoint",()=>{
 const s=hingeSpec();s.weights[4]=[.5,.5,0,0];s.jointIndices[4]=[0,1,0,0];
 const r=admitRig(authorRig(s)),p=samplePose(r,"hinge-loop",.5,"ideal");
 expect(p.positions[12]).toBeCloseTo(-.375,12);expect(p.positions[13]).toBeCloseTo(1.375,12);
 const quarter=samplePose(fixture(),"hinge-loop",.25,"ideal");
 expect(quarter.positions[12]).toBeCloseTo(.125+(-.25-1)/Math.sqrt(2),12);
 expect(quarter.positions[13]).toBeCloseTo(1+(.75)/Math.sqrt(2),12);
});
test("malformed skeleton, joint weights, binds, timing and nonfinite keys reject",()=>{
 const cases=[
  [g=>{g.nodes[2].children=[1];},"cyclic"],
  [g=>{g.nodes[1].children=[2,2];},"cyclic"],
  [g=>{g.nodes[2].scale=[1,2,1];},"non-rigid"],
  [(g,d)=>d.setUint16(at(g,g.meshes[0].primitives[0].attributes.JOINTS_0),99,true),"joint index"],
  [(g,d)=>d.setFloat32(at(g,g.meshes[0].primitives[0].attributes.WEIGHTS_0),.5,true),"skin weight"],
  [(g,d)=>d.setFloat32(at(g,g.meshes[0].primitives[0].attributes.WEIGHTS_0),-1,true),"skin weight"],
  [(g,d)=>d.setFloat32(at(g,g.skins[0].inverseBindMatrices)+48,.1,true),"inverse bind"],
  [(g,d)=>d.setFloat32(at(g,g.animations[0].samplers[0].input)+4,0,true),"clip timing"],
  [(g,d)=>d.setFloat32(at(g,g.animations[0].samplers[0].output),NaN,true),"nonfinite"],
  [g=>{g.animations[0].samplers[0].interpolation="CUBICSPLINE";},"LINEAR"],
  [g=>{g.accessors[g.skins[0].inverseBindMatrices].count=10000;},"accessor format"],
  [g=>{g.buffers[0].uri="https://example.invalid/a";},"external reference"]
 ];
 for(const [mutate,reason] of cases)expect(()=>admitRig(corrupt(mutate))).toThrow(reason);
});
test("repeatable pose comparison, exact roundtrip and explicit advisory mappings",()=>{
 const a=fixture(),b=admitRig(repackRig(a)),p={...DEFAULT_RIG_PROFILE,requireClosedLoop:true,
  envelopes:[{name:"bounds",min:[-2,-1,-1],max:[2,3,1]}],
  attachments:[{name:"socket",joint:"hinge",region:"consumer-arm",offset:[0,1,0]}]};
 const r=compareRig(a,b,p);
 expect(r.numericalDisposition).toBe("PASS");
 expect(JSON.stringify(r)).toBe(JSON.stringify(compareRig(a,b,p)));
 expect(r.clips[0].sourceClosureM).toBe(0);
 expect(r.clips[0].rows[8].sourceAdvisory.envelopes[0].contains).toBe(true);
 const storedQ=a.clips[0].tracks[1].storedValues[1];
 expect(r.clips[0].rows[8].sourceAdvisory.attachments[0].positionM[0]).toBeCloseTo(.25-2*storedQ[2]*storedQ[3],12);
 expect(()=>compareRig(a,b,{...p,attachments:[{name:"x",joint:"missing",region:"arm",offset:[0,0,0]}]})).toThrow("unknown attachment");
});
test("deformation, root motion, loop and material defects cannot pass",()=>{
 const a=fixture(),s=hingeSpec();s.clips[0].tracks[0].values[1]=[.5,0,0];s.clips[0].tracks[0].values[2]=[.2,0,0];s.appearance.roughnessFactor=.1;
 const b=admitRig(authorRig(s)),r=compareRig(a,b,{...DEFAULT_RIG_PROFILE,requireClosedLoop:true});
 for(const k of ["deformation","rootMotion","loopDisplacement","absoluteLoopClosure","material"])expect(r.checks[k].status).toBe("FAIL");
 expect(r.numericalDisposition).toBe("FAIL");
 const c=hingeSpec();c.normals=null;
 expect(compareRig(a,admitRig(authorRig(c))).checks.animatedNormals.status).toBe("NOT RUN");
 const d=hingeSpec();d.indices.reverse();
 expect(compareRig(a,admitRig(authorRig(d))).checks.correspondence.status).toBe("NOT RUN");
});

test("admitted rounding is normalized for rest; unweighted joint drift is still checked",()=>{
 const a=hingeSpec();a.weights[0]=[.999995,0,0,0];
 const r=admitRig(authorRig(a));
 expect([...samplePose(r).positions]).toEqual(r.positions.flat());
 const b=hingeSpec();b.jointIndices=b.positions.map(()=>[0,0,0,0]);
 const c=hingeSpec();c.jointIndices=c.positions.map(()=>[0,0,0,0]);
 c.clips[0].tracks[1].values[2]=[0,0,Math.SQRT1_2,Math.SQRT1_2];
 const result=compareRig(admitRig(authorRig(b)),admitRig(authorRig(c)),{...DEFAULT_RIG_PROFILE,requireClosedLoop:true});
 expect(result.checks.deformation.status).toBe("PASS");
 expect(result.checks.jointRotation.status).toBe("FAIL");
 expect(result.checks.absoluteJointLoopRotation.status).toBe("FAIL");
});

test("admitted stored inverse-bind coefficients govern both rest and animated positions",()=>{
 const s=hingeSpec();s.positions.forEach(p=>p[0]*=1000);
 const a=admitRig(authorRig(s)),bin=a.sourceBIN.slice(),g=a.sourceJSON,d=new DataView(bin.buffer);
 const offset=at(g,g.skins[0].inverseBindMatrices);
 d.setFloat32(offset,1.000009,true);
 const stored=d.getFloat32(offset,true),b=admitRig(packGLB(g,bin));
 expect(b.inverseBinds[0][0]).toBe(stored);
 const expected=250*(stored-1);
 expect(expected).toBeCloseTo(.0022351741790771484,12);
 expect(samplePose(b).positions[3]).toBeCloseTo(250*stored,12);
 expect(samplePose(b,"hinge-loop",.5).positions[3]).toBeCloseTo(250*stored+.25,12);
 const result=compareRig(a,b);
 for(const k of ["restPose","deformation"]){
  expect(result.checks[k].value).toBeCloseTo(expected,12);
  expect(result.checks[k].status).toBe("FAIL");
 }
 expect(result.numericalDisposition).toBe("FAIL");
 expect([...samplePose(admitRig(repackRig(b))).positions]).toEqual([...samplePose(b).positions]);
});
test("stored column-major bind linear part and translation affect the correct quantities",()=>{
 const a=fixture(),bin=a.sourceBIN.slice(),g=a.sourceJSON,d=new DataView(bin.buffer);
 const offset=at(g,g.skins[0].inverseBindMatrices);
 d.setFloat32(offset+8*4,0.000009,true); // Z-to-X linear term
 d.setFloat32(offset+12*4,0.000008,true); // X translation
 const shear=d.getFloat32(offset+8*4,true),translation=d.getFloat32(offset+12*4,true);
 const b=admitRig(packGLB(g,bin)),p=samplePose(b);
 expect(p.positions[0]).toBeCloseTo(-.25+translation,12);
 expect(p.normals[0]).toBeCloseTo(shear/Math.hypot(shear,1),12);
 expect(p.normals[2]).toBeCloseTo(1/Math.hypot(shear,1),12);
 expect(compareRig(a,b,{...DEFAULT_RIG_PROFILE,normalDeg:0}).checks.animatedNormals.status).toBe("FAIL");
 expect(()=>admitRig(corrupt((g,d)=>d.setFloat32(at(g,g.skins[0].inverseBindMatrices)+3*4,0.000009,true)))).toThrow("inverse bind must be affine");
});
test("explicit null joint transforms reject; omitted identity defaults remain valid",()=>{
 for(const key of ["translation","rotation"]){
  // Root has identity transforms, so the old inverse-bind check did not catch
  // a null silently replaced with a default.
  expect(()=>admitRig(corrupt(g=>{g.nodes[1][key]=null;}))).toThrow("joint transform");
  const omitted=admitRig(corrupt(g=>{delete g.nodes[1][key];}));
  expect([...samplePose(omitted).positions]).toEqual([...samplePose(fixture()).positions]);
 }
});
test("zero angular thresholds pass identical and sign-equivalent rotations and detect real change",()=>{
 const s=hingeSpec();s.normals=s.positions.map(()=>[Math.SQRT1_2,Math.SQRT1_2,0]);
 const a=admitRig(authorRig(s)),profile={...DEFAULT_RIG_PROFILE,jointDeg:0,normalDeg:0,requireClosedLoop:true};
 const same=compareRig(a,a,profile);
 expect(same.checks.jointRotation.value).toBe(0);
 expect(same.checks.animatedNormals.value).toBe(0);
 expect(same.checks.absoluteJointLoopRotation.value).toBe(0);
 expect(same.numericalDisposition).toBe("PASS");
 const b=hingeSpec();b.clips[0].tracks[1].values=b.clips[0].tracks[1].values.map(q=>q.map(x=>-x));
 const equivalent=compareRig(fixture(),admitRig(authorRig(b)),profile);
 expect(equivalent.checks.jointRotation.value).toBe(0);
 expect(equivalent.numericalDisposition).toBe("PASS");
 b.clips[0].tracks[1].values[1]=[0,0,Math.sin(Math.PI/4+1e-7),Math.cos(Math.PI/4+1e-7)];
 const altered=compareRig(fixture(),admitRig(authorRig(b)),profile);
 expect(altered.checks.jointRotation.value>0).toBe(true);
 expect(altered.checks.jointRotation.status).toBe("FAIL");
});

test("explicit null PBR factors reject in import and authoring; omitted defaults and zero survive",()=>{
 const defaults={baseColorFactor:[1,1,1,1],metallicFactor:1,roughnessFactor:1};
 for(const key of Object.keys(defaults)){
  expect(()=>admitRig(corrupt(g=>{g.materials[0].pbrMetallicRoughness[key]=null;}))).toThrow("opaque PBR material");
  const spec=hingeSpec();spec.appearance[key]=null;
  expect(()=>authorRig(spec)).toThrow("author appearance");
  const a=admitRig(corrupt(g=>{delete g.materials[0].pbrMetallicRoughness[key];}));
  expect(a.appearance[key]).toEqual(defaults[key]);
  expect(admitRig(repackRig(a)).appearance[key]).toEqual(defaults[key]);
  const zero=key==="baseColorFactor"?[0,0,0,1]:0;
  const b=admitRig(corrupt(g=>{g.materials[0].pbrMetallicRoughness[key]=zero;}));
  expect(b.appearance[key]).toEqual(zero);
  expect(compareRig(a,b).checks.material.status).toBe("FAIL");
 }
});
test("other optional skeletal fields cannot silently default explicit null",()=>{
 for(const [mutate,reason] of [
  [g=>{g.nodes[2].children=null;},"children"],
  [g=>{g.meshes[0].primitives[0].mode=null;},"primitive subset"],
  [g=>{g.bufferViews[0].byteOffset=null;},"packed buffer view"],
  [g=>{g.accessors[0].byteOffset=null;},"accessor range/alignment"],
  [g=>{g.animations[0].samplers[0].interpolation=null;},"LINEAR channels only"]
 ])expect(()=>admitRig(corrupt(mutate))).toThrow(reason);
});
test("small spherical rotations preserve key subdivision at the admitted coordinate ceiling",()=>{
 const s=hingeSpec();s.normals=null;s.positions=s.positions.map(([x,y])=>[Math.sign(x)*1000,y*500,0]);
 const q=t=>[0,0,Math.sin(.0316*t),Math.cos(.0316*t)];
 s.clips[0].tracks=[{joint:0,path:"rotation",times:[0,1],values:[q(0),q(1)]}];
 const b=JSON.parse(JSON.stringify(s));b.clips[0].tracks[0].times=[0,.25,1];b.clips[0].tracks[0].values=[q(0),q(.25),q(1)];
 const a=admitRig(authorRig(s)),candidate=admitRig(authorRig(b)),result=compareRig(a,candidate);
 expect(result.numericalDisposition).toBe("PASS");
 expect(result.checks.deformation.value<.000002).toBe(true);
 // Independent analytic oracle: use admitted endpoint angle and a 2D
 // rotation matrix, not another implementation of quaternion SLERP.
 const end=a.clips[0].tracks[0].values[1],theta=2*Math.atan2(end[2],end[3]);
 for(const t of [0,.125,.25,.375,.75,1]){
  const p=samplePose(a,"hinge-loop",t,"ideal"),c=Math.cos(theta*t),sn=Math.sin(theta*t);
  expect(p.positions[0]).toBeCloseTo(-1000*c,9);
  expect(p.positions[1]).toBeCloseTo(-1000*sn,9);
  expect(p.positions[12]).toBeCloseTo(-1000*c-1000*sn,9);
  expect(p.positions[13]).toBeCloseTo(-1000*sn+1000*c,9);
 }
});
test("SLERP keeps tiny rotations when dot rounds to one and respects shortest arc",()=>{
 const s=hingeSpec(),q=[0,0,1e-10,1];
 s.clips[0].tracks=[{joint:0,path:"rotation",times:[0,1],values:[[0,0,0,1],q]}];
 const a=admitRig(authorRig(s)),p=samplePose(a,"hinge-loop",.25);
 expect(p.jointWorld[0].q[2]>0).toBe(true);
 expect(p.jointWorld[0].q[2]).toBeCloseTo(a.clips[0].tracks[0].values[1][2]*.25,18);
 s.clips[0].tracks[0].values[1]=q.map(v=>-v);
 const b=admitRig(authorRig(s));
 expect(compareRig(a,b,{...DEFAULT_RIG_PROFILE,jointDeg:0,normalDeg:0,positionM:0}).numericalDisposition).toBe("PASS");
});

test("scaled stored JSON quaternions reject instead of hiding a non-rigid transform",()=>{
 const spec=hingeSpec();spec.positions=spec.positions.map(([x,y,z])=>[x*1000,y*500,z]);
 spec.joints[0].q=[0,0,Math.SQRT1_2,Math.SQRT1_2];
 const source=admitRig(authorRig(spec)),scaled=spec.joints[0].q.map(v=>v*1.000009);
 const g=JSON.parse(JSON.stringify(source.sourceJSON));
 g.nodes[1].rotation=scaled;
 expect(()=>admitRig(packGLB(g,source.sourceBIN))).toThrow("unit quaternion");
 spec.joints[0].q=scaled;
 expect(()=>authorRig(spec)).toThrow("unit quaternion");
 // Float32-sized drift is not admissible in a JSON node transform either.
 g.nodes[1].rotation=[0,0,Math.fround(Math.SQRT1_2),Math.fround(Math.SQRT1_2)];
 expect(()=>admitRig(packGLB(g,source.sourceBIN))).toThrow("unit quaternion");
 const copy=admitRig(repackRig(source));
 expect(copy.sourceJSON.nodes[1].rotation).toEqual(source.sourceJSON.nodes[1].rotation);
 expect(compareRig(source,copy,{...DEFAULT_RIG_PROFILE,positionM:0,jointDeg:0,normalDeg:0}).numericalDisposition).toBe("PASS");
 // Independent raw matrix formula: a norm-scaled 90-degree rotation
 // changes the stored transform at large coordinates.
 const z=scaled[2],w=scaled[3],x=250,y=1000;
 const delta=Math.hypot((1-2*z*z)*x-2*z*w*y+y,2*z*w*x+(1-2*z*z)*y-x);
 expect(delta>.02).toBe(true);
});
test("rotation accessor rounding accepts Float32 unit keys but rejects magnitude drift",()=>{
 const a=fixture(),q=a.clips[0].tracks[1].values[1];
 expect(Math.hypot(...q)).toBeCloseTo(1,14);
 for(const scale of [1.000009,.999991]){
  const spec=hingeSpec();spec.clips[0].tracks[1].values[1]=[0,0,Math.SQRT1_2*scale,Math.SQRT1_2*scale];
  expect(()=>authorRig(spec)).toThrow("unit quaternion");
  expect(()=>admitRig(corrupt((g,d)=>{
   const offset=at(g,g.animations[0].samplers[1].output)+16;
   d.setFloat32(offset+8,Math.SQRT1_2*scale,true);d.setFloat32(offset+12,Math.SQRT1_2*scale,true);
  }))).toThrow("unit quaternion");
 }
 expect(compareRig(a,admitRig(repackRig(a))).numericalDisposition).toBe("PASS");
});
test("optional exported object names require strings and preserve valid supplied values",()=>{
 const objects=[
  [g=>g.nodes[0],"mesh node"],[g=>g.meshes[0],"mesh"],[g=>g.scenes[0],"scene"],
  [g=>g.skins[0],"skin"],[g=>g.materials[0],"material"]
 ];
 for(const [select,label] of objects){
  for(const value of [7,null,false,{},[]])expect(()=>admitRig(corrupt(g=>{select(g).name=value;}))).toThrow(label+" name must be a string");
  for(const value of ["","Original model – 01"]){
   const a=admitRig(corrupt(g=>{select(g).name=value;})),b=admitRig(repackRig(a));
   expect(select(b.sourceJSON).name).toBe(value);
   expect(compareRig(a,b).numericalDisposition).toBe("PASS");
  }
  const omitted=admitRig(corrupt(g=>{delete select(g).name;}));
  expect(select(admitRig(repackRig(omitted)).sourceJSON).name).toBe(undefined);
 }
 for(const key of ["generator","copyright"]){
  for(const value of [7,null,{}])expect(()=>admitRig(corrupt(g=>{g.asset[key]=value;}))).toThrow("asset metadata must be strings");
  const a=admitRig(corrupt(g=>{g.asset[key]="Original metadata";}));
  expect(admitRig(repackRig(a)).sourceJSON.asset[key]).toBe("Original metadata");
 }
});

test("stored Float32 key magnitudes accumulate through a 32-joint affine hierarchy",()=>{
 const s=hingeSpec();s.normals=null;s.positions=s.positions.map(([x,y,z])=>[x*1000,y*500,z]);
 s.joints=Array.from({length:32},(_,i)=>({name:"joint-"+i,parent:i-1,t:[0,0,0],q:[0,0,0,1]}));
 s.jointIndices=s.positions.map(()=>[31,0,0,0]);
 s.clips[0].tracks=s.joints.map((_,i)=>({joint:i,path:"rotation",times:[0,1],values:[[0,0,0,1],[0,0,.6,.8]]}));
 const a=admitRig(authorRig(s)),g=a.sourceJSON,bin=a.sourceBIN.slice(),d=new DataView(bin.buffer);
 for(const sampler of g.animations[0].samplers){
  const offset=at(g,sampler.output)+16;
  d.setFloat32(offset+8,.5999999642372131,true);d.setFloat32(offset+12,.7999999523162842,true);
 }
 const b=admitRig(packGLB(g,bin));
 expect(a.clips[0].tracks[0].storedValues[1]).toEqual([0,0,Math.fround(.6),Math.fround(.8)]);
 expect(b.clips[0].tracks[0].storedValues[1]).toEqual([0,0,.5999999642372131,.7999999523162842]);
 // Independent complex-plane oracle: multiply raw local XY linear maps 32
 // times, not a product of normalized orientation quaternions.
 const oracle=(q,p)=>{
  const re=1-2*q[2]*q[2],im=2*q[2]*q[3];let [x,y,z]=p;
  for(let j=0;j<32;j++)[x,y]=[re*x-im*y,im*x+re*y];
  return [x,y,z];
 };
 const ap=samplePose(a,"hinge-loop",1),bp=samplePose(b,"hinge-loop",1);let expected=0;
 for(let i=0;i<a.positions.length;i++){
  const x=oracle(a.clips[0].tracks[0].storedValues[1],a.positions[i]),y=oracle(b.clips[0].tracks[0].storedValues[1],b.positions[i]);
  for(let k=0;k<3;k++){
   expect(ap.positions[i*3+k]).toBeCloseTo(x[k],8);
   expect(bp.positions[i*3+k]).toBeCloseTo(y[k],8);
  }
  expected=Math.max(expected,Math.hypot(...x.map((v,k)=>v-y[k])));
 }
 expect(expected).toBeCloseTo(.007250428150297341,9);
 const r=compareRig(a,b);
 expect(r.clips[0].rows.at(-1).maximumM).toBeCloseTo(expected,8);
 expect(r.checks.deformation.status).toBe("FAIL");
 expect(r.numericalDisposition).toBe("FAIL");
 expect(compareRig(b,admitRig(repackRig(b)),{...DEFAULT_RIG_PROFILE,positionM:0,jointDeg:0}).numericalDisposition).toBe("PASS");
});
