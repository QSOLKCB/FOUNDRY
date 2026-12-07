# SPDX-License-Identifier: Apache-2.0
"""Bounded local search; selection is not approval. No public export action."""
import hashlib
import json
import os
import platform
import shutil
import struct
import subprocess
import tempfile
import time
from pathlib import Path

from af002.assets import admit, read_bounded, digest, decode_admitted
from af002.compare import canonical, compare, validate

ROOT = Path(__file__).resolve().parents[1]
MIB = 1024 * 1024
CAPS = dict(triangles=30000, vertices=1000000, dimension=2048, images=4,
            bytes=8*MIB, decodedBytes=64*MIB, textureBytes=89478486,
            materials=128, primitives=128, textures=32, bufferViewBytes=48*MIB)
FILES = ('af003/engine.py', 'scripts/optimisation.py', 'scripts/foundry_blender.py',
         'af002/assets.py', 'af002/compare.py', 'af002/geometry.py',
         'scripts/equivalence_admit.js', 'foundry/glb.js', 'requirements-af002.txt')
BENCH_CANDIDATE = 'cdb2310ab900c395093390e48da2b8a22f63b71364541a2c52edcf24ea9274a6'
BENCH = 'b574078b3f8aac4ef7ea25d1000b83ebcca504f137003415d0560e8901f7d8fc'
MAX_RECEIPT = 2*MIB


def sealed(record):
    record = dict(record)
    record['receiptSha256'] = digest(canonical(record))
    return record


def unseal(record):
    if type(record) is not dict:
        raise ValueError('receipt object required')
    body = dict(record)
    claim = body.pop('receiptSha256', None)
    if digest(canonical(body)) != claim:
        raise ValueError('receipt digest mismatch')
    return body


def read_json(path, limit=MAX_RECEIPT):
    def pairs(items):
        result = {}
        for k, v in items:
            if k in result:
                raise ValueError('duplicate JSON key')
            result[k] = v
        return result
    return json.loads(read_bounded(path, limit), object_pairs_hook=pairs)


def validate_plan(plan):
    if type(plan) is not dict or set(plan) != {'format','budget','targets','repeat','timeoutSeconds'} or plan['format'] != 'foundry.optimisation-plan.v1':
        raise ValueError('plan fields/version')
    budget = plan['budget']
    if type(budget) is not dict or set(budget) != set(CAPS):
        raise ValueError('budget fields')
    for k, cap in CAPS.items():
        low = 0 if k in ('images','textures','materials','decodedBytes','textureBytes') else 1
        if type(budget[k]) is not int or not low <= budget[k] <= cap:
            raise ValueError('budget '+k)
    targets = plan['targets']
    if type(targets) is not list or not 1 <= len(targets) <= 4:
        raise ValueError('target count')
    seen = set()
    for target in targets:
        if type(target) is not dict or set(target) != {'triangles','dimension'}:
            raise ValueError('target fields')
        for k in target:
            if type(target[k]) is not int or not 1 <= target[k] <= budget[k]:
                raise ValueError('target '+k)
        key = (target['triangles'], target['dimension'])
        if key in seen:
            raise ValueError('duplicate target')
        seen.add(key)
    if type(plan['repeat']) is not int or not 1 <= plan['repeat'] <= 2:
        raise ValueError('repeat budget')
    if type(plan['timeoutSeconds']) is not int or not 1 <= plan['timeoutSeconds'] <= 600:
        raise ValueError('timeout budget')
    return json.loads(canonical(plan))


def implementation():
    return {p: digest((ROOT/p).read_bytes()) for p in FILES}


def environment():
    return dict(python=platform.python_version(), platform=platform.platform())


def git_identity():
    result = {}
    for k, ref in [('gitHead','HEAD'),('gitTree','HEAD^{tree}')]:
        try:
            result[k] = subprocess.check_output(['git','rev-parse',ref], cwd=ROOT,
                       stderr=subprocess.DEVNULL, text=True, timeout=5).strip()
        except (OSError, subprocess.SubprocessError):
            result[k] = None
    return result


def inventory(data, report):
    if report['sha256'] != digest(data) or report['bytes'] != len(data):
        raise ValueError('admission identity mismatch')
    n = struct.unpack_from('<I',data,12)[0]
    g = json.loads(data[20:20+n])
    images = report['images']
    metrics = {k:report[k] for k in ('triangles','vertices','bytes','primitives','bufferViewBytes')}
    metrics.update(dimension=max((max(i['width'],i['height']) for i in images),default=0),
                   images=len(images), decodedBytes=report['rgbaBytes'],
                   textureBytes=report['estimatedTextureBytes'],
                   materials=len(g.get('materials',[])), textures=len(g.get('textures',[])))
    # Report changes without claiming topological correspondence of seams.
    layout = {'attributes':[sorted(p['attributes']) for m in g['meshes'] for p in m['primitives']],
              'materialAssignments':[p.get('material') for m in g['meshes'] for p in m['primitives']],
              'nodes':[ {k:n[k] for k in ('mesh','children','matrix','translation','rotation','scale') if k in n}
                        for n in g['nodes']]}
    return metrics, {k:digest(canonical(v)) for k,v in layout.items()}


def budget_issues(metrics, budget, report):
    issues = [k for k in CAPS if metrics[k]>budget[k]]
    if report['pixels']>16*MIB or report['texturePixels']>16*MIB:
        issues.append('preview pixel budget')
    return issues


def equivalence(a, ar, b, br, profile):
    if ar['triangles']+br['triangles']>1000000:
        raise ValueError('combined comparison triangle budget')
    result = compare(decode_admitted(a,ar),decode_admitted(b,br),profile)
    return sealed(result)


def numerical_pass(eq):
    body = unseal(eq)
    checks = body.get('checks',{})
    required = {'bounds','pivot','area','degeneracy','surfaceP95','surfaceMaximum','faceNormals',
                'authoredNormals','silhouette','material','texture','surfaceColor'}
    return (body.get('format')=='foundry.equivalence.v1' and body.get('numericalDisposition')=='PASS'
            and set(checks)==required and all(v.get('status')=='PASS' or
                (k in ('authoredNormals','texture') and v.get('status')=='NOT APPLICABLE' and v.get('reason'))
                for k,v in checks.items())
            and len(body.get('admission',[]))==2 and all(x.get('status')=='PASS' for x in body['admission']))


def new_directory(path):
    path = Path(path).absolute()
    if path.resolve().is_relative_to(ROOT):
        raise ValueError('output must be outside the repository')
    path.mkdir(mode=0o700, parents=False, exist_ok=False)
    return path


def publish(path, data):
    temp = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent,prefix='.af003-',delete=False) as f:
            temp = Path(f.name); f.write(data); f.flush(); os.fsync(f.fileno())
        os.link(temp,path)
    finally:
        if temp is not None:
            temp.unlink()


def blender_info():
    executable = shutil.which('blender')
    if not executable:
        raise ValueError('Blender CLI unavailable')
    executable = Path(executable).resolve()
    result = subprocess.run([str(executable),'--version'],check=True,capture_output=True,timeout=10)
    lines = result.stdout.decode(errors='replace').splitlines()
    if not lines or not lines[0].startswith('Blender '):
        raise ValueError('unexpected Blender version response')
    version = lines[0][:200]
    with executable.open('rb') as f:
        binary = hashlib.file_digest(f,'sha256').hexdigest()
    return executable, {'backend':'blender','version':version,'binarySha256':binary,
                        'workerSha256':digest((ROOT/'scripts/foundry_blender.py').read_bytes()),
                        'decimationMargin':.94,'factoryStartup':True,'autoexec':False}


def transform(executable, source, output, target, timeout):
    args = [str(executable),'--background','--factory-startup','--disable-autoexec',
            '--python-exit-code','1','--python',str(ROOT/'scripts/foundry_blender.py'),'--',
            str(source),str(output),str(target['triangles']),str(target['dimension'])]
    subprocess.run(args,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,
                   stderr=subprocess.DEVNULL,timeout=timeout,check=True)


def assess(a, ar, b, br, plan, profile):
    am, al = inventory(a,ar); bm, bl = inventory(b,br)
    issues = budget_issues(bm,plan['budget'],br)
    eq = equivalence(a,ar,b,br,profile)
    eligible = not issues and numerical_pass(eq)
    return {'candidateSha256':digest(b),'metrics':bm,'budgetIssues':issues,
            'layoutSha256':{'source':al,'candidate':bl},
            'layoutChanges':[k for k in al if al[k]!=bl[k]],
            'equivalence':eq,'eligible':bool(eligible),
            'limitations':['UV seam correspondence and complete material assignment correspondence are not certified',
                           'visual and intended-use review required']}


def assess_existing(source, candidate, receipt_path, plan, profile, *, revenant=False):
    plan=validate_plan(plan); profile=validate(profile)
    a,b=read_bounded(source),read_bounded(candidate)
    if revenant and (digest(a),digest(b))!=(BENCH,BENCH_CANDIDATE):
        raise ValueError('AF-BENCH-001 identity mismatch')
    if Path(receipt_path).resolve().is_relative_to(ROOT):
        raise ValueError('receipt must be outside repository')
    impl=implementation(); start=time.monotonic()
    result=assess(a,admit(a),b,admit(b),plan,profile)
    if digest(read_bounded(source))!=digest(a) or digest(read_bounded(candidate))!=digest(b) or implementation()!=impl:
        raise ValueError('identity changed during assessment')
    record=sealed({'format':'foundry.optimisation-assessment.v1','sourceSha256':digest(a),
                   'benchmark':'AF-BENCH-001' if revenant else None,
                   'candidateOrigin':'existing candidate; no new transformation',
                   'plan':plan,'implementation':impl,'environment':environment(),**git_identity(),
                   'elapsedSeconds':round(time.monotonic()-start,6),'assessment':result})
    publish(Path(receipt_path),canonical(record)+b'\n'); return record


def choose(rows):
    eligible = [r for r in rows if r.get('eligible') is True]
    return min(eligible,key=lambda r:(r['metrics']['triangles'],r['metrics']['bytes'],r['id']))['id'] if eligible else None


def sweep(source, output, plan, profile, *, revenant=False):
    plan=validate_plan(plan); profile=validate(profile)
    a=read_bounded(source); ar=admit(a); am,_=inventory(a,ar)
    if revenant and digest(a)!=BENCH:
        raise ValueError('AF-BENCH-001 source digest mismatch')
    exe, backend=blender_info(); impl=implementation()
    out=new_directory(output); (out/'pending').mkdir(); (out/'rejected').mkdir()
    rows=[]
    for i,target in enumerate(plan['targets']):
        for repeat in range(plan['repeat']):
            ident=f't{i+1:02d}-r{repeat+1:02d}'
            row={'id':ident,'target':target,'repeat':repeat+1,'eligible':False}
            start=time.monotonic()
            try:
                with tempfile.TemporaryDirectory(dir=out,prefix='.trial-') as folder:
                    snapshot=Path(folder)/'source.glb'; candidate=Path(folder)/'candidate.glb'
                    snapshot.write_bytes(a)
                    transform(exe,snapshot,candidate,target,plan['timeoutSeconds'])
                    if digest(read_bounded(snapshot))!=digest(a) or digest(read_bounded(source))!=digest(a):
                        raise RuntimeError('source changed during transformation')
                    b=read_bounded(candidate); br=admit(b)
                    row.update(assess(a,ar,b,br,plan,profile))
                    # A specific trial must meet its requested limits too.
                    for k in ('triangles','dimension'):
                        if row['metrics'][k]>target[k]:
                            row['budgetIssues'].append('target '+k); row['eligible']=False
                    group='pending' if row['eligible'] else 'rejected'
                    rel=f'{group}/{ident}.glb'
                    publish(out/rel,b); row['asset']=rel
            except (OSError,ValueError,RuntimeError,subprocess.SubprocessError) as e:
                row['eligible']=False; row['error']=type(e).__name__
                if isinstance(e,subprocess.TimeoutExpired): row['error']='timeout'
                if isinstance(e,subprocess.CalledProcessError): row['exitCode']=e.returncode
            row['elapsedSeconds']=round(time.monotonic()-start,6); rows.append(row)
    with exe.open('rb') as f:
        backend_unchanged = hashlib.file_digest(f,'sha256').hexdigest()==backend['binarySha256']
    if digest(read_bounded(source))!=digest(a) or implementation()!=impl or not backend_unchanged:
        raise RuntimeError('source or implementation changed; incomplete run, no receipt')
    repeats=[]
    for i in range(len(plan['targets'])):
        group=rows[i*plan['repeat']:(i+1)*plan['repeat']]
        hashes=[x.get('candidateSha256') for x in group if 'asset' in x]
        repeats.append({'target':group[0]['target'],'hashes':hashes,'status':
            'NOT RUN' if len(hashes)<2 else 'IDENTICAL' if len(set(hashes))==1 else 'VARIATION'})
    record=sealed({'format':'foundry.optimisation-sweep.v1','sourceSha256':digest(a),'sourceMetrics':am,
                   'benchmark':'AF-BENCH-001' if revenant else None,'plan':plan,'profile':profile,
                   'profileSha256':digest(canonical(profile)),'implementation':impl,'backend':backend,
                   'environment':environment(),**git_identity(),'trials':rows,'repeatability':repeats,
                   'selected':choose(rows),'disposition':'UNREVIEWED LOCAL ONLY'})
    publish(out/'sweep.json',canonical(record)+b'\n'); return record


def review_template(run, output):
    record=read_json(Path(run)/'sweep.json');body=unseal(record)
    if body.get('format')!='foundry.optimisation-sweep.v1' or body.get('selected') is None:
        raise ValueError('no selected trial')
    rows=[r for r in body['trials'] if r['id']==body['selected'] and r.get('eligible') is True]
    if len(rows)!=1: raise ValueError('ambiguous selected trial')
    row=rows[0]
    result={'format':'foundry.promotion-review.v1','sweepSha256':record['receiptSha256'],
            'sourceSha256':record['sourceSha256'],'candidateSha256':row['candidateSha256'],
            'equivalenceSha256':row['equivalence']['receiptSha256'],'profileSha256':record['profileSha256'],
            'reviewer':'','visual':{'status':'NOT RUN','evidence':''},
            'intendedUse':{'status':'NOT RUN','evidence':''},
            'redistribution':{'status':'NOT RUN','evidence':'','author':None,'source':None,'licence':None,'permissionEvidence':None},
            'scope':'local-only'}
    if Path(output).resolve().is_relative_to(ROOT): raise ValueError('review must be outside repository')
    publish(Path(output),canonical(result)+b'\n'); return result


def review_check(review, record, row):
    keys={'format','sweepSha256','sourceSha256','candidateSha256','equivalenceSha256','profileSha256',
          'reviewer','visual','intendedUse','redistribution','scope'}
    if type(review) is not dict or set(review)!=keys or review['format']!='foundry.promotion-review.v1':
        raise ValueError('review fields')
    expected={'sweepSha256':record['receiptSha256'],'sourceSha256':record['sourceSha256'],
              'candidateSha256':row['candidateSha256'],'equivalenceSha256':row['equivalence']['receiptSha256'],
              'profileSha256':record['profileSha256']}
    if any(review[k]!=v for k,v in expected.items()): raise ValueError('review identity mismatch')
    def substantive(s): return type(s) is str and 3<=len(s.strip())<=4096
    if not substantive(review['reviewer']) or review['scope'] not in ('local-only','redistribution'):
        raise ValueError('reviewer/scope')
    for key in ('visual','intendedUse','redistribution'):
        field=review[key]
        fields={'status','evidence'} if key!='redistribution' else {'status','evidence','author','source','licence','permissionEvidence'}
        if type(field) is not dict or set(field)!=fields or not substantive(field['evidence']):
            raise ValueError('review evidence '+key)
        if key!='redistribution' or review['scope']=='redistribution':
            if field['status']!='PASS': raise ValueError('review not approved '+key)
        elif field['status'] not in ('PASS','FAIL','NOT RUN'):
            raise ValueError('rights status')
    rights=review['redistribution']
    if review['scope']=='redistribution' and not all(substantive(rights[k]) for k in ('author','source','licence','permissionEvidence')):
        raise ValueError('missing redistribution evidence')
    return review


def promote(source, run, review_path, output):
    record=read_json(Path(run)/'sweep.json'); body=unseal(record)
    if body.get('format')!='foundry.optimisation-sweep.v1' or body['implementation']!=implementation():
        raise ValueError('sweep implementation mismatch')
    plan=validate_plan(body['plan']); profile=validate(body['profile'])
    if digest(canonical(profile))!=body['profileSha256'] or choose(body['trials'])!=body['selected'] or body['selected'] is None:
        raise ValueError('no valid selected trial')
    matches=[row for row in body['trials'] if row['id']==body['selected']]
    if len(matches)!=1: raise ValueError('ambiguous selected trial')
    row=matches[0]
    ident=row['id']
    if ident not in {f't{i+1:02d}-r{j+1:02d}' for i in range(len(plan['targets'])) for j in range(plan['repeat'])} or row['asset']!=f'pending/{ident}.glb':
        raise ValueError('invalid candidate path')
    ti,ri=int(ident[1:3])-1,int(ident[5:7])
    if row['target']!=plan['targets'][ti] or row['repeat']!=ri:
        raise ValueError('trial settings mismatch')
    if row['budgetIssues'] or not numerical_pass(row['equivalence']): raise ValueError('unqualified candidate')
    review=review_check(read_json(review_path,32768),record,row)
    a=read_bounded(source); b=read_bounded(Path(run)/row['asset'])
    if digest(a)!=body['sourceSha256'] or digest(b)!=row['candidateSha256']:
        raise ValueError('asset identity changed')
    ar,br=admit(a),admit(b); fresh=assess(a,ar,b,br,plan,profile)
    if not fresh['eligible'] or fresh['metrics']!=row['metrics'] or fresh['equivalence']!=row['equivalence']:
        raise ValueError('fresh equivalence or budget differs; new sweep and review required')
    if any(fresh['metrics'][k]>row['target'][k] for k in ('triangles','dimension')):
        raise ValueError('target budget failed')
    if digest(read_bounded(source))!=digest(a) or digest(read_bounded(Path(run)/row['asset']))!=digest(b) or implementation()!=body['implementation']:
        raise ValueError('identity changed during review')
    out=new_directory(output)
    receipt=sealed({'format':'foundry.promotion.v1','sweepSha256':record['receiptSha256'],
                    'sourceSha256':digest(a),'candidateSha256':digest(b),'review':review,
                    'freshEquivalence':fresh['equivalence'],'metrics':fresh['metrics'],
                    'implementation':body['implementation'],'disposition':review['scope']})
    publish(out/'asset.glb',b)
    try:
        publish(out/'promotion.json',canonical(receipt)+b'\n')
    except BaseException:
        (out/'asset.glb').unlink()
        raise
    return receipt
