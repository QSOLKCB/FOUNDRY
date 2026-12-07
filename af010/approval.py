# SPDX-License-Identifier: Apache-2.0
"""Explicit local maintainer release disposition; never creates a tag or release."""
from pathlib import Path
from af008.store import canonical, digest, ident, outside, publish, publish_record, read, read_json, require, unseal
from af009.package import identity, source_inventory
from .distribution import verify_bytes, MAX_ARCHIVE, VERSION

GATES=('technical','visual','intendedUse','provenance','reproducibility','resources','security','distribution')
TAG='v'+VERSION


def dossier(work, trust_sha, archive_sha, prepared_sha, lifecycle_sha):
    from af009.evidence import verify_evidence, FULL
    from .lifecycle import verify_lifecycle
    work=Path(work);who=identity()
    trust=verify_evidence(work/'trust',ident(trust_sha))
    require(trust['head']==who['head'] and trust['tree']==who['tree'] and trust['status']=='PASS'
            and trust['mode']=='full' and trust['cycles']==1000 and
            [x['name'] for x in trust['gates']]==list(FULL) and all(x['status']=='PASS' for x in trust['gates']),'full exact-head 1000-cycle trust required')
    src=unseal(read_json(work/'trust'/'source-inventory.json'))
    require(src==source_inventory(),'trust source inventory differs from current tree')
    m,payload=verify_bytes(read(work/'foundry-1.0.0.zip',MAX_ARCHIVE),archive_sha)
    require(all(m[k]==v for k,v in who.items()),'distribution exact identity')
    for name,data in payload.items():
        require(name in src['files'] and src['files'][name]['sha256']==digest(data)
                and src['files'][name]['bytes']==len(data),'distribution source linkage')
    life=verify_lifecycle(work/'prepared',ident(prepared_sha),work/'completed',ident(lifecycle_sha),who,archive_sha)
    # All distributed code was exercised from this verified archive; ensure
    # the retained extracted source is still exactly the same payload.
    for name,data in payload.items():
        require(read(work/'completed'/'distribution'/name,len(data))==data,'consumed distribution changed')
    require(read(work/'completed'/'distribution'/'distribution.json')==canonical(m)+b'\n','consumed distribution manifest changed')
    return {'format':'foundry.release-dossier.v1','version':VERSION,'tag':TAG,**who,
            'trustSha256':trust_sha,'publicManifestSha256':trust['package']['manifestSha256'],
            'archiveSha256':archive_sha,'distributionManifestSha256':m['receiptSha256'],
            'preparedSha256':prepared_sha,'lifecycleSha256':lifecycle_sha,
            'sourceSha256':life['sourceSha256'],'candidateSha256':life['candidateSha256'],
            'promotionSha256':life['promotionSha256'],'sdkManifestSha256':life['sdkManifestSha256'],
            'scope':'standalone-toolkit-and-original-fixture-local-demo',
            'nativeGpuTiming':'NOT RUN','downstreamIntegration':'REFERENCE ONLY',
            'privateBenchmark':'NOT RUN'}


def template(body):
    return {'format':'foundry.release-review.v1','dossier':body,'reviewer':'',
            'gates':{name:{'status':'NOT RUN','evidence':''} for name in GATES},
            'decision':'NOT RUN'}


def validate_review(review, body):
    require(type(review) is dict and set(review)=={'format','dossier','reviewer','gates','decision'}
            and review['format']=='foundry.release-review.v1' and review['dossier']==body,'release review identity')
    def text(x):
        return type(x) is str and 3<=len(x.strip())<=4096
    require(text(review['reviewer']) and review['decision']=='APPROVE EXACT TAG AND RELEASE','explicit maintainer decision required')
    gates=review['gates']
    require(type(gates) is dict and set(gates)==set(GATES),'release review gate inventory')
    for name in GATES:
        row=gates[name]
        require(type(row) is dict and set(row)=={'status','evidence'} and row['status']=='PASS' and text(row['evidence']),'maintainer review incomplete: '+name)
    return review


def write_template(work, body):
    p=outside(Path(work)/'release-review.json')
    publish(p,canonical(template(body))+b'\n')
    return {'review':'release-review.json','status':'NOT RUN','dossier':body}


def approve(work, body):
    work=Path(work);review=read_json(work/'release-review.json',128*1024)
    validate_review(review,body)
    require(identity()=={k:body[k] for k in ('head','tree')},'release identity changed')
    return publish_record(outside(work/'release-approval.json'),{
        'format':'foundry.release-approval.v1','dossier':body,'review':review,
        'reviewSha256':digest(canonical(review)),'disposition':'MAINTAINER APPROVED EXACT TAG AND RELEASE',
        'publication':'NOT PERFORMED','authentication':'local maintainer declaration; not a digital signature'})
