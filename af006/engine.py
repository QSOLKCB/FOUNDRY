# SPDX-License-Identifier: Apache-2.0
"""Static LOD families. Every reduced level must pass fresh pair comparisons."""
import hashlib
import math
import json
from pathlib import Path
import subprocess
import tempfile
import time

from af003 import engine as e
from af002.assets import admit, read_bounded, digest, decode_admitted
from af002.compare import canonical, validate

ROOT = e.ROOT
MAX_MANIFEST = 2 * e.MIB
METRIC_KEYS = tuple(e.CAPS)
FILES = e.FILES + ('af006/engine.py', 'scripts/lod.py', 'foundry/lod-policy.js')
DEFAULT = {
    'format': 'foundry.lod-plan.v1',
    'levels': [
        {'budget': dict(e.CAPS), 'enterM': 5., 'exitM': 4.},
        {'budget': {**e.CAPS, 'triangles': 15000, 'dimension': 1024}, 'enterM': 12., 'exitM': 10.},
    ],
    'timeoutSeconds': 120,
    'maxSurfaceErrorM': .005,
    'minDwellFrames': 4,
}


def number(value, low, high):
    return type(value) in (int, float) and math.isfinite(value) and low <= value <= high


def validate_plan(plan):
    if type(plan) is not dict or set(plan) != set(DEFAULT) or plan['format'] != DEFAULT['format']:
        raise ValueError('LOD plan fields/version')
    levels = plan['levels']
    if type(levels) is not list or not 1 <= len(levels) <= 4:
        raise ValueError('LOD level count')
    if type(plan['minDwellFrames']) is not int or not 1 <= plan['minDwellFrames'] <= 120:
        raise ValueError('dwell frame budget')
    if not number(plan['maxSurfaceErrorM'], 0, 100):
        raise ValueError('LOD error tolerance')
    previous = None
    for level in levels:
        if type(level) is not dict or set(level) != {'budget', 'enterM', 'exitM'}:
            raise ValueError('LOD level fields')
        budget = level['budget']
        if type(budget) is not dict:
            raise ValueError('LOD budget fields')
        e.validate_plan({'format':'foundry.optimisation-plan.v1', 'budget':budget,
                         'targets':[{'triangles':budget.get('triangles'), 'dimension':budget.get('dimension')}],
                         'repeat':1, 'timeoutSeconds':plan['timeoutSeconds']})
        enter, exit_ = level['enterM'], level['exitM']
        if not number(exit_, .001, 1e6) or not number(enter, .001, 1e6) or not exit_ < enter:
            raise ValueError('LOD hysteresis band')
        if previous and (exit_ <= previous['enterM'] or budget['triangles'] >= previous['budget']['triangles']
                         or any(budget[k] > previous['budget'][k] for k in METRIC_KEYS)):
            raise ValueError('LOD budget or distance ordering')
        previous = level
    return json.loads(canonical(plan))


def implementation():
    return {p: digest((ROOT/p).read_bytes()) for p in FILES}


def preview_issues(report):
    return ['preview pixels'] if report['pixels'] > 16*e.MIB or report['texturePixels'] > 16*e.MIB else []


def pair(a, ar, b, br, profile):
    # AF-002 preserves the exact common native frame in every pair.
    eq = e.equivalence(a, ar, b, br, profile)
    _, al = e.inventory(a, ar)
    _, bl = e.inventory(b, br)
    return {'equivalence': eq, 'layoutChanges': [k for k in al if al[k] != bl[k]],
            'layoutSha256': {'source': al, 'candidate': bl}}


def error_of(result):
    return result['equivalence']['checks']['surfaceMaximum']['value']


def evaluate(source, output, plan, profile, candidates=None):
    """Generate from immutable original or assess explicitly ordered existing GLBs.
    A rejected run retains evidence but never publishes a preview manifest.
    """
    plan, profile = validate_plan(plan), validate(profile)
    if profile['frame']['mode'] != 'native':
        raise ValueError('LOD requires native common frame; no independent normalization')
    if candidates is not None and len(candidates) != len(plan['levels']):
        raise ValueError('candidate count must match plan')
    source = Path(source)
    a = read_bounded(source); ar = admit(a)
    am, _ = e.inventory(a, ar)
    if preview_issues(ar):
        raise ValueError('LOD0 exceeds individual preview pixel limit')
    # Do not compare a large original to itself: that could exceed the
    # pair triangle cap even when every original/reduced pair is admissible.
    decoded = decode_admitted(a,ar)
    lo,hi = decoded['triangles'].min(axis=(0,1)),decoded['triangles'].max(axis=(0,1))
    source_bounds = {'min':lo.tolist(),'max':hi.tolist(),'dimensions':(hi-lo).tolist()}
    if not all(number(x,-1e7,1e7) for x in (*source_bounds['min'],*source_bounds['max'])) or max(source_bounds['dimensions'])<1e-6:
        raise ValueError('LOD source bounds outside preview domain')
    del decoded
    impl = implementation()
    exe, backend = e.blender_info() if candidates is None else (None, {'backend':'existing local candidates'})
    out = e.new_directory(output)
    rows = [{'index':0,'sha256':digest(a),'metrics':am,'asset':'level-0.glb',
             'sampledErrorM':0.,'adjacentSampledErrorM':0.,'enterM':None,'exitM':None}]
    e.publish(out/'level-0.glb', a)
    previous, pr, pm = a, ar, am
    failures = []
    for i, level in enumerate(plan['levels'], 1):
        start = time.monotonic()
        row = {'index':i,'budget':level['budget'],'enterM':level['enterM'],'exitM':level['exitM']}
        try:
            if candidates is None:
                with tempfile.TemporaryDirectory(dir=out,prefix='.lod-') as tmp:
                    snapshot, target = Path(tmp)/'source.glb', Path(tmp)/'candidate.glb'
                    snapshot.write_bytes(a)
                    e.transform(exe,snapshot,target,{k:level['budget'][k] for k in ('triangles','dimension')},plan['timeoutSeconds'])
                    if digest(read_bounded(snapshot)) != digest(a):
                        raise ValueError('source snapshot mutated')
                    b = read_bounded(target)
            else:
                b = read_bounded(candidates[i-1])
            br = admit(b); bm, _ = e.inventory(b,br)
            issues = e.budget_issues(bm,level['budget'],br)
            if bm['triangles'] >= pm['triangles']:
                issues.append('strict triangle reduction')
            issues.extend('nonmonotonic '+k for k in METRIC_KEYS if bm[k]>pm[k])
            if digest(b) in {x.get('sha256') for x in rows}:
                issues.append('duplicate asset identity')
            original = pair(a,ar,b,br,profile)
            adjacent = original if i==1 else pair(previous,pr,b,br,profile)
            errors = [error_of(original),error_of(adjacent)]
            if any(x is None or x>plan['maxSurfaceErrorM'] for x in errors):
                issues.append('LOD surface error tolerance')
            eligible = not issues and all(e.numerical_pass(x['equivalence']) for x in (original,adjacent))
            row.update(sha256=digest(b),metrics=bm,original=original,adjacent=adjacent,
                       budgetIssues=issues,eligible=eligible,sampledErrorM=errors[0],adjacentSampledErrorM=errors[1])
            path = f'level-{i}.glb' if eligible else f'rejected-{i}.glb'
            e.publish(out/path,b); row['asset']=path
            if candidates is not None and digest(read_bounded(candidates[i-1]))!=digest(b):
                raise ValueError('candidate changed during assessment')
            if not eligible: failures.append(i)
            previous,pr,pm=b,br,bm
        except (OSError,ValueError,RuntimeError,subprocess.SubprocessError) as error:
            row.update(eligible=False,error=type(error).__name__)
            failures.append(i)
            rows.append(row)
            break # no fabricated adjacency after missing level
        row['elapsedSeconds']=round(time.monotonic()-start,6)
        rows.append(row)
    if digest(read_bounded(source)) != digest(a) or implementation()!=impl:
        raise RuntimeError('source or implementation changed; incomplete run')
    if exe is not None:
        with exe.open('rb') as f:
            if hashlib.file_digest(f,'sha256').hexdigest()!=backend['binarySha256']:
                raise RuntimeError('Blender binary changed')
    passed = not failures and len(rows)==len(plan['levels'])+1
    report = e.sealed({'format':'foundry.lod-assessment.v1','sourceSha256':digest(a),'plan':plan,
        'profile':profile,'profileSha256':digest(canonical(profile)),'sourceBounds':source_bounds,
        'levels':rows,'failedLevels':failures,'numericalDisposition':'PASS' if passed else 'FAIL',
        'implementation':impl,'backend':backend,'environment':e.environment(),**e.git_identity(),
        'visualReview':'NOT RUN','intendedUseReview':'NOT RUN','redistributionReview':'NOT RUN','disposition':'LOCAL ONLY'})
    e.publish(out/'assessment.json',canonical(report)+b'\n')
    if passed:
        levels=[{k:row[k] for k in ('index','sha256','metrics','asset','sampledErrorM','adjacentSampledErrorM','enterM','exitM')} for row in rows]
        for i in range(1,len(levels)):
            levels[i]['originalReceiptSha256']=rows[i]['original']['equivalence']['receiptSha256']
            levels[i]['adjacentReceiptSha256']=rows[i]['adjacent']['equivalence']['receiptSha256']
        manifest={'format':'foundry.lod-family.v1','sourceSha256':digest(a),
            'assessmentSha256':report['receiptSha256'],'profileSha256':report['profileSha256'],
            'levels':levels,'sourceBounds':source_bounds,
            'selection':{'maxSurfaceErrorM':plan['maxSurfaceErrorM'],'minDwellFrames':plan['minDwellFrames']},
            'residency':'single','texturePolicy':'independent embedded textures; no shared GPU ownership',
            'disposition':'local-preview-only'}
        payload=canonical(manifest).decode('utf-8')
        raw=canonical({'format':'foundry.lod-manifest.v1','payload':payload,'payloadSha256':digest(payload.encode())})+b'\n'
        if len(raw)>MAX_MANIFEST: raise ValueError('manifest budget')
        e.publish(out/'manifest.json',raw)
    return report
