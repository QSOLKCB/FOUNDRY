// SPDX-License-Identifier: Apache-2.0
import {test,expect} from 'bun:test';
import {buildPackage} from '../sdk/builder.js';
import {inspectPaletteItem} from '../sdk/palette.js';
import {demoGLB} from '../foundry/demo.js';
const make=()=>buildPackage({assetId:'prop',assets:[{bytes:demoGLB()}],
  provenance:{author:null,origin:'synthetic',licence:null,rightsStatus:'NOT REVIEWED'}});
test('palette dimensions, resource metrics and local rights follow verified bytes',async()=>{
  const p=await make(),r=await inspectPaletteItem(p.manifestBytes,p.files,p.manifestSha256);
  expect(r.provenance.rightsStatus).toBe('NOT REVIEWED');
  expect(r.disposition).toBe('local-preview-only');
  expect(r.levels[0].triangles).toBe(4);
  expect(r.size[1]).toBe(Math.fround(1.8));
  expect(r.center[1]).toBe(r.size[1]/2);
  expect(Object.isFrozen(r.size)).toBe(true);
  expect(r.sourceSha256).toBe(p.manifest.sourceSha256);
});
test('missing, substituted and incorrectly pinned inputs fail before listing',async()=>{
  const p=await make(),inspect=(files,pin=p.manifestSha256)=>inspectPaletteItem(p.manifestBytes,files,pin);
  await expect(inspect([])).rejects.toThrow(/missing/);
  await expect(inspect(p.files,'0'.repeat(64))).rejects.toThrow(/pin/);
  new Uint8Array(p.files.get('level-0.glb'))[0]^=1;
  await expect(inspect(p.files)).rejects.toThrow(/digest/);
});
