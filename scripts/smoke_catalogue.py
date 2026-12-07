#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Native Blender catalogue job, immutable source and retained local export."""
import argparse
import json
from pathlib import Path
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from af008 import catalogue as c, store as s
from scripts.smoke_optimisation import fixture, smoke_profile


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--evidence',type=Path,required=True)
    a=p.parse_args();out=s.outside(a.evidence);out.mkdir(mode=0o700,exist_ok=False)
    with tempfile.TemporaryDirectory() as tmp:
        source=Path(tmp)/'grid.glb';fixture(source,32);original=source.read_bytes()
        task=dict(operation='optimise',kind='static',source=str(source),category='prop',
                  origin='original synthetic grid',author='FOUNDRY',licence='Apache-2.0',licenceStatus='DECLARED')
        project=c.default_project();project['equivalence']=smoke_profile()
        project['optimisation']['targets']=[{'triangles':512,'dimension':512}]
        store=s.Store.create(out/'catalogue')
        with store.lock():
            job=c.create_job(store,'native',{'format':'foundry.catalogue-batch.v1','items':[task]},project)
            result=c.run_job(store,'native')
            derived=c.search(store,role='derived')['entries']
            audit=c.audit(store)
            receipt=s.publish_record(out/'af008-native.json',{'format':'foundry.catalogue-native-smoke.v1',
                'jobSha256':job['receiptSha256'],'result':result,'derived':derived,'audit':audit,
                'sourceSha256':s.digest(original),'sourceUnchanged':source.read_bytes()==original})
            s.require(result['counts']['COMPLETE']==1 and derived and not audit['issues'] and source.read_bytes()==original,'native catalogue generation failed; inspect retained evidence')
            c.export_local(store,[derived[0]['entryId']],out/'export')
        print(json.dumps({'receiptSha256':receipt['receiptSha256'],'derived':len(derived)},indent=2))


if __name__=='__main__':main()
