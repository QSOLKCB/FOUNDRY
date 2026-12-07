#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Real browser render/decode/failure/disposal endurance; no private inputs."""
import argparse
from http.server import ThreadingHTTPServer
import json
from pathlib import Path
import sys
import threading

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.serve import FoundryHandler
from af008.store import outside, publish_record, require
from af009.package import identity


def main():
    from playwright.sync_api import sync_playwright
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--receipt',type=Path,required=True);p.add_argument('--cycles',type=int,default=20)
    p.add_argument('--chromium');p.add_argument('--headed',action='store_true')
    a=p.parse_args();require(1<=a.cycles<=1000,'cycle budget')
    path=outside(a.receipt);require(not path.exists() and not path.is_symlink(),'new receipt required')
    who=identity()
    server=ThreadingHTTPServer(('127.0.0.1',0),FoundryHandler);threading.Thread(target=server.serve_forever,daemon=True).start()
    origin=f'http://127.0.0.1:{server.server_port}';errors=[];external=[]
    try:
        with sync_playwright() as pw:
            browser=pw.chromium.launch(executable_path=a.chromium,headless=not a.headed,args=['--enable-unsafe-swiftshader'])
            try:
                page=browser.new_page(viewport={'width':800,'height':600})
                page.on('pageerror',lambda e:errors.append(str(e)))
                page.on('console',lambda m:errors.append(m.text) if m.type=='error' else None)
                def route(r):
                    if r.request.url.startswith(origin+'/'):r.continue_()
                    else:external.append(r.request.url);r.abort()
                page.route('**/*',route);page.goto(origin+'/examples/sdk/index.html')
                result=page.evaluate("""async cycles=>{
                  const T=await import('three');
                  const {demoGLB}=await import('/foundry/demo.js');
                  const {loadLocalModel,disposeModel}=await import('/foundry/model.js');
                  const {inspectGLB}=await import('/foundry/glb.js');
                  const canvas=document.createElement('canvas'),renderer=new T.WebGLRenderer({canvas,antialias:false,preserveDrawingBuffer:true});
                  renderer.setSize(320,240,false);
                  const gl=renderer.getContext(),debug=gl.getExtension('WEBGL_debug_renderer_info');
                  const device=debug?gl.getParameter(debug.UNMASKED_RENDERER_WEBGL):gl.getParameter(gl.RENDERER);
                  const scene=new T.Scene(),camera=new T.PerspectiveCamera(45,4/3,.01,100);
                  scene.background=new T.Color(0x17252e);scene.add(new T.HemisphereLight(0xffffff,0xaaaaaa,3));
                  camera.position.set(3,2,4);camera.lookAt(0,1,0);
                  const image=document.createElement('canvas');image.width=image.height=2;
                  const ctx=image.getContext('2d');ctx.fillStyle='#e7a96c';ctx.fillRect(0,0,2,2);
                  const png=new Uint8Array(await (await new Promise(r=>image.toBlob(r,'image/png'))).arrayBuffer());
                  const broken=png.slice(0,33);
                  const textured=data=>demoGLB((g,bin)=>{
                    const uv=new Float32Array([0,0,1,0,.5,1,.5,.5]),off=bin.length+uv.byteLength;
                    const out=new Uint8Array((off+data.length+3)&~3);out.set(bin);out.set(new Uint8Array(uv.buffer),bin.length);out.set(data,off);
                    g.bufferViews.push({buffer:0,byteOffset:bin.length,byteLength:uv.byteLength},{buffer:0,byteOffset:off,byteLength:data.length});
                    g.accessors.push({bufferView:2,componentType:5126,count:4,type:'VEC2'});
                    g.meshes[0].primitives[0].attributes.TEXCOORD_0=2;g.images=[{bufferView:3,mimeType:'image/png'}];g.textures=[{source:0}];g.buffers[0].byteLength=out.length;
                    g.materials[0].pbrMetallicRoughness.baseColorTexture={index:0};return out;
                  });
                  const good=textured(png),bad=textured(broken);
                  if(inspectGLB(bad).images.length!==1)throw Error('fault must reach image decoder');
                  const sha=async b=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',b)),v=>v.toString(16).padStart(2,'0')).join('');
                  const fixtureSha256=await sha(good),faultSha256=await sha(bad),loadMs=[],drawMs=[],cycleMs=[];
                  let completed=0,rejected=0,peakGeometry=0,peakTextures=0,pixelColors=0;
                  const require=(ok,m)=>{if(!ok)throw Error(m);};
                  function distribution(a){a=a.slice().sort((x,y)=>x-y);return {count:a.length,min:a[0],median:a[Math.ceil(a.length*.5)-1],p95:a[Math.ceil(a.length*.95)-1],max:a.at(-1)};}
                  try{
                    for(let i=0;i<cycles;i++){
                      const start=performance.now();
                      let model=null;
                      try{
                        model=await loadLocalModel(good,renderer.capabilities.maxTextureSize);
                        loadMs.push(performance.now()-start);scene.add(model.group);
                        const t=performance.now();renderer.render(scene,camera);
                        const pixels=new Uint8Array(320*240*4);gl.readPixels(0,0,320,240,gl.RGBA,gl.UNSIGNED_BYTE,pixels);
                        drawMs.push(performance.now()-t);
                        require(gl.getError()===gl.NO_ERROR&&renderer.info.render.triangles===4&&renderer.info.render.calls>0,'render admission');
                        const colors=new Set();for(let j=0;j<pixels.length;j+=64)colors.add(pixels[j]+','+pixels[j+1]+','+pixels[j+2]);
                        require(colors.size>1,'blank rendered frame');pixelColors=Math.max(pixelColors,colors.size);
                        peakGeometry=Math.max(peakGeometry,renderer.info.memory.geometries);peakTextures=Math.max(peakTextures,renderer.info.memory.textures);
                      }finally{if(model){scene.remove(model.group);disposeModel(model.group);}}
                      let failed=false,unexpected=null;
                      try{unexpected=await loadLocalModel(bad,renderer.capabilities.maxTextureSize);}
                      catch{failed=true;}finally{if(unexpected)disposeModel(unexpected.group);}
                      require(failed,'invalid image decoded');rejected++;
                      renderer.render(scene,camera);
                      require(gl.getError()===gl.NO_ERROR&&renderer.info.memory.geometries===0&&renderer.info.memory.textures===0,'resource residency after disposal');
                      cycleMs.push(performance.now()-start);completed++;
                      if(i%20===0)await new Promise(r=>requestAnimationFrame(r));
                    }
                    return {status:'PASS',requested:cycles,completed,failuresRejected:rejected,fixtureSha256,faultSha256,
                      device,threeRevision:T.REVISION,framebuffer:[320,240],peakGeometry,peakTextures,finalGeometry:renderer.info.memory.geometries,
                      finalTextures:renderer.info.memory.textures,pixelColors,loadMs:distribution(loadMs),drawReadbackMs:distribution(drawMs),
                      cycleMs:distribution(cycleMs),measurement:'wall time; draw includes synchronous readback, not GPU timer'};
                  }finally{renderer.dispose();}
                }""",a.cycles)
                require(not errors and not external and identity()==who,'browser errors, network request or source changed')
                row=publish_record(path,{'format':'foundry.trust-preview.v1',**who,'browser':browser.version,
                    'mode':'headed' if a.headed else 'headless','result':result,'errors':errors,'external':external,
                    'nativeGpuTiming':'NOT RUN'})
                print(json.dumps(row,indent=2))
            finally:browser.close()
    finally:server.shutdown();server.server_close()


if __name__=='__main__':main()
