// SPDX-License-Identifier: Apache-2.0
import {test,expect} from "bun:test";
import {resourceScope,decodeEmbedded,attachParserOwnership} from "../foundry/preview-resources.js";
test("second decode rejection closes earlier bitmap once and never allocates URLs",async()=>{
 const scope=resourceScope(),counts={closed:0,attempted:0},buffer=new ArrayBuffer(16);
 const report={images:[{offset:0,bytes:8,mime:"image/png",width:2,height:2},{offset:8,bytes:8,mime:"image/png",width:2,height:2}]};
 try{
  await expect(decodeEmbedded(buffer,report,scope,async blob=>{
   expect(blob.size).toBe(8);
   if(++counts.attempted===2)throw Error("decode failed");
   return {width:2,height:2,close(){counts.closed++;}};
  })).rejects.toThrow("decode failed");
 }finally{scope.dispose();scope.dispose();}
 expect(counts).toEqual({closed:1,attempted:2});
});
test("decoded dimensions mismatch retains ownership for failure cleanup",async()=>{
 const scope=resourceScope();let closed=0;
 try{await expect(decodeEmbedded(new ArrayBuffer(8),{images:[{offset:0,bytes:8,mime:"image/png",width:2,height:2}]},scope,async()=>({width:3,height:2,close(){closed++;}}))).rejects.toThrow("dimensions disagree");}
 finally{scope.dispose();}
 expect(closed).toBe(1);
});
test("loader null texture is fatal and late sibling resources are disposed once",async()=>{
 const scope=resourceScope(),counts={bitmap:0,texture:0,geometry:0,material:0},bitmap=scope.ownImage({close(){counts.bitmap++;}});
 const tex={isTexture:true,image:bitmap,dispose(){counts.texture++;}},geo={isBufferGeometry:true,dispose(){counts.geometry++;}},mat={isMaterial:true,map:tex,dispose(){counts.material++;}};
 let complete;
 const sibling=new Promise(resolve=>{complete=resolve;});
 const parser={json:{images:[{mimeType:"image/png"}]},getDependency(){return sibling;},loadGeometries(){return Promise.resolve([geo]);},assignTexture(){return Promise.resolve(tex);},loadTextureImage(){return Promise.resolve(null);},assignFinalMaterial(){}};
 const drain=attachParserOwnership(parser,scope,[bitmap],()=>tex);
 expect(await parser.loadImageSource(0)).toBe(tex);
 parser.getDependency("material",0);parser.loadGeometries([]);parser.assignTexture();
 await expect(parser.loadTextureImage()).rejects.toThrow("texture loading failed");
 const settled=drain();complete(mat);await settled;scope.dispose();scope.dispose();
 expect(counts).toEqual({bitmap:1,texture:1,geometry:1,material:1});
});
