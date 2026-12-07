// SPDX-License-Identifier: Apache-2.0
// A miniature fixed-step consumer integration, not an imported game engine.
// Collision and simulation remain owned here, independent of asset metadata.
export const COLLISION=Object.freeze({minX:-2,maxX:2,radius:.2});
export function initialState(){return {tick:0,x:0};}
export function step(state,direction){
 if(![-1,0,1].includes(direction)||!Number.isSafeInteger(state.tick)||!Number.isFinite(state.x))throw Error("consumer input");
 const x=Math.max(COLLISION.minX+COLLISION.radius,Math.min(COLLISION.maxX-COLLISION.radius,state.x+direction/60));
 return {tick:state.tick+1,x};
}
export function attachPresentation(root,state){root.position.x=state.x;return root;}
