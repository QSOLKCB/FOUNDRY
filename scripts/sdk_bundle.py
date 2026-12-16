#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Copy only the portable runtime closure. No editor, Python or Blender required at runtime."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil

ROOT=Path(__file__).resolve().parents[1]
CORE=("sdk/manifest.js","sdk/palette.js","sdk/runtime.js","foundry/glb.js","foundry/rig-format.js","LICENSE")
THREE=("sdk/three.js","foundry/rig-pose.js","foundry/preview-resources.js",
       "vendor/three/build/three.module.min.js","vendor/three/build/three.core.min.js",
       "vendor/three/examples/jsm/loaders/GLTFLoader.js","vendor/three/examples/jsm/utils/BufferGeometryUtils.js","vendor/three/LICENSE")


def bundle(output, three=False):
    output=Path(output).absolute()
    if output.resolve().is_relative_to(ROOT):
        raise ValueError("runtime bundle must remain outside checkout")
    output.mkdir(mode=0o700,exist_ok=False)
    inventory={}
    for name in sorted(CORE+(THREE if three else ())):
        source=ROOT/name
        if not source.is_file() or any(p.is_symlink() for p in (source,*source.parents) if p.is_relative_to(ROOT)):
            raise ValueError("invalid runtime source "+name)
        dest=output/name;dest.parent.mkdir(parents=True,exist_ok=True)
        data=source.read_bytes()
        with dest.open("xb") as f:f.write(data)
        inventory[name]={"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest()}
    record={"format":"foundry.sdk-runtime-bundle.v1","sdkVersion":"1.0.0","adapter":"three-r180" if three else None,"files":inventory}
    payload=json.dumps(record,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()
    record["payloadSha256"]=hashlib.sha256(payload).hexdigest()
    with (output/"runtime-inventory.json").open("x") as f:json.dump(record,f,sort_keys=True,indent=2);f.write("\n")
    return record


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("output",type=Path);p.add_argument("--three",action="store_true")
    a=p.parse_args();print(json.dumps(bundle(a.output,a.three),indent=2))


if __name__=="__main__":main()
