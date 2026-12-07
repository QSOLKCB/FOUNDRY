#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Native offline SDK example, rendering, consumer state and disposal."""
import argparse
from http.server import ThreadingHTTPServer
import json
from pathlib import Path
import subprocess
import sys
import threading

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.serve import FoundryHandler


def require(ok,msg):
    if not ok:raise RuntimeError(msg)


def main():
    from playwright.sync_api import sync_playwright
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--evidence",type=Path,required=True);p.add_argument("--chromium")
    a=p.parse_args();require(not a.evidence.resolve().is_relative_to(ROOT),"evidence outside checkout")
    a.evidence.mkdir(parents=True,exist_ok=True)
    server=ThreadingHTTPServer(("127.0.0.1",0),FoundryHandler);threading.Thread(target=server.serve_forever,daemon=True).start()
    origin=f"http://127.0.0.1:{server.server_port}"
    errors,external,cycles=[],[],[]
    try:
        with sync_playwright() as pw:
            browser=pw.chromium.launch(executable_path=a.chromium,args=["--enable-unsafe-swiftshader"])
            try:
                page=browser.new_page(viewport={"width":1280,"height":800})
                page.on("pageerror",lambda e:errors.append(str(e)))
                page.on("console",lambda m:errors.append(m.text) if m.type=="error" else None)
                def route(r):
                    if r.request.url.startswith(origin+"/"):r.continue_()
                    else:external.append(r.request.url);r.abort()
                page.route("**/*",route);page.goto(origin+"/examples/sdk/index.html")
                def report():return json.loads(page.locator("#report").inner_text())
                def load(kind):
                    page.click("#"+kind)
                    page.wait_for_function("""kind=>{const r=JSON.parse(document.querySelector('#report').textContent);return r.descriptor?.kind===kind&&r.triangles>0&&!document.querySelector('#dispose').disabled;}""",arg=kind)
                    return report()
                static=load("static")
                require(static["triangles"]==4 and static["drawCalls"]>0,"static runtime draw")
                page.click("#right");moved=report();require(moved["simulation"]["tick"]==60,"consumer tick")
                rig=load("rigged");require(rig["simulation"]==moved["simulation"] and rig["collision"]==moved["collision"],"asset replacement altered consumer authority")
                page.click("#animate");posed=report();require(posed["triangles"]==4 and posed["simulation"]==moved["simulation"],"rig pose draw")
                pixels=page.evaluate("""()=>{const c=document.querySelector('#view'),gl=c.getContext('webgl2'),p=new Uint8Array(4),colors=new Set();for(let y=1;y<20;y++)for(let x=1;x<20;x++){gl.readPixels(Math.floor(c.width*x/20),Math.floor(c.height*y/20),1,1,gl.RGBA,gl.UNSIGNED_BYTE,p);colors.add(p.slice(0,3).join(','));}return {colors:colors.size,error:gl.getError()};}""")
                require(pixels["colors"]>1 and pixels["error"]==0,"actual rendered pixels")
                page.locator("#view").screenshot(path=str(a.evidence/"sdk-consumer.png"))
                for i in range(6):
                    load("static" if i%2==0 else "rigged");page.click("#dispose")
                    page.wait_for_function("""()=>{const c=document.querySelector('#view');return c.dataset.sha256===''&&Number(c.dataset.geometries)===0&&Number(c.dataset.textures)===0&&!document.querySelector('#static').disabled;}""")
                    cycles.append({"cycle":i+1,"geometries":0,"textures":0})
                # Explicit malformed package pin must not reuse stale presentation.
                page.click("#load")
                page.wait_for_function("""()=>document.querySelector('#status').textContent.includes('manifest byte budget')&&!document.querySelector('#load').disabled""")
                require(report()["assetSha256"] is None and not errors and not external,f"errors={errors}; external={external}")
                result={"head":subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip(),"tree":subprocess.check_output(["git","rev-parse","HEAD^{tree}"],cwd=ROOT,text=True).strip(),
                        "browser":browser.version,"static":static,"rig":rig,"posed":posed,"pixels":pixels,"disposedCycles":cycles,"errors":errors,"external":external,"visualReview":"NOT RUN"}
                (a.evidence/"af007-browser.json").write_text(json.dumps(result,indent=2)+"\n")
            finally:browser.close()
    finally:server.shutdown();server.server_close()


if __name__=="__main__":main()
