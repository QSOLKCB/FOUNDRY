// SPDX-License-Identifier: Apache-2.0
import {test,expect} from "bun:test";
import * as T from "../vendor/three/build/three.core.min.js";
import {normaliseModel,disposeModel} from "../foundry/model-bounds.js";
test("normalises transformed mesh to metres and floor origin, retaining proportions",()=>{
 const geo=new T.BoxGeometry(.4,2,.6),mat=new T.MeshStandardMaterial(),root=new T.Group();
 const mesh=new T.Mesh(geo,mat);mesh.position.set(4,5,-2);mesh.scale.setScalar(2);root.add(mesh);
 const model=normaliseModel(root,1.8),bounds=new T.Box3().setFromObject(model.group,true),size=bounds.getSize(new T.Vector3()),center=bounds.getCenter(new T.Vector3());
 expect(Math.abs(size.y-1.8)<1e-6).toBe(true);
 expect(Math.abs(size.x-.36)<1e-6&&Math.abs(size.z-.54)<1e-6).toBe(true);
 expect(Math.abs(bounds.min.y)<1e-6&&Math.abs(center.x)<1e-6&&Math.abs(center.z)<1e-6).toBe(true);
 disposeModel(model.group);
});
test("shared owned geometry material texture and decoded image dispose exactly once",()=>{
 const geo=new T.BoxGeometry(),image={close(){count.image++;}},tex=new T.Texture(image),mat=new T.MeshStandardMaterial({map:tex,roughnessMap:tex}),root=new T.Group(),count={geo:0,mat:0,tex:0,image:0};
 for(const [key,obj] of [["geo",geo],["mat",mat],["tex",tex]])obj.addEventListener("dispose",()=>count[key]++);
 root.add(new T.Mesh(geo,mat),new T.Mesh(geo,mat));disposeModel(root);
 expect(count).toEqual({geo:1,mat:1,tex:1,image:1});
});
test("invalid target and zero-height geometry reject",()=>{
 const root=new T.Group(),geo=new T.PlaneGeometry(2,2);geo.rotateX(-Math.PI/2);
 const mat=new T.MeshStandardMaterial();root.add(new T.Mesh(geo,mat));
 expect(()=>normaliseModel(root,0)).toThrow("invalid target");
 expect(()=>normaliseModel(root)).toThrow("degenerate");
 disposeModel(root);
});
