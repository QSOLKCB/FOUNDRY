// SPDX-License-Identifier: Apache-2.0
import * as T from "../vendor/three/build/three.module.min.js";
import {resourceScope} from "./preview-resources.js";
const ownership=new WeakMap();
export function retainOwnership(root,scope){scope.own(root);ownership.set(root,scope);}
export function disposeModel(root){
 const scope=ownership.get(root);
 if(scope){scope.dispose();return;}
 const local=resourceScope();local.own(root);local.dispose();
}
export function normaliseModel(root,height=1.8){
 if(!Number.isFinite(height)||height<=0||height>10)throw Error("invalid target height");
 root.updateMatrixWorld(true);const bounds=new T.Box3().setFromObject(root,true),size=bounds.getSize(new T.Vector3());
 if(!size.toArray().every(v=>Number.isFinite(v)&&v>=0)||size.y<1e-6||Math.max(...size.toArray())>1e7)throw Error("degenerate model bounds");
 const scale=height/size.y,center=bounds.getCenter(new T.Vector3()),group=new T.Group();
 group.add(root);group.scale.setScalar(scale);group.position.set(-center.x*scale,-bounds.min.y*scale,-center.z*scale);
 group.updateMatrixWorld(true);const fitted=new T.Box3().setFromObject(group,true);
 return {group,size:fitted.getSize(new T.Vector3()).toArray(),sourceSize:size.toArray(),scale};
}
