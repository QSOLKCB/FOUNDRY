// SPDX-License-Identifier: Apache-2.0
import {writeFileSync} from "node:fs";
import {demoGLB} from "../foundry/demo.js";
const [path,...rest]=process.argv.slice(2);
if(!path||rest.length||!path.endsWith(".glb"))throw Error("usage: bun scripts/write_fixture.js NEW.glb");
writeFileSync(path,new Uint8Array(demoGLB()),{flag:"wx"});
