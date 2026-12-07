# SPDX-License-Identifier: Apache-2.0
"""Deterministic public package and exact Git tree inventory. No release action."""
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import subprocess

from scripts.serve import ALLOWED, ROOT, open_public
from af008.store import canonical, digest, publish, publish_record, read, read_json, require, unseal, outside

MAX_PUBLIC = 8 * 1024 * 1024
MAX_TRACKED = 2048
MAX_SOURCE_BYTES = 128 * 1024 * 1024


def git(root, *args):
    return subprocess.check_output(['git', *args], cwd=root, timeout=30, stderr=subprocess.DEVNULL)


def identity(root=ROOT):
    head = git(root,'rev-parse','HEAD').decode().strip()
    tree = git(root,'rev-parse','HEAD^{tree}').decode().strip()
    require(not git(root,'status','--porcelain=v1','--untracked-files=no'),'tracked worktree must match HEAD')
    require(git(root,'rev-parse','--show-object-format').strip()==b'sha1','unsupported Git object format')
    return {'head':head,'tree':tree}


def tracked(root, tree):
    entries={}
    for line in git(root,'ls-tree','-r','-z',tree).split(b'\0'):
        if not line:continue
        meta,path=line.split(b'\t',1);mode,kind,sha=meta.decode().split()
        name=path.decode('utf-8')
        require(len(entries)<MAX_TRACKED and kind=='blob' and mode in ('100644','100755')
                and not PurePosixPath(name).is_absolute() and '..' not in PurePosixPath(name).parts,
                'unsupported tracked entry')
        entries[name]=(mode,sha)
    return entries


def blob_hash(data):
    return hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()


def source_inventory(root=ROOT):
    who=identity(root);entries=tracked(root,who['tree']);rows={};total=0
    for path,(mode,sha) in sorted(entries.items()):
        # Hash committed bytes, not an untracked or locally replaced file.
        size=int(git(root,'cat-file','-s',sha))
        require(0<=size<=MAX_PUBLIC and total+size<=MAX_SOURCE_BYTES,'source inventory budget')
        raw=git(root,'cat-file','blob',sha)
        require(len(raw)==size and blob_hash(raw)==sha,'Git blob identity')
        p=root/path
        require(not any(q.is_symlink() for q in (p,*p.parents) if q.is_relative_to(root)) and p.is_file(),'tracked worktree file type')
        if size:actual=read(p,MAX_PUBLIC)
        else:
            with p.open('rb') as f:actual=f.read(1)
        require(actual==raw,'tracked worktree bytes differ: '+path)
        total+=size
        rows[path]={'mode':mode,'gitBlobSha1':sha,'bytes':size,'sha256':digest(raw)}
    require(identity(root)==who,'source changed during inventory')
    return {'format':'foundry.source-inventory.v1',**who,'files':rows,'bytes':total}


def build(output, *, root=ROOT, allowed=ALLOWED, pages=False):
    root=Path(root).resolve()
    who=identity(root);entries=tracked(root,who['tree'])
    require(set(allowed)<=set(entries),'public file not tracked')
    # The only in-checkout output is the fixed Pages staging directory.
    output=Path(output).absolute()
    if pages:
        require(output==root/'_site' and not output.exists() and not output.is_symlink(),'invalid Pages staging path')
    else:
        outside(output)
        require(not output.resolve().is_relative_to(root),'private output must be outside source tree')
    payload={};total=0
    for name in sorted(allowed):
        with open_public(name,root) as f:
            size=os.fstat(f.fileno()).st_size
            require(0<size<=MAX_PUBLIC and total+size<=MAX_PUBLIC,'public package byte budget')
            data=f.read(size+1)
        require(len(data)==size and blob_hash(data)==entries[name][1],'public file differs from exact tree: '+name)
        total+=size;payload[name]=data
    require(identity(root)==who,'source changed during packaging')
    output.mkdir(mode=0o700,exist_ok=False)
    manifest={}
    for name,data in payload.items():
        dest=output/name;dest.parent.mkdir(parents=True,exist_ok=True)
        publish(dest,data);manifest[name]={'bytes':len(data),'sha256':digest(data)}
    # Keep the existing Pages manifest mapping; include the empty marker.
    with (output/'.nojekyll').open('xb'):pass
    manifest['.nojekyll']={'bytes':0,'sha256':digest(b'')}
    raw=canonical(manifest)+b'\n'
    publish(output/'manifest.json',raw)
    verify(output,allowed=allowed,expected=digest(raw))
    return {'format':'foundry.public-package.v1',**who,'manifestSha256':digest(raw),
            'files':len(manifest),'bytes':total,'scope':'public-code-only','releaseApproval':'NOT RUN'}


def verify(folder, *, allowed=ALLOWED, expected=None):
    folder=Path(folder)
    require(folder.is_dir() and not folder.is_symlink(),'package directory')
    raw=read(folder/'manifest.json',1024*1024);m=json.loads(raw)
    require(raw==canonical(m)+b'\n' and (expected is None or digest(raw)==expected),'manifest digest/canonical form')
    require(type(m) is dict and set(m)==set(allowed)|{'.nojekyll'},'public manifest inventory')
    paths=set();dirs=set()
    for name in m:
        dirs.update(str(p) for p in PurePosixPath(name).parents if str(p)!='.')
    for p in folder.rglob('*'):
        name=p.relative_to(folder).as_posix()
        require(not p.is_symlink(),'package symlink')
        if p.is_dir():require(name in dirs,'unexpected package directory')
        else:
            require(p.is_file() and len(paths)<len(m)+1,'unexpected package file')
            paths.add(name)
    require(paths==set(m)|{'manifest.json'},'unexpected or missing package file')
    total=0
    for name,item in m.items():
        require(type(item) is dict and set(item)=={'bytes','sha256'} and type(item['bytes']) is int and 0<=item['bytes']<=MAX_PUBLIC,'package metric')
        p=folder/name
        if name=='.nojekyll':
            require(item['bytes']==0 and p.stat().st_size==0 and item['sha256']==digest(b''),'invalid marker')
        else:
            data=read(p,MAX_PUBLIC)
            require(len(data)==item['bytes'] and digest(data)==item['sha256'],'package file identity: '+name)
        total+=item['bytes'];require(total<=MAX_PUBLIC,'public package byte budget')
    return {'manifestSha256':digest(raw),'files':len(m),'bytes':total}
