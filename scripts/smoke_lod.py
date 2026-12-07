#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Actual static LOD comparisons and browser transition/readback acceptance."""
import argparse
import hashlib
from http.server import ThreadingHTTPServer
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import threading

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.serve import FoundryHandler
from scripts.smoke_optimisation import fixture, smoke_profile
from af006.engine import evaluate, DEFAULT


def require(ok,message):
    if not ok: raise RuntimeError(message)


def main():
    from playwright.sync_api import sync_playwright
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--evidence',type=Path,required=True)
    p.add_argument('--chromium')
    args=p.parse_args()
    require(not args.evidence.resolve().is_relative_to(ROOT),'evidence outside checkout')
    args.evidence.mkdir(parents=True,exist_ok=True)
    server=ThreadingHTTPServer(('127.0.0.1',0),FoundryHandler)
    threading.Thread(target=server.serve_forever,daemon=True).start()
    origin=f'http://127.0.0.1:{server.server_port}'
    errors,external,cycles=[],[],[]
    try:
        with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
            folder=Path(tmp)
            sources=[folder/f'grid-{n}.glb' for n in (16,8,4)]
            for path,n in zip(sources,(16,8,4)): fixture(path,n)
            plan=json.loads(json.dumps(DEFAULT))
            plan['levels'][0].update(enterM=3.,exitM=2.5)
            plan['levels'][0]['budget'].update(triangles=128,dimension=512)
            plan['levels'][1].update(enterM=6.,exitM=5.)
            plan['levels'][1]['budget'].update(triangles=32,dimension=512)
            # Retain the original synthetic family for the owner's interactive review.
            family=args.evidence/'family'
            numerical=evaluate(sources[0],family,plan,smoke_profile(),sources[1:])
            require(numerical['numericalDisposition']=='PASS','original/adjacent numerical acceptance')
            ids=[x['sha256'] for x in numerical['levels']]
            browser=pw.chromium.launch(executable_path=args.chromium,args=['--enable-unsafe-swiftshader'])
            try:
                page=browser.new_page(viewport={'width':1280,'height':800})
                page.on('pageerror',lambda e:errors.append(str(e)))
                page.on('console',lambda m:errors.append(m.text) if m.type=='error' else None)
                def route(r):
                    if r.request.url.startswith(origin+'/') or r.request.url.startswith('blob:'+origin+'/'):r.continue_()
                    else:external.append(r.request.url);r.abort()
                page.route('**/*',route)
                page.goto(origin+'/foundry/lod.html')
                files=[family/f'level-{i}.glb' for i in range(3)]
                def load(manifest=family/'manifest.json',assets=files):
                    page.locator('#manifest').set_input_files(manifest)
                    page.locator('#files').set_input_files(assets)
                    page.click('#load')
                def wait_level(i):
                    page.wait_for_function("""arg=>{const c=document.querySelector('#lodView');return c.dataset.sha256===arg.hash&&Number(c.dataset.level)===arg.level&&Number(c.dataset.triangles)===arg.triangles&&!document.querySelector('#export').disabled;}""",arg={'hash':ids[i],'level':i,'triangles':[512,128,32][i]})
                def report():
                    return json.loads(page.locator('#report').inner_text())
                def distance(d,i):
                    page.locator('#distance').fill(str(d))
                    wait_level(i)
                    page.wait_for_function("""arg=>{const r=JSON.parse(document.querySelector('#report').textContent);return r.active===arg.level&&r.view.distance===arg.distance;}""",arg={'level':i,'distance':d})
                load();wait_level(0)
                colors=page.evaluate("""()=>new Promise(resolve=>requestAnimationFrame(()=>{const c=document.querySelector('#lodView'),gl=c.getContext('webgl2'),p=new Uint8Array(4),colors=new Set();for(let y=1;y<20;y++)for(let x=1;x<20;x++){gl.readPixels(Math.floor(c.width*x/20),Math.floor(c.height*y/20),1,1,gl.RGBA,gl.UNSIGNED_BYTE,p);colors.add(p.slice(0,3).join(','));}resolve({colors:colors.size,error:gl.getError()});}))""")
                require(colors['colors']>1 and colors['error']==0,'actual rendered pixels')
                distance(3,1);distance(2.75,1);distance(6,2);distance(5.5,2);distance(5,1);distance(2.5,0)
                row=report()
                require([(x['from'],x['to']) for x in row['transitions']]==[(0,1),(1,2),(2,1),(1,0)],'hysteretic transitions')
                for x in row['transitions']:
                    require(x['before']['sha256']==ids[x['from']] and x['after']['sha256']==ids[x['to']],'transition identity')
                    require(x['before']['width']==x['after']['width'] and x['before']['height']==x['after']['height'] and x['before']['view']==x['after']['view'],'fixed framebuffer and camera')
                    require(x['before']['drawCalls']>0 and x['after']['drawCalls']>0 and x['before']['triangles']==[512,128,32][x['from']] and x['after']['triangles']==[512,128,32][x['to']],'actual transition draws')
                    require(0<=x['difference']['rgbMae']<=1 and 0<=x['difference']['changedFraction']<=1,'measured RGB difference')
                    require(x['before']['geometries']==1 and x['after']['geometries']==1,'single resident geometry')
                page.locator('#lodView').screenshot(path=str(args.evidence/'lod-preview.png'))
                with page.expect_download() as d:page.click('#export')
                exported=json.loads(Path(d.value.path()).read_text())
                require(exported['assessmentSha256']==numerical['receiptSha256'] and exported['visualReview']=='NOT RUN','export identity/review')
                require(exported['submissionCpuMs']['count']>0 and exported['frameIntervalMs']['count']>0,'frame distribution')
                # Tampered bytes with the expected filename must not be admitted.
                tampered=folder/'tampered'
                tampered.mkdir()
                broken=tampered/'level-2.glb'
                raw=files[2].read_bytes()
                # Mutate only a same-length generator string, not an index
                # or padding byte that could fail structural admission first.
                marker=b'FOUNDRY original AF-003 grid'
                require(raw.count(marker)==1,'synthetic generator marker')
                broken.write_bytes(raw.replace(marker,b'FOUNDRY original AF-003 griD',1))
                page.locator('#files').set_input_files([files[0],files[1],broken])
                page.click('#load')
                page.wait_for_function("""()=>document.querySelector('#status').textContent.includes('digest mismatch')&&!document.querySelector('#load').disabled""")
                require(page.locator('#export').is_disabled(),'stale export after rejection')
                # Inject one read failure only after all local files have passed
                # preflight. The real UI must restore LOD0 and stop retrying.
                load();wait_level(0)
                page.evaluate("""()=>{const original=File.prototype.arrayBuffer;File.prototype.arrayBuffer=function(){if(this.name==='level-1.glb'){File.prototype.arrayBuffer=original;return Promise.reject(Error('injected read failure'));}return original.call(this);};}""")
                page.locator('#distance').fill('3')
                page.wait_for_function("""()=>document.querySelector('#status').textContent.includes('LOD0 fallback held')&&!document.querySelector('#export').disabled""")
                wait_level(0)
                fallback=report()
                require(fallback['fallback'] is True and fallback['transitions'][-1]['status']=='FALLBACK','locked source fallback')
                # An invalid local manifest also clears all stale preview state.
                bad_manifest=folder/'bad-manifest.json'
                bad=json.loads((family/'manifest.json').read_text());bad['payload']+=' '
                bad_manifest.write_text(json.dumps(bad))
                load(bad_manifest)
                page.wait_for_function("""()=>document.querySelector('#status').textContent.includes('manifest digest')&&!document.querySelector('#load').disabled""")
                require(page.locator('#export').is_disabled(),'invalid manifest retained stale export')
                for i in range(6):
                    load();wait_level(0)
                    page.click('#clear')
                    page.wait_for_function("""()=>{const c=document.querySelector('#lodView');return c.dataset.sha256===''&&Number(c.dataset.geometries)===0&&Number(c.dataset.textures)===0;}""")
                    cycles.append({'cycle':i+1,'geometries':0,'textures':0})
                require(not errors and not external,f'errors={errors}; external={external}')
                (args.evidence/'af006-browser.json').write_text(json.dumps({'head':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),'tree':subprocess.check_output(['git','rev-parse','HEAD^{tree}'],cwd=ROOT,text=True).strip(),'browser':browser.version,'numericalReceipt':numerical['receiptSha256'],'renderPixels':colors,'report':exported,'fallback':fallback,'disposedCycles':cycles,'errors':errors,'external':external,'renderer':'headless Chromium; CPU submission only; native GPU NOT RUN'},indent=2)+'\n')
                (args.evidence/'assessment.json').write_bytes((family/'assessment.json').read_bytes())
            finally:browser.close()
    finally:server.shutdown();server.server_close()


if __name__=='__main__':main()
