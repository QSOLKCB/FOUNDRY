// SPDX-License-Identifier: Apache-2.0
import * as T from "three";
import {admitManifest,admitLevel,initialSelection,selectLOD,pixelDifference,MAX_MANIFEST} from "./lod-policy.js";
import {loadLocalModel,disposeModel} from "./model.js";
import {PREVIEW} from "./glb.js";
const $=id=>document.getElementById(id),canvas=$("lodView"),scene=new T.Scene(),camera=new T.PerspectiveCamera(48,1,.0001,100);
scene.background=new T.Color("#17252e");scene.add(new T.HemisphereLight("#e9f5ff","#59656b",2.5));
const key=new T.DirectionalLight("#fff1dd",3);key.position.set(3,4,5);scene.add(key);
let renderer,admitted=null,files=[],model=null,selection=initialSelection(),active=null,busy=false,stopped=false,fallback=false,frame=0,transitions=[],timings=[],intervals=[],lastFrameAt=null,display=null,lastRender=null;
const status=s=>$("status").textContent=s;
function sync(){
 for(const id of ["manifest","files","load","clear"])$(id).disabled=busy||stopped;
 for(const id of ["distance","ceiling","export","yaw","elevation"])$(id).disabled=busy||stopped||!admitted||active===null;
}
function dispose(){
 if(model){scene.remove(model.group);disposeModel(model.group);model=null;}active=null;
}
function clear(){
 dispose();admitted=null;files=[];selection=initialSelection();fallback=false;transitions=[];timings=[];intervals=[];lastFrameAt=null;display=null;lastRender=null;
 canvas.dataset.sha256="";canvas.dataset.level="";canvas.dataset.triangles="0";$("report").textContent="";sync();
}
async function bytes(file,limit){
 if(!file||file.size<1||file.size>limit)throw Error("LOD: selected file byte budget");
 return file.arrayBuffer();
}
async function decode(index){
 const level=admitted.family.levels[index],buffer=await bytes(files[index],PREVIEW.bytes);
 await admitLevel(buffer,level,renderer.capabilities.maxTextureSize);
 if(stopped)throw Error("LOD stopped");
 const next=await loadLocalModel(buffer,renderer.capabilities.maxTextureSize);
 if(stopped){disposeModel(next.group);throw Error("LOD stopped");}
 next.group.scale.setScalar(display.scale);next.group.position.set(...display.offset);next.group.updateMatrixWorld(true);
 model=next;scene.add(model.group);active=index;
}
function readControls(){
 const distance=$("distance").valueAsNumber,ceiling=$("ceiling").valueAsNumber;
 if(!Number.isFinite(distance)||distance<.001||distance>1e6||!Number.isFinite(ceiling)||ceiling<0||ceiling>admitted.family.selection.maxSurfaceErrorM)return null;
 return {distance,ceiling,yaw:Number($("yaw").value),elevation:Number($("elevation").value)};
}
function render(view,capture=false,shape=null){
 const w=Math.max(1,canvas.clientWidth),h=Math.max(1,canvas.clientHeight),ratio=Math.min(devicePixelRatio,1.5,Math.sqrt(2097152/(w*h)),renderer.capabilities.maxTextureSize/Math.max(w,h));
 const width=shape?.width??Math.max(1,Math.floor(w*ratio)),height=shape?.height??Math.max(1,Math.floor(h*ratio));
 if(canvas.width!==width||canvas.height!==height)renderer.setSize(width,height,false);
 const d=view&&display?view.distance*display.scale:4,yaw=(view?.yaw??25)*Math.PI/180,e=(view?.elevation??15)*Math.PI/180;
 camera.aspect=width/height;camera.near=Math.max(1e-9,d*1e-5);camera.far=Math.max(camera.near*2,d+100);camera.updateProjectionMatrix();
 camera.position.set(d*Math.sin(yaw)*Math.cos(e),d*Math.sin(e),d*Math.cos(yaw)*Math.cos(e));camera.lookAt(0,0,0);
 const start=performance.now();renderer.render(scene,camera);const cpu=performance.now()-start;
 const gl=renderer.getContext(),error=gl.getError();if(error!==gl.NO_ERROR)throw Error("LOD: graphics error "+error);
 const row={level:active,view:view?{...view}:null,sha256:active===null?null:admitted.family.levels[active].sha256,triangles:renderer.info.render.triangles,drawCalls:renderer.info.render.calls,geometries:renderer.info.memory.geometries,textures:renderer.info.memory.textures,submissionCpuMs:cpu,width,height};
 if(capture){const pixels=new Uint8Array(width*height*4);gl.readPixels(0,0,width,height,gl.RGBA,gl.UNSIGNED_BYTE,pixels);if(gl.getError()!==gl.NO_ERROR)throw Error("LOD: readback failed");return {row,pixels};}
 lastRender=row;canvas.dataset.sha256=row.sha256??"";canvas.dataset.level=active===null?"":String(active);canvas.dataset.triangles=String(row.triangles);canvas.dataset.geometries=String(row.geometries);canvas.dataset.textures=String(row.textures);canvas.dataset.frame=String(++frame);
 return {row};
}
function stats(values){
 if(!values.length)return null;
 const s=[...values].sort((a,b)=>a-b);
 return {count:s.length,min:s[0],median:s[Math.floor((s.length-1)*.5)],p95:s[Math.ceil(s.length*.95)-1],max:s.at(-1)};
}
function snapshot(){
 return {format:"foundry.lod-preview.v1",manifestSha256:admitted.manifestSha256,payloadSha256:admitted.payloadSha256,assessmentSha256:admitted.family.assessmentSha256,sourceSha256:admitted.family.sourceSha256,
  levels:admitted.family.levels,sourceBounds:admitted.family.sourceBounds,selectionProfile:admitted.family.selection,view:lastRender?.view??null,selection,active,fallback,residency:"single",texturePolicy:admitted.family.texturePolicy,render:lastRender,
  submissionCpuMs:stats(timings),frameIntervalMs:stats(intervals),transitions,visualReview:"NOT RUN",intendedUseReview:"NOT RUN",redistributionReview:"NOT RUN",disposition:"local-preview-only"};
}
function refresh(){if(admitted&&active!==null)$("report").textContent=JSON.stringify(snapshot(),null,2);}
async function load(){
 if(busy||stopped)return;busy=true;clear();sync();status("Checking manifest and exact level bytes…");
 try{
  const selected=Array.from($("files").files),manifest=await admitManifest(await bytes($("manifest").files[0],MAX_MANIFEST));
  if(selected.length!==manifest.family.levels.length)throw Error("LOD: select exactly every level GLB");
  const map=new Map(selected.map(f=>[f.name,f]));if(map.size!==selected.length)throw Error("LOD: duplicate filename");
  const ordered=manifest.family.levels.map(l=>map.get(l.asset));
  for(const [i,f] of ordered.entries()){if(stopped)throw Error("LOD stopped");await admitLevel(await bytes(f,PREVIEW.bytes),manifest.family.levels[i],renderer.capabilities.maxTextureSize);}
  if(stopped)throw Error("LOD stopped");
  admitted=manifest;files=ordered;
  const b=admitted.family.sourceBounds,span=Math.max(...b.dimensions),scale=2/span;
  display={scale,offset:b.min.map((v,i)=>-(v+b.max[i])/2*scale)};
  $("distance").value=String(Math.max(.001,Math.min(1e6,span*2)));$("ceiling").max=String(admitted.family.selection.maxSurfaceErrorM);$("ceiling").value=$("ceiling").max;
  await decode(0);render(readControls());status("Verified local family · LOD0 resident");
 }catch(e){clear();status(String(e.message??e));}
 finally{busy=false;sync();refresh();}
}
async function transition(next,view){
 if(busy||stopped||active===null)return;busy=true;sync();
 const previous=active,start=performance.now();
 try{
  const before=render(view,true);dispose(); // no two decoded assets resident
  await decode(next);
  const after=render(view,true,before.row);
  const row={from:previous,to:next,distanceM:view.distance,yaw:view.yaw,elevation:view.elevation,before:before.row,after:after.row,difference:pixelDifference(before.pixels,after.pixels),elapsedMs:performance.now()-start};
  transitions.push(row);if(transitions.length>64)transitions.shift();
  selection={level:next,dwell:0};render(view);status("LOD"+next+" resident · measured fixed-camera transition");
 }catch(e){
  dispose();fallback=true;
  try{if(!stopped){await decode(0);selection=initialSelection();render(view);transitions.push({from:previous,to:0,attempted:next,distanceM:view.distance,status:"FALLBACK",reason:String(e.message??e).slice(0,256)});if(transitions.length>64)transitions.shift();status("Transition failed; LOD0 fallback held: "+String(e.message??e));}}
  catch(f){clear();status("Fallback failed: "+String(f.message??f));}
 }finally{busy=false;sync();refresh();}
}
$("load").onclick=load;$("clear").onclick=()=>{clear();status("Family disposed.");};
for(const id of ["manifest","files"])$(id).onchange=()=>{if(!busy){clear();status("Selection changed; load selected family.");}};
$("export").onclick=()=>{if(!admitted||active===null||busy||!lastRender||lastRender.level!==active)return;const url=URL.createObjectURL(new Blob([JSON.stringify(snapshot(),null,2)+"\n"],{type:"application/json"})),a=document.createElement("a");a.href=url;a.download="foundry-lod-preview.json";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);};
function loop(){
 if(stopped)return;
 try{
  if(!busy){
   const view=admitted?readControls():null;
   if(admitted&&active!==null&&!view){status("Enter a valid native distance and sampled error ceiling.");}
   else{
    const {row}=render(view);
    if(admitted&&active!==null){
     timings.push(row.submissionCpuMs);if(timings.length>256)timings.shift();
     const now=performance.now();if(lastFrameAt!==null){intervals.push(now-lastFrameAt);if(intervals.length>256)intervals.shift();}lastFrameAt=now;
     if(!fallback){const next=selectLOD(admitted.family,selection,view.distance,view.ceiling);if(next.level!==active)transition(next.level,view);else selection=next;}
     if(frame%15===0)refresh();
    }
   }
  }
 }catch(e){stopped=true;clear();status("Rendering stopped: "+String(e.message??e));}
 if(!stopped)requestAnimationFrame(loop);
}
try{renderer=new T.WebGLRenderer({canvas,antialias:true});renderer.toneMapping=T.ACESFilmicToneMapping;requestAnimationFrame(loop);}
catch(e){stopped=true;status("WebGL2 unavailable: "+String(e.message??e));}
canvas.addEventListener("webglcontextlost",e=>{e.preventDefault();stopped=true;clear();status("Graphics context lost; reload.");});
window.addEventListener("pagehide",()=>{stopped=true;clear();renderer?.dispose();});
sync();
