# SPDX-License-Identifier: Apache-2.0
"""Bounded exact-head evidence runner. A failed gate stays failed."""
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import re
import selectors
import signal
import subprocess
import sys
import time

from af008.store import canonical, digest, outside, publish_record, read, read_json, require, unseal
from .package import ROOT, build, verify, identity, source_inventory

MAX_LOG = 16 * 1024 * 1024
MAX_EVIDENCE = 512 * 1024 * 1024
MAX_FILES = 4096
PINS = {'numpy':'2.3.5','numba':'0.65.1','llvmlite':'0.47.0','Pillow':'12.3.0','playwright':'1.56.0'}
QUICK = ('vendor','python','bun','inspection')
FULL = QUICK+('af002','af003','af006','af008','nearest','batch','preview',
              'browser-foundry','browser-laboratory','browser-armature','browser-lod','browser-sdk',
              'blender-cli','blender-sweep','blender-lod','blender-catalogue')


def tool_version(args):
    try:
        out=subprocess.check_output(args,cwd=ROOT,stderr=subprocess.DEVNULL,timeout=10)
        return out.decode(errors='replace').splitlines()[0][:200]
    except (OSError, subprocess.SubprocessError, IndexError):
        return None


def environment():
    installed={}
    for k in PINS:
        try:installed[k]=importlib.metadata.version(k)
        except importlib.metadata.PackageNotFoundError:installed[k]=None
    return {'platform':platform.system(),'release':platform.release(),'machine':platform.machine(),
            'python':platform.python_version(),'bun':tool_version(['bun','--version']),
            'uv':tool_version(['uv','--version']),'blender':tool_version(['blender','--version']),
            'pythonPackages':installed,'nativeGpuTiming':'NOT RUN'}


def policy(root=ROOT):
    # Explicit versions and immutable action refs, no credential persistence.
    requirements=(root/'requirements-af002.txt').read_text().splitlines()
    pins={}
    for row in requirements:
        row=row.strip()
        if not row or row.startswith('#'):continue
        require(re.fullmatch(r'[A-Za-z0-9_-]+==[0-9]+(?:\.[0-9]+)+',row),'unpinned requirement')
        name,v=row.split('==');require(name not in pins,'duplicate requirement');pins[name]=v
    require(pins=={k:v for k,v in PINS.items() if k!='playwright'},'numerical dependency pins changed')
    workflows={}
    for p in sorted((root/'.github/workflows').glob('*.yml')):
        text=p.read_text()
        refs=re.findall(r'^\s*(?:-\s*)?uses:\s*([^\s#]+)',text,re.M)
        require(refs and all(re.fullmatch(r'[^@\s]+@[0-9a-f]{40}',x) for x in refs),'unpinned workflow action: '+p.name)
        require('pull_request_target:' not in text,'privileged PR trigger')
        require(text.count('persist-credentials: false')>=sum(x.startswith('actions/checkout@') for x in refs),'checkout credential policy')
        for line in text.splitlines():
            if '--with playwright' in line:require('--with playwright==1.56.0' in line,'Playwright pin')
        workflows[p.name]=refs
    require({'verify.yml','pages.yml','endurance.yml'}==set(workflows),'workflow inventory')
    for name in ('LICENSE','vendor/three/LICENSE','vendor/lock.json'):
        require((root/name).is_file() and (root/name).stat().st_size>0,'missing notice/provenance')
    return {'requirements':pins,'workflowActions':workflows,'status':'PASS'}


def kill(p):
    # Give Python workers a chance to clean up their own nested process
    # groups (the catalogue worker deliberately creates a separate session).
    try:os.killpg(p.pid,signal.SIGINT)
    except ProcessLookupError:pass
    try:p.wait(timeout=5)
    except subprocess.TimeoutExpired:pass
    try:os.killpg(p.pid,signal.SIGKILL)
    except ProcessLookupError:pass
    p.wait()


def run_gate(name,args,out,timeout):
    start=time.monotonic();path=out/'logs'/f'{name}.log'
    status='FAIL';reason=None;code=None;size=0;p=None
    with path.open('xb') as f:
        try:
            env={**os.environ,'OMP_NUM_THREADS':'1','OPENBLAS_NUM_THREADS':'1','NUMBA_NUM_THREADS':'1','MKL_NUM_THREADS':'1'}
            p=subprocess.Popen(args,cwd=ROOT,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,
                               stderr=subprocess.STDOUT,start_new_session=True)
            with selectors.DefaultSelector() as s:
                s.register(p.stdout,selectors.EVENT_READ)
                while True:
                    remaining=timeout-(time.monotonic()-start)
                    if remaining<=0:raise TimeoutError('gate timeout')
                    if not s.select(min(remaining,1)):continue
                    b=os.read(p.stdout.fileno(),65536)
                    if not b:break
                    if size+len(b)>MAX_LOG:raise ValueError('gate log budget')
                    f.write(b);size+=len(b)
            code=p.wait(timeout=max(.001,timeout-(time.monotonic()-start)))
            status='PASS' if code==0 else 'FAIL'
            if code:reason='nonzero exit'
        except (OSError,ValueError,TimeoutError,subprocess.SubprocessError) as e:
            reason=type(e).__name__
            if p is not None:kill(p);code=p.returncode
        except BaseException:
            if p is not None:kill(p)
            raise
        finally:
            if p is not None and p.stdout is not None:p.stdout.close()
    raw=path.read_bytes()
    return {'name':name,'status':status,'exitCode':code,'reason':reason,'timeoutSeconds':timeout,
            'elapsedMs':(time.monotonic()-start)*1000,'log':path.relative_to(out).as_posix(),
            'logBytes':len(raw),'logSha256':digest(raw)}


def commands(out,mode,cycles):
    py=sys.executable
    def cmd(name,script,args=(),timeout=180):
        return name,[py,str(ROOT/script),*map(str,args)],timeout
    def tests(name,folder,pattern='test_*.py'):
        return name,[py,'-m','unittest','discover','-s',folder,'-p',pattern,'-v'],240
    jobs=[cmd('vendor','scripts/verify_vendor.py'),tests('python','tests'),
          ('bun',['bun','test','./tests'],180),
          ('inspection',['bun','scripts/trust_inspect.js',str(cycles)],120)]
    if mode=='quick':return jobs
    jobs.extend(tests(k,'tests/'+k) for k in ('af002','af003','af006','af008'))
    jobs.extend([
        cmd('nearest','scripts/trust_observe.py',['nearest','--cycles',min(cycles,30),'--receipt',out/'nearest.json'],240),
        cmd('batch','scripts/trust_observe.py',['batch','--cycles',cycles,'--receipt',out/'batch.json'],600),
        cmd('preview','scripts/trust_preview.py',['--cycles',cycles,'--receipt',out/'preview.json'],900),
    ])
    for name,script in [('browser-foundry','smoke_foundry'),('browser-laboratory','smoke_laboratory'),
                        ('browser-armature','smoke_armature'),('browser-lod','smoke_lod'),('browser-sdk','smoke_sdk'),
                        ('blender-cli','smoke_cli'),('blender-catalogue','smoke_catalogue')]:
        jobs.append(cmd(name,'scripts/'+script+'.py',['--evidence',out/name],600))
    for name,script in [('blender-sweep','smoke_optimisation'),('blender-lod','smoke_lod_generation')]:
        jobs.append(cmd(name,'scripts/'+script+'.py',['--receipt',out/(name+'.json')],600))
    # Stable canonical gate order independent of execution timing.
    return sorted(jobs,key=lambda x:FULL.index(x[0]))


def inventory(out):
    rows={};total=0
    for p in sorted(out.rglob('*')):
        name=p.relative_to(out).as_posix()
        require(not p.is_symlink(),'evidence symlink')
        if p.is_dir():continue
        require(p.is_file(),'evidence nonregular file')
        if name=='evidence.json':continue
        size=p.stat().st_size
        require(len(rows)<MAX_FILES and total+size<=MAX_EVIDENCE and size<=48*1024*1024,'evidence budget')
        raw=p.read_bytes();require(len(raw)==size,'evidence file changed')
        rows[name]={'bytes':size,'sha256':digest(raw)};total+=size
    return rows


BROWSER_RECEIPTS={'browser-foundry':'foundry-smoke.json','browser-laboratory':'af004-browser.json',
                  'browser-armature':'af005-browser.json','browser-lod':'af006-browser.json','browser-sdk':'af007-browser.json'}


def gate_evidence(out,name,who,cycles):
    """Check required result records, not just successful process exit."""
    if name=='inspection':
        row=json.loads(read(out/'logs/inspection.log',MAX_LOG))
        require(row['format']=='foundry.trust-inspection.v1' and row['status']=='PASS' and
                row['requested']==row['completed']==row['failuresRejected']==cycles,'inspection receipt')
    elif name in ('nearest','batch','preview'):
        row=unseal(read_json(out/(name+'.json')))
        require(row['head']==who['head'] and row['tree']==who['tree'] and row['result']['status']=='PASS','observatory identity')
        result=row['result']
        if name=='nearest':
            require(row['workload']=='nearest' and result['warmQueryMs']['count']==min(cycles,30) and result['maxOracleErrorM']<=1e-12,'nearest workload receipt')
        elif name=='batch':
            require(row['workload']=='batch' and result['requested']==cycles and result['completed']+result['expectedFailures']==cycles and result['expectedFailures']==cycles//10 and result['sourceUnchanged'] is True and not result['audit']['issues'] and not result['audit']['pending'] and not result['audit']['unreferencedObjects'],'batch workload receipt')
        else:
            require(result['requested']==result['completed']==result['failuresRejected']==cycles and result['finalGeometry']==result['finalTextures']==0 and not row['errors'] and not row['external'],'preview workload receipt')
    elif name in BROWSER_RECEIPTS:
        row=read_json(out/name/BROWSER_RECEIPTS[name])
        require(row['head']==who['head'] and row.get('tree',who['tree'])==who['tree'] and row['errors']==[] and row['external']==[],'browser smoke receipt')
        if name!='browser-foundry':
            require(len(row['disposedCycles'])==6 and all(x['geometries']==x['textures']==0 for x in row['disposedCycles']),'browser disposal receipt')
    elif name=='blender-cli':
        row=read_json(out/name/'cli-smoke.json')
        require(row['head']==who['head'] and row['equivalence']=='NOT RUN' and not row['after']['budgetIssues'],'Blender CLI receipt')
    elif name in ('blender-sweep','blender-lod'):
        row=unseal(read_json(out/(name+'.json')))
        require(row['gitHead']==who['head'] and row['gitTree']==who['tree'],'Blender receipt identity')
        if name=='blender-sweep':
            require(row['selected'] is not None and len(row['trials'])==4 and all('asset' in x and not x['budgetIssues'] for x in row['trials']),'Blender sweep receipt')
        else:
            require(row['numericalDisposition']=='PASS' and not row['failedLevels'] and len(row['levels'])==3,'Blender LOD receipt')
    elif name=='blender-catalogue':
        row=unseal(read_json(out/name/'af008-native.json'))
        require(row['sourceUnchanged'] is True and row['result']['counts']=={'COMPLETE':1,'CORRUPT':0,'FAILED':0,'REJECTED':0}
                and row['derived'] and not row['audit']['issues'] and not row['audit']['pending'],'Blender catalogue receipt')


def disposition(mode,cycles,rows,environment_):
    expected=QUICK if mode=='quick' else FULL
    require(type(cycles) is int and 1<=cycles<=1000 and [x['name'] for x in rows]==list(expected),'gate inventory')
    require(all(x['status'] in ('PASS','FAIL') and (x['status']=='PASS')==(x['exitCode']==0 and x['reason'] is None) for x in rows),'gate disposition')
    if mode=='full' and (not environment_['python'].startswith('3.13.') or
        environment_['pythonPackages']!=PINS or not environment_['blender'] or not environment_['bun']):
        return 'FAIL'
    return 'PASS' if all(x['status']=='PASS' for x in rows) else 'FAIL'


def execute(out,mode,cycles):
    require(mode in ('quick','full') and type(cycles) is int and 1<=cycles<=1000,'run mode/cycles')
    out=outside(out);who=identity();require(not subprocess.check_output(['git','ls-files','--others','--exclude-standard'],cwd=ROOT,timeout=30),'untracked worktree files')
    policy_=policy();env=environment()
    out.mkdir(mode=0o700,exist_ok=False);(out/'logs').mkdir(mode=0o700)
    source=source_inventory();publish_record(out/'source-inventory.json',source)
    package=build(out/'public')
    # Two independent publications must have identical manifest and payload.
    import tempfile
    with tempfile.TemporaryDirectory(prefix='foundry-trust-package-') as tmp:
        second=build(Path(tmp)/'public')
        require(package==second,'nonreproducible package')
    rows=[]
    for name,args,timeout in commands(out,mode,cycles):
        row=run_gate(name,args,out,timeout)
        if row['status']=='PASS':
            try:gate_evidence(out,name,who,cycles)
            except (OSError,ValueError,TypeError,KeyError,RuntimeError):row.update(status='FAIL',reason='required gate receipt invalid or missing')
        rows.append(row)
        print(name,row['status'],round(row['elapsedMs'],1),'ms',flush=True)
    require(identity()==who and source_inventory()==source,'exact source changed during verification')
    status=disposition(mode,cycles,rows,env)
    body={'format':'foundry.trust-evidence.v1',**who,'mode':mode,'cycles':cycles,
          'environment':env,'policy':policy_,'package':package,'gates':rows,'status':status,
          'inventory':inventory(out),'nativeGpuTiming':'NOT RUN','releaseApproval':'NOT RUN'}
    record=publish_record(out/'evidence.json',body)
    verify_evidence(out,record['receiptSha256'])
    return record


def verify_evidence(out,expected):
    out=Path(out);require(out.is_dir() and not out.is_symlink(),'evidence directory')
    r=read_json(out/'evidence.json');body=unseal(r)
    require(r['receiptSha256']==expected and body['format']=='foundry.trust-evidence.v1','evidence pin/version')
    require(body['mode'] in ('quick','full') and body['inventory']==inventory(out),'evidence inventory mismatch')
    require(body['status']==disposition(body['mode'],body['cycles'],body['gates'],body['environment']),'evidence status mismatch')
    for row in body['gates']:
        require(row['log']=='logs/'+row['name']+'.log','gate log path')
        require(body['inventory'][row['log']]=={'bytes':row['logBytes'],'sha256':row['logSha256']},'gate log identity')
        if row['status']=='PASS':gate_evidence(out,row['name'],body,body['cycles'])
    src=unseal(read_json(out/'source-inventory.json'))
    require(src['head']==body['head'] and src['tree']==body['tree'] and body['package']['head']==body['head'] and body['package']['tree']==body['tree'],'exact source/package identity')
    verify(out/'public',expected=body['package']['manifestSha256'])
    public=read_json(out/'public'/'manifest.json')
    for name,row in public.items():
        if name!='.nojekyll':require({k:src['files'][name][k] for k in ('bytes','sha256')}==row,'package/source payload mismatch')
    require(body['releaseApproval']=='NOT RUN' and body['nativeGpuTiming']=='NOT RUN','approval boundary')
    return r
