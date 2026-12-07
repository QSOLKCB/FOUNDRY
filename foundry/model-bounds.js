// SPDX-License-Identifier: Apache-2.0
import * as T from "../vendor/three/build/three.module.min.js";
import {resourceScope} from "./preview-resources.js";
import {admitFit} from "./profiles.js";
const ownership=new WeakMap();
export function retainOwnership(root,scope){scope.own(root);ownership.set(root,scope);}
export function disposeModel(root){
 const scope=ownership.get(root);
 if(scope){scope.dispose();return;}
 const local=resourceScope();local.own(root);local.dispose();
}
// The existing height API is retained for donor callers/tests. The standalone
// preview uses fitPreview, with a longest-axis default and explicit fit record.
export function normaliseModel(root,height=1.8){
 if(!Number.isFinite(height)||height<=0||height>10)throw Error("invalid target height");
 return fitPreview(root,{mode:"height",target:height});
}
export function fitPreview(root,fit){
 root.updateMatrixWorld(true);const bounds=new T.Box3().setFromObject(root,true),size=bounds.getSize(new T.Vector3());
 if(!size.toArray().every(v=>Number.isFinite(v)&&v>=0)||Math.max(...size.toArray())>1e7)throw Error("degenerate model bounds");
 const group=new T.Group(),model={group,sourceSize:size.toArray(),sourceMin:bounds.min.toArray(),sourceMax:bounds.max.toArray()};
 // Validate fit before transferring ownership to the wrapper.
 const config=fitValues(model,fit);
 group.add(root);applyFit(model,config);return model;
}
function fitValues(model,fit){
 const f=admitFit(fit),divisor=f.mode==="height"?model.sourceSize[1]:Math.max(...model.sourceSize);
 if(!Number.isFinite(divisor)||divisor<1e-6)throw Error("degenerate model bounds");
 const scale=f.target/divisor,size=model.sourceSize.map(v=>v*scale);
 if(!size.every(v=>Number.isFinite(v)&&v>=0&&v<=100))throw Error("preview extent exceeds bound");
 const min=model.sourceMin,max=model.sourceMax,offset=[-(min[0]+max[0])/2*scale,-min[1]*scale,-(min[2]+max[2])/2*scale];
 if(!offset.every(Number.isFinite))throw Error("preview transform nonfinite");
 return {fit:f,scale,size,offset};
}
function applyFit(model,config){
 model.group.scale.setScalar(config.scale);model.group.position.set(...config.offset);model.group.updateMatrixWorld(true);
 Object.assign(model,config);return model;
}
export function refitPreview(model,fit){return applyFit(model,fitValues(model,fit));}
