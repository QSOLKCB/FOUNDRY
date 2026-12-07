#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Native browser preview smoke. Optional private source is never copied into the repo."""
import argparse
from http.server import ThreadingHTTPServer
from serve import FoundryHandler
import hashlib
import json
from pathlib import Path
import threading
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def main():
    from playwright.sync_api import sync_playwright
    parser = argparse.ArgumentParser()
    parser.add_argument("--asset", type=Path)
    parser.add_argument("--evidence", type=Path, required=True)
    parser.add_argument("--chromium", help="optional already installed Chromium executable")
    args = parser.parse_args()
    args.evidence.mkdir(parents=True, exist_ok=True)
    server = ThreadingHTTPServer(("127.0.0.1", 0), FoundryHandler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    origin = f"http://127.0.0.1:{server.server_port}"
    errors, external, rows = [], [], []
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=args.chromium, args=["--enable-unsafe-swiftshader"])
            try:
                page = browser.new_page(viewport={"width": 1280, "height": 800})
                page.on("pageerror", lambda e: errors.append(str(e)))
                page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
                def route(req):
                    if req.request.url.startswith(origin + "/") or req.request.url.startswith("blob:" + origin + "/"):
                        req.continue_()
                    else:
                        external.append(req.request.url)
                        req.abort()
                page.route("**/*", route)
                page.goto(origin + "/foundry/")
                # Check the served runtime cannot expose local/private repository paths.
                require(page.request.get(origin + "/.git/config").status == 404, "private path served")
                for i in range(3):
                    page.click("#demo")
                    page.wait_for_function("() => (!document.querySelector('#export').disabled)")
                    row = json.loads(page.locator("#report").inner_text())
                    require(row["triangles"] == 4 and abs(row["normalisedSize"][1] - 2) < 1e-5, "fixture bounds or count")
                    page.wait_for_function("""hash => {const canvas=document.querySelector("#view");return canvas.dataset.renderedSha256===hash && Number(canvas.dataset.renderedTriangles)===4;}""", arg=row["sha256"])
                    rows.append(row)
                page.locator("#file").set_input_files({"name": "invalid.glb", "mimeType": "model/gltf-binary", "buffer": b"invalid"})
                page.wait_for_function("() => (document.querySelector('#status').textContent.startsWith('GLB:'))")
                page.click("#demo")
                page.wait_for_function("() => (!document.querySelector('#export').disabled)")
                with page.expect_download() as download:
                    page.click("#export")
                require(json.loads(Path(download.value.path()).read_text())["triangles"] == 4, "inspection export invalid")
                pixels = page.evaluate("""() => new Promise(resolve => requestAnimationFrame(() => {
                    const canvas=document.querySelector("#view"),gl=canvas.getContext("webgl2"),colors=new Set(),pixel=new Uint8Array(4);
                    for(let y=1;y<10;y++)for(let x=1;x<10;x++){
                        gl.readPixels(Math.floor(canvas.width*x/10),Math.floor(canvas.height*y/10),1,1,gl.RGBA,gl.UNSIGNED_BYTE,pixel);
                        colors.add(pixel.slice(0,3).join(","));
                    }
                    resolve({colors:colors.size,error:gl.getError()});
                }))""")
                require(pixels["colors"] > 2 and pixels["error"] == 0, "blank or invalid preview frame")
                page.locator("#view").screenshot(path=str(args.evidence / "original-fixture.png"))
                page.locator("#fitTarget").fill("3")
                page.check("#envelopeEnabled")
                page.locator("#envelopeY").fill("2")
                page.click("#applyProfile")
                profile_row = json.loads(page.locator("#report").inner_text())
                require(abs(profile_row["normalisedSize"][1] - 3) < 1e-5 and profile_row["envelopeFits"] is False, "custom fitting or envelope not applied")
                # Header-valid but undecodable image, then recover to a clean fixture.
                page.evaluate("""async () => {
                    const {demoGLB}=await import('./demo.js');
                    const buffer=demoGLB((g,bin)=>{
                        const out=new Uint8Array(bin.length+36);out.set(bin);
                        const d=new DataView(out.buffer,bin.length,36);
                        d.setUint32(0,0x89504e47);d.setUint32(4,0x0d0a1a0a);
                        out.set([73,72,68,82],bin.length+12);d.setUint32(16,2);d.setUint32(20,2);
                        g.images=[{bufferView:2,mimeType:'image/png'}];g.textures=[{source:0}];
                        g.bufferViews.push({buffer:0,byteOffset:bin.length,byteLength:33});g.buffers[0].byteLength=out.length;
                        g.materials[0].pbrMetallicRoughness.baseColorTexture={index:0};return out;
                    });
                    const transfer=new DataTransfer();transfer.items.add(new File([buffer],'corrupt-image.glb'));
                    const input=document.querySelector('#file');input.files=transfer.files;input.dispatchEvent(new Event('change'));
                }""")
                page.wait_for_function("() => (!document.querySelector('#file').disabled)")
                require(page.locator("#export").is_disabled(), "corrupt image was accepted")
                require("Local preview" not in page.locator("#status").inner_text(), "corrupt image reported success")
                page.click("#demo")
                page.wait_for_function("() => (!document.querySelector('#export').disabled)")

                # Always exercise the asynchronous file selection path with an original
                # textured fixture, even when no private benchmark is supplied.
                import base64
                public_data = page.evaluate("""async () => {
                    const {demoGLB}=await import('./demo.js');
                    const canvas=document.createElement('canvas');canvas.width=canvas.height=2;
                    const ctx=canvas.getContext('2d');ctx.fillStyle='#e7a96c';ctx.fillRect(0,0,2,2);
                    const png=new Uint8Array(await (await new Promise(resolve=>canvas.toBlob(resolve,'image/png'))).arrayBuffer());
                    const buffer=demoGLB((g,bin)=>{
                        const uv=new Float32Array([0,0,1,0,.5,1,.5,.5]),offset=bin.length+uv.byteLength;
                        const out=new Uint8Array((offset+png.length+3)&~3);out.set(bin);out.set(new Uint8Array(uv.buffer),bin.length);out.set(png,offset);
                        g.bufferViews.push({buffer:0,byteOffset:bin.length,byteLength:uv.byteLength},{buffer:0,byteOffset:offset,byteLength:png.length});
                        g.accessors.push({bufferView:2,componentType:5126,count:4,type:'VEC2'});
                        g.meshes[0].primitives[0].attributes.TEXCOORD_0=2;
                        g.images=[{bufferView:3,mimeType:'image/png'}];g.textures=[{source:0}];g.buffers[0].byteLength=out.length;
                        g.materials[0].pbrMetallicRoughness.baseColorTexture={index:0};return out;
                    });
                    return btoa(String.fromCharCode(...new Uint8Array(buffer)));
                }""")
                assets = [("textured-original.glb", base64.b64decode(public_data))]
                if args.asset:
                    assets.append((args.asset.name, args.asset.read_bytes()))
                for asset_name, asset_data in assets:
                    expected_hash = hashlib.sha256(asset_data).hexdigest()
                    # Hold the selected file read so stale export and category races are observable.
                    page.evaluate("""() => {
                        const read=File.prototype.arrayBuffer;
                        File.prototype.arrayBuffer=function(){File.prototype.arrayBuffer=read;return new Promise((resolve,reject)=>{window.releaseFoundryRead=()=>read.call(this).then(resolve,reject);});};
                    }""")
                    page.locator("#file").set_input_files({"name": asset_name, "mimeType": "model/gltf-binary", "buffer": asset_data})
                    page.wait_for_function("() => (typeof window.releaseFoundryRead === 'function')")
                    require(page.locator("#export").is_disabled(), "stale export enabled during file read")
                    page.select_option("#category", "prop")
                    page.evaluate("window.releaseFoundryRead()")
                    page.wait_for_function("""expected => {
                        try { return !document.querySelector("#export").disabled && JSON.parse(document.querySelector("#report").textContent).sha256 === expected; }
                        catch { return false; }
                    }""", arg=expected_hash, timeout=120000)
                    row = json.loads(page.locator("#report").inner_text())
                    require(row["sha256"] == expected_hash and row["name"] == asset_name, "stale private asset evidence")
                    require(row["category"] == "prop", "explicit category overwritten while loading")
                    require(row["disposition"] == "local-preview-only", "unexpected asset admission")
                    page.wait_for_function("""hash => {const canvas=document.querySelector("#view");return canvas.dataset.renderedSha256===hash && Number(canvas.dataset.renderedTriangles)>0;}""", arg=expected_hash)
                    rows.append(row)
                    page.locator("#view").screenshot(path=str(args.evidence / ("textured-original.png" if asset_name == "textured-original.glb" else "private-model.png")))
                require(not errors and not external, f"errors={errors}; external={external}")
                (args.evidence / "foundry-smoke.json").write_text(json.dumps({"head": subprocess.check_output(["git","rev-parse","HEAD"], cwd=ROOT, text=True).strip(), "browser": browser.version, "rows": rows, "errors": errors, "external": external, "privateBenchmark": "previewed" if args.asset else "NOT RUN", "renderer": "headless Chromium; no native GPU performance claim"}, indent=2) + "\n")
            finally:
                browser.close()
    finally:
        server.shutdown()
        server.server_close()


if __name__ == "__main__":
    main()
