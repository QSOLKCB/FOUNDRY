#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Actual local AF-002 measurements plus Chromium AF-004 render/export lifecycle."""
import argparse
import hashlib
from http.server import ThreadingHTTPServer
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
from serve import FoundryHandler

ROOT = Path(__file__).resolve().parents[1]


def require(ok, reason):
    if not ok:
        raise RuntimeError(reason)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def main():
    from playwright.sync_api import sync_playwright
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", type=Path, required=True)
    parser.add_argument("--chromium")
    args = parser.parse_args()
    if args.evidence.resolve().is_relative_to(ROOT):
        raise ValueError("evidence must remain outside checkout")
    args.evidence.mkdir(parents=True, exist_ok=True)
    server = ThreadingHTTPServer(("127.0.0.1", 0), FoundryHandler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    origin = f"http://127.0.0.1:{server.server_port}"
    errors, external, residency = [], [], []
    try:
        with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
            folder = Path(tmp)
            browser = pw.chromium.launch(executable_path=args.chromium, args=["--enable-unsafe-swiftshader"])
            try:
                page = browser.new_page(viewport={"width": 1440, "height": 900})
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
                def route(req):
                    if req.request.url.startswith(origin + "/") or req.request.url.startswith("blob:" + origin + "/"):
                        req.continue_()
                    else:
                        external.append(req.request.url)
                        req.abort()
                page.route("**/*", route)
                page.goto(origin + "/foundry/compare.html")
                data = page.evaluate("""async () => {
                    const {demoGLB}=await import('./demo.js');
                    return [demoGLB(),demoGLB(g=>{g.nodes[0].translation=[.45,0,0];})].map(b=>Array.from(new Uint8Array(b)));
                }""")
                source, candidate = folder/"original.glb", folder/"candidate.glb"
                source.write_bytes(bytes(data[0]))
                candidate.write_bytes(bytes(data[1]))
                identities = [digest(source.read_bytes()), digest(candidate.read_bytes())]
                p = json.loads((ROOT/"profiles/equivalence-default.json").read_text())
                p.update(samples=512,resolution=64,views=[[0,0],[45,30]])
                profile, bundle = folder/"profile.json", folder/"measurements.json"
                profile.write_text(json.dumps(p))
                result = subprocess.run([sys.executable, str(ROOT/"scripts/equivalence.py"),
                                         str(source), str(candidate), "--profile", str(profile),
                                         "--receipt", str(bundle), "--laboratory"],
                                        cwd=ROOT, capture_output=True, text=True, timeout=180)
                require(result.returncode == 2 and bundle.is_file(), "known bad AF-002 fixture: "+result.stderr)
                measured = json.loads(json.loads(bundle.read_text())["payload"])
                receipt = json.loads(measured["receiptText"])
                require(receipt["numericalDisposition"]=="FAIL" and receipt["checks"]["bounds"]["status"]=="FAIL", "numerical fault not detected")

                def report():
                    return json.loads(page.locator("#report").inner_text())

                def wait_pair():
                    page.wait_for_function("""ids=>{const c=document.querySelector('#comparison');return c.dataset.sourceSha256===ids[0]&&c.dataset.candidateSha256===ids[1]&&Number(c.dataset.sourceTriangles)===4&&Number(c.dataset.candidateTriangles)===4&&!document.querySelector('#export').disabled;}""", arg=identities)

                def load_pair():
                    page.locator("#source").set_input_files(source)
                    page.locator("#candidate").set_input_files(candidate)
                    page.click("#load")

                def pixels():
                    return page.evaluate("""() => new Promise(resolve=>requestAnimationFrame(()=>{
                        const c=document.querySelector('#comparison'),gl=c.getContext('webgl2'),pixel=new Uint8Array(4),halves=[new Set(),new Set()];
                        for(let i=0;i<2;i++)for(let x=1;x<20;x++)for(let y=1;y<20;y++){
                            gl.readPixels(Math.floor(c.width*(i+x/20)/2),Math.floor(c.height*y/20),1,1,gl.RGBA,gl.UNSIGNED_BYTE,pixel);
                            halves[i].add(pixel.slice(0,3).join(','));
                        }
                        resolve({colors:halves.map(s=>s.size),error:gl.getError()});
                    }))""")

                load_pair()
                wait_pair()
                require([a["sha256"] for a in report()["assets"]]==identities, "selected identity")
                p0=pixels()
                require(min(p0["colors"])>2 and p0["error"]==0, "missing real rendered model pixels")
                page.locator("#yaw").fill("65")
                page.locator("#exposure").fill("1.5")
                page.wait_for_function("""()=>{const p=JSON.parse(document.querySelector('#comparison').dataset.pose);return p.yaw===65&&p.exposure===1.5;}""")
                wait_pair()
                for overlay in ("wire","normal","texture","material"):
                    page.select_option("#mode", overlay)
                    page.wait_for_function("""m=>JSON.parse(document.querySelector('#comparison').dataset.pose).mode===m""", arg=overlay)
                page.locator("#measurement").set_input_files(bundle)
                page.wait_for_function("""()=>document.querySelector('#measurementStatus').textContent.startsWith('Imported numerical FAIL')""")
                r=report()
                require(r["measurements"]["receiptSha256"]==measured["receiptSha256"], "receipt identity")
                require(r["numericalDisposition"]=="FAIL" and r["visualReview"]=="NOT RUN", "review boundary")
                require(r["measurements"]["fileSha256"]==digest(bundle.read_bytes()), "bundle file identity")
                require(r["display"]["scale"]>0 and r["assets"][1]["rawBounds"]["min"][0]>r["assets"][0]["rawBounds"]["min"][0], "shared placement")
                page.select_option("#mode","heat")
                page.check("#pivot")
                page.wait_for_function("""()=>JSON.parse(document.querySelector('#comparison').dataset.pose).mode==='heat'""")
                colors=page.evaluate("""()=>{const c=document.querySelector('#silhouette'),p=c.getContext('2d').getImageData(0,0,c.width,c.height).data,s=new Set();for(let i=0;i<p.length;i+=4)s.add(p.slice(i,i+3).join(','));return [...s];}""")
                require("66,190,245" in colors and "255,151,72" in colors, "known bad silhouette disagreement not visible")
                with page.expect_download() as download:
                    page.click("#screenshot")
                png=Path(download.value.path()).read_bytes()
                require(png.startswith(b"\x89PNG\r\n\x1a\n"), "invalid screenshot")
                with page.expect_download() as download:
                    page.click("#export")
                exported=json.loads(Path(download.value.path()).read_text())
                require(exported["screenshot"]["sha256"]==digest(png), "screenshot identity")
                require(exported["screenshot"]["report"]["measurements"]["receiptSha256"]==measured["receiptSha256"], "screenshot receipt identity")
                require([a["sha256"] for a in exported["screenshot"]["report"]["assets"]]==identities, "screenshot asset identity")
                (args.evidence/"comparison.png").write_bytes(png)
                (args.evidence/"comparison.json").write_text(json.dumps(exported,indent=2)+"\n")

                tampered = json.loads(bundle.read_text())
                tampered["payload"] += " "
                page.locator("#measurement").set_input_files({"name":"bad.json","mimeType":"application/json","buffer":json.dumps(tampered).encode()})
                page.wait_for_function("""()=>document.querySelector('#status').textContent.includes('digest mismatch')""")
                require(report()["measurements"] is None and report()["screenshot"] is None, "stale evidence")
                # Correctly sealed bundle with the wrong selected ordering must also fail.
                page.locator("#source").set_input_files(candidate)
                page.locator("#candidate").set_input_files(source)
                page.click("#load")
                page.wait_for_function("() => (!document.querySelector('#export').disabled)")
                page.locator("#measurement").set_input_files(bundle)
                page.wait_for_function("""()=>document.querySelector('#status').textContent.includes('identity mismatch')""")
                require(report()["measurements"] is None, "wrong pair evidence admitted")

                # Exercise one-resident fallback and then repeated simultaneous replacement/disposal.
                page.check("#sequential")
                load_pair()
                page.wait_for_function("() => (!document.querySelector('#switch').disabled)")
                page.wait_for_function("""()=>{const c=document.querySelector('#comparison');return c.dataset.sourceSha256===''&&Number(c.dataset.candidateTriangles)===4;}""")
                page.click("#switch")
                page.wait_for_function("""()=>{const c=document.querySelector('#comparison');return c.dataset.candidateSha256===''&&Number(c.dataset.sourceTriangles)===4;}""")
                require(report()["residency"]["active"]=="Original", "sequential switch")
                page.uncheck("#sequential")
                for i in range(6):
                    load_pair()
                    wait_pair()
                    page.click("#clear")
                    page.wait_for_function("""()=>{const c=document.querySelector('#comparison');return c.dataset.sourceSha256===''&&c.dataset.candidateSha256===''&&Number(c.dataset.geometries)===0&&Number(c.dataset.textures)===0;}""")
                    residency.append({"cycle":i+1,"geometries":int(page.locator("#comparison").get_attribute("data-geometries")),"textures":int(page.locator("#comparison").get_attribute("data-textures"))})
                page.locator("#source").set_input_files(source)
                page.locator("#candidate").set_input_files({"name":"invalid.glb","mimeType":"model/gltf-binary","buffer":b"invalid"})
                page.click("#load")
                page.wait_for_function("""()=>document.querySelector('#status').textContent.startsWith('GLB:')""")
                require(page.locator("#export").is_disabled(), "invalid selection exported")
                require(not errors and not external, f"errors={errors}; external={external}")
                (args.evidence/"af004-browser.json").write_text(json.dumps({
                    "head":subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip(),
                    "tree":subprocess.check_output(["git","rev-parse","HEAD^{tree}"],cwd=ROOT,text=True).strip(),
                    "browser":browser.version,"pair":identities,"receipt":measured["receiptSha256"],
                    "numericalDisposition":"FAIL","visualReview":"NOT RUN","renderPixels":p0,
                    "disposedCycles":residency,"privateBenchmark":"NOT RUN","errors":errors,"external":external,
                    "renderer":"headless Chromium; no native GPU performance claim"},indent=2)+"\n")
            finally:
                browser.close()
    finally:
        server.shutdown()
        server.server_close()


if __name__=="__main__":
    main()
