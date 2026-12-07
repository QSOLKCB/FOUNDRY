// SPDX-License-Identifier: Apache-2.0
import * as T from "three";
import {inspectGLB,PREVIEW,budgetIssues,runtimeIssues} from "./glb.js";
import {loadLocalModel,disposeModel} from "./model.js";
import {demoGLB} from "./demo.js";
import {CATALOG} from "./catalog.js";
const $=id=>document.getElementById(id),canvas=$("view");
let renderer,model=null,box=null,report=null,busy=false,stopped=false,categoryRevision=0;
const scene=new T.Scene();scene.background=new T.Color("#17252e");
const camera=new T.PerspectiveCamera(48,1,.02,100);
scene.add(new T.HemisphereLight("#d6eaff","#45403a",2));
const key=new T.DirectionalLight("#fff1dd",3);key.position.set(4,6,5);scene.add(key);
const rim=new T.DirectionalLight("#78bdff",2);rim.position.set(-4,2,-5);scene.add(rim);
const grid=new T.GridHelper(8,16,"#7894a3","#3a4f58");scene.add(grid);
const envelopeBox=new T.BoxGeometry(.7,1.8,.7),envelope=new T.LineSegments(new T.EdgesGeometry(envelopeBox),new T.LineBasicMaterial({color:"#f8b96c"}));envelopeBox.dispose();envelope.position.y=.9;scene.add(envelope);
function clear(){
 if(box){scene.remove(box);box.geometry.dispose();box.material.dispose();box=null;}
 if(model){scene.remove(model.group);disposeModel(model.group);model=null;}
 report=null;$("export").disabled=true;$("report").textContent="";
}
function refresh(){
 if(!report)return;
 const category=$("category").value,issues=budgetIssues(report,category);
 const fit=report.normalisedSize[0]<=.7+1e-5&&report.normalisedSize[2]<=.7+1e-5;
 const out={...report,category,budgetIssues:issues,envelopeFits:fit,runtimeIssues:runtimeIssues(report,category,null),disposition:"local-preview-only"};
 $("report").textContent=JSON.stringify(out,null,2);return out;
}
async function open(buffer,name,revision){
 if(stopped)return;
 clear();
 const maxTextureSize=renderer.capabilities.maxTextureSize;
 const stats=inspectGLB(buffer,{maxTextureSize});
 const sha256=Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",buffer)),n=>n.toString(16).padStart(2,"0")).join("");
 const next=await loadLocalModel(buffer,maxTextureSize);
 if(stopped){disposeModel(next.group);return;}
 model=next;scene.add(model.group);box=new T.BoxHelper(model.group,0x9bd6e9);scene.add(box);
 const candidate=CATALOG.find(c=>c.sha256===sha256);
 if(candidate&&categoryRevision===revision)$("category").value=candidate.category;
 report={format:"blacksector.asset-inspection.v1",name,sha256,candidate:candidate?candidate.label:null,...stats,sourceSize:next.sourceSize,normalisedSize:next.size,scale:next.scale};
 refresh();$("export").disabled=false;$("status").textContent="Local preview · "+name;
}
async function request(get){
 if(busy||stopped)return;busy=true;const revision=categoryRevision;clear();$("file").disabled=$("demo").disabled=true;
 $("status").textContent="Inspecting local model…";
 try{const [buffer,name]=await get();await open(buffer,name,revision);}
 catch(e){$("status").textContent=String(e.message??e);}
 finally{busy=false;$("file").disabled=$("demo").disabled=stopped;}
}
$("file").onchange=()=>{const f=$("file").files[0];if(f)request(async()=>{if(f.size>PREVIEW.bytes)throw Error("File exceeds preview byte budget");return [await f.arrayBuffer(),f.name];});};
$("demo").onclick=()=>request(async()=>[demoGLB(),"BlackSector original tetrahedron"]);
$("category").onchange=()=>{categoryRevision++;refresh();};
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
   camera.position.set(d*Math.sin(a)*Math.cos(e),.9+d*Math.sin(e),d*Math.cos(a)*Math.cos(e));camera.lookAt(0,.9,0);
   envelope.visible=$("bounds").checked;if(box)box.visible=envelope.visible;
   model?.group.traverse(o=>{for(const m of Array.isArray(o.material)?o.material:o.material?[o.material]:[])m.wireframe=$("wire").checked;});
   renderer.render(scene,camera);
  }
 }catch(e){$("status").textContent="Rendering stopped: "+String(e.message??e);stopped=true;}
 if(!stopped)requestAnimationFrame(frame);
}
try{renderer=new T.WebGLRenderer({canvas,antialias:true});renderer.toneMapping=T.ACESFilmicToneMapping;requestAnimationFrame(frame);}
catch(e){stopped=true;$("status").textContent="WebGL2 unavailable: "+String(e.message??e);$("file").disabled=$("demo").disabled=true;}
canvas.addEventListener("webglcontextlost",e=>{e.preventDefault();stopped=true;$("status").textContent="Graphics context lost; reload the laboratory.";});
window.addEventListener("pagehide",()=>{stopped=true;clear();grid.geometry.dispose();grid.material.dispose();envelope.geometry.dispose();envelope.material.dispose();renderer?.dispose();});
