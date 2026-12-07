// SPDX-License-Identifier: Apache-2.0
// Original fixtures only; inspection and failure admission, not GPU timing.
import {inspectGLB} from "../foundry/glb.js";
import {admitRig} from "../foundry/rig-format.js";
import {demoGLB} from "../foundry/demo.js";
import {hingeGLB} from "../foundry/rig-author.js";
import {createHash} from "node:crypto";
const n=Number(process.argv[2]??1000);
if(!Number.isSafeInteger(n)||n<1||n>1000)throw Error("cycle budget");
const a=demoGLB(),b=hingeGLB(),bad=a.slice(0);
new DataView(bad).setUint32(8,0,true);
const hash=x=>createHash("sha256").update(new Uint8Array(x)).digest("hex");
const elapsed=[],before=process.memoryUsage(),identity=JSON.stringify([inspectGLB(a),admitRig(b).geometry]);
let completed=0,failuresRejected=0;
for(let i=0;i<n;i++){
 const t=performance.now(),out=JSON.stringify([inspectGLB(a),admitRig(b).geometry]);
 if(out!==identity)throw Error("inspection replay disagreement");
 elapsed.push(performance.now()-t);
 let rejected=false;try{inspectGLB(bad);}catch(e){rejected=String(e.message).includes("header");}
 if(!rejected)throw Error("malformed fixture was admitted");
 failuresRejected++;completed++;
}
const sorted=elapsed.slice().sort((a,b)=>a-b),q=p=>sorted[Math.ceil(sorted.length*p)-1];
console.log(JSON.stringify({format:"foundry.trust-inspection.v1",status:"PASS",requested:n,completed,failuresRejected,
 runtime:Bun.version,fixtures:[{kind:"static",sha256:hash(a),bytes:a.byteLength},{kind:"rigged",sha256:hash(b),bytes:b.byteLength}],
 measurement:"CPU wall time for paired admission and deterministic report serialization, after one warmup",
 milliseconds:{min:sorted[0],median:q(.5),p95:q(.95),max:sorted.at(-1)},memory:{before,after:process.memoryUsage()},nativeGPU:"NOT RUN"}));
