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
 const pose=samplePose(r,"hinge-loop",.5);
 expect(pose.root).toEqual([.25,0,0]);
 const expected=[0,0,0,.5,0,0,0,1,0,.5,1,0,-.75,.75,0,-.75,1.25,0];
 for(const [i,v] of pose.positions.entries())expect(v).toBeCloseTo(expected[i],12);
 expect([...samplePose(r,"hinge-loop",1).positions]).toEqual([...samplePose(r,"hinge-loop",0).positions]);
});
test("mixed skin weights and quaternion interpolation use analytic midpoint",()=>{
 const s=hingeSpec();s.weights[4]=[.5,.5,0,0];s.jointIndices[4]=[0,1,0,0];
 const r=admitRig(authorRig(s)),p=samplePose(r,"hinge-loop",.5);
 expect(p.positions[12]).toBeCloseTo(-.375,12);expect(p.positions[13]).toBeCloseTo(1.375,12);
 const quarter=samplePose(fixture(),"hinge-loop",.25);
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
 expect(r.clips[0].rows[8].sourceAdvisory.attachments[0].positionM[0]).toBeCloseTo(-.75,12);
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
