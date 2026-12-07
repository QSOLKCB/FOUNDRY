// SPDX-License-Identifier: Apache-2.0
import {test,expect} from "bun:test";
import {combinedBudget,commonDisplay,measuredToDisplay} from "../foundry/lab-budget.js";
import {PREVIEW,inspectGLB} from "../foundry/glb.js";
import {demoGLB} from "../foundry/demo.js";
import {silhouettePixels} from "../foundry/lab-evidence.js";
test("combined estimates respect each inherited ceiling, not individual eligibility alone",()=>{
 const a=inspectGLB(demoGLB()),b=inspectGLB(demoGLB());
 expect(combinedBudget([a,b]).mode).toBe("simultaneous");
 for(const key of ["bytes","bufferViewBytes","triangles","vertices","nodes","primitives","pixels","texturePixels"]){
  const c={...a,[key]:PREVIEW[key]},d={...b,[key]:1};
  expect(combinedBudget([c,d]).issues).toContain(key);
 }
 expect(combinedBudget([{...a,images:Array(8)},{...b,images:[{}]}]).mode).toBe("sequential");
 expect(()=>combinedBudget([a])).toThrow();
 expect(()=>combinedBudget([a,{...b,triangles:-1}])).toThrow();
});
test("one display frame preserves translation and measured source-height offsets",()=>{
 const d=commonDisplay([{min:[0,0,0],max:[1,1,1]},{min:[1,0,0],max:[2,1,1]}]);
 expect(d.scale).toBe(1);
 expect(d.offset).toEqual([-1,-.5,-.5]);
 expect(measuredToDisplay([2,0,0,0],{scale:2,offsetM:[0,0,0]},d)).toEqual([0,-.5,-.5]);
 expect(measuredToDisplay([4,3,2,0],{scale:2,offsetM:[2,3,2]},d)).toEqual([0,-.5,-.5]);
 expect(()=>commonDisplay([{min:[0,0,0],max:[0,0,0]},{min:[0,0,0],max:[0,0,0]}])).toThrow();
});
test("silhouette colors and vertical orientation match the measured raster",()=>{
 // bottom-left source-only, bottom-right overlap, top-left candidate-only
 const pixels=silhouettePixels([Uint8Array.of(3),Uint8Array.of(6)],2);
 expect([...pixels]).toEqual([255,151,72,255,23,37,46,255,66,190,245,255,220,225,229,255]);
});
