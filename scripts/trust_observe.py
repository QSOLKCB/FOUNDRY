#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Deterministic numerical and catalogue observatory (original fixtures only)."""
import argparse
import copy
import json
from pathlib import Path
import resource
import sys
import tempfile
import time

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from af008.store import Store, canonical, digest, outside, publish_record, require
from af008 import catalogue as c


def distribution(values):
    a=sorted(values)
    import math
    return {'count':len(a),'min':a[0],'median':a[(len(a)-1)//2],
            'p95':a[math.ceil(len(a)*.95)-1],'max':a[-1]}


def nearest(repeat):
    import numpy as np
    from af002.geometry import BVH, surface
    # Disjoint planar right triangles; sample points directly over known
    # interiors. Exact distance is |z|; known face and barycentric weights.
    triangles=np.array([[[2.*i,0.,0.],[2.*i+1,0.,0.],[2.*i,1.,0.]] for i in range(512)])
    rng=np.random.Generator(np.random.PCG64(19017))
    ids=rng.integers(0,512,2048)
    z=rng.uniform(-.5,.5,len(ids))
    points=np.column_stack((2.*ids+.25,np.full(len(ids),.25),z))
    _,_,valid=surface(triangles);start=time.perf_counter();tree=BVH(triangles,valid)
    build_ms=(time.perf_counter()-start)*1000
    start=time.perf_counter();warm=tree.query(points);first_ms=(time.perf_counter()-start)*1000
    require(np.array_equal(warm[1],ids) and np.allclose(warm[0],abs(z),rtol=0,atol=1e-12)
            and np.allclose(warm[2],np.tile([.5,.25,.25],(len(ids),1)),rtol=0,atol=1e-12),'analytic nearest oracle')
    times=[];replay=None
    for _ in range(repeat):
        start=time.perf_counter();d,f,w,work=tree.query(points);times.append((time.perf_counter()-start)*1000)
        identity=digest(d.astype('<f8').tobytes()+f.astype('<i8').tobytes()+w.astype('<f8').tobytes())
        require(replay in (None,identity) and np.array_equal(d,warm[0]) and np.array_equal(f,warm[1]) and np.array_equal(w,warm[2]),'nearest replay')
        replay=identity
    return {'status':'PASS','triangles':len(triangles),'points':len(points),'seed':19017,'work':int(work),
            'buildMs':build_ms,'firstQueryMs':first_ms,'warmQueryMs':distribution(times),
            'maxOracleErrorM':float(np.max(np.abs(warm[0]-abs(z)))),'resultSha256':replay,
            'numpy':np.__version__,'scope':'CPU; first query includes possible JIT/cache loading'}


def batch(cycles):
    from scripts.smoke_optimisation import fixture
    # Each cycle processes one new item in a bounded 64-item job. Every
    # invocation revalidates previous terminal receipts, simulating restart.
    with tempfile.TemporaryDirectory(prefix='foundry-trust-batch-') as tmp:
        root=Path(tmp);a=root/'original.glb';bad=root/'malformed.glb'
        fixture(a,4);bad.write_bytes(b'bad GLB');original=a.read_bytes()
        store=Store.create(root/'catalogue');project=c.default_project()
        completed=failed=0;times=[];jobs=0
        def task(path):
            return dict(operation='inspect',kind='static',source=str(path),category='prop',origin='original trust fixture',
                        author='FOUNDRY',licence='Apache-2.0',licenceStatus='DECLARED')
        with store.lock():
            for offset in range(0,cycles,64):
                count=min(64,cycles-offset);name=f'batch-{jobs:03d}';jobs+=1
                inputs=[task(bad if (offset+i)%10==9 else a) for i in range(count)]
                c.create_job(store,name,{'format':'foundry.catalogue-batch.v1','items':inputs},project)
                for i in range(count):
                    start=time.perf_counter();r=c.run_job(store,name,max_items=1);times.append((time.perf_counter()-start)*1000)
                    require(r['processedThisRun']==1 and r['remaining']==count-i-1 and not r['counts']['CORRUPT'] and not r['counts']['REJECTED'],'batch restart accounting')
                final=c.run_job(store,name);require(final['processedThisRun']==0,'terminal replay')
                completed+=final['counts']['COMPLETE'];failed+=final['counts']['FAILED']
            audit=c.audit(store)
            require(not audit['issues'] and not audit['pending'] and not audit['unreferencedObjects'] and audit['deleted']==0 and a.read_bytes()==original,'batch audit')
            require(failed==cycles//10 and completed+failed==cycles,'batch failure accounting')
            return {'status':'PASS','requested':cycles,'completed':completed,'expectedFailures':failed,'jobs':jobs,
                    'resumeInvocationMs':distribution(times),'objectCount':audit['objectCount'],'objectBytes':audit['objectBytes'],
                    'sourceSha256':digest(original),'sourceUnchanged':True,'audit':audit,'scope':'CPU/wall; native Bun per item and prior receipt revalidation'}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('workload',choices=['nearest','batch'])
    p.add_argument('--receipt',type=Path,required=True);p.add_argument('--cycles',type=int,default=20)
    a=p.parse_args();require(1<=a.cycles<=(100 if a.workload=='nearest' else 1000),'cycle budget')
    path=outside(a.receipt);require(not path.exists() and not path.is_symlink(),'new receipt required')
    start=time.perf_counter()
    result=nearest(a.cycles) if a.workload=='nearest' else batch(a.cycles)
    from af009.package import identity
    r=publish_record(path,{'format':'foundry.trust-observatory.v1',**identity(),'workload':a.workload,
                          'elapsedSeconds':time.perf_counter()-start,'processPeakRssKiB':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                          'result':result,'nativeGPU':'NOT RUN'})
    print(json.dumps(r,indent=2))


if __name__=='__main__':main()
