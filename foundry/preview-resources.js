// SPDX-License-Identifier: Apache-2.0
// One ownership scope per preview; bitmap decode happens before loader parsing.
// No object URL is ever created for an embedded image.
export function resourceScope(){
 const geometries=new Set(),materials=new Set(),textures=new Set(),images=new Set();
 let disposed=false;
 function own(v){
  if(!v)return v;
  if(Array.isArray(v)){for(const x of v)own(x);return v;}
  if(v.isObject3D){v.traverse(o=>{own(o.geometry);own(o.material);});return v;}
  if(v.isBufferGeometry)geometries.add(v);
  if(v.isMaterial){materials.add(v);for(const x of Object.values(v))if(x?.isTexture)own(x);}
  if(v.isTexture){textures.add(v);if(typeof v.image?.close==="function")images.add(v.image);}
  return v;
 }
 function ownImage(image){images.add(image);return image;}
 function dispose(){
  if(disposed)return;disposed=true;
  let first;
  for(const [set,method] of [[textures,"dispose"],[materials,"dispose"],[geometries,"dispose"],[images,"close"]]){
   for(const x of set)try{x[method]();}catch(e){first??=e;}
   set.clear();
  }
  if(first)throw first;
 }
 return {own,ownImage,dispose};
}
export async function decodeEmbedded(buffer,report,scope,decode){
 const result=[];
 for(const image of report.images){
  const bitmap=scope.ownImage(await decode(new Blob([new Uint8Array(buffer,image.offset,image.bytes)],{type:image.mime})));
  if(bitmap.width!==image.width||bitmap.height!==image.height)throw Error("GLB: decoded image dimensions disagree with header");
  result.push(bitmap);
 }
 return result;
}
// Pin-specific parser adapter. Track promises until all sibling work settles,
// including resources that never make it into the final scene.
export function attachParserOwnership(parser,scope,bitmaps,makeTexture){
 const pending=[];
 const track=p=>{
  const promise=Promise.resolve(p);
  pending.push(promise.then(v=>{scope.own(v);},()=>{}));
  return promise;
 };
 parser.loadImageSource=function(index){
  if(!bitmaps[index])return Promise.reject(Error("GLB: missing decoded image"));
  return Promise.resolve(scope.own(makeTexture(bitmaps[index],parser.json.images[index].mimeType)));
 };
 for(const name of ["getDependency","loadGeometries","assignTexture","loadTextureImage"]){
  const original=parser[name];
  if(typeof original!=="function")throw Error("unsupported GLTFLoader parser seam: "+name);
  parser[name]=function(...args){
   const p=Promise.resolve(original.apply(this,args));
   if(name==="loadGeometries")for(const entry of Object.values(this.primitiveCache??{}))track(entry.promise);
   return track(name==="loadTextureImage"?p.then(v=>{if(!v)throw Error("GLB: texture loading failed");return v;}):p);
  };
 }
 const finalMaterial=parser.assignFinalMaterial;
 parser.assignFinalMaterial=function(mesh){scope.own(mesh);finalMaterial.call(this,mesh);scope.own(mesh);};
 return async()=>{for(let i=0;i<pending.length;){const end=pending.length;await Promise.allSettled(pending.slice(i,end));i=end;}};
}
