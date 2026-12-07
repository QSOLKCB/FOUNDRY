# SPDX-License-Identifier: Apache-2.0
"""Append-only catalogue and restartable, single-worker project jobs."""
import json
from pathlib import Path
import re
import subprocess
import tempfile

from . import worker
from .store import (ROOT, MIB, MAX_ASSET, MAX_RECORD, MAX_ITEMS, MAX_CAPTURE,
                    Store, require, digest, canonical, decode, seal, unseal,
                    ident, slug, read, read_json, publish, publish_record, outside)

CATEGORIES = ('prop','machinery','enemy','elite','landmark','other')
LICENCE = ('UNKNOWN','DECLARED','RESTRICTED')
ROLES = ('source','derived','rejected','promoted-record')
METRICS = ('triangles','vertices','dimension','images','bytes','decodedBytes',
           'textureBytes','materials','primitives','textures','bufferViewBytes')
CAPS = dict(zip(METRICS,(30000,1000000,2048,4,8*MIB,64*MIB,89478486,128,128,32,48*MIB)))
IMPLEMENTATION = ('af008/store.py','af008/catalogue.py','af008/worker.py',
                  'scripts/catalogue.py','scripts/catalogue_inspect.js',
                  'foundry/glb.js','foundry/rig-format.js','af003/engine.py',
                  'scripts/optimisation.py','scripts/foundry_blender.py',
                  'af002/assets.py','af002/compare.py','af002/geometry.py',
                  'scripts/equivalence_admit.js','requirements-af002.txt')
ID = re.compile(r'([a-z0-9][a-z0-9_-]{0,63}):([0-9]{3}):([0-9]{2})\Z')


def fields(x, keys):
    return type(x) is dict and set(x) == set(keys)


def string(x, limit=512):
    return type(x) is str and 0 < len(x) <= limit and not any(ord(c)<32 or ord(c)==127 for c in x)


def implementation():
    return {p:digest((ROOT/p).read_bytes()) for p in IMPLEMENTATION}


def default_project():
    plan = read_json(ROOT/'profiles/optimisation-default.json', 16384)
    # One target, one repeat by default. User may choose up to four trials.
    plan['targets'] = plan['targets'][:1]
    plan['repeat'] = 1
    plan['timeoutSeconds'] = 120
    return {'format':'foundry.catalogue-project.v1','itemTimeoutSeconds':300,
            'optimisation':plan,'equivalence':read_json(ROOT/'profiles/equivalence-default.json',16384)}


def validate_project(p, numerical=False):
    require(fields(p,('format','itemTimeoutSeconds','optimisation','equivalence')) and p['format']=='foundry.catalogue-project.v1','project schema')
    require(type(p['itemTimeoutSeconds']) is int and 1<=p['itemTimeoutSeconds']<=1800,'item timeout')
    plan = p['optimisation']
    require(fields(plan,('format','budget','targets','repeat','timeoutSeconds')) and plan['format']=='foundry.optimisation-plan.v1','optimisation plan')
    budget=plan['budget']
    require(fields(budget,CAPS) and all(type(v) is int and (0 if k in ('images','textures','materials','decodedBytes','textureBytes') else 1)<=v<=CAPS[k] for k,v in budget.items()),'project budget')
    require(type(plan['targets']) is list and 1<=len(plan['targets'])<=4 and type(plan['repeat']) is int and 1<=plan['repeat']<=2 and len(plan['targets'])*plan['repeat']<=4,'trial budget')
    require(type(plan['timeoutSeconds']) is int and 1<=plan['timeoutSeconds']<=600,'transform timeout')
    require(all(fields(t,('triangles','dimension')) and all(type(t[k]) is int and 1<=t[k]<=budget[k] for k in t) for t in plan['targets']),'target budget')
    require(len({(t['triangles'],t['dimension']) for t in plan['targets']})==len(plan['targets']),'duplicate target')
    require(type(p['equivalence']) is dict and p['equivalence'].get('format')=='foundry.equivalence-profile.v1','equivalence profile')
    if numerical:
        # Use the existing authoritative validators for numerical operations.
        from af003.engine import validate_plan
        from af002.compare import validate
        validate_plan(plan); validate(p['equivalence'])
    raw=canonical(p);require(len(raw)<=32768,'project profile size')
    return decode(raw)


def validate_task(t):
    base=('operation','kind','source','category','origin','author','licence','licenceStatus')
    op=t.get('operation') if type(t) is dict else None
    extra=() if op in ('inspect','optimise') else ('candidate',) if op=='compare' else ('candidate','promotionReceipt')
    require(op in ('inspect','compare','optimise','register-promotion') and fields(t,base+extra),'task fields/operation')
    require(t['kind'] in ('static','rigged') and (op=='inspect' or t['kind']=='static'),'static numerical tasks only')
    require(t['category'] in CATEGORIES and string(t['origin']) and t['licenceStatus'] in LICENCE,'provenance/category')
    for key in ('author','licence'):
        require(t[key] is None or string(t[key]),'provenance text')
    require(t['licenceStatus']!='DECLARED' or t['licence'] is not None,'declared licence required')
    for k in ('source',)+extra:
        require(string(t[k],4096),'input path')
    return t


def create_job(store, name, spec, project):
    slug(name)
    require(fields(spec,('format','items')) and spec['format']=='foundry.catalogue-batch.v1' and type(spec['items']) is list and 1<=len(spec['items'])<=MAX_ITEMS,'batch schema/count')
    tasks=[validate_task(t) for t in spec['items']]
    project=validate_project(project,any(t['operation'] in ('compare','optimise') for t in tasks))
    path=store.new_job(name)
    captured=[];total=0
    for i,t in enumerate(tasks):
        # Copy every explicit input before the job is published. Resume never
        # rereads mutable user paths, including failed capture attempts.
        row={k:t[k] for k in ('operation','kind','category','origin','author','licence','licenceStatus')}
        row.update(index=i,inputs={},captureError=None)
        try:
            for key in ('source','candidate','promotionReceipt'):
                if key not in t:continue
                limit=MAX_RECORD if key=='promotionReceipt' else MAX_ASSET
                data=read(Path(t[key]),min(limit,MAX_CAPTURE-total))
                total+=len(data)
                row['inputs'][key]={'sha256':store.put(data),'bytes':len(data),'name':Path(t[key]).name}
        except (OSError,ValueError) as error:
            row['captureError']='IO_ERROR' if isinstance(error,OSError) else 'INVALID_INPUT'
        captured.append(row)
    return publish_record(path/'job.json',{'format':'foundry.catalogue-job.v1','job':name,
        'project':project,'projectSha256':digest(canonical(project)),'implementation':implementation(),
        'items':captured,'capturedBytes':total})


def load_job(store,name):
    path=store.job(name)
    record=read_json(path/'job.json');body=unseal(record)
    require(fields(body,('format','job','project','projectSha256','implementation','items','capturedBytes')) and body['format']=='foundry.catalogue-job.v1' and body['job']==name,'job schema')
    require(digest(canonical(body['project']))==body['projectSha256'],'job project identity')
    validate_project(body['project'])
    require(type(body['items']) is list and 1<=len(body['items'])<=MAX_ITEMS,'job item count')
    require(type(body['capturedBytes']) is int and 0<=body['capturedBytes']<=MAX_CAPTURE,'capture budget')
    total=0
    for i,t in enumerate(body['items']):
        require(fields(t,('index','operation','kind','category','origin','author','licence','licenceStatus','inputs','captureError')) and t['index']==i and type(t['inputs']) is dict,'captured task')
        original={k:t[k] for k in ('operation','kind','category','origin','author','licence','licenceStatus')}
        for k in ('source','candidate','promotionReceipt'):
            if k=='source' or k=='candidate' and t['operation'] in ('compare','register-promotion') or k=='promotionReceipt' and t['operation']=='register-promotion':original[k]='placeholder'
        validate_task(original)
        expected=set(original)&{'source','candidate','promotionReceipt'}
        require(set(t['inputs'])<=expected and (t['captureError'] in ('IO_ERROR','INVALID_INPUT') or t['captureError'] is None and set(t['inputs'])==expected),'capture status')
        for k,x in t['inputs'].items():
            require(fields(x,('sha256','bytes','name')) and type(x['bytes']) is int and 0<x['bytes']<=(MAX_RECORD if k=='promotionReceipt' else MAX_ASSET) and string(x['name'],4096),'captured input')
            ident(x['sha256']);total+=x['bytes']
    require(total<=body['capturedBytes'],'capture accounting')
    return path,record


def inspection(store,data,kind,project):
    sha=digest(data)
    report=worker.inspect(data,kind,project['itemTimeoutSeconds'])
    require(fields(report,('format','sha256','kind','metrics','pixels','texturePixels','rig','runtime')) and report['format']=='foundry.catalogue-inspection.v1' and report['sha256']==sha and report['kind']==kind and bool(report['runtime'].get('bun')),'inspection identity/runtime')
    m=report['metrics']
    require(fields(m,METRICS) and all(type(v) is int and v>=0 for v in m.values()) and m['bytes']==len(data) and m['triangles']>0,'inspection metrics')
    require(all(type(report[k]) is int and report[k]>=0 for k in ('pixels','texturePixels')),'inspection pixels')
    issues=[k for k in METRICS if m[k]>project['optimisation']['budget'][k]]
    if report['pixels']>16*MIB or report['texturePixels']>16*MIB:issues.append('preview pixel budget')
    return report,issues,store.put(canonical(seal(report)))


def entry(task,report,issues,inspection_sha,role,source_sha,evidence_sha=None,trial_id=None):
    return {**{k:task[k] for k in ('category','origin','author','licence','licenceStatus')},
            'sha256':report['sha256'],'kind':report['kind'],'role':role,'sourceSha256':source_sha,
            'metrics':report['metrics'],'budgetIssues':issues,'inspectionSha256':inspection_sha,
            'evidenceSha256':evidence_sha,'trialId':trial_id,
            'reviewDisposition':'RECORDED PROMOTION (HISTORICAL)' if role=='promoted-record' else 'NOT REVIEWED',
            'scope':'local-only'}


def captured_bytes(store,task,key):
    ref=task['inputs'][key];data=store.get(ref['sha256'],MAX_RECORD if key=='promotionReceipt' else MAX_ASSET)
    require(len(data)==ref['bytes'],'captured byte count')
    return data


def pair_ok(eq,a,b,profile=None):
    body=unseal(eq)
    require(body.get('format')=='foundry.equivalence.v1' and body.get('source',{}).get('sha256')==a and body.get('candidate',{}).get('sha256')==b,'pair receipt identity')
    if profile is not None:
        require(body.get('profile')==profile and body.get('profileSha256')==digest(canonical(profile)),'pair profile identity')
    required={'bounds','pivot','area','degeneracy','surfaceP95','surfaceMaximum','faceNormals',
              'authoredNormals','silhouette','material','texture','surfaceColor'}
    checks=body.get('checks')
    require(body.get('numericalDisposition') in ('PASS','FAIL','NOT RUN'),'pair disposition')
    if body['numericalDisposition']=='PASS':
        # Same mandatory gate as AF-003 numerical_pass, without importing
        # NumPy/Numba when searching historical metadata.
        require(type(checks) is dict and set(checks)==required and all(
            v.get('status')=='PASS' or (k in ('authoredNormals','texture') and
            v.get('status')=='NOT APPLICABLE' and v.get('reason')) for k,v in checks.items())
            and type(body.get('admission')) is list and len(body['admission'])==2
            and all(x.get('status')=='PASS' for x in body['admission']),'mandatory comparison checks')
    return body


def process(store,task,project):
    if task['captureError'] is not None:
        raise ValueError('input capture failed: '+task['captureError'])
    a=captured_bytes(store,task,'source');source_sha=digest(a)
    ar,ai,aseal=inspection(store,a,task['kind'],project)
    source_entry=entry(task,ar,ai,aseal,'source',source_sha)
    op=task['operation']
    if op=='inspect':
        return 'COMPLETE',[source_entry],None
    b=captured_bytes(store,task,'candidate') if op in ('compare','register-promotion') else None
    if op=='register-promotion':
        # Import an existing AF-003 record as historical evidence only.
        # This neither performs promotion nor trusts a claim of public rights.
        raw=captured_bytes(store,task,'promotionReceipt');p=unseal(decode(raw))
        candidate_sha=digest(b)
        require(p.get('format')=='foundry.promotion.v1' and p.get('sourceSha256')==source_sha and p.get('candidateSha256')==candidate_sha,'promotion identity')
        eq=pair_ok(p.get('freshEquivalence'),source_sha,candidate_sha)
        review=p.get('review')
        require(type(review) is dict and review.get('sourceSha256')==source_sha and review.get('candidateSha256')==candidate_sha and review.get('visual',{}).get('status')=='PASS' and review.get('intendedUse',{}).get('status')=='PASS' and eq.get('numericalDisposition')=='PASS','historical promotion evidence')
        br,bi,bseal=inspection(store,b,'static',project)
        ev=store.put(raw)
        return 'COMPLETE',[source_entry,entry(task,br,bi,bseal,'promoted-record',source_sha,ev)],ev
    if b is not None:
        br,bi,bseal=inspection(store,b,'static',project)
    # External worker receives private copies, never writable CAS paths.
    with tempfile.TemporaryDirectory(prefix='foundry-workshop-') as tmp:
        folder=Path(tmp);source=folder/'source.glb';source.write_bytes(a)
        candidate=folder/'candidate.glb'
        if b is not None:candidate.write_bytes(b)
        output=folder/('assessment.json' if op=='compare' else 'sweep')
        code,receipt=worker.numerical(op,source,candidate if b is not None else None,output,
                                     project['optimisation'],project['equivalence'],project['itemTimeoutSeconds'])
        require(read(source)==a and (b is None or read(candidate)==b),'worker input changed')
        body=unseal(receipt)
        require(body.get('sourceSha256')==source_sha and body.get('plan')==project['optimisation'],'worker source/project identity')
        raw=canonical(receipt);require(len(raw)<=MAX_RECORD,'worker receipt budget')
        ev=store.put(raw)
        entries=[source_entry]
        if op=='compare':
            require(body.get('format')=='foundry.optimisation-assessment.v1','assessment format')
            row=body['assessment'];candidate_sha=digest(b)
            eq=pair_ok(row['equivalence'],source_sha,candidate_sha,project['equivalence'])
            require(row['candidateSha256']==candidate_sha and row['metrics']==br['metrics'] and
                    type(row['eligible']) is bool and row['eligible']==(code==0),'assessment identity/disposition')
            require(not row['eligible'] or not row['budgetIssues'] and eq.get('numericalDisposition')=='PASS','assessment gate')
            issues=sorted(set(bi+row['budgetIssues']))
            entries.append(entry(task,br,issues,bseal,'derived' if row['eligible'] and not issues else 'rejected',source_sha,ev))
            return ('COMPLETE' if entries[-1]['role']=='derived' else 'REJECTED'),entries,ev
        require(body.get('format')=='foundry.optimisation-sweep.v1' and type(body.get('trials')) is list and 1<=len(body['trials'])<=4,'sweep format/trials')
        require(body.get('profile')==project['equivalence'] and body.get('profileSha256')==digest(canonical(project['equivalence'])),'sweep profile identity')
        plan=project['optimisation']
        expected=[(f't{i+1:02d}-r{j+1:02d}',t,j+1) for i,t in enumerate(plan['targets']) for j in range(plan['repeat'])]
        require([(r.get('id'),r.get('target'),r.get('repeat')) for r in body['trials']]==expected,'complete sweep trial identity')
        eligible=[r for r in body['trials'] if r.get('eligible') is True]
        selected=min(eligible,key=lambda x:(x['metrics']['triangles'],x['metrics']['bytes'],x['id']))['id'] if eligible else None
        require(body.get('selected')==selected and (selected is not None)==(code==0),'sweep disposition')
        for row in body['trials']:
            if 'asset' not in row:continue
            ident_=row['id'];require(type(ident_) is str and re.fullmatch(r't0[1-4]-r0[1-2]',ident_),'trial identity')
            require(type(row['eligible']) is bool,'trial eligibility')
            group='pending' if row['eligible'] else 'rejected'
            require(row['asset']==f'{group}/{ident_}.glb','trial asset path')
            data=read(output/group/f'{ident_}.glb');candidate_sha=digest(data)
            eq=pair_ok(row['equivalence'],source_sha,candidate_sha,project['equivalence'])
            cr,ci,cseal=inspection(store,data,'static',project)
            require(row['candidateSha256']==candidate_sha and row['metrics']==cr['metrics'],'trial asset identity')
            require(not row['eligible'] or not row['budgetIssues'] and eq.get('numericalDisposition')=='PASS','trial gate')
            require(store.put(data)==candidate_sha,'trial storage identity')
            issues=sorted(set(ci+row['budgetIssues']))
            entries.append(entry(task,cr,issues,cseal,'derived' if row['eligible'] and not issues else 'rejected',source_sha,ev,ident_))
        return ('COMPLETE' if any(x['role']=='derived' for x in entries) else 'REJECTED'),entries,ev


def item_path(path,index):
    return path/f'item-{index:03d}.json'


def verify_entry(store,e,task,project):
    keys=('category','origin','author','licence','licenceStatus','sha256','kind','role','sourceSha256','metrics','budgetIssues','inspectionSha256','evidenceSha256','trialId','reviewDisposition','scope')
    require(fields(e,keys) and e['role'] in ROLES and e['scope']=='local-only','entry schema')
    require(all(e[k]==task[k] for k in ('category','origin','author','licence','licenceStatus')) and e['kind']==task['kind'],'entry provenance')
    require(e['sourceSha256']==task['inputs']['source']['sha256'],'entry source identity')
    require(e['reviewDisposition']==('RECORDED PROMOTION (HISTORICAL)' if e['role']=='promoted-record' else 'NOT REVIEWED'),'entry review disposition')
    require(e['role']!='source' or e['sha256']==e['sourceSha256'],'source entry identity')
    require((type(e['trialId']) is str and re.fullmatch(r't0[1-4]-r0[1-2]',e['trialId'])) if task['operation']=='optimise' and e['role']!='source' else e['trialId'] is None,'entry trial identity')
    data=store.get(e['sha256'])
    ins=unseal(decode(store.get(e['inspectionSha256'],MAX_RECORD)))
    require(ins.get('format')=='foundry.catalogue-inspection.v1' and ins.get('sha256')==e['sha256'] and ins.get('kind')==e['kind'] and ins.get('metrics')==e['metrics'] and e['metrics']['bytes']==len(data),'entry inspection identity')
    require(fields(e['metrics'],METRICS) and all(type(v) is int and v>=0 for v in e['metrics'].values()),'entry metrics')
    issues=[k for k in METRICS if e['metrics'][k]>project['optimisation']['budget'][k]]
    if ins['pixels']>16*MIB or ins['texturePixels']>16*MIB:issues.append('preview pixel budget')
    require((e['role']=='source')==(e['evidenceSha256'] is None),'entry evidence')
    if e['role']=='source':
        require(e['budgetIssues']==issues,'source budget identity')
        return
    ev=unseal(decode(store.get(e['evidenceSha256'],MAX_RECORD)))
    require(ev.get('sourceSha256')==e['sourceSha256'],'entry evidence source')
    op=task['operation']
    if op=='register-promotion':
        require(e['role']=='promoted-record' and ev.get('format')=='foundry.promotion.v1' and ev.get('candidateSha256')==e['sha256']==task['inputs']['candidate']['sha256'] and e['budgetIssues']==issues,'promotion record linkage')
        pair_ok(ev['freshEquivalence'],e['sourceSha256'],e['sha256'])
        return
    require(e['role'] in ('derived','rejected') and ev.get('plan')==project['optimisation'],'numerical entry role/project')
    if op=='compare':
        require(ev.get('format')=='foundry.optimisation-assessment.v1' and e['sha256']==task['inputs']['candidate']['sha256'],'comparison record linkage')
        rows=[ev['assessment']]
    else:
        require(op=='optimise' and ev.get('format')=='foundry.optimisation-sweep.v1','sweep record linkage')
        rows=ev['trials']
    matched=False
    for row in rows:
        if row.get('candidateSha256')!=e['sha256'] or row.get('metrics')!=e['metrics'] or (op=='optimise' and row.get('id')!=e['trialId']):continue
        eq=pair_ok(row['equivalence'],e['sourceSha256'],e['sha256'],project['equivalence'])
        combined=sorted(set(issues+row['budgetIssues']))
        eligible=row['eligible'] is True and not combined and eq.get('numericalDisposition')=='PASS'
        if e['role']==('derived' if eligible else 'rejected') and e['budgetIssues']==combined:matched=True
    require(matched,'entry numerical receipt linkage')


def verify_result(store,path,job,task):
    return validate_result(store,read_json(item_path(path,task['index'])),job,task)


def validate_result(store,rec,job,task):
    b=unseal(rec)
    require(fields(b,('format','job','jobSha256','index','status','entries','evidenceSha256','error')) and b['format']=='foundry.catalogue-item.v1' and b['job']==job['job'] and b['jobSha256']==job['receiptSha256'] and b['index']==task['index'],'item identity')
    require(b['status'] in ('COMPLETE','REJECTED','FAILED') and type(b['entries']) is list and len(b['entries'])<=5,'item status')
    require(task['captureError'] is None or b['status']=='FAILED','failed capture cannot own entries')
    if b['status']=='FAILED':
        require(not b['entries'] and b['evidenceSha256'] is None and string(b['error']),'failed item cannot own entries')
    else:
        require(b['error'] is None and b['entries'] and b['entries'][0]['role']=='source','completed item evidence')
        require((b['evidenceSha256'] is None)==(task['operation']=='inspect'),'item evidence')
        require(sum(e['role']=='source' for e in b['entries'])==1,'one source entry')
        roles=[e['role'] for e in b['entries'][1:]]
        op=task['operation']
        require((op=='inspect' and not roles and b['status']=='COMPLETE') or
                (op=='register-promotion' and roles==['promoted-record'] and b['status']=='COMPLETE') or
                (op=='compare' and len(roles)==1 and roles[0] in ('derived','rejected') and (b['status']=='COMPLETE')==('derived' in roles)) or
                (op=='optimise' and all(x in ('derived','rejected') for x in roles) and (b['status']=='COMPLETE')==('derived' in roles)), 'item role/disposition')
        for e in b['entries']:
            verify_entry(store,e,task,job['project'])
            require(e['evidenceSha256'] is None or e['evidenceSha256']==b['evidenceSha256'],'item evidence linkage')
        if b['evidenceSha256'] is not None:
            evidence=unseal(decode(store.get(b['evidenceSha256'],MAX_RECORD)))
            require(evidence.get('sourceSha256')==task['inputs']['source']['sha256'],'item evidence source')
            if op=='optimise':
                require(evidence.get('format')=='foundry.optimisation-sweep.v1' and evidence.get('plan')==job['project']['optimisation'] and evidence.get('profile')==job['project']['equivalence'] and evidence.get('profileSha256')==digest(canonical(job['project']['equivalence'])) and [r['id'] for r in evidence['trials'] if 'asset' in r]==[e['trialId'] for e in b['entries'][1:]],'complete ordered sweep inventory')
    return rec


def run_job(store,name,max_items=MAX_ITEMS):
    require(type(max_items) is int and 1<=max_items<=MAX_ITEMS,'run item limit')
    path,job=load_job(store,name)
    require(job['implementation']==implementation(),'job implementation changed; create a new job')
    completed=0;remaining=0;counts={'COMPLETE':0,'REJECTED':0,'FAILED':0,'CORRUPT':0}
    for task in job['items']:
        p=item_path(path,task['index'])
        if p.exists() or p.is_symlink():
            try:r=verify_result(store,path,job,task);counts[r['status']]+=1
            except (OSError,ValueError,KeyError,TypeError,RuntimeError):counts['CORRUPT']+=1
            continue
        if completed>=max_items:
            remaining+=1;continue
        try:
            status,entries,ev=process(store,task,job['project']);error=None
        except (OSError,ValueError,RuntimeError,KeyError,TypeError,subprocess.SubprocessError) as exc:
            message=''.join(x if x.isprintable() else ' ' for x in str(exc))
            status,entries,ev,error='FAILED',[],None,(type(exc).__name__+': '+message)[:512]
        require(job['implementation']==implementation(),'implementation changed during job')
        body={'format':'foundry.catalogue-item.v1','job':name,'jobSha256':job['receiptSha256'],
              'index':task['index'],'status':status,'entries':entries,'evidenceSha256':ev,'error':error}
        try:
            validate_result(store,seal(body),job,task)
        except (OSError,ValueError,KeyError,TypeError,RuntimeError):
            body.update(status='FAILED',entries=[],evidenceSha256=None,error='ResultIntegrityError')
            status='FAILED'
        publish_record(p,body)
        counts[status]+=1;completed+=1
    return {'job':name,'jobSha256':job['receiptSha256'],'counts':counts,'remaining':remaining,'processedThisRun':completed}


def catalogue_entries(store,issues):
    for path in store.job_dirs():
        # Report corruption explicitly, but retain unrelated completed work.
        try:path,job=load_job(store,path.name)
        except (OSError,ValueError,KeyError,TypeError,RuntimeError):
            issues.append({'job':path.name,'error':'invalid or incomplete job'});continue
        for task in job['items']:
            p=item_path(path,task['index'])
            if not p.exists() and not p.is_symlink():continue
            try:result=verify_result(store,path,job,task)
            except (OSError,ValueError,KeyError,TypeError,RuntimeError):
                issues.append({'job':path.name,'index':task['index'],'error':'invalid item receipt'});continue
            for i,e in enumerate(result['entries']):
                yield {'entryId':f"{path.name}:{task['index']:03d}:{i:02d}",'itemReceiptSha256':result['receiptSha256'],'itemStatus':result['status'],'sourceName':task['inputs']['source']['name'],**e}


def job_status(store,name):
    path,job=load_job(store,name);rows=[]
    for task in job['items']:
        row={'index':task['index'],'operation':task['operation'],'inputs':task['inputs'],'captureError':task['captureError']}
        p=item_path(path,task['index'])
        if not p.exists() and not p.is_symlink():
            row.update(status='PENDING',error=None,entryIds=[])
        else:
            try:
                rec=verify_result(store,path,job,task)
                row.update(status=rec['status'],error=rec['error'],receiptSha256=rec['receiptSha256'],
                           entryIds=[f"{name}:{task['index']:03d}:{i:02d}" for i in range(len(rec['entries']))])
            except (OSError,ValueError,KeyError,TypeError,RuntimeError):
                row.update(status='CORRUPT',error='invalid item receipt',entryIds=[])
        rows.append(row)
    return {'job':name,'jobSha256':job['receiptSha256'],'projectSha256':job['projectSha256'],'items':rows}


def search(store,*,query='',category=None,licence=None,review=None,role=None,budget=None,limit=100):
    require(type(limit) is int and 1<=limit<=1000,'search limit')
    require(type(query) is str and len(query)<=512,'search query')
    require(category is None or category in CATEGORIES,'category')
    require(licence is None or licence in LICENCE,'licence')
    require(role is None or role in ROLES,'role')
    require(budget in (None,'PASS','FAIL'),'budget status')
    rows=[];issues=[];matched=0
    require(review in (None,'NOT REVIEWED','RECORDED PROMOTION (HISTORICAL)'),'review status')
    for e in catalogue_entries(store,issues):
        if query.casefold() not in ' '.join(str(e[k]) for k in ('entryId','sourceName','origin','author','licence','sha256','sourceSha256')).casefold():continue
        if category is not None and e['category']!=category:continue
        if licence is not None and e['licenceStatus']!=licence:continue
        if review is not None and e['reviewDisposition']!=review:continue
        if role is not None and e['role']!=role:continue
        if budget is not None and ('FAIL' if e['budgetIssues'] else 'PASS')!=budget:continue
        matched+=1
        if len(rows)<limit:rows.append(e)
    return {'entries':rows,'matched':matched,'truncated':matched>len(rows),'issues':issues}


def audit(store):
    """Diagnose corrupt/incomplete records and orphan bytes; never delete."""
    issues=[];referenced=set();pending=[]
    inventory=store.object_inventory()
    for path in store.job_dirs():
        try:
            path,job=load_job(store,path.name)
            expected={'job.json'}|{item_path(path,t['index']).name for t in job['items']}
            for i,p in enumerate(path.iterdir()):
                require(i<MAX_ITEMS+16,'job file count budget')
                if p.name not in expected:issues.append({'job':path.name,'file':p.name,'error':'unexpected or staging file'})
            for task in job['items']:
                for ref in task['inputs'].values():
                    referenced.add(ref['sha256'])
                    try:require(len(store.get(ref['sha256']))==ref['bytes'],'captured byte count')
                    except (OSError,ValueError):issues.append({'job':path.name,'index':task['index'],'error':'captured object invalid'})
                p=item_path(path,task['index'])
                if not p.exists() and not p.is_symlink():pending.append(f"{path.name}:{task['index']:03d}");continue
                try:
                    rec=verify_result(store,path,job,task)
                    for e in rec['entries']:
                        referenced.update(e[k] for k in ('sha256','inspectionSha256','evidenceSha256') if e[k] is not None)
                    if rec['evidenceSha256']:referenced.add(rec['evidenceSha256'])
                except (OSError,ValueError,KeyError,TypeError,RuntimeError):issues.append({'job':path.name,'index':task['index'],'error':'invalid item receipt'})
        except (OSError,ValueError,KeyError,TypeError,RuntimeError):issues.append({'job':path.name,'error':'invalid or incomplete job'})
    for name in sorted(inventory):
        if name.startswith('.stage-'):issues.append({'object':name,'error':'interrupted staging file'});continue
        try:store.get(name)
        except (OSError,ValueError):issues.append({'object':name,'error':'invalid object bytes'})
    return {'format':'foundry.catalogue-audit.v1','issues':issues,'pending':pending,
            'unreferencedObjects':sorted(set(inventory)-referenced),'objectCount':len(inventory),
            'objectBytes':sum(inventory.values()),'deleted':0}


def export_local(store,ids,output,scope='local-only'):
    require(scope=='local-only','public export disabled; catalogue cannot grant approval')
    require(type(ids) is list and 1<=len(ids)<=MAX_ITEMS and all(type(x) is str and ID.fullmatch(x) for x in ids) and len(set(ids))==len(ids),'export selection')
    wanted=set(ids);issues=[];rows=[e for e in catalogue_entries(store,issues) if e['entryId'] in wanted]
    require(len(rows)==len(ids),'missing or corrupt catalogue entry')
    unique={};records={}
    for e in rows:
        for k in ('sha256','inspectionSha256','evidenceSha256'):
            if e[k] is not None:unique[e[k]]=store.object_path(e[k]).stat().st_size
        name,index,_=e['entryId'].split(':');path=store.job(name)
        for field,p in [('itemRecordObjectSha256',item_path(path,int(index))),('jobRecordObjectSha256',path/'job.json')]:
            raw=read(p,MAX_RECORD);sha=digest(raw);records[sha]=raw;unique[sha]=len(raw);e[field]=sha
    require(sum(unique.values())<=MAX_CAPTURE,'export byte budget')
    out=outside(output);require(not out.resolve().is_relative_to(store.root.resolve()),'export must remain outside catalogue')
    out.mkdir(mode=0o700,exist_ok=False);(out/'objects').mkdir(mode=0o700)
    for sha in sorted(unique):publish(out/'objects'/sha,records[sha] if sha in records else store.get(sha))
    return publish_record(out/'manifest.json',{'format':'foundry.catalogue-export.v1','scope':'local-only',
        'entries':rows,'objects':[{'sha256':sha,'bytes':unique[sha],'path':'objects/'+sha} for sha in sorted(unique)],
        'publicExport':'BLOCKED','visualReview':'NOT RUN','redistributionReview':'NOT RUN','catalogueIssues':issues})
