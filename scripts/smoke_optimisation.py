#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Native Blender multi-target smoke. Original indexed planar grid; no private inputs."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from af003.engine import sweep, CAPS, read_json, canonical, publish


def fixture(path, side=16):
    xyz=[(x/side,y/side,0.) for y in range(side+1) for x in range(side+1)]
    position=struct.pack('<'+'f'*(3*len(xyz)),*(v for point in xyz for v in point))
    normals=struct.pack('<'+'f'*(3*len(xyz)),*([0.,0.,1.]*len(xyz)))
    ix=[]
    for y in range(side):
        for x in range(side):
            a=y*(side+1)+x;b=a+1;c=a+side+1;d=c+1
            ix.extend((a,b,c,b,d,c))
    index=struct.pack('<'+'H'*len(ix),*ix)
    raw=position+normals+index
    g={'asset':{'version':'2.0','generator':'FOUNDRY original AF-003 grid'},'scene':0,'scenes':[{'nodes':[0]}],
       'nodes':[{'mesh':0}],'meshes':[{'primitives':[{'attributes':{'POSITION':0,'NORMAL':1},'indices':2,'material':0}]}],
       'materials':[{'pbrMetallicRoughness':{'baseColorFactor':[.5,.5,.5,1.],'metallicFactor':0.,'roughnessFactor':.5}}],
       'buffers':[{'byteLength':len(raw)}],
       'bufferViews':[{'buffer':0,'byteLength':len(position)},{'buffer':0,'byteOffset':len(position),'byteLength':len(normals)},
                      {'buffer':0,'byteOffset':len(position)+len(normals),'byteLength':len(index)}],
       'accessors':[{'bufferView':0,'componentType':5126,'count':len(xyz),'type':'VEC3','min':[0.,0.,0.],'max':[1.,1.,0.]},
                    {'bufferView':1,'componentType':5126,'count':len(xyz),'type':'VEC3'},
                    {'bufferView':2,'componentType':5123,'count':len(ix),'type':'SCALAR'}]}
    j=json.dumps(g,separators=(',',':')).encode();j+=b' '*(-len(j)%4)
    raw+=b'\0'*(-len(raw)%4)
    path.write_bytes(struct.pack('<III',0x46546c67,2,28+len(j)+len(raw))+struct.pack('<II',len(j),0x4e4f534a)+j+struct.pack('<II',len(raw),0x004e4942)+raw)


def smoke_profile():
    profile=read_json(ROOT/'profiles/equivalence-default.json')
    # The XY grid has zero projected area at yaw 90/270. Substitute
    # oblique views before generating candidates; keep the mandatory IoU gate.
    profile.update(samples=1024,resolution=128,
                   views=[[0,0],[45,0],[60,0],[135,0],[180,0],[225,0],
                          [240,0],[315,0],[45,30],[135,30],[225,-20],[315,-20]])
    return profile


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--receipt',type=Path,required=True);args=p.parse_args()
    plan={'format':'foundry.optimisation-plan.v1','budget':dict(CAPS),'targets':[{'triangles':192,'dimension':512},{'triangles':96,'dimension':512}],'repeat':2,'timeoutSeconds':120}
    profile=smoke_profile()
    with tempfile.TemporaryDirectory() as tmp:
        folder=Path(tmp);source=folder/'grid.glb';fixture(source)
        original=hashlib.sha256(source.read_bytes()).hexdigest()
        record=sweep(source,folder/'sweep',plan,profile)
        if record['sourceMetrics']['triangles']!=512 or record['sourceSha256']!=original or hashlib.sha256(source.read_bytes()).hexdigest()!=original:
            raise RuntimeError('source identity')
        for row in record['trials']:
            if 'asset' not in row or row['budgetIssues'] or not 0<row['metrics']['triangles']<=row['target']['triangles']:
                raise RuntimeError('native reduction did not satisfy target: '+str(row.get('error',row.get('budgetIssues'))))
            if hashlib.sha256((folder/'sweep'/row['asset']).read_bytes()).hexdigest()!=row['candidateSha256']:
                raise RuntimeError('candidate identity')
        # Retain complete evidence even if numerical preservation blocks selection;
        # a budget-compliant transform is not necessarily a faithful one.
        publish(args.receipt,canonical(record)+b'\n')
        print(json.dumps({'selected':record['selected'],'trials':[{'id':r['id'],'triangles':r['metrics']['triangles'],'numericalDisposition':r['equivalence']['numericalDisposition']} for r in record['trials']], 'repeatability':record['repeatability']},indent=2))
        if record['selected'] is None:
            raise RuntimeError('no numerically eligible native candidate; inspect receipt')


if __name__=='__main__':main()
