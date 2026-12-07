// SPDX-License-Identifier: Apache-2.0
import * as T from "../../vendor/three/build/three.module.min.js";
import {openPackage,localResolver} from "../../sdk/runtime.js";
import {threeAdapter} from "../../sdk/three.js";
import {buildPackage} from "../../sdk/builder.js";
import {LIMITS} from "../../sdk/manifest.js";
import {demoGLB} from "../../foundry/demo.js";
import {hingeGLB} from "../../foundry/rig-author.js";
import {initialState,step,attachPresentation,COLLISION} from "./consumer.js";
const $=id=>document.getElementById(id),canvas=$("view"),scene=new T.Scene(),camera=new T.PerspectiveCamera(45,960/540,.01,100);
scene.background=new T.Color("#18242b");scene.add(new T.HemisphereLight("#f2f6ff","#48545f",2.5));
const key=new T.DirectionalLight("#fff0db",3);key.position.set(3,4,5);scene.add(key);
camera.position.set(3,2.5,6);camera.lookAt(0,.8,0);
let renderer,session=null,handle=null,state=initialState(),busy=false,stopped=false;
const status=s=>$("status").textContent=s;
function sync(){
 for(const id of ["static","rigged","manifest","resources","pin","load","dispose"])$(id).disabled=busy||stopped;
 for(const id of ["level","left","right","animate"])$(id).disabled=busy||stopped||!handle;
 $("animate").disabled=$("animate").disabled||handle?.descriptor.kind!=="rigged";
}
function draw(){
 if(stopped)return;
 renderer.render(scene,camera);const gl=renderer.getContext(),error=gl.getError();if(error!==gl.NO_ERROR)throw Error("graphics error "+error);
 canvas.dataset.sha256=handle?.sha256??"";canvas.dataset.triangles=String(renderer.info.render.triangles);canvas.dataset.geometries=String(renderer.info.memory.geometries);canvas.dataset.textures=String(renderer.info.memory.textures);
 $("report").textContent=JSON.stringify({manifestSha256:session?.manifestSha256??null,assetSha256:handle?.sha256??null,level:handle?.index??null,descriptor:handle?.descriptor??null,simulation:state,collision:COLLISION,drawCalls:renderer.info.render.calls,triangles:renderer.info.render.triangles,geometries:renderer.info.memory.geometries,textures:renderer.info.memory.textures,disposition:"local-preview-only"},null,2);
}
async function dispose(){const old=session;session=null;handle=null;if(old)await old.close();$("level").replaceChildren();}
async function present(index){if(handle){const old=handle;handle=null;await old.dispose();}
 const loaded=await session.load(index,threeAdapter());if(stopped){await loaded.dispose();return;}
 handle=loaded;const root=attachPresentation(handle.value.root,state);scene.add(root);draw();
}
async function run(fn){if(busy||stopped)return;busy=true;sync();try{await fn();}catch(e){try{await dispose();}catch{}status(String(e.message??e));}finally{busy=false;sync();if(!stopped)draw();}}
async function install(bytes,pin,resolver){
 await dispose();session=await openPackage(bytes,resolver,{expectedManifestSha256:pin,maxTextureSize:renderer.capabilities.maxTextureSize});
 if(stopped){await dispose();return;}
 for(const l of session.manifest.levels){const o=document.createElement("option");o.value=String(l.index);o.textContent="LOD"+l.index+" · "+l.descriptor.metrics.triangles+" triangles";$("level").append(o);}
 await present(0);status("Verified package resident; consumer state unchanged.");
}
function original(kind){return run(async()=>{
 const p=await buildPackage({assetId:kind==="static"?"original-tetrahedron":"original-hinge",assets:[{kind,bytes:kind==="static"?demoGLB():hingeGLB()}],provenance:{origin:"original FOUNDRY synthetic fixture",author:"FOUNDRY",licence:"Apache-2.0",rightsStatus:"NOT REVIEWED"}});
 await install(p.manifestBytes,p.manifestSha256,localResolver(p.files));
});}
$("static").onclick=()=>original("static");$("rigged").onclick=()=>original("rigged");
$("load").onclick=()=>run(async()=>{
 const f=$("manifest").files[0];if(!f||f.size<1||f.size>LIMITS.manifest)throw Error("SDK: manifest byte budget");
 const resources=Array.from($("resources").files);if(resources.length>LIMITS.resources)throw Error("SDK: resource count");
 await install(await f.arrayBuffer(),$("pin").value.trim(),localResolver(resources.map(x=>[x.name,x])));
});
$("level").onchange=()=>run(async()=>{await present(Number($("level").value));status("Presentation changed; consumer state unchanged.");});
for(const [id,d] of [["left",-1],["right",1]])$(id).onclick=()=>{if(!handle||busy)return;for(let i=0;i<60;i++)state=step(state,d);attachPresentation(handle.value.root,state);draw();};
$("animate").onclick=()=>{if(!handle||busy)return;const c=handle.descriptor.rig.clips[0];handle.value.setPose(c.name,c.duration/2);draw();};
$("dispose").onclick=()=>run(async()=>{await dispose();status("Package disposed; consumer simulation retained.");});
try{renderer=new T.WebGLRenderer({canvas,antialias:true,preserveDrawingBuffer:true});renderer.setSize(960,540,false);renderer.toneMapping=T.ACESFilmicToneMapping;draw();}
catch(e){stopped=true;status("WebGL2 unavailable: "+String(e.message??e));}
function stop(){if(stopped)return;stopped=true;sync();void dispose().catch(()=>{}).finally(()=>renderer?.dispose());}
canvas.addEventListener("webglcontextlost",e=>{e.preventDefault();stop();status("Graphics context lost; reload.");});
window.addEventListener("pagehide",stop);
sync();
