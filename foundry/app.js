// SPDX-License-Identifier: Apache-2.0
import * as T from "three";
import {inspectGLB,PREVIEW,budgetIssues,runtimeIssues} from "./glb.js";
import {loadLocalModel,disposeModel} from "./model.js";
import {demoGLB} from "./demo.js";
import {CATALOG} from "./catalog.js";
import {profileRecord,envelopeFits} from "./profiles.js";
import {refitPreview} from "./model-bounds.js";
const $=id=>document.getElementById(id),canvas=$("view");
let renderer,model=null,box=null,report=null,busy=false,stopped=false;
let profile=profileRecord("standard"),profileName="standard";
const scene=new T.Scene();scene.background=new T.Color("#17252e");
const camera=new T.PerspectiveCamera(48,1,.02,100);
scene.add(new T.HemisphereLight("#d6eaff","#45403a",2));
const key=new T.DirectionalLight("#fff1dd",3);key.position.set(4,6,5);scene.add(key);
const rim=new T.DirectionalLight("#78bdff",2);rim.position.set(-4,2,-5);scene.add(rim);
const grid=new T.GridHelper(8,16,"#7894a3","#3a4f58");scene.add(grid);
const envelopeBox=new T.BoxGeometry(1,1,1),envelope=new T.LineSegments(new T.EdgesGeometry(envelopeBox),new T.LineBasicMaterial({color:"#f8b96c"}));envelopeBox.dispose();envelope.visible=false;scene.add(envelope);
function clear(){
 if(box){scene.remove(box);box.geometry.dispose();box.material.dispose();box=null;}
 if(model){scene.remove(model.group);disposeModel(model.group);model=null;}
 report=null;canvas.dataset.renderedSha256="";canvas.dataset.renderedTriangles="0";$("export").disabled=true;$("report").textContent="";
}
function refresh(){
 if(!report)return;
 const issues=budgetIssues(report,profile.budget);
 const out={...report,normalisedSize:[...model.size],scale:model.scale,previewTransform:{scale:model.scale,offset:[...model.offset]},category:profileName,profile, budgetIssues:issues,envelopeFits:envelopeFits(model.size,profile.envelope),runtimeIssues:runtimeIssues(report,profile.budget,null),equivalence:"NOT RUN",disposition:"local-preview-only"};
 $("report").textContent=JSON.stringify(out,null,2);return out;
}
async function open(buffer,name){
 if(stopped)return;
 clear();
 const maxTextureSize=renderer.capabilities.maxTextureSize;
 const stats=inspectGLB(buffer,{maxTextureSize});
 const sha256=Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",buffer)),n=>n.toString(16).padStart(2,"0")).join("");
 const next=await loadLocalModel(buffer,maxTextureSize);
 if(stopped){disposeModel(next.group);return;}
 // The profile may have changed during an asynchronous decode.
 try{refitPreview(next,profile.fit);}catch(e){disposeModel(next.group);throw e;}
 model=next;scene.add(model.group);box=new T.BoxHelper(model.group,0x9bd6e9);scene.add(box);
 const candidate=CATALOG.find(c=>c.sha256===sha256);
 report={format:"foundry.asset-inspection.v1",name,sha256,candidate:candidate?candidate.label:null,...stats,sourceSize:next.sourceSize,sourceMin:next.sourceMin,sourceMax:next.sourceMax};
 refresh();$("export").disabled=false;$("status").textContent="Local preview · "+name;
}
async function request(get){
 if(busy||stopped)return;busy=true;clear();$("file").disabled=$("demo").disabled=true;
 $("status").textContent="Inspecting local model…";
 try{const [buffer,name]=await get();await open(buffer,name);}
 catch(e){clear();$("status").textContent=String(e.message??e);}
 finally{busy=false;$("file").disabled=$("demo").disabled=stopped;}
}
$("file").onchange=()=>{const f=$("file").files[0];if(f)request(async()=>{if(f.size>PREVIEW.bytes)throw Error("File exceeds preview byte budget");return [await f.arrayBuffer(),f.name];});};
$("demo").onclick=()=>request(async()=>[demoGLB(),"Original tetrahedron (BlackSector donor fixture)"]);
function applyProfile(){
 try{
  const name=$("category").value;
  const budget=name==="custom"?Object.fromEntries(["triangles","dimension","images","bytes"].map(k=>[k,$(k).valueAsNumber])):name;
  const next=profileRecord(budget,{mode:$("fitMode").value,target:$("fitTarget").valueAsNumber},$("envelopeEnabled").checked?["envelopeX","envelopeY","envelopeZ"].map(k=>$(k).valueAsNumber):null);
  if(model){refitPreview(model,next.fit);box.update();}
  profile=next;profileName=name;
  if(profile.envelope){envelope.scale.set(...profile.envelope);envelope.position.y=profile.envelope[1]/2;}
  $("profileStatus").textContent="Profile applied (preview only).";refresh();
 }catch(e){$("profileStatus").textContent=String(e.message??e);}
}
$("category").onchange=()=>{$("customBudget").hidden=$("category").value!=="custom";applyProfile();};
$("applyProfile").onclick=applyProfile;
$("export").onclick=()=>{const result=refresh();if(!result)return;const url=URL.createObjectURL(new Blob([JSON.stringify(result,null,2)+"\n"],{type:"application/json"}));const a=document.createElement("a");a.href=url;a.download="asset-inspection.json";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);};
function frame(){
 if(stopped)return;
 try{
  const w=canvas.clientWidth,h=canvas.clientHeight;
  if(w&&h){
   const ratio=Math.min(devicePixelRatio,1.5,Math.sqrt(4194304/(w*h)),renderer.capabilities.maxTextureSize/Math.max(w,h));
   if(canvas.width!==Math.floor(w*ratio)||canvas.height!==Math.floor(h*ratio)){renderer.setPixelRatio(ratio);renderer.setSize(w,h,false);}
   camera.aspect=w/h;camera.updateProjectionMatrix();
   const a=Number($("yaw").value)*Math.PI/180,e=Number($("elevation").value)*Math.PI/180,d=Number($("distance").value);
   const targetY=model?model.size[1]/2:1,span=model?Math.max(...model.size):2,distance=d*span/2;
   camera.near=Math.max(.0001,span/1000);camera.far=Math.max(100,span*30);camera.updateProjectionMatrix();
   camera.position.set(distance*Math.sin(a)*Math.cos(e),targetY+distance*Math.sin(e),distance*Math.cos(a)*Math.cos(e));camera.lookAt(0,targetY,0);
   envelope.visible=$("bounds").checked&&profile.envelope!==null;if(box)box.visible=$("bounds").checked;
   model?.group.traverse(o=>{for(const m of Array.isArray(o.material)?o.material:o.material?[o.material]:[])m.wireframe=$("wire").checked;});
   renderer.render(scene,camera);
   canvas.dataset.renderedSha256=report?.sha256??"";
   canvas.dataset.renderedTriangles=String(renderer.info.render.triangles);
  }
 }catch(e){stopped=true;clear();$("file").disabled=$("demo").disabled=true;$("status").textContent="Rendering stopped: "+String(e.message??e);}
 if(!stopped)requestAnimationFrame(frame);
}
try{renderer=new T.WebGLRenderer({canvas,antialias:true});renderer.toneMapping=T.ACESFilmicToneMapping;requestAnimationFrame(frame);}
catch(e){stopped=true;$("status").textContent="WebGL2 unavailable: "+String(e.message??e);$("file").disabled=$("demo").disabled=true;}
canvas.addEventListener("webglcontextlost",e=>{e.preventDefault();stopped=true;clear();$("file").disabled=$("demo").disabled=true;$("status").textContent="Graphics context lost; reload the laboratory.";});
window.addEventListener("pagehide",()=>{stopped=true;clear();grid.geometry.dispose();grid.material.dispose();envelope.geometry.dispose();envelope.material.dispose();renderer?.dispose();});
