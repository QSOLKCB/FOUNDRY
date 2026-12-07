# SPDX-License-Identifier: Apache-2.0
"""Versioned numerical profile and comparison receipt; never promotes assets."""
import hashlib
import json
import platform
import sys
import numpy as np
import numba
import PIL
import llvmlite
from .geometry import BVH, surface, sample, stats, silhouettes, AREA_EPS
from .assets import appearance, sample_color, texture_metric

ALGORITHM = 'foundry.af002.bvh.v1'
VIEWS = [[i,0] for i in range(0,360,45)]+[[45,30],[135,30],[225,-20],[315,-20]]
LIMITS = {'surfaceP95M':.001, 'surfaceMaximumM':.005, 'boundsM':.005,
          'pivotM':.005, 'areaRelative':.01, 'degenerateFraction':.001,
          'faceNormalP95Deg':20., 'authoredNormalP95Deg':20., 'silhouetteMinIoU':.98,
          'textureMae':.02, 'surfaceColorMae':.03}
DEFAULT = {'format':'foundry.equivalence-profile.v1','frame':{'mode':'native','targetHeightM':None},
           'seed':19017,'samples':8192,'resolution':512,'views':VIEWS,'thresholds':LIMITS,
           'envelopes':[]}


def canonical(value):
    # Python JSON v1: UTF-8, sorted keys, compact separators, finite floats.
    # Not RFC 8785 and not promised byte-identical across Python versions.
    return json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode('utf-8')


def finite(v, lo, hi):
    return type(v) in (int,float) and np.isfinite(v) and lo<=v<=hi


def validate(profile):
    if type(profile)!=dict or set(profile)!=set(DEFAULT) or profile['format']!=DEFAULT['format']:
        raise ValueError('profile fields/version')
    frame=profile['frame']
    if type(frame)!=dict or set(frame)!={'mode','targetHeightM'} or frame['mode'] not in ('native','source-height'):
        raise ValueError('frame')
    if (frame['mode']=='native' and frame['targetHeightM'] is not None) or (frame['mode']=='source-height' and not finite(frame['targetHeightM'],.01,100)):
        raise ValueError('frame target')
    for k,lo,hi in [('seed',0,2**32-2),('samples',1,100000),('resolution',32,1024)]:
        if type(profile[k])!=int or not lo<=profile[k]<=hi:
            raise ValueError(k+' budget')
    views=profile['views']
    if type(views)!=list or not 1<=len(views)<=12 or any(type(v)!=list or len(v)!=2 or not finite(v[0],-360,360) or not finite(v[1],-90,90) for v in views):
        raise ValueError('view budget')
    thresholds=profile['thresholds']
    if type(thresholds)!=dict or set(thresholds)!=set(LIMITS):
        raise ValueError('threshold fields')
    for k,v in thresholds.items():
        upper=1 if k in ('areaRelative','degenerateFraction','silhouetteMinIoU','textureMae','surfaceColorMae') else 180 if 'Deg' in k else 100
        if not finite(v,0,upper):
            raise ValueError('threshold '+k)
    env=profile['envelopes']
    if type(env)!=list or len(env)>16:
        raise ValueError('envelope budget')
    names=set()
    for e in env:
        if type(e)!=dict or set(e)!={'name','min','max','yRegion'} or type(e['name'])!=str or not 1<=len(e['name'])<=64 or e['name'] in names:
            raise ValueError('envelope fields')
        names.add(e['name'])
        for k,n in [('min',3),('max',3),('yRegion',2)]:
            if type(e[k])!=list or len(e[k])!=n or not all(finite(x,-1e7,1e7) for x in e[k]):
                raise ValueError('envelope bounds')
        if any(a>b for a,b in zip(e['min'],e['max'])) or e['yRegion'][0]>e['yRegion'][1]:
            raise ValueError('reversed envelope')
    return json.loads(canonical(profile))


def interpolated(array, ids, bary):
    return np.einsum('ij,ijk->ik',bary,array[ids])


def angles(a,b):
    la=np.linalg.norm(a,axis=1); lb=np.linalg.norm(b,axis=1)
    if np.any(la<1e-12) or np.any(lb<1e-12):
        raise ValueError('zero interpolated normal')
    return np.degrees(np.arccos(np.clip(np.sum(a*b,axis=1)/(la*lb),-1,1)))


def envelope_metrics(points, definitions):
    rows=[]
    for e in definitions:
        region=(points[:,1]>=e['yRegion'][0])&(points[:,1]<=e['yRegion'][1]); n=int(region.sum())
        inside=np.all((points>=e['min'])&(points<=e['max']),axis=1)&region
        rows.append({'name':e['name'],'samplesInRegion':n,'inside':int(inside.sum()),
                     'coverage':float(inside.sum()/n) if n else None,'status':'MEASURED' if n else 'NOT RUN'})
    return rows


def compare(source,candidate,profile,observe=None):
    profile=validate(profile); thresholds=profile['thresholds']; checks={}
    def check(name,value,limit,lower=False):
        checks[name]={'value':value,'threshold':limit,'operator':'>=' if lower else '<=',
                      'status':('NOT RUN' if value is None else 'PASS' if (value>=limit if lower else value<=limit) else 'FAIL')}
    def unavailable(name,reason,na=False):
        checks[name]={'status':'NOT APPLICABLE' if na else 'NOT RUN','reason':reason}
    a,b=source['triangles'],candidate['triangles']; amin=a.min(axis=(0,1)); amax=a.max(axis=(0,1))
    scale=1.; offset=np.zeros(3)
    if profile['frame']['mode']=='source-height':
        height=amax[1]-amin[1]
        if height<1e-6:
            raise ValueError('source height degenerate')
        scale=profile['frame']['targetHeightM']/height
        offset=-np.array([(amin[0]+amax[0])/2,amin[1],(amin[2]+amax[2])/2])*scale
    a=a*scale+offset;b=b*scale+offset
    if not np.isfinite(a).all() or not np.isfinite(b).all() or max(np.max(np.abs(a)),np.max(np.abs(b)))>1e7:
        raise ValueError('common frame coordinate bound')
    aa,an,av=surface(a);ba,bn,bv=surface(b)
    bounds=[]
    for t in (a,b):
        lo=t.min(axis=(0,1));hi=t.max(axis=(0,1));bounds.append({'min':lo.tolist(),'max':hi.tolist(),'dimensions':(hi-lo).tolist()})
    bound_delta=max(float(np.max(np.abs(np.array(bounds[0][k])-bounds[1][k]))) for k in ('min','max','dimensions'))
    check('bounds',bound_delta,thresholds['boundsM'])
    piv_a=source['pivots']*scale+offset;piv_b=candidate['pivots']*scale+offset
    # A unique mesh-node pivot is unambiguous; do not infer instance correspondence.
    if len(piv_a)==len(piv_b)==1:
        check('pivot',float(np.linalg.norm(piv_a[0]-piv_b[0])),thresholds['pivotM'])
    else:
        unavailable('pivot','multiple mesh-node pivots require explicit correspondence')
    area_delta=abs(float(ba.sum()/aa.sum()-1));check('area',area_delta,thresholds['areaRelative'])
    check('degeneracy',float((~bv).mean()),thresholds['degenerateFraction'])
    sa,ia,wa=sample(a,aa,av,profile['samples'],profile['seed'])
    sb,ib,wb=sample(b,ba,bv,profile['samples'],profile['seed']+1)
    at,bt=BVH(a,av),BVH(b,bv)
    ab,ab_ids,ab_w,ab_work=bt.query(sa);bb,ba_ids,ba_w,ba_work=at.query(sb)
    if observe is not None:
        observe.samples(sa,ab,sb,bb)
    directions=[]
    for label,d,n1,n2,work in [('sourceToCandidate',ab,an[ia],bn[ab_ids],ab_work),('candidateToSource',bb,bn[ib],an[ba_ids],ba_work)]:
        row={'direction':label,'distanceM':stats(d),'faceNormalDegrees':stats(angles(n1,n2)), 'work':int(work)}
        directions.append(row)
    check('surfaceP95',max(x['distanceM']['p95'] for x in directions),thresholds['surfaceP95M'])
    check('surfaceMaximum',max(x['distanceM']['maximum'] for x in directions),thresholds['surfaceMaximumM'])
    check('faceNormals',max(x['faceNormalDegrees']['p95'] for x in directions),thresholds['faceNormalP95Deg'])
    na,nb=source['normals'],candidate['normals']
    if np.isfinite(na).all() and np.isfinite(nb).all():
        directions[0]['authoredNormalDegrees']=stats(angles(interpolated(na,ia,wa),interpolated(nb,ab_ids,ab_w)))
        directions[1]['authoredNormalDegrees']=stats(angles(interpolated(nb,ib,wb),interpolated(na,ba_ids,ba_w)))
        check('authoredNormals',max(x['authoredNormalDegrees']['p95'] for x in directions),thresholds['authoredNormalP95Deg'])
    else:
        unavailable('authoredNormals','both assets lack authored normals' if np.isnan(na).all() and np.isnan(nb).all() else 'one or both assets lack complete authored normals',np.isnan(na).all() and np.isnan(nb).all())
    sil=silhouettes(a,b,av,bv,profile['views'],profile['resolution'],
                    observe.masks if observe is not None else None)
    check('silhouette',min(x['iou'] for x in sil) if all(x['iou'] is not None for x in sil) else None,thresholds['silhouetteMinIoU'],True)
    app_a,err_a=appearance(source); app_b,err_b=appearance(candidate); tex=None
    if err_a or err_b:
        for name in ('material','texture','surfaceColor'):
            unavailable(name,'; '.join(x for x in (err_a,err_b) if x))
    else:
        check('material',0 if app_a['material']==app_b['material'] else 1,0)
        tex=texture_metric(app_a,app_b)
        if tex is not None:
            check('texture',tex['mae'],thresholds['textureMae'])
        elif app_a['image'] is None and app_b['image'] is None:
            unavailable('texture','neither asset has a base colour texture',True)
        else:
            unavailable('texture','one asset lacks a base colour texture')
        for row,first,second,asset1,asset2,i1,w1,i2,w2 in [(directions[0],app_a,app_b,source,candidate,ia,wa,ab_ids,ab_w),(directions[1],app_b,app_a,candidate,source,ib,wb,ba_ids,ba_w)]:
            c1=sample_color(first,interpolated(asset1['uv'],i1,w1));c2=sample_color(second,interpolated(asset2['uv'],i2,w2))
            row['surfaceColorLinearRGB']=stats(np.mean(np.abs(c1-c2),axis=1))
        check('surfaceColor',max(x['surfaceColorLinearRGB']['mean'] for x in directions),thresholds['surfaceColorMae'])
    result='FAIL' if any(x['status']=='FAIL' for x in checks.values()) else 'NOT RUN' if any(x['status']=='NOT RUN' for x in checks.values()) else 'PASS'
    return {'format':'foundry.equivalence.v1','algorithm':ALGORITHM,'profile':profile,'profileSha256':hashlib.sha256(canonical(profile)).hexdigest(),
            'source':source['identity'],'candidate':candidate['identity'],
            'admission':[{'status':'PASS' if asset['admission'].get('admissionRuntime') else 'NOT RUN',
                          'runtime':asset['admission'].get('admissionRuntime'),
                          'bufferViewBytes':asset['admission'].get('bufferViewBytes')} for asset in (source,candidate)],
            'environment':{'python':platform.python_version(),'numpy':np.__version__,'numba':numba.__version__,'llvmlite':llvmlite.__version__,'pillow':PIL.__version__,'platform':platform.platform()},
            'commonFrame':{'scale':scale,'offsetM':offset.tolist(),'units':'metres','axes':'glTF right-handed Y-up','bounds':'referenced triangle vertices'},
            'bounds':bounds,'pivotsM':[piv_a.tolist(),piv_b.tolist()],'areaM2':[float(aa.sum()),float(ba.sum())],
            'degenerateFaces':[int((~av).sum()),int((~bv).sum())],'degenerateAreaThresholdM2':AREA_EPS,
            'directions':directions,'silhouettes':sil,'texture':tex,'advisoryEnvelopes':[envelope_metrics(sa,profile['envelopes']),envelope_metrics(sb,profile['envelopes'])],
            'checks':checks,'numericalDisposition':result,'visualReview':'NOT RUN','intendedUseReview':'NOT RUN','redistributionReview':'NOT RUN',
            'disposition':'LOCAL ONLY — numerical comparison is not asset qualification or promotion',
            'limitations':['sampled distances are not certified Hausdorff bounds','opaque geometric silhouettes ignore material, alpha and lighting','base colour only; no rendered shading claim','sampled regional coverage is advisory, not collision qualification']}
