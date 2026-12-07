// SPDX-License-Identifier: Apache-2.0
import {test,expect} from "bun:test";
import {admitBudget,budgetIssues,inspectGLB,PREVIEW} from "../foundry/glb.js";
import {profileRecord,admitFit,admitEnvelope,envelopeFits} from "../foundry/profiles.js";
import {demoGLB} from "../foundry/demo.js";
import * as T from "../vendor/three/build/three.core.min.js";
import {fitPreview,refitPreview,disposeModel} from "../foundry/model-bounds.js";
test("generic presets and exact bounded custom budget are independent of preview limits",()=>{
 const a=admitBudget("compact"),b=admitBudget("standard"),c=admitBudget("detailed");
 expect([a.triangles,b.triangles,c.triangles]).toEqual([2000,15000,30000]);
 const custom={triangles:3,dimension:128,images:0,bytes:8388608},record=profileRecord(custom);
 expect(budgetIssues(inspectGLB(demoGLB()),record.budget)).toEqual(["triangles"]);
 custom.triangles=30000;expect(record.budget.triangles).toBe(3);
 expect(PREVIEW.triangles).toBe(1000000);
 for(const x of [{...custom,triangles:30001},{...custom,bytes:8388609},{...custom,dimension:0},{...custom,images:-1},{...custom,other:1},Object.create(custom),{...custom,get triangles(){return 1;}}])
  expect(()=>admitBudget(x)).toThrow();
});
test("configurable preview profile rejects nonfinite and excessive values",()=>{
 expect(profileRecord("standard").fit).toEqual({mode:"longest",target:2});
 expect(profileRecord("elite",{mode:"height",target:1.8},[.7,1.8,.7]).envelope).toEqual([.7,1.8,.7]);
 expect(envelopeFits([1,2,3],null)).toBeNull();
 expect(envelopeFits([1,2,3],[2,2,3])).toBe(true);
 expect(envelopeFits([1,2,3],[2,2,2])).toBe(false);
 for(const x of [0,NaN,Infinity,11])expect(()=>admitFit({mode:"longest",target:x})).toThrow();
 expect(()=>admitFit({mode:"width",target:1})).toThrow();
 for(const x of [[1,2],[1,NaN,3],[1,2,101]])expect(()=>admitEnvelope(x)).toThrow();
});
test("flat and wide assets fit longest-axis, refit from original source not prior display",()=>{
 const root=new T.Group(),geo=new T.PlaneGeometry(8,2),mat=new T.MeshStandardMaterial(),mesh=new T.Mesh(geo,mat);
 mesh.rotation.x=-Math.PI/2;mesh.position.set(4,3,-1);root.add(mesh);
 const model=fitPreview(root,{mode:"longest",target:2});
 expect(model.sourceSize[0]).toBe(8);expect(Math.abs(model.size[0]-2)<1e-6).toBe(true);
 expect(()=>refitPreview(model,{mode:"height",target:2})).toThrow("degenerate");
 expect(model.scale).toBe(.25);
 refitPreview(model,{mode:"longest",target:4});
 expect(model.scale).toBe(.5);expect(model.size[0]).toBe(4);
 expect(root.children[0].position.toArray()).toEqual([4,3,-1]);
 const bounds=new T.Box3().setFromObject(model.group,true);
 expect(Math.abs(bounds.min.y)<1e-6).toBe(true);expect(Math.abs(bounds.getCenter(new T.Vector3()).x)<1e-6).toBe(true);
 disposeModel(model.group);
});
