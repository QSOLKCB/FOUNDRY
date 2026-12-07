#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Verify two exact archive builds and execute the detached original consumer."""
import argparse
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from af008.store import digest, outside, publish_record, read, read_json, require, unseal
from af009.package import identity
from af010.distribution import build, unpack, MAX_ARCHIVE
from af010.lifecycle import run


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--evidence',type=Path,required=True)
    a=p.parse_args();who=identity();out=outside(a.evidence);out.mkdir(mode=0o700,exist_ok=False)
    first,second=out/'first.zip',out/'second.zip'
    r=build(first);s=build(second)
    require(r==s and read(first,MAX_ARCHIVE)==read(second,MAX_ARCHIVE),'nonreproducible distribution')
    extracted=out/'standalone';unpack(first,r['archiveSha256'],extracted)
    require(not (extracted/'.git').exists(),'unexpected Git metadata')
    run([sys.executable,str(extracted/'scripts/verify_vendor.py')],cwd=extracted)
    source=out/'original.glb'
    run(['bun',str(extracted/'scripts/write_fixture.js'),str(source)],cwd=extracted)
    original=read(source)
    ins=json.loads(run(['bun',str(extracted/'scripts/asset_foundry.js'),'inspect',str(source),'standard'],cwd=extracted))
    require(ins['sha256']==digest(original) and ins['triangles']==4 and not ins['budgetIssues'],'standalone inspector')
    pkg=out/'package'
    result=json.loads(run(['bun',str(extracted/'scripts/sdk_package.js'),'static',str(source),str(pkg),'original-tetrahedron'],cwd=extracted))
    run([sys.executable,str(extracted/'scripts/release_consume.py'),'--package',str(pkg),'--sha256',
         result['manifestSha256'],'--receipt',str(out/'consumer.json'),'--original-fixture'],cwd=extracted)
    c=read_json(out/'consumer.json');unseal(c)
    require(c['scope']=='original-fixture-only' and c['status']=='PASS' and c['assetSha256']==digest(original)
            and c['manifestSha256']==result['manifestSha256'] and c['simulationUnchanged'] is True
            and c['disposed']=={'geometries':0,'textures':0} and c['errors']==c['external']==[]
            and read(source)==original and identity()==who,'standalone consumer evidence')
    record=publish_record(out/'distribution-smoke.json',{'format':'foundry.distribution-smoke.v1',**who,
        'archiveSha256':r['archiveSha256'],'manifestSha256':r['manifestSha256'],
        'consumerSha256':c['receiptSha256'],'sourceSha256':digest(original),
        'status':'PASS','scope':'original-fixture-only','promotion':'NOT RUN','releaseApproval':'NOT RUN'})
    print(json.dumps(record,indent=2))


if __name__=='__main__':main()
