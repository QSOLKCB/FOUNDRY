// SPDX-License-Identifier: Apache-2.0
import * as T from "three";
import {inspectGLB,PREVIEW,budgetIssues} from "./glb.js";
import {loadLocalModel,disposeModel} from "./model.js";
import {demoGLB} from "./demo.js";
import {combinedBudget,commonDisplay,measuredToDisplay} from "./lab-budget.js";
import {admitMeasurements,MAX_BUNDLE,sha256,silhouettePixels} from "./lab-evidence.js";
const $=id=>document.getElementById(id),canvas=$("comparison"),sil=$("silhouette");
const controls=["budget","yaw","elevation","distance","exposure","mode","bounds","pivot","silhouetteView"];
const names=["Original","Candidate"],camera=new T.PerspectiveCamera(48,1,.001,100);
const scenes=names.map(()=>{
 const scene=new T.Scene();scene.background=new T.Color("#17252e");
 scene.add(new T.HemisphereLight("#d6eaff","#45403a",2));
 for(const [color,power,pos] of [["#fff1dd",3,[4,6,5]],["#78bdff",2,[-4,2,-5]]]){
  const light=new T.DirectionalLight(color,power);light.position.set(...pos);scene.add(light);
 }
 return scene;
});
const wire=new T.MeshBasicMaterial({color:0xa8d7e8,wireframe:true,side:T.DoubleSide});
const normal=new T.MeshNormalMaterial({side:T.DoubleSide,flatShading:true});
const heatBase=new T.MeshBasicMaterial({color:0x344550,side:T.DoubleSide,polygonOffset:true,polygonOffsetFactor:1,polygonOffsetUnits:1});
let renderer,slots=[null,null],models=[null,null],combined=null,display=null,measurement=null,capture=null;
let busy=false,stopped=false,active=0,mode="simultaneous",generation=0,frames=0;
const status=s=>$("status").textContent=s;
function sync(){
 const ready=!!display&&!busy&&!stopped, measured=ready&&!!measurement;
 for(const id of ["source","candidate","load","demo","clear","sequential"])$(id).disabled=busy||stopped;
 $("switch").disabled=!ready||mode!=="sequential";
 $("measurement").disabled=!ready;
 $("screenshot").disabled=$("export").disabled=!ready;
 $("silhouetteView").disabled=!measured;
 for(const id of controls.filter(x=>x!=="silhouetteView"))$(id).disabled=busy||stopped;
}
function disposeObject(scene,object){
 if(!object)return;
 scene.remove(object);
 object.traverse(o=>{o.geometry?.dispose();if(o.material){for(const m of Array.isArray(o.material)?o.material:[o.material])m.dispose();}});
}
function clearOverlays(i){
 const m=models[i];if(!m)return;
 for(const key of ["box","pivots","heat"]){disposeObject(scenes[i],m[key]);m[key]=null;}
}
function disposeSlot(i){
 const m=models[i];if(!m)return;
 clearOverlays(i);scenes[i].remove(m.model.group);
 for(const material of m.textureMaterials.values())material.dispose();
 disposeModel(m.model.group);models[i]=null;
}
function resetMeasurements(){
 measurement=null;capture=null;
 $("measurement").value="";$("measurementStatus").textContent="NOT RUN — no measurements loaded.";
 $("silhouetteView").replaceChildren();sil.hidden=true;$("silhouetteStatus").textContent="NOT RUN — load a matching measurement bundle.";
 for(let i=0;i<2;i++)if(models[i]){clearOverlays(i);if(display)overlays(i);}
}
function reset(){
 generation++;capture=null;measurement=null;display=null;combined=null;slots=[null,null];
 for(let i=0;i<2;i++)disposeSlot(i);
 resetMeasurements();canvas.dataset.sourceSha256="";canvas.dataset.candidateSha256="";
 canvas.dataset.sourceTriangles="0";canvas.dataset.candidateTriangles="0";
 $("sourceLabel").textContent="Original";$("candidateLabel").textContent="Candidate";$("report").textContent="";
 sync();
}
async function bufferFor(file){
 if(file.size>PREVIEW.bytes||file.size<28)throw Error("GLB: file byte budget");
 return file.arrayBuffer();
}
async function inspect(file){
 const buffer=await bufferFor(file),stats=inspectGLB(buffer,{maxTextureSize:renderer.capabilities.maxTextureSize});
 return {file,identity:{name:file.name,sha256:await sha256(buffer),...stats},bounds:null};
}
async function decode(i){
 if(stopped)throw Error("Laboratory stopped");
 const slot=slots[i],buffer=await bufferFor(slot.file);
 if(await sha256(buffer)!==slot.identity.sha256)throw Error("Selected file changed; reload the pair");
 if(stopped)throw Error("Laboratory stopped");
 const model=await loadLocalModel(buffer,renderer.capabilities.maxTextureSize);
 if(stopped){disposeModel(model.group);throw Error("Laboratory stopped");}
 slot.bounds={min:model.sourceMin,max:model.sourceMax};
 const record={model,textureMaterials:new Map(),box:null,pivots:null,heat:null};
 models[i]=record;
 scenes[i].add(model.group);
 if(display)applyDisplay(i);
}
function applyDisplay(i){
 const m=models[i];if(!m)return;
 m.model.group.scale.setScalar(display.scale);m.model.group.position.set(...display.offset);m.model.group.updateMatrixWorld(true);
 overlays(i);
}
function overlays(i){
 const m=models[i];if(!m)return;
 clearOverlays(i);
 m.box=new T.BoxHelper(m.model.group,0x9bd6e9);scenes[i].add(m.box);
 m.pivots=new T.Group();
 const positions=measurement?measurement.receipt.pivotsM[i].map(p=>measuredToDisplay(p,measurement.receipt.commonFrame,display)):[display.offset];
 for(const p of positions){
  // Pivots may lie outside the model; keep distant axes out of render work.
  if(!p.every(x=>Number.isFinite(x)&&Math.abs(x)<=100))continue;
  const axes=new T.AxesHelper(.12);axes.position.set(...p);m.pivots.add(axes);
 }
 scenes[i].add(m.pivots);
 if(measurement){
  const rows=measurement.points[i],pos=new Float32Array(rows.length*3),colors=new Float32Array(rows.length*3);
  const p95=measurement.receipt.profile.thresholds.surfaceP95M,max=measurement.receipt.profile.thresholds.surfaceMaximumM;
  for(let j=0;j<rows.length;j++){
   const row=rows[j];pos.set(measuredToDisplay(row,measurement.receipt.commonFrame,display),j*3);
   colors.set(row[3]>max?[1,.1,.08]:row[3]>p95?[1,.65,.08]:[.12,.85,.35],j*3);
  }
  const g=new T.BufferGeometry();g.setAttribute("position",new T.BufferAttribute(pos,3));g.setAttribute("color",new T.BufferAttribute(colors,3));
  m.heat=new T.Points(g,new T.PointsMaterial({size:3,sizeAttenuation:false,vertexColors:true,depthTest:true,depthWrite:false}));
  scenes[i].add(m.heat);
 }
}
async function run(action,onError){
 if(busy||stopped)return;
 busy=true;capture=null;sync();
 try{await action();}
 catch(e){onError?.();status(String(e.message??e));}
 finally{busy=false;sync();refresh();}
}
async function loadPair(files){
 await run(async()=>{
  reset();sync();status("Inspecting selected pair…");
  for(let i=0;i<2;i++){
   const slot=await inspect(files[i]);if(stopped)throw Error("Laboratory stopped");slots[i]=slot;
  }
  combined=combinedBudget(slots.map(s=>s.identity));
  mode=combined.issues.length||$("sequential").checked?"sequential":"simultaneous";
  await decode(0);
  if(mode==="sequential")disposeSlot(0);
  await decode(1);active=1;
  display=commonDisplay(slots.map(s=>s.bounds));
  for(let i=0;i<2;i++)applyDisplay(i);
  status(mode==="sequential"?"Sequential residency · switch to compare at the same pose.":"Synchronized comparison · both assets resident.");
 },()=>reset());
}
$("load").onclick=()=>{const files=[$("source").files[0],$("candidate").files[0]];if(files.every(Boolean))loadPair(files);else status("Select both GLB files first.");};
$("demo").onclick=()=>{
 $("source").value=$("candidate").value="";
 loadPair([new File([demoGLB()],"original-fixture.glb"),new File([demoGLB(g=>{g.nodes[0].translation=[.45,0,0];})],"displaced-fixture.glb")]);
};
for(const id of ["source","candidate","sequential"])$(id).onchange=()=>{if(!busy&&!stopped){reset();status("Selection or residency changed; load the pair.");}};
$("clear").onclick=()=>{reset();$("source").value=$("candidate").value="";status("Pair disposed.");};
$("switch").onclick=()=>run(async()=>{
 if(mode!=="sequential"||!display)return;
 const next=1-active;disposeSlot(active);await decode(next);active=next;
 status("Sequential residency · "+names[active]+" active.");
},()=>reset());
$("measurement").onchange=()=>run(async()=>{
 const file=$("measurement").files[0];
 resetMeasurements();
 if(!file)return;
 if(file.size>MAX_BUNDLE)throw Error("Measurements: file byte budget");
 const admitted=await admitMeasurements(await file.arrayBuffer(),slots.map(s=>s.identity));
 if(stopped)throw Error("Laboratory stopped");
 // Guard GPU coordinates after the measured-to-display transform.
 for(const rows of admitted.points)for(const p of rows){
  if(!measuredToDisplay(p,admitted.receipt.commonFrame,display).every(v=>Number.isFinite(v)&&Math.abs(v)<=100))throw Error("Measurements: display frame mismatch");
 }
 measurement=admitted;
 for(let i=0;i<2;i++)overlays(i);
 const select=$("silhouetteView");
 for(const [i,row] of measurement.receipt.silhouettes.entries()){
  const option=document.createElement("option");option.value=String(i);option.textContent=row.yaw+"°, "+row.elevation+"°";select.append(option);
 }
 $("measurementStatus").textContent="Imported numerical "+measurement.receipt.numericalDisposition+" · exact selected pair · "+measurement.receiptSha256;
 drawSilhouette();
},()=>resetMeasurements());
function drawSilhouette(){
 if(!measurement){sil.hidden=true;return;}
 const i=Number($("silhouetteView").value),size=measurement.receipt.profile.resolution,row=measurement.receipt.silhouettes[i];
 sil.width=sil.height=size;sil.getContext("2d").putImageData(new ImageData(silhouettePixels(measurement.masks[i],size),size,size),0,0);sil.hidden=false;
 $("silhouetteStatus").textContent="Measured IoU: "+(row.iou===null?"NOT RUN (empty union)":row.iou.toFixed(6))+" · "+size+" × "+size;
}
function state(){
 return {yaw:Number($("yaw").value),elevation:Number($("elevation").value),distance:Number($("distance").value),exposure:Number($("exposure").value),mode:$("mode").value,bounds:$("bounds").checked,pivot:$("pivot").checked,silhouetteView:measurement?Number($("silhouetteView").value):null,budget:$("budget").value};
}
function snapshot(){
 if(!display)return null;
 const view=state();
 return {format:"foundry.laboratory-report.v1",assets:slots.map((s,i)=>({role:names[i],...s.identity,budgetIssues:budgetIssues(s.identity,view.budget),rawBounds:s.bounds})),
  display,view,residency:{mode,active:mode==="sequential"?names[active]:null,combined},
  measurements:measurement?{fileSha256:measurement.fileSha256,payloadSha256:measurement.payloadSha256,receiptSha256:measurement.receiptSha256,profileSha256:measurement.receipt.profileSha256,profile:measurement.receipt.profile,commonFrame:measurement.receipt.commonFrame,checks:measurement.receipt.checks,numericalDisposition:measurement.receipt.numericalDisposition,silhouettes:measurement.receipt.silhouettes}:null,
  numericalDisposition:measurement?.receipt.numericalDisposition??"NOT RUN",
  visualReview:"NOT RUN",intendedUseReview:"NOT RUN",redistributionReview:"NOT RUN",disposition:"local-preview-only"};
}
function refresh(){
 const out=snapshot();if(!out)return;
 for(let i=0;i<2;i++)$(i?"candidateLabel":"sourceLabel").textContent=names[i]+" · "+slots[i].identity.name+" · "+slots[i].identity.sha256.slice(0,12)+(models[i]?"":" · not resident");
 $("report").textContent=JSON.stringify({...out,screenshot:capture},null,2);
 $("legend").textContent=measurement?"Sample distances: red > "+measurement.receipt.profile.thresholds.surfaceMaximumM+" m; otherwise amber > "+measurement.receipt.profile.thresholds.surfaceP95M+" m; otherwise green. Not a continuous error bound.":"Measured heatmap unavailable without a matching bundle. Rendered normals are not authored-normal qualification.";
}
for(const id of controls)$(id).oninput=()=>{capture=null;if(id==="silhouetteView")drawSilhouette();refresh();};
function textureMaterial(record,m){
 if(!record.textureMaterials.has(m))record.textureMaterials.set(m,new T.MeshBasicMaterial({map:m.map??null,color:m.map?0xffffff:0x777777,side:m.side}));
 return record.textureMaterials.get(m);
}
function draw(){
 const view=state(),w=Math.max(2,canvas.clientWidth),h=Math.max(1,canvas.clientHeight);
 const ratio=Math.min(devicePixelRatio,1.5,Math.sqrt(2097152/(w*h)),renderer.capabilities.maxTextureSize/Math.max(w,h));
 const half=Math.max(1,Math.floor(w*ratio/2)),height=Math.max(1,Math.floor(h*ratio));
 if(canvas.width!==half*2||canvas.height!==height)renderer.setSize(half*2,height,false);
 renderer.toneMappingExposure=view.exposure;
 const a=view.yaw*Math.PI/180,e=view.elevation*Math.PI/180,d=view.distance;
 camera.aspect=half/height;camera.updateProjectionMatrix();
 camera.position.set(d*Math.sin(a)*Math.cos(e),d*Math.sin(e),d*Math.cos(a)*Math.cos(e));camera.lookAt(0,0,0);
 renderer.setScissorTest(false);renderer.setClearColor("#17252e");renderer.clear();renderer.setScissorTest(true);
 const triangles=[0,0];
 for(let i=0;i<2;i++){
  const record=models[i];if(!record)continue;
  const scene=scenes[i],saved=[];
  record.box.visible=view.bounds;record.pivots.visible=view.pivot;
  if(record.heat)record.heat.visible=view.mode==="heat";
  // Scene override materials would also override helpers; swap meshes only.
  record.model.group.traverse(o=>{
   if(!o.isMesh)return;
   const original=o.material;
   const select=m=>view.mode==="wire"?wire:view.mode==="normal"?normal:view.mode==="heat"&&measurement?heatBase:view.mode==="texture"?textureMaterial(record,m):m;
   saved.push([o,original]);o.material=Array.isArray(original)?original.map(select):select(original);
  });
  try{
   renderer.setViewport(i*half,0,half,height);renderer.setScissor(i*half,0,half,height);renderer.render(scene,camera);
   triangles[i]=renderer.info.render.triangles;
  }finally{for(const [o,m] of saved)o.material=m;}
 }
 renderer.setScissorTest(false);renderer.setViewport(0,0,half*2,height);
 canvas.dataset.sourceSha256=models[0]?slots[0].identity.sha256:"";canvas.dataset.candidateSha256=models[1]?slots[1].identity.sha256:"";
 canvas.dataset.sourceTriangles=String(triangles[0]);canvas.dataset.candidateTriangles=String(triangles[1]);
 canvas.dataset.frame=String(++frames);canvas.dataset.pose=JSON.stringify(view);
 canvas.dataset.geometries=String(renderer.info.memory.geometries);canvas.dataset.textures=String(renderer.info.memory.textures);
}
function loop(){
 if(stopped)return;
 try{if(!busy||display)draw();}
 catch(e){stopped=true;reset();status("Rendering stopped: "+String(e.message??e));sync();}
 if(!stopped)requestAnimationFrame(loop);
}
function download(blob,name){
 const url=URL.createObjectURL(blob),a=document.createElement("a");a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
}
$("screenshot").onclick=()=>run(async()=>{
 if(!display)return;
 draw();const report=snapshot(),epoch=generation;
 const out=document.createElement("canvas");out.width=Math.max(960,canvas.width);const silhouetteHeight=measurement?Math.min(384,sil.height):0;out.height=canvas.height+152+(measurement?silhouetteHeight+36:0);
 const ctx=out.getContext("2d");ctx.fillStyle="#10191e";ctx.fillRect(0,0,out.width,out.height);ctx.fillStyle="#e2e9ec";ctx.font="14px monospace";
 ctx.fillText("FOUNDRY AF-004 · LOCAL ONLY · "+report.numericalDisposition+" · visual review NOT RUN",12,19);
 for(let i=0;i<2;i++){
  const x=12+i*out.width/2;ctx.fillText(names[i]+(models[i]?"":" (not resident)")+" · "+slots[i].identity.sha256.slice(0,16),x,42);
  ctx.fillText(slots[i].identity.sha256.slice(16,40),x,62);ctx.fillText(slots[i].identity.sha256.slice(40),x,82);
 }
 ctx.fillText("Receipt: "+(measurement?.receiptSha256??"NOT RUN"),12,103);
 ctx.fillText("Mode: "+report.view.mode+" · yaw "+report.view.yaw+" · elevation "+report.view.elevation+" · distance "+report.view.distance,12,123);
 ctx.fillText("Exposure "+report.view.exposure+" · budget "+report.view.budget+" · "+report.residency.mode,12,143);
 ctx.drawImage(canvas,(out.width-canvas.width)/2,152);
 if(measurement){ctx.fillText("Measured silhouette: "+$("silhouetteStatus").textContent+" · white overlap / blue original / orange candidate",12,canvas.height+176);
  ctx.imageSmoothingEnabled=false;ctx.drawImage(sil,12,canvas.height+188,silhouetteHeight,silhouetteHeight);}

 const png=await new Promise(resolve=>out.toBlob(resolve,"image/png"));
 if(!png||epoch!==generation||stopped)throw Error("Screenshot interrupted");
 capture={sha256:await sha256(await png.arrayBuffer()),bytes:png.size,width:out.width,height:out.height,report};
 if(epoch!==generation||stopped){capture=null;throw Error("Screenshot interrupted");}
 download(png,"foundry-comparison.png");
});
$("export").onclick=()=>{
 const report=snapshot();if(report)download(new Blob([JSON.stringify({...report,screenshot:capture},null,2)+"\n"],{type:"application/json"}),"foundry-comparison.json");
};
try{renderer=new T.WebGLRenderer({canvas,antialias:true});renderer.toneMapping=T.ACESFilmicToneMapping;requestAnimationFrame(loop);}
catch(e){stopped=true;status("WebGL2 unavailable: "+String(e.message??e));}
canvas.addEventListener("webglcontextlost",e=>{e.preventDefault();stopped=true;reset();status("Graphics context lost; reload laboratory.");});
window.addEventListener("pagehide",()=>{stopped=true;reset();wire.dispose();normal.dispose();heatBase.dispose();renderer?.dispose();});
sync();
