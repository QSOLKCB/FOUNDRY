// SPDX-License-Identifier: Apache-2.0
import * as T from "three";
import {admitRig,repackRig,RIG_LIMITS} from "./rig-format.js";
import {samplePose,RIG_POSE_ALGORITHM} from "./rig-pose.js";
import {hingeGLB} from "./rig-author.js";
import {sha256} from "./lab-evidence.js";
const $=id=>document.getElementById(id),canvas=$("rigView"),scene=new T.Scene(),camera=new T.PerspectiveCamera(48,1,.01,100);
scene.background=new T.Color("#17252e");scene.add(new T.HemisphereLight("#e9f5ff","#59656b",2.5));
const key=new T.DirectionalLight("#fff1dd",3);key.position.set(3,4,5);scene.add(key);
let renderer,record=null,busy=false,stopped=false,playing=false,rest=true,time=0,last=0,pose=null,frame=0,poseCost=0,renderCost=0,dirty=true;
const status=s=>$("status").textContent=s;
function sync(){
 for(const id of ["file","demo","clear"])$(id).disabled=busy||stopped;
 for(const id of ["clip","play","rest","time","export","exportRig"])$(id).disabled=busy||stopped||!record;
 $("play").textContent=playing?"Pause":"Play";
}
function clear(){
 playing=false;rest=true;time=0;pose=null;
 if(record){scene.remove(record.group);record.geometry.dispose();record.material.dispose();record.lines.geometry.dispose();record.lines.material.dispose();record.points.geometry.dispose();record.points.material.dispose();record=null;}
 $("clip").replaceChildren();$("report").textContent="";canvas.dataset.sha256="";canvas.dataset.triangles="0";dirty=true;sync();
}
function fit(p){
 const span=Math.max(...p.bounds.max.map((v,k)=>v-p.bounds.min[k]));
 if(!(span>=1e-6))throw Error("degenerate rest bounds");
 const scale=2/span,offset=p.bounds.min.map((v,k)=>-(v+p.bounds.max[k])/2*scale);
 return {scale,offset};
}
function updatePose(){
 if(!record)return;
 const start=performance.now(),clip=rest?null:$("clip").value;
 pose=samplePose(record.rig,clip,time);
 const a=record.geometry.getAttribute("position");a.array.set(pose.positions);a.needsUpdate=true;
 if(pose.normals){const n=record.geometry.getAttribute("normal");n.array.set(pose.normals);n.needsUpdate=true;}
 record.geometry.computeBoundingSphere();
 const lines=record.lines.geometry.getAttribute("position"),points=record.points.geometry.getAttribute("position");let i=0;
 for(const [j,w] of pose.jointWorld.entries()){
  points.array.set(w.t,j*3);const parent=record.rig.joints[j].parent;
  if(parent>=0){lines.array.set(pose.jointWorld[parent].t,i);lines.array.set(w.t,i+3);i+=6;}
 }
 lines.needsUpdate=points.needsUpdate=true;
 $("time").value=String(time);poseCost=performance.now()-start;
 const report=snapshot();$("report").textContent=JSON.stringify(report,null,2);dirty=false;
}
function snapshot(){
 return {format:"foundry.rig-pose-report.v1",algorithm:RIG_POSE_ALGORITHM,sha256:record.hash,name:record.name,geometry:record.rig.geometry,
  shading:{flatShading:record.material.flatShading,normalAttribute:record.geometry.hasAttribute("normal")},
  clip:rest?null:$("clip").value,timeS:time,frame:"native glTF metres, right-handed Y-up",display:record.fit,
  bounds:pose.bounds,root:pose.root,joints:pose.jointWorld.map((w,i)=>({name:record.rig.joints[i].name,positionM:w.t,rotation:w.q,linear:w.linear})),
  poseCpuMs:poseCost,renderSubmissionCpuMs:renderCost,visualReview:"NOT RUN",numericalEquivalence:"NOT RUN",disposition:"local-preview-only"};
}
async function load(get){
 if(busy||stopped)return;busy=true;clear();sync();status("Validating local rig…");
 let group,geometry,material,lines,points;
 try{
  const [buffer,name]=await get(),rig=admitRig(buffer),hash=await sha256(buffer),initial=samplePose(rig),transform=fit(initial);
  if(stopped)return;
  group=new T.Group();group.scale.setScalar(transform.scale);group.position.set(...transform.offset);
  geometry=new T.BufferGeometry();
  geometry.setAttribute("position",new T.BufferAttribute(new Float32Array(initial.positions),3).setUsage(T.DynamicDrawUsage));
  geometry.setIndex(new T.BufferAttribute(Uint32Array.from(rig.indices),1));
  if(initial.normals)geometry.setAttribute("normal",new T.BufferAttribute(new Float32Array(initial.normals),3).setUsage(T.DynamicDrawUsage));
  // Match the pinned glTF loader: missing authored normals means flat
  // shading, evaluated per deformed face, not averaged vertex normals.
  const a=rig.appearance;
  material=new T.MeshStandardMaterial({color:new T.Color(...a.baseColorFactor.slice(0,3)),metalness:a.metallicFactor,roughness:a.roughnessFactor,flatShading:initial.normals===null,side:a.doubleSided?T.DoubleSide:T.FrontSide});
  const mesh=new T.Mesh(geometry,material);mesh.frustumCulled=false;group.add(mesh);
  lines=new T.LineSegments(new T.BufferGeometry().setAttribute("position",new T.BufferAttribute(new Float32Array((rig.joints.length-1)*6),3)),new T.LineBasicMaterial({color:0xffbe67,depthTest:false}));lines.frustumCulled=false;group.add(lines);
  points=new T.Points(new T.BufferGeometry().setAttribute("position",new T.BufferAttribute(new Float32Array(rig.joints.length*3),3)),new T.PointsMaterial({color:0x7ee6ff,size:8,sizeAttenuation:false,depthTest:false}));points.frustumCulled=false;group.add(points);
  scene.add(group);record={rig,hash,name,group,geometry,material,lines,points,fit:transform};
  for(const clip of rig.clips){const o=document.createElement("option");o.value=clip.name;o.textContent=clip.name+" · "+clip.duration+" s";$("clip").append(o);}
  $("time").max=rig.clips[0].duration;updatePose();status("Admitted local rig · "+name);
 }catch(e){
  if(record)clear();else{if(group)scene.remove(group);geometry?.dispose();material?.dispose();lines?.geometry.dispose();lines?.material.dispose();points?.geometry.dispose();points?.material.dispose();}
  status(String(e.message??e));
 }finally{busy=false;sync();}
}
$("file").onchange=()=>{const f=$("file").files[0];if(f)load(async()=>{if(f.size>RIG_LIMITS.bytes)throw Error("Rig: file byte budget");return [await f.arrayBuffer(),f.name];});};
$("demo").onclick=()=>{$("file").value="";load(async()=>[hingeGLB(),"original-hinge.glb"]);};
$("clear").onclick=()=>{clear();$("file").value="";status("Rig disposed.");};
$("clip").onchange=()=>{playing=false;rest=false;time=0;$("time").max=record.rig.clips.find(c=>c.name===$("clip").value).duration;dirty=true;sync();};
$("rest").onclick=()=>{playing=false;rest=true;time=0;dirty=true;sync();};
$("time").oninput=()=>{playing=false;rest=false;time=Number($("time").value);dirty=true;sync();};
$("play").onclick=()=>{rest=false;playing=!playing;if(playing&&time>=Number($("time").max))time=0;last=performance.now();dirty=true;sync();};
function download(data,name,type){const url=URL.createObjectURL(new Blob([data],{type})),a=document.createElement("a");a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}
$("export").onclick=()=>{if(record){if(dirty)updatePose();download(JSON.stringify(snapshot(),null,2)+"\n","foundry-pose.json","application/json");}};
$("exportRig").onclick=()=>{if(record)download(repackRig(record.rig),"foundry-rig.pending.glb","model/gltf-binary");};
function draw(now){
 if(stopped)return;
 try{
  if(record&&playing&&now-last>=1000/15){
   time+=Math.min(.25,(now-last)/1000);last=now;const end=Number($("time").max);
   if(time>=end){if($("loop").checked)time%=end;else{time=end;playing=false;sync();}}dirty=true;
  }
  if(record&&dirty)updatePose();
  const w=Math.max(1,canvas.clientWidth),h=Math.max(1,canvas.clientHeight),ratio=Math.min(devicePixelRatio,1.5,Math.sqrt(2097152/(w*h)),renderer.capabilities.maxTextureSize/Math.max(w,h));
  const width=Math.max(1,Math.floor(w*ratio)),height=Math.max(1,Math.floor(h*ratio));
  if(canvas.width!==width||canvas.height!==height)renderer.setSize(width,height,false);
  camera.aspect=width/height;camera.updateProjectionMatrix();
  const yaw=Number($("yaw").value)*Math.PI/180,e=Number($("elevation").value)*Math.PI/180,d=Number($("distance").value);
  camera.position.set(d*Math.sin(yaw)*Math.cos(e),d*Math.sin(e),d*Math.cos(yaw)*Math.cos(e));camera.lookAt(0,0,0);
  if(record){record.lines.visible=record.points.visible=$("bones").checked;}
  const start=performance.now();renderer.render(scene,camera);renderCost=performance.now()-start;
  canvas.dataset.sha256=record?.hash??"";canvas.dataset.triangles=String(renderer.info.render.triangles);canvas.dataset.frame=String(++frame);
  canvas.dataset.time=String(time);canvas.dataset.geometries=String(renderer.info.memory.geometries);canvas.dataset.textures=String(renderer.info.memory.textures);
 }catch(e){stopped=true;clear();status("Rendering stopped: "+String(e.message??e));}
 if(!stopped)requestAnimationFrame(draw);
}
try{renderer=new T.WebGLRenderer({canvas,antialias:true});renderer.toneMapping=T.ACESFilmicToneMapping;requestAnimationFrame(draw);}
catch(e){stopped=true;status("WebGL2 unavailable: "+String(e.message??e));}
canvas.addEventListener("webglcontextlost",e=>{e.preventDefault();stopped=true;clear();status("Graphics context lost; reload.");});
window.addEventListener("pagehide",()=>{stopped=true;clear();renderer?.dispose();});
sync();
