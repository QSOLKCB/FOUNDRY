# SPDX-License-Identifier: Apache-2.0
"""Original-fixture release demonstration. The owner supplies actual review."""
import json
from pathlib import Path
import subprocess
import sys

from af008.store import canonical, digest, outside, publish_record, read, read_json, require, unseal
from af009.package import ROOT, identity, source_inventory
from .distribution import verify_bytes, unpack, MAX_ARCHIVE

ORIGINAL_GRID_SHA256='cb23b743016e5893f397ee923f815670fab7ae8808bf7a3d7699941d3f122314'


def file_sha(path, limit=48*1024*1024):
    return digest(read(path,limit))


def run(args, cwd=ROOT, timeout=300):
    result=subprocess.run(args,cwd=cwd,check=True,capture_output=True,timeout=timeout)
    require(len(result.stdout)<=4*1024*1024,'command receipt budget')
    return result.stdout


def prepare(output):
    from af003.engine import sweep, CAPS, numerical_pass, review_template, inventory
    from af002.assets import admit
    from scripts.smoke_optimisation import fixture, smoke_profile
    who=identity();out=outside(output);out.mkdir(mode=0o700,exist_ok=False)
    source=out/'source.glb';fixture(source,32)
    original=read(source);source_sha=digest(original)
    require(source_sha==ORIGINAL_GRID_SHA256,'original fixture identity changed')
    metrics,_=inventory(original,admit(original))
    plan={'format':'foundry.optimisation-plan.v1','budget':dict(CAPS),
          'targets':[{'triangles':512,'dimension':512}],'repeat':1,'timeoutSeconds':120}
    profile=smoke_profile()
    result=sweep(source,out/'sweep',plan,profile)
    require(result['selected'] is not None,'no eligible original fixture candidate; inspect sweep')
    row=next(x for x in result['trials'] if x['id']==result['selected'])
    candidate=out/'sweep'/row['asset']
    require(row['eligible'] and not row['budgetIssues'] and numerical_pass(row['equivalence'])
            and row['metrics']['triangles']<metrics['triangles'],'numerical/budget reduction')
    require(file_sha(source)==source_sha and file_sha(candidate)==row['candidateSha256'],'source/candidate identity')
    # Produce the actual comparison-laboratory bundle for the owner's visual review.
    (out/'profile.json').write_bytes(canonical(profile)+b'\n')
    run([sys.executable,str(ROOT/'scripts/equivalence.py'),str(source),str(candidate),
         '--profile',str(out/'profile.json'),'--laboratory','--receipt',str(out/'measurements.json')])
    review_template(out/'sweep',out/'asset-review.json')
    require(identity()==who,'source tree changed')
    return publish_record(out/'prepared.json',{'format':'foundry.release-prepared.v1',**who,
        'fixture':'original AF-003 indexed grid, side 32','sourceSha256':source_sha,'sourceMetrics':metrics,
        'candidateSha256':row['candidateSha256'],'candidateMetrics':row['metrics'],'selected':row['id'],
        'candidatePath':row['asset'],'sweepSha256':result['receiptSha256'],
        'equivalenceSha256':row['equivalence']['receiptSha256'],'profileSha256':result['profileSha256'],
        'measurementSha256':file_sha(out/'measurements.json'),'visualReview':'NOT RUN',
        'intendedUseReview':'NOT RUN','releaseApproval':'NOT RUN'})


def prepared(out, expected, who):
    from af003.engine import numerical_pass
    out=Path(out);rec=read_json(out/'prepared.json');b=unseal(rec)
    require(rec['receiptSha256']==expected and b['format']=='foundry.release-prepared.v1'
            and all(b[k]==v for k,v in who.items()),'prepared identity')
    require(b['sourceSha256']==ORIGINAL_GRID_SHA256 and b['selected']=='t01-r01','original release fixture/trial identity')
    sweep=read_json(out/'sweep'/'sweep.json');s=unseal(sweep)
    require(sweep['receiptSha256']==b['sweepSha256'] and s['selected']==b['selected'] and
            s['sourceSha256']==b['sourceSha256'] and s['sourceMetrics']==b['sourceMetrics']
            and s['profileSha256']==b['profileSha256'],'sweep linkage')
    rows=[x for x in s['trials'] if x['id']==b['selected']]
    require(len(rows)==1,'selected trial');row=rows[0]
    require(row['asset']=='pending/'+row['id']+'.glb'==b['candidatePath'] and row['eligible'] is True
            and not row['budgetIssues'] and numerical_pass(row['equivalence'])
            and row['candidateSha256']==b['candidateSha256'] and row['metrics']==b['candidateMetrics']
            and row['equivalence']['receiptSha256']==b['equivalenceSha256'],'selected trial linkage')
    require(file_sha(out/'source.glb')==b['sourceSha256'] and
            file_sha(out/'sweep'/b['candidatePath'])==b['candidateSha256'] and
            file_sha(out/'measurements.json')==b['measurementSha256'],'prepared payload identity')
    require(b['visualReview']==b['intendedUseReview']==b['releaseApproval']=='NOT RUN','prepared approval boundary')
    return rec,row


def finish(work, expected, archive, archive_sha, output):
    from af003.engine import promote
    who=identity();work=Path(work);prep,_=prepared(work,expected,who)
    m,payload=verify_bytes(read(archive,MAX_ARCHIVE),archive_sha)
    require(all(m[k]==v for k,v in who.items()),'archive is not current candidate')
    src=source_inventory()
    require(all(name in src['files'] and src['files'][name]['sha256']==digest(data) and src['files'][name]['bytes']==len(data) for name,data in payload.items()),'archive payload differs from exact tree')
    # The review template is never filled by automation. The existing
    # promotion engine rejects incomplete review and recomputes equivalence.
    review=read_json(work/'asset-review.json',32768)
    require(review.get('scope')=='local-only','demonstration is local-only')
    out=outside(output);out.mkdir(mode=0o700,exist_ok=False)
    promotion=promote(work/'source.glb',work/'sweep',work/'asset-review.json',out/'promoted')
    require(promotion['review']==review,'review changed during promotion')
    extracted=out/'distribution';unpack(archive,archive_sha,extracted)
    for name,data in payload.items():require(read(extracted/name,len(data))==data,'extracted archive identity')
    # Exercise the DISTRIBUTED tools rather than the checkout equivalents.
    require(not (extracted/'.git').exists(),'distribution must not depend on Git checkout')
    run([sys.executable,str(extracted/'scripts/verify_vendor.py')],cwd=extracted)
    ins=json.loads(run(['bun',str(extracted/'scripts/asset_foundry.js'),'inspect',
                        str((out/'promoted'/'asset.glb').absolute()),'standard'],cwd=extracted))
    require(ins['sha256']==prep['candidateSha256'] and not ins['budgetIssues'],'distributed CLI inspection')
    sdk=json.loads(run(['bun',str(extracted/'scripts/sdk_package.js'),'static',
        str((out/'promoted'/'asset.glb').absolute()),str((out/'sdk-package').absolute()),'original-grid',
        'promotion',str((out/'promoted'/'promotion.json').absolute())],cwd=extracted))
    pin=sdk['manifestSha256']
    run([sys.executable,str(extracted/'scripts/release_consume.py'),'--package',str((out/'sdk-package').absolute()),
        '--sha256',pin,'--receipt',str((out/'consumer.json').absolute())],cwd=extracted)
    consumer=read_json(out/'consumer.json');unseal(consumer)
    require(consumer['assetSha256']==prep['candidateSha256'] and consumer['manifestSha256']==pin,'distributed consumer identity')
    require(identity()==who and file_sha(work/'source.glb')==prep['sourceSha256'],'source changed')
    return publish_record(out/'lifecycle.json',{'format':'foundry.release-lifecycle.v1',**who,
        'preparedSha256':prep['receiptSha256'],'archiveSha256':archive_sha,
        'sourceSha256':prep['sourceSha256'],'candidateSha256':prep['candidateSha256'],
        'promotionSha256':promotion['receiptSha256'],'sdkManifestSha256':pin,
        'consumerSha256':consumer['receiptSha256'],'sourceUnchanged':True,
        'status':'PASS','scope':'original-fixture-local-only','releaseApproval':'NOT RUN'})


def verify_lifecycle(work, expected, out, lifecycle_sha, who, archive_sha):
    from af003.engine import numerical_pass, review_check
    prep,row=prepared(work,expected,who)
    out=Path(out);record=read_json(out/'lifecycle.json');b=unseal(record)
    require(record['receiptSha256']==lifecycle_sha and b['format']=='foundry.release-lifecycle.v1'
            and all(b[k]==v for k,v in who.items()) and b['preparedSha256']==expected
            and b['archiveSha256']==archive_sha and b['status']=='PASS' and b['scope']=='original-fixture-local-only'
            and b['releaseApproval']=='NOT RUN' and b['sourceUnchanged'] is True,'lifecycle identity/status')
    require(b['sourceSha256']==prep['sourceSha256'] and b['candidateSha256']==prep['candidateSha256'],'lifecycle pair')
    p=read_json(out/'promoted'/'promotion.json');unseal(p)
    s=read_json(Path(work)/'sweep'/'sweep.json')
    review_check(p['review'],s,row)
    require(p['receiptSha256']==b['promotionSha256'] and p['format']=='foundry.promotion.v1'
            and p['disposition']=='local-only' and p['review']['scope']=='local-only'
            and p['sourceSha256']==b['sourceSha256'] and p['candidateSha256']==b['candidateSha256']
            and p['sweepSha256']==prep['sweepSha256'] and p['freshEquivalence']==row['equivalence']
            and numerical_pass(p['freshEquivalence']) and p['metrics']==prep['candidateMetrics']
            and file_sha(out/'promoted'/'asset.glb')==b['candidateSha256'],'promotion identity/evidence')
    folder=out/'sdk-package';raw=read(folder/'manifest.json',1024*1024);m=json.loads(raw)
    require(digest(raw)==b['sdkManifestSha256'] and m['format']=='foundry.asset-package.v1'
            and m['sourceSha256']==b['candidateSha256'] and m['disposition']=='local-preview-only'
            and len(m['levels'])==1 and len(m['resources'])==2 and len(m['receipts'])==1,'SDK package linkage')
    resources={x['path']:x for x in m['resources']}
    require(set(resources)=={'level-0.glb','receipt-0.json'} and
            m['receipts'][0]['role']=='promotion' and m['receipts'][0]['path']=='receipt-0.json'
            and m['receipts'][0]['subjectSha256']==b['candidateSha256'],'SDK receipt linkage')
    for name,r in resources.items():
        data=read(folder/name);require(len(data)==r['bytes'] and digest(data)==r['sha256'],'SDK resource identity')
    require(file_sha(folder/'level-0.glb')==b['candidateSha256'] and
            read(folder/'receipt-0.json')==read(out/'promoted'/'promotion.json'),'SDK promoted bytes')
    c=read_json(out/'consumer.json');unseal(c)
    require(c['receiptSha256']==b['consumerSha256'] and c['format']=='foundry.release-consumer.v1'
            and c['status']=='PASS' and c['scope']=='promoted-local-fixture' and c['assetSha256']==b['candidateSha256']
            and c['manifestSha256']==b['sdkManifestSha256'] and c['errors']==c['external']==[]
            and c['triangles']==prep['candidateMetrics']['triangles'] and c['drawCalls']>0
            and c['pixelColors']>1 and c['graphicsError']==0 and c['simulationUnchanged'] is True
            and c['disposed']=={'geometries':0,'textures':0},'consumer evidence')
    return record
