// SPDX-License-Identifier: Apache-2.0
import {RIG_LIMITS,requireRig,finite,vector,worlds,rotate,add,sub,qmul} from "./rig-format.js";
export const RIG_POSE_ALGORITHM="foundry.af005.cpu-rigid-lbs.v5";
// glTF stores MAT4 column-major. Directions use w=0, positions use w=1.
function bindVector(m,p,w){
 const [x,y,z]=p;
 return [m[0]*x+m[4]*y+m[8]*z+m[12]*w,m[1]*x+m[5]*y+m[9]*z+m[13]*w,m[2]*x+m[6]*y+m[10]*z+m[14]*w];
}
// sin(x)/x evaluated without a singularity at zero. The small-angle
// polynomial is accurate to double precision on this interval; it is
// not a substitution of normalized linear interpolation for SLERP.
function sinc(x){
 if(Math.abs(x)<1e-4){const x2=x*x;return 1-x2/6+x2*x2/120;}
 return Math.sin(x)/x;
}
function slerp(a,b,u){
 if(a.reduce((s,x,i)=>s+x*b[i],0)<0)b=b.map(x=>-x);
 if(u===0)return a;if(u===1)return b;
 const difference=Math.hypot(...a.map((v,i)=>v-b[i]));
 if(difference===0)return a;
 // Chord lengths preserve tiny angles even when the dot rounds to one.
 const sum=Math.hypot(...a.map((v,i)=>v+b[i]));
 const theta=2*Math.atan2(difference,sum),denominator=sinc(theta);
 const wa=(1-u)*sinc((1-u)*theta)/denominator,wb=u*sinc(u*theta)/denominator;
 const q=a.map((v,i)=>wa*v+wb*b[i]);
 const n=Math.hypot(...q);return q.map(x=>x/n);
}
// Stored-key interpolation follows the pinned r180 QuaternionLinearInterpolant
// / Quaternion.slerpFlat contract, including unmodified endpoints and its
// machine-epsilon fallback. See vendor/three/build/three.core.min.js (MIT).
// Unlike ideal SLERP, raw dot products need not be the cosine of a unit arc.
function storedSlerp(a,b,u){
 if(u===0||a.every((v,i)=>v===b[i]))return a;
 if(u===1)return b;
 const dot=a.reduce((s,v,i)=>s+v*b[i],0),sign=dot<0?-1:1,sinSquared=1-dot*dot;
 let wa=1-u,wb=u;
 if(sinSquared>Number.EPSILON){
  const sin=Math.sqrt(sinSquared),theta=Math.atan2(sin,Math.abs(dot));
  wa=Math.sin((1-u)*theta)/sin;wb=Math.sin(u*theta)/sin;
 }
 const q=a.map((v,i)=>v*wa+b[i]*(wb*sign));
 // r180 normalizes its near-identity linear fallback, not the general arc.
 if(wa===1-wb){const scale=1/Math.sqrt(q.reduce((s,v)=>s+v*v,0));return q.map(v=>v*scale);}
 return q;
}
function interpolate(track,time,stored=false){
 const {times,path}=track,values=stored&&path==="rotation"?track.storedValues:track.values;
 if(time<=times[0])return values[0];if(time>=times.at(-1))return values.at(-1);
 let lo=0,hi=times.length-1;while(hi-lo>1){const m=(lo+hi)>>1;if(times[m]<=time)lo=m;else hi=m;}
 const u=(time-times[lo])/(times[hi]-times[lo]),a=values[lo],b=values[hi];
 return path==="rotation"?(stored?storedSlerp:slerp)(a,b,u):a.map((v,i)=>v+(b[i]-v)*u);
}
// Column-major affine linear parts, composed without a quaternion-product
// shortcut: non-unit stored coefficients introduce tiny scale/shear terms.
function linear(q){
 const [x,y,z,w]=q,xx=2*x*x,yy=2*y*y,zz=2*z*z,xy=2*x*y,xz=2*x*z,yz=2*y*z,wx=2*w*x,wy=2*w*y,wz=2*w*z;
 return [1-(yy+zz),xy+wz,xz-wy,xy-wz,1-(xx+zz),yz+wx,xz+wy,yz-wx,1-(xx+yy)];
}
function applyLinear(m,v){const [x,y,z]=v;return [m[0]*x+m[3]*y+m[6]*z,m[1]*x+m[4]*y+m[7]*z,m[2]*x+m[5]*y+m[8]*z];}
function multiplyLinear(a,b){return [...applyLinear(a,b.slice(0,3)),...applyLinear(a,b.slice(3,6)),...applyLinear(a,b.slice(6,9))];}
function affineWorlds(joints,local){
 const out=[];
 for(let i=0;i<joints.length;i++){
  const {t,q}=local[i],parent=joints[i].parent,p=parent<0?null:out[parent];
  const norm=Math.hypot(...q);requireRig(Number.isFinite(norm)&&norm>0,"stored pose quaternion");
  const orientation=q.map(v=>v/norm),m=linear(q);
  const w=p?{t:add(p.t,applyLinear(p.linear,t)),q:qmul(p.q,orientation),linear:multiplyLinear(p.linear,m)}:{t:[...t],q:orientation,linear:m};
  requireRig(vector(w.t,3,-32000,32000)&&w.linear.every(Number.isFinite)&&w.q.every(Number.isFinite),"world transform range");
  out.push(w);
 }
 return out;
}
const jointDirection=(w,v)=>w.linear?applyLinear(w.linear,v):rotate(w.q,v);
export function samplePose(rig,clipName=null,time=0,evaluation="stored"){
 requireRig(evaluation==="stored"||evaluation==="ideal","pose evaluation mode");
 const stored=evaluation==="stored",local=rig.joints.map(j=>({t:j.t,q:stored?j.storedRotation:j.q}));
 if(clipName!==null){
  const clip=rig.clips.find(c=>c.name===clipName);requireRig(clip&&finite(time,0,clip.duration),"unknown clip or sample time");
  for(const track of clip.tracks)local[track.joint][track.path==="translation"?"t":"q"]=interpolate(track,time,stored);
 }
 const jointWorld=stored?affineWorlds(rig.joints,local):worlds(rig.joints,local),positions=new Float64Array(rig.positions.length*3),normals=rig.normals?new Float64Array(positions.length):null;
 const transforms=jointWorld.map((w,i)=>({current:w,bind:rig.inverseBinds[i]}));
 for(let i=0;i<rig.positions.length;i++){
  const p=rig.positions[i],n=rig.normals?.[i];
  let out=[0,0,0],normal=[0,0,0];
  // Match r180 normalization into the Float32 skin-weight attribute in
  // stored mode; ideal mode retains the earlier double-weight diagnostic.
  const weightSum=rig.weights[i].reduce((a,b)=>a+b,0);
  for(let k=0;k<4;k++){
   const weight=stored?Math.fround(rig.weights[i][k]*(1/weightSum)):rig.weights[i][k]/weightSum;if(weight===0)continue;
   const {current,bind}=transforms[rig.jointIndices[i][k]];
   const x=add(jointDirection(current,bindVector(bind,p,1)),current.t);
   out=out.map((v,j)=>v+x[j]*weight);
   if(n){const y=jointDirection(current,bindVector(bind,n,0));normal=normal.map((v,j)=>v+y[j]*weight);}
  }
  requireRig(vector(out,3,-33000,33000),"deformation coordinate bound");positions.set(out,i*3);
  if(normals){const len=Math.hypot(...normal);requireRig(len>1e-8,"collapsed skinned normal");normals.set(normal.map(v=>v/len),i*3);}
 }
 const min=[Infinity,Infinity,Infinity],max=[-Infinity,-Infinity,-Infinity];
 for(let i=0;i<positions.length;i++){const k=i%3;min[k]=Math.min(min[k],positions[i]);max[k]=Math.max(max[k],positions[i]);}
 return {positions,normals,jointWorld,bounds:{min,max},root:jointWorld[0].t};
}
export const DEFAULT_RIG_PROFILE=Object.freeze({format:"foundry.rig-profile.v1",frames:17,positionM:.001,rootM:.001,loopM:.001,normalDeg:1,jointDeg:1,requireClosedLoop:false,envelopes:[],attachments:[]});
export function validateRigProfile(p){
 requireRig(p&&Object.keys(p).sort().join(",")==="attachments,envelopes,format,frames,jointDeg,loopM,normalDeg,positionM,requireClosedLoop,rootM"&&p.format===DEFAULT_RIG_PROFILE.format&&Number.isInteger(p.frames)&&p.frames>=2&&p.frames<=RIG_LIMITS.frames&&["positionM","rootM","loopM"].every(k=>finite(p[k],0,100))&&["normalDeg","jointDeg"].every(k=>finite(p[k],0,180))&&typeof p.requireClosedLoop==="boolean","comparison profile");
 const names=new Set();
 for(const [key,limit] of [["envelopes",16],["attachments",32]]){
  requireRig(Array.isArray(p[key])&&p[key].length<=limit,"profile region budget");
  for(const e of p[key]){
   requireRig(e&&typeof e.name==="string"&&e.name.length>=1&&e.name.length<=64&&!names.has(e.name),"region name");names.add(e.name);
   if(key==="envelopes")requireRig(Object.keys(e).sort().join(",")==="max,min,name"&&vector(e.min,3,-33000,33000)&&vector(e.max,3,-33000,33000)&&e.min.every((v,i)=>v<=e.max[i]),"envelope");
   else requireRig(Object.keys(e).sort().join(",")==="joint,name,offset,region"&&typeof e.joint==="string"&&e.joint.length<=64&&typeof e.region==="string"&&e.region.length>=1&&e.region.length<=64&&vector(e.offset,3),"attachment mapping");
  }
 }
 return JSON.parse(JSON.stringify(p));
}
function distance(a,b){return Math.hypot(...sub(a,b));}
// Quaternion chord lengths avoid acos rounding near zero. Sign alignment
// identifies q and -q as the same rotation; identical inputs give exact zero.
function angle(a,b){
 const sign=a.reduce((s,v,i)=>s+v*b[i],0)<0?-1:1;
 const difference=Math.hypot(...a.map((v,i)=>v-sign*b[i]));
 const sum=Math.hypot(...a.map((v,i)=>v+sign*b[i]));
 return 4*Math.atan2(difference,sum)*180/Math.PI;
}
function normalDelta(a,b){
 let maximum=0;
 for(let i=0;i<a.length;i+=3){
  const dot=a[i]*b[i]+a[i+1]*b[i+1]+a[i+2]*b[i+2];
  const cross=Math.hypot(a[i+1]*b[i+2]-a[i+2]*b[i+1],a[i+2]*b[i]-a[i]*b[i+2],a[i]*b[i+1]-a[i+1]*b[i]);
  maximum=Math.max(maximum,Math.atan2(cross,dot)*180/Math.PI);
 }
 return maximum;
}
function maxDelta(a,b){
 requireRig(a.length===b.length,"vertex correspondence");
 let max=0,sum=0;
 for(let i=0;i<a.length;i+=3){const d=Math.hypot(a[i]-b[i],a[i+1]-b[i+1],a[i+2]-b[i+2]);max=Math.max(max,d);sum+=d*d;}
 return {maximumM:max,rmsM:Math.sqrt(sum/(a.length/3))};
}
export function advisoryPose(rig,pose,profile){
 return {envelopes:profile.envelopes.map(e=>({name:e.name,contains:pose.bounds.min.every((v,k)=>v>=e.min[k]&&pose.bounds.max[k]<=e.max[k])})),
  attachments:profile.attachments.map(e=>{
   const i=rig.joints.findIndex(j=>j.name===e.joint);requireRig(i>=0,"unknown attachment joint "+e.joint);
   const w=pose.jointWorld[i];return {name:e.name,joint:e.joint,region:e.region,positionM:add(w.t,jointDirection(w,e.offset))};
  })};
}
export function compareRig(a,b,config=DEFAULT_RIG_PROFILE){
 const profile=validateRigProfile(config),checks={};
 function check(k,value,threshold){checks[k]={value,threshold,status:value<=threshold?"PASS":"FAIL"};}
 const compatible=a.positions.length===b.positions.length&&a.indices.length===b.indices.length&&a.indices.every((v,i)=>v===b.indices[i])&&a.joints.length===b.joints.length&&a.joints.every((j,i)=>j.name===b.joints[i].name&&j.parent===b.joints[i].parent)&&a.clips.length===b.clips.length&&a.clips.every(c=>b.clips.some(x=>x.name===c.name&&x.duration===c.duration));
 checks.correspondence={status:compatible?"PASS":"NOT RUN",reason:"exact vertex/index ordering, named hierarchy and clip duration contract"};
 const material=JSON.stringify(a.appearance)===JSON.stringify(b.appearance);
 checks.material={status:material?"PASS":"FAIL",reason:"exact supported opaque PBR factors"};
 if(!compatible)return {format:"foundry.rig-comparison.v1",profile,checks,clips:[],numericalDisposition:material?"NOT RUN":"FAIL",visualReview:"NOT RUN",intendedUseReview:"NOT RUN",redistributionReview:"NOT RUN"};
 requireRig(a.positions.length*profile.frames*a.clips.length<=2000000,"comparison vertex-frame budget");
 const restA=samplePose(a),restB=samplePose(b),rest=maxDelta(restA.positions,restB.positions);
 check("restPose",rest.maximumM,profile.positionM);
 const restJoints=Math.max(...restA.jointWorld.map((w,i)=>distance(w.t,restB.jointWorld[i].t)));
 check("restJoints",restJoints,profile.positionM);
 let deform=0,root=0,loop=0,absoluteClosure=0,jointMotion=0,jointLoop=0,jointLoopAngle=0,jointAngle=Math.max(...restA.jointWorld.map((w,i)=>angle(w.q,restB.jointWorld[i].q))),normalAngle=restA.normals&&restB.normals?normalDelta(restA.normals,restB.normals):null;
 const clips=[];
 for(const clip of a.clips){
  const rows=[];let first,last;
  for(let i=0;i<profile.frames;i++){
   const time=clip.duration*i/(profile.frames-1),x=samplePose(a,clip.name,time),y=samplePose(b,clip.name,time);
   if(i===0)first=[x,y];if(i===profile.frames-1)last=[x,y];
   const delta=maxDelta(x.positions,y.positions),rootDelta=distance(sub(x.root,first[0].root),sub(y.root,first[1].root));
   deform=Math.max(deform,delta.maximumM);root=Math.max(root,rootDelta);
   jointAngle=Math.max(jointAngle,...x.jointWorld.map((w,j)=>angle(w.q,y.jointWorld[j].q)));
   jointMotion=Math.max(jointMotion,...x.jointWorld.map((w,j)=>distance(w.t,y.jointWorld[j].t)));
   if(normalAngle!==null)normalAngle=Math.max(normalAngle,normalDelta(x.normals,y.normals));
   rows.push({time,...delta,rootMotionDeltaM:rootDelta,sourceBounds:x.bounds,candidateBounds:y.bounds,sourceAdvisory:advisoryPose(a,x,profile),candidateAdvisory:advisoryPose(b,y,profile)});
  }
  // Report absolute closure independently; compare per-vertex loop displacement
  // rather than merely comparing two scalar magnitudes.
  const x=first[0].positions,y=first[1].positions,u=last[0].positions,v=last[1].positions;
  const dx=Float64Array.from(u,(z,i)=>z-x[i]),dy=Float64Array.from(v,(z,i)=>z-y[i]),closure=maxDelta(dx,dy);
  loop=Math.max(loop,closure.maximumM);
  const sourceClosureM=maxDelta(x,u).maximumM,candidateClosureM=maxDelta(y,v).maximumM;
  absoluteClosure=Math.max(absoluteClosure,sourceClosureM,candidateClosureM);
  const jointClosures=first.map((f,k)=>({positionM:Math.max(...f.jointWorld.map((w,j)=>distance(w.t,last[k].jointWorld[j].t))),rotationDeg:Math.max(...f.jointWorld.map((w,j)=>angle(w.q,last[k].jointWorld[j].q)))}));
  jointLoop=Math.max(jointLoop,...jointClosures.map(x=>x.positionM));
  jointLoopAngle=Math.max(jointLoopAngle,...jointClosures.map(x=>x.rotationDeg));
  clips.push({name:clip.name,duration:clip.duration,sourceClosureM,candidateClosureM,closureDeltaM:closure.maximumM,sourceJointClosure:jointClosures[0],candidateJointClosure:jointClosures[1],rows});
 }
 check("deformation",deform,profile.positionM);check("rootMotion",root,profile.rootM);check("loopDisplacement",loop,profile.loopM);
 check("jointRotation",jointAngle,profile.jointDeg);check("jointPosition",jointMotion,profile.positionM);
 if(normalAngle!==null)check("animatedNormals",normalAngle,profile.normalDeg);
 else checks.animatedNormals={status:!a.normals&&!b.normals?"NOT APPLICABLE":"NOT RUN",reason:"authored vertex normals absent on "+(!a.normals&&!b.normals?"both":"one")+" asset(s)"};
 if(profile.requireClosedLoop){check("absoluteLoopClosure",absoluteClosure,profile.loopM);check("absoluteJointLoopPosition",jointLoop,profile.loopM);check("absoluteJointLoopRotation",jointLoopAngle,profile.jointDeg);}
 else for(const name of ["absoluteLoopClosure","absoluteJointLoopPosition","absoluteJointLoopRotation"])checks[name]={status:"NOT APPLICABLE",reason:"profile permits non-looping clips; closure distances still reported"};
 return {format:"foundry.rig-comparison.v1",profile,checks,rest,clips,numericalDisposition:Object.values(checks).some(c=>c.status==="FAIL")?"FAIL":Object.values(checks).some(c=>c.status==="NOT RUN")?"NOT RUN":"PASS",visualReview:"NOT RUN",intendedUseReview:"NOT RUN",redistributionReview:"NOT RUN"};
}
