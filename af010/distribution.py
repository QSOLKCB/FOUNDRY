# SPDX-License-Identifier: Apache-2.0
"""Reproducible source/runtime distribution; no Git or network needed to consume it."""
import io
import json
from pathlib import Path, PurePosixPath
import stat
import zipfile

from af008.store import canonical, digest, ident, outside, publish, publish_record, read, read_json, require, seal, unseal
from af009.package import ROOT, identity, source_inventory, git

VERSION = '1.0.0'
FORMAT = 'foundry.distribution.v1'
MANIFEST = 'distribution.json'
POLICY = 'profiles/release-files.json'
MAX_ARCHIVE = 16*1024*1024
MAX_FILES = 512
MAX_FILE = 4*1024*1024
REQUIRED = {'LICENSE','README.md','RELEASE-NOTES.md','requirements-af002.txt','package.json',
            'scripts/serve.py','scripts/verify_vendor.py','scripts/asset_foundry.js',
            'scripts/optimisation.py','scripts/sdk_package.js','scripts/release_consume.py',
            'scripts/release.py','vendor/three/LICENSE','vendor/lock.json',POLICY,
            'docs/QUICKSTART.md','docs/REFERENCE.md','docs/MIGRATION.md','docs/ADOPTION.md',
            'docs/RELEASE.md','docs/provenance/af-001-laboratory.json','docs/provenance/af-001-tools-tests.json'}


def path_ok(name):
    return (type(name) is str and 0<len(name)<=200 and '\\' not in name and
            all(c.isascii() and (c.isalnum() or c in '._-/') for c in name) and
            not PurePosixPath(name).is_absolute() and
            all(p not in ('','.','..','.git','__pycache__') for p in name.split('/')) and
            not name.startswith(('.github/','docs/evidence/')) and
            (name in ('LICENSE','vendor/three/LICENSE') or PurePosixPath(name).suffix in
             ('.py','.js','.html','.css','.json','.md','.svg','.txt')))


def policy(raw):
    p=json.loads(raw)
    require(type(p) is dict and set(p)=={'format','files'} and p['format']=='foundry.release-files.v1','release file policy')
    names=p['files']
    require(type(names) is list and 1<=len(names)<=MAX_FILES and all(path_ok(x) for x in names)
            and names==sorted(set(names)) and REQUIRED<=set(names) and MANIFEST not in names,'release inventory')
    return names


def zip_bytes(payload, who):
    require(set(who)=={'head','tree'} and all(type(v) is str and len(v)==40 and all(c in '0123456789abcdef' for c in v) for v in who.values()),'Git identity')
    require(1<=len(payload)<=MAX_FILES and all(path_ok(k) and k!=MANIFEST and type(v) is bytes and 0<len(v)<=MAX_FILE for k,v in payload.items()),'distribution file budget')
    require(sum(map(len,payload.values()))<=MAX_ARCHIVE,'distribution total budget')
    manifest=seal({'format':FORMAT,'version':VERSION,**who,'files':{
        k:{'bytes':len(v),'sha256':digest(v)} for k,v in sorted(payload.items())},
        'scope':'source-code-and-original-fixture-generators','releaseApproval':'NOT RUN'})
    stream=io.BytesIO()
    with zipfile.ZipFile(stream,'w',compression=zipfile.ZIP_STORED,allowZip64=False) as z:
        for name,data in sorted({**payload,MANIFEST:canonical(manifest)+b'\n'}.items()):
            info=zipfile.ZipInfo(name,(1980,1,1,0,0,0));info.create_system=3
            info.external_attr=(stat.S_IFREG|0o644)<<16
            info.compress_type=zipfile.ZIP_STORED
            z.writestr(info,data)
    raw=stream.getvalue();require(len(raw)<=MAX_ARCHIVE,'archive budget')
    return raw,manifest


def build(output, root=ROOT):
    root=Path(root).resolve();output=outside(output)
    require(not output.resolve().is_relative_to(root),'distribution outside source tree')
    source=source_inventory(root);who={k:source[k] for k in ('head','tree')}
    names=policy(git(root,'show',who['head']+':'+POLICY))
    require(set(names)=={name for name in source['files'] if path_ok(name)},'release policy differs from eligible tracked inventory')
    payload={}
    for name in names:
        row=source['files'][name];data=git(root,'cat-file','blob',row['gitBlobSha1'])
        require(len(data)==row['bytes'] and digest(data)==row['sha256'],'release source identity')
        payload[name]=data
    require(json.loads(payload['package.json'])['version']==VERSION,'release version')
    raw,m=zip_bytes(payload,who)
    require(source_inventory(root)==source,'source changed during distribution')
    verify_bytes(raw,digest(raw))
    publish(output,raw)
    return {'format':'foundry.distribution-build.v1',**who,'version':VERSION,'archiveSha256':digest(raw),
            'archiveBytes':len(raw),'manifestSha256':m['receiptSha256'],'files':len(payload),'releaseApproval':'NOT RUN'}


def verify_bytes(raw, expected):
    require(type(raw) is bytes and 0<len(raw)<=MAX_ARCHIVE and digest(raw)==ident(expected),'distribution archive pin')
    payload={};total=0
    with zipfile.ZipFile(io.BytesIO(raw),'r') as z:
        infos=z.infolist()
        require(1<len(infos)<=MAX_FILES+1 and [x.filename for x in infos]==sorted({x.filename for x in infos}),'archive order/duplicate')
        for x in infos:
            name=x.filename
            require((name==MANIFEST or path_ok(name)) and not x.is_dir() and x.compress_type==zipfile.ZIP_STORED
                    and x.flag_bits==0 and x.file_size==x.compress_size and 0<x.file_size<=MAX_FILE
                    and x.date_time==(1980,1,1,0,0,0) and x.create_system==3
                    and x.external_attr==((stat.S_IFREG|0o644)<<16),'archive entry')
            total+=x.file_size;require(total<=MAX_ARCHIVE,'archive expansion budget')
            payload[name]=z.read(x)
    m_raw=payload.pop(MANIFEST);m=json.loads(m_raw);body=unseal(m)
    require(body.get('format')==FORMAT and body.get('version')==VERSION and body.get('releaseApproval')=='NOT RUN','distribution version/approval')
    require(set(payload)==set(policy(payload[POLICY])),'distribution file policy mismatch')
    require(json.loads(payload['package.json'])['version']==VERSION,'distribution package version')
    # Reconstruct the complete canonical archive, including its manifest.
    # This also rejects trailing junk, unexpected flags and forged metadata.
    rebuilt,expected_manifest=zip_bytes(payload,{k:body[k] for k in ('head','tree')})
    require(rebuilt==raw and m==expected_manifest and m_raw==canonical(m)+b'\n','distribution bytes/manifest mismatch')
    return m,payload


def verify(path, expected):
    m,_=verify_bytes(read(path,MAX_ARCHIVE),expected)
    return m


def unpack(path, expected, output):
    m,payload=verify_bytes(read(path,MAX_ARCHIVE),expected)
    output=outside(output);output.mkdir(mode=0o700,exist_ok=False)
    for name,data in payload.items():
        target=output/name;target.parent.mkdir(parents=True,exist_ok=True);publish(target,data)
    publish(output/MANIFEST,canonical(m)+b'\n')
    return m
