#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Native local skeletal preview and resource lifecycle acceptance."""
import argparse
import hashlib
from http.server import ThreadingHTTPServer
import json
from pathlib import Path
import subprocess
import struct
import tempfile
import threading
from serve import FoundryHandler

ROOT = Path(__file__).resolve().parents[1]


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def main():
    from playwright.sync_api import sync_playwright
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--evidence", type=Path, required=True)
    p.add_argument("--chromium")
    args = p.parse_args()
    require(not args.evidence.resolve().is_relative_to(ROOT), "private evidence outside checkout")
    args.evidence.mkdir(parents=True, exist_ok=True)
    server = ThreadingHTTPServer(("127.0.0.1", 0), FoundryHandler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    origin = f"http://127.0.0.1:{server.server_port}"
    errors, external, cycles = [], [], []
    try:
        with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
            folder = Path(tmp)
            spec, glb, copy, receipt = [folder / x for x in ("rig.json", "rig.glb", "roundtrip.glb", "comparison.json")]
            for command in (["template", spec], ["author", spec, glb], ["roundtrip", glb, copy], ["compare", glb, copy, receipt]):
                subprocess.run(["bun", str(ROOT/"scripts/armature.js"), *map(str, command)], cwd=ROOT, check=True, timeout=60)
            original = glb.read_bytes()
            existing = copy.read_bytes()
            repeated = subprocess.run(["bun", str(ROOT/"scripts/armature.js"), "roundtrip", str(glb), str(copy)], cwd=ROOT, capture_output=True, timeout=60)
            require(repeated.returncode==1 and copy.read_bytes()==existing and glb.read_bytes()==original, "exclusive roundtrip publication")
            wedge_spec, wedge = folder/"wedge.json", folder/"wedge.glb"
            faceted = json.loads(spec.read_text())
            faceted.update(positions=[[0,0,0],[1,0,0],[0,1,0],[0,0,1]], indices=[0,1,2,0,3,1],
                           normals=None, jointIndices=[[0,0,0,0]]*3+[[1,0,0,0]], weights=[[1,0,0,0]]*4)
            wedge_spec.write_text(json.dumps(faceted))
            subprocess.run(["bun", str(ROOT/"scripts/armature.js"), "author", str(wedge_spec), str(wedge)], cwd=ROOT, check=True, timeout=60)
            wedge_hash = hashlib.sha256(wedge.read_bytes()).hexdigest()
            comparison = json.loads(receipt.read_text())
            require(comparison["numericalDisposition"]=="PASS", "roundtrip numerical comparison")
            expected = hashlib.sha256(glb.read_bytes()).hexdigest()
            browser = pw.chromium.launch(executable_path=args.chromium, args=["--enable-unsafe-swiftshader"])
            try:
                page = browser.new_page(viewport={"width":1280,"height":800})
                page.on("pageerror", lambda e: errors.append(str(e)))
                page.on("console", lambda m: errors.append(m.text) if m.type=="error" else None)
                def route(route_):
                    if route_.request.url.startswith(origin+"/") or route_.request.url.startswith("blob:"+origin+"/"):
                        route_.continue_()
                    else:
                        external.append(route_.request.url)
                        route_.abort()
                page.route("**/*", route)
                page.goto(origin+"/foundry/armature.html")
                def load():
                    page.locator("#file").set_input_files(glb)
                    page.wait_for_function("""hash=>{const c=document.querySelector('#rigView');return c.dataset.sha256===hash&&Number(c.dataset.triangles)===4&&!document.querySelector('#export').disabled;}""",arg=expected)
                def report():
                    return json.loads(page.locator("#report").inner_text())
                load()
                require(report()["clip"] is None, "initial rest pose")
                # Compare independent evaluator against actual pinned loader/mixer
                # on the original review repro, not merely a normalized pose.
                oracle = page.evaluate("""async () => {
                    const T=await import('three');
                    const {GLTFLoader}=await import('../vendor/three/examples/jsm/loaders/GLTFLoader.js');
                    const {authorRig,hingeSpec}=await import('./rig-author.js');
                    const {admitRig,packGLB}=await import('./rig-format.js');
                    const {samplePose,compareRig}=await import('./rig-pose.js');
                    const s=hingeSpec();s.normals=null;s.positions=s.positions.map(([x,y,z])=>[x*1000,y*500,z]);
                    s.joints=Array.from({length:32},(_,i)=>({name:'joint-'+i,parent:i-1,t:[0,0,0],q:[0,0,0,1]}));
                    s.jointIndices=s.positions.map(()=>[31,0,0,0]);
                    s.clips[0].tracks=s.joints.map((_,i)=>({joint:i,path:'rotation',times:[0,1],values:[[0,0,0,1],[0,0,.6,.8]]}));
                    const aBytes=authorRig(s),a=admitRig(aBytes),g=a.sourceJSON,bin=a.sourceBIN.slice(),d=new DataView(bin.buffer);
                    for(const sampler of g.animations[0].samplers){
                        const acc=g.accessors[sampler.output],offset=(g.bufferViews[acc.bufferView].byteOffset??0)+(acc.byteOffset??0)+16;
                        d.setFloat32(offset+8,.5999999642372131,true);d.setFloat32(offset+12,.7999999523162842,true);
                    }
                    const bBytes=packGLB(g,bin),b=admitRig(bBytes),rows=[];
                    async function evaluate(bytes,rig){
                        const gltf=await new GLTFLoader().parseAsync(bytes,'');
                        let mesh;gltf.scene.traverse(o=>{if(o.isSkinnedMesh)mesh=o;});
                        const mixer=new T.AnimationMixer(gltf.scene),action=mixer.clipAction(gltf.animations[0]);
                        action.setLoop(T.LoopOnce,1);action.clampWhenFinished=true;action.play();
                        const out=[];let parity=0;
                        try{
                            for(const time of [0,.25,.5,.75,1]){
                                mixer.setTime(time);gltf.scene.updateMatrixWorld(true);
                                const expected=samplePose(rig,'hinge-loop',time).positions,positions=[];
                                for(let i=0;i<rig.positions.length;i++){
                                    const p=mesh.getVertexPosition(i,new T.Vector3());positions.push(p.toArray());
                                    parity=Math.max(parity,Math.hypot(p.x-expected[i*3],p.y-expected[i*3+1],p.z-expected[i*3+2]));
                                }
                                out.push(positions);
                            }
                        }finally{
                            mixer.stopAllAction();mixer.uncacheRoot(gltf.scene);
                            mesh.skeleton.dispose();mesh.geometry.dispose();mesh.material.dispose();
                        }
                        return {out,parity};
                    }
                    const x=await evaluate(aBytes,a),y=await evaluate(bBytes,b);
                    const endpoint=Math.max(...x.out.at(-1).map((p,i)=>Math.hypot(...p.map((v,k)=>v-y.out.at(-1)[i][k]))));
                    const comparison=compareRig(a,b);
                    return {endpoint,parityM:Math.max(x.parity,y.parity),reportedEndpointM:comparison.clips[0].rows.at(-1).maximumM,disposition:comparison.numericalDisposition};
                }""")
                require(oracle["parityM"]<1e-7 and abs(oracle["endpoint"]-oracle["reportedEndpointM"])<1e-7
                        and oracle["endpoint"]>.007 and oracle["disposition"]=="FAIL", "stored key renderer parity")
                require(report()["shading"]=={"flatShading":False,"normalAttribute":True}, "authored normal shading")
                page.locator("#time").fill("0.5")
                page.wait_for_function("""()=>{const c=document.querySelector('#rigView');return Number(c.dataset.time)===.5;}""")
                row=report()
                # The endpoint stores Float32 sqrt(1/2), not its ideal unit value.
                q = struct.unpack("<f", struct.pack("<f", 2**-.5))[0]
                expected_min_x = .25 - 2*q*q - .25*(1 - 2*q*q)
                require(row["sha256"]==expected and row["root"]==[.25,0,0]
                        and abs(row["bounds"]["min"][0]-expected_min_x)<1e-8, "analytic stored posed bounds")
                pixels=page.evaluate("""()=>new Promise(resolve=>requestAnimationFrame(()=>{
                    const c=document.querySelector('#rigView'),gl=c.getContext('webgl2'),p=new Uint8Array(4),colors=new Set();
                    for(let y=1;y<20;y++)for(let x=1;x<20;x++){gl.readPixels(Math.floor(c.width*x/20),Math.floor(c.height*y/20),1,1,gl.RGBA,gl.UNSIGNED_BYTE,p);colors.add(p.slice(0,3).join(','));}
                    resolve({colors:colors.size,error:gl.getError()});
                }))""")
                require(pixels["colors"]>2 and pixels["error"]==0,"blank or invalid render")
                page.locator("#rigView").screenshot(path=str(args.evidence/"hinge-pose.png"))
                with page.expect_download() as download:
                    page.click("#export")
                exported=json.loads(Path(download.value.path()).read_text())
                require(exported["sha256"]==expected and exported["timeS"]==.5, "pose report identity")
                with page.expect_download() as download:
                    page.click("#exportRig")
                require(hashlib.sha256(Path(download.value.path()).read_bytes()).hexdigest()==comparison["candidate"]["sha256"],"browser roundtrip identity")
                page.uncheck("#loop")
                page.click("#play")
                page.wait_for_function("""()=>Number(document.querySelector('#rigView').dataset.time)===1&&document.querySelector('#play').textContent==='Play'""")
                page.click("#rest")
                page.wait_for_function("""()=>JSON.parse(document.querySelector('#report').textContent).clip===null""")
                for i in range(6):
                    page.click("#clear")
                    page.wait_for_function("""()=>{const c=document.querySelector('#rigView');return c.dataset.sha256===''&&Number(c.dataset.geometries)===0&&Number(c.dataset.textures)===0;}""")
                    cycles.append({"cycle":i+1,"geometries":0,"textures":0})
                    load()
                page.locator("#file").set_input_files(wedge)
                page.wait_for_function("""hash=>{const c=document.querySelector('#rigView');return c.dataset.sha256===hash&&Number(c.dataset.triangles)===2&&!document.querySelector('#export').disabled;}""",arg=wedge_hash)
                require(report()["shading"]=={"flatShading":True,"normalAttribute":False}, "missing normals must remain faceted")
                page.locator("#time").fill("0.5")
                page.wait_for_function("""()=>Number(document.querySelector('#rigView').dataset.time)===.5""")
                faceted_report = report()
                require(faceted_report["sha256"]==wedge_hash and faceted_report["shading"]=={"flatShading":True,"normalAttribute":False}, "deformation must preserve flat shading")
                page.locator("#rigView").screenshot(path=str(args.evidence/"faceted-wedge.png"))
                page.locator("#file").set_input_files({"name":"invalid.glb","mimeType":"model/gltf-binary","buffer":b"invalid"})
                page.wait_for_function("""()=>document.querySelector('#status').textContent.startsWith('Rig:')&&!document.querySelector('#file').disabled""")
                require(page.locator("#export").is_disabled(),"invalid rig retained stale export")
                require(not errors and not external,f"errors={errors}; external={external}")
                evidence={"head":subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip(),
                          "tree":subprocess.check_output(["git","rev-parse","HEAD^{tree}"],cwd=ROOT,text=True).strip(),
                          "browser":browser.version,"sourceSha256":expected,"roundtripReceipt":comparison["receiptSha256"],
                          "pixels":pixels,"storedKeyOracle":oracle,"pose":exported,"facetedPose":faceted_report,"disposedCycles":cycles,"errors":errors,"external":external,
                          "renderer":"headless Chromium, CPU submission times only; native GPU NOT RUN","visualReview":"NOT RUN"}
                (args.evidence/"af005-browser.json").write_text(json.dumps(evidence,indent=2)+"\n")
            finally:
                browser.close()
    finally:
        server.shutdown()
        server.server_close()


if __name__=="__main__":
    main()
