#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Load an actual promoted package in the distributed browser consumer."""
import argparse
from http.server import ThreadingHTTPServer
import json
from pathlib import Path
import sys
import threading
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.serve import FoundryHandler
from af008.store import digest, read, outside, publish_record, require


def main():
    from playwright.sync_api import sync_playwright
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--package',type=Path,required=True);p.add_argument('--sha256',required=True)
    p.add_argument('--receipt',type=Path,required=True)
    p.add_argument('--original-fixture',action='store_true',help='standalone distribution smoke only, not promotion evidence')
    a=p.parse_args()
    manifest=a.package/'manifest.json';raw=read(manifest,1024*1024)
    require(digest(raw)==a.sha256,'consumer manifest pin')
    m=json.loads(raw);asset=m['sourceSha256']
    names=('level-0.glb',) if a.original_fixture else ('level-0.glb','receipt-0.json')
    require(len(m['levels'])==1 and {x['path'] for x in m['resources']}==set(names),'consumer fixture resources')
    if a.original_fixture:
        require(asset=='ae326002c5f4363c8e38b0cd6a5d939b7dd4801f6a6f5a00ec3e21f1b372d720' and not m['receipts'],'original fixture identity')
    else:
        require(len(m['receipts'])==1 and m['receipts'][0]['role']=='promotion' and m['receipts'][0]['subjectSha256']==asset,'promotion receipt reference')
    files=[a.package/x for x in names]
    server=ThreadingHTTPServer(('127.0.0.1',0),FoundryHandler);threading.Thread(target=server.serve_forever,daemon=True).start()
    origin=f'http://127.0.0.1:{server.server_port}';errors=[];external=[]
    try:
        with sync_playwright() as pw:
            browser=pw.chromium.launch(args=['--enable-unsafe-swiftshader'])
            try:
                page=browser.new_page(viewport={'width':1280,'height':800})
                page.on('pageerror',lambda e:errors.append(str(e)))
                page.on('console',lambda m:errors.append(m.text) if m.type=='error' else None)
                def route(r):
                    if r.request.url.startswith(origin+'/'):r.continue_()
                    else:external.append(r.request.url);r.abort()
                page.route('**/*',route);page.goto(origin+'/examples/sdk/index.html')
                def report():return json.loads(page.locator('#report').inner_text())
                page.click('#static')
                page.wait_for_function("()=>!document.querySelector('#right').disabled")
                page.click('#right');before=report()
                page.locator('#manifest').set_input_files(manifest)
                page.locator('#resources').set_input_files(files)
                page.locator('#pin').fill(a.sha256);page.click('#load')
                page.wait_for_function("""sha=>{const r=JSON.parse(document.querySelector('#report').textContent);return r.assetSha256===sha&&r.triangles>0&&!document.querySelector('#dispose').disabled;}""",arg=asset)
                after=report()
                require(after['manifestSha256']==a.sha256 and after['simulation']==before['simulation'] and
                        after['collision']==before['collision'] and after['drawCalls']>0 and
                        after['triangles']==m['levels'][0]['descriptor']['metrics']['triangles'],'consumer state/draw identity')
                pixels=page.evaluate("""()=>{const c=document.querySelector('#view'),gl=c.getContext('webgl2'),p=new Uint8Array(c.width*c.height*4);gl.readPixels(0,0,c.width,c.height,gl.RGBA,gl.UNSIGNED_BYTE,p);const colors=new Set();for(let i=0;i<p.length;i+=16)colors.add(p[i]+','+p[i+1]+','+p[i+2]);return {colors:colors.size,error:gl.getError()};}""")
                require(pixels['colors']>1 and pixels['error']==0,'actual rendered pixels')
                page.click('#dispose')
                page.wait_for_function("""()=>{const c=document.querySelector('#view');return c.dataset.sha256===''&&Number(c.dataset.geometries)===0&&Number(c.dataset.textures)===0&&!document.querySelector('#load').disabled;}""")
                require(not errors and not external and report()['simulation']==before['simulation'],'consumer cleanup/network/state')
                r=publish_record(outside(a.receipt),{'format':'foundry.release-consumer.v1','status':'PASS',
                    'assetSha256':asset,'manifestSha256':a.sha256,'browser':browser.version,
                    'scope':'original-fixture-only' if a.original_fixture else 'promoted-local-fixture',
                    'triangles':after['triangles'],'drawCalls':after['drawCalls'],'pixelColors':pixels['colors'],
                    'graphicsError':pixels['error'],'simulationUnchanged':True,'disposed':{'geometries':0,'textures':0},
                    'errors':errors,'external':external,'nativeGpuTiming':'NOT RUN'})
                print(json.dumps(r,indent=2))
            finally:browser.close()
    finally:server.shutdown();server.server_close()


if __name__=='__main__':main()
