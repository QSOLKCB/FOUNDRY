// SPDX-License-Identifier: Apache-2.0
import {admitBudget} from "./glb.js";
const finite=(n,min,max)=>typeof n==="number"&&Number.isFinite(n)&&n>=min&&n<=max;
export const DEFAULT_FIT=Object.freeze({mode:"longest",target:2});
export function admitFit(value=DEFAULT_FIT){
 if(!value||!["longest","height"].includes(value.mode)||!finite(value.target,.01,10))throw RangeError("invalid preview fit");
 return Object.freeze({mode:value.mode,target:value.target});
}
export function admitEnvelope(value){
 if(value===null)return null;
 if(!Array.isArray(value)||value.length!==3||!value.every(n=>finite(n,.01,100)))throw RangeError("invalid advisory envelope");
 return Object.freeze([...value]);
}
export function envelopeFits(size,envelope){
 if(envelope===null)return null;
 const admitted=admitEnvelope(envelope);
 if(!Array.isArray(size)||size.length!==3||!size.every(n=>finite(n,0,100)))throw RangeError("invalid displayed dimensions");
 return size.every((n,i)=>n<=admitted[i]+1e-5);
}
export function profileRecord(budget,fit=DEFAULT_FIT,envelope=null){
 return {format:"foundry.profile.v1",budget:{...admitBudget(budget)},fit:{...admitFit(fit)},envelope:admitEnvelope(envelope)};
}
