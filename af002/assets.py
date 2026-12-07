# SPDX-License-Identifier: Apache-2.0
"""Decode immutable bytes only after the shared AF-001 admission gate."""
import hashlib
import io
import json
import os
import stat
import struct
import subprocess
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
MAX_FILE = 48*1024*1024
MAX_TRIANGLES = 1_000_000
MAX_ABS = 1e7


def read_bounded(path, limit=MAX_FILE):
    fd = os.open(path, os.O_RDONLY | getattr(os, 'O_NONBLOCK', 0) | getattr(os, 'O_NOFOLLOW', 0))
    with os.fdopen(fd, 'rb') as f:
        before = os.fstat(f.fileno())
        if not stat.S_ISREG(before.st_mode) or not 0 < before.st_size <= limit:
            raise ValueError('bounded regular file required')
        data = f.read(before.st_size+1)
        after = os.fstat(f.fileno())
        if len(data)!=before.st_size or (before.st_size,before.st_mtime_ns,before.st_ctime_ns)!=(after.st_size,after.st_mtime_ns,after.st_ctime_ns):
            raise ValueError('input changed during read')
    if not data or len(data)>limit:
        raise ValueError('file byte budget')
    return data


def digest(data):
    return hashlib.sha256(data).hexdigest()


def admit(data):
    # Same immutable bytes enter the existing AF-001 inspector and Python decoder.
    result = subprocess.run(['bun', str(ROOT/'scripts/equivalence_admit.js')],
                            input=data, capture_output=True, timeout=60, check=False)
    if result.returncode:
        raise ValueError('AF-001 admission failed: '+result.stderr.decode(errors='replace')[:512])
    report = json.loads(result.stdout)
    if report['sha256'] != digest(data) or report['bytes'] != len(data):
        raise ValueError('admission identity mismatch')
    return report


def node_matrix(node):
    if 'matrix' in node:
        if any(k in node for k in ('translation','rotation','scale')):
            raise ValueError('mixed matrix/TRS')
        m = np.asarray(node['matrix'], dtype=np.float64).reshape(4,4).T.copy()
        if not np.array_equal(m[3], [0,0,0,1]):
            raise ValueError('non-affine matrix')
    else:
        q = np.asarray(node.get('rotation',[0,0,0,1]), dtype=np.float64)
        if abs(np.linalg.norm(q)-1)>2**-24+8*np.finfo(np.float64).eps:
            raise ValueError('non-unit quaternion')
        x,y,z,w=q  # use the admitted stored coefficients, as the pinned loader does
        m=np.eye(4)
        m[:3,:3]=np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],
                           [2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],
                           [2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])*node.get('scale',[1,1,1])
        m[:3,3]=node.get('translation',[0,0,0])
    if not np.isfinite(m).all() or np.max(np.abs(m))>MAX_ABS:
        raise ValueError('transform bound')
    return m


def decode_admitted(data, report):
    """Internal decoder; report must originate from admit(data), not the user."""
    if report['sha256']!=digest(data) or report['bytes']!=len(data):
        raise ValueError('decoder identity mismatch')
    jlen=struct.unpack_from('<I',data,12)[0]
    g=json.loads(data[20:20+jlen]); start=28+jlen
    types={5120:'i1',5121:'u1',5122:'<i2',5123:'<u2',5125:'<u4',5126:'<f4'}
    widths={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}
    cache={}
    def accessor(i):
        if i in cache:
            return cache[i]
        a=g['accessors'][i]; v=g['bufferViews'][a['bufferView']]
        dtype=np.dtype(types[a['componentType']]); width=widths[a['type']]
        values=np.ndarray((a['count'],width),dtype=dtype,buffer=data,
                          offset=start+v.get('byteOffset',0)+a.get('byteOffset',0),
                          strides=(v.get('byteStride',width*dtype.itemsize),dtype.itemsize))
        if a.get('normalized',False):
            if dtype.kind not in 'iu':
                raise ValueError('invalid normalized accessor')
            info=np.iinfo(dtype)
            values=np.maximum(values.astype(np.float64)/info.max,-1.)
        cache[i]=values
        return values
    faces=[]; uv=[]; normals=[]; mat_ids=[]; pivots=[]; count=0
    def visit(i,parent,depth):
        nonlocal count
        if depth>32:
            raise ValueError('transform depth')
        node=g['nodes'][i]; matrix=parent@node_matrix(node)
        if not np.isfinite(matrix).all() or np.max(np.abs(matrix))>MAX_ABS:
            raise ValueError('world transform bound')
        if 'mesh' in node:
            pivots.append(matrix[:3,3].copy())
            for p in g['meshes'][node['mesh']]['primitives']:
                a=p['attributes']; raw=accessor(a['POSITION'])
                ix=accessor(p['indices']).reshape(-1) if 'indices' in p else np.arange(len(raw))
                if ix.dtype.kind not in 'iu':
                    raise ValueError('non-integer index accessor')
                ix=ix.reshape(-1,3)
                count+=len(ix)
                if count>MAX_TRIANGLES:
                    raise ValueError('instantiated triangle budget')
                xyz=raw.astype(np.float64)@matrix[:3,:3].T+matrix[:3,3]
                if not np.isfinite(xyz).all() or np.max(np.abs(xyz))>MAX_ABS:
                    raise ValueError('world position bound')
                faces.append(xyz[ix])
                if 'TEXCOORD_0' in a:
                    v=accessor(a['TEXCOORD_0']).astype(np.float64)
                    if v.shape[1]!=2 or not np.isfinite(v).all() or np.max(np.abs(v))>1e5:
                        raise ValueError('UV range/shape')
                    uv.append(v[ix])
                else:
                    uv.append(np.full((len(ix),3,2),np.nan))
                if 'NORMAL' in a:
                    v=accessor(a['NORMAL']).astype(np.float64)
                    if v.shape[1]!=3 or not np.isfinite(v).all() or np.max(np.abs(v))>1e5:
                        raise ValueError('normal range/shape')
                    v=v@np.linalg.inv(matrix[:3,:3])
                    length=np.linalg.norm(v,axis=1)
                    if np.any(length<1e-12) or not np.isfinite(length).all():
                        raise ValueError('degenerate authored normal')
                    normals.append((v/length[:,None])[ix])
                else:
                    normals.append(np.full((len(ix),3,3),np.nan))
                mat_ids.append(np.full(len(ix),p.get('material',-1),dtype=np.int32))
        for child in node.get('children',[]):
            visit(child,matrix,depth+1)
    for i in g['scenes'][0]['nodes']:
        visit(i,np.eye(4),0)
    if count!=report['triangles']:
        raise ValueError('admission/decoder triangle disagreement')
    return dict(triangles=np.concatenate(faces),uv=np.concatenate(uv),normals=np.concatenate(normals),
                material=np.concatenate(mat_ids),pivots=np.asarray(pivots),g=g,data=data,start=start,
                identity={'sha256':digest(data),'bytes':len(data),'triangles':count},admission=report)


def load(path):
    data=read_bounded(path)
    return decode_admitted(data,admit(data))


def appearance(asset):
    """Single effective material/base-colour texture subset; no shading claims."""
    g=asset['g']; ids=np.unique(asset['material'])
    if len(ids)!=1:
        return None,'multiple effective materials unsupported for appearance'
    m=g.get('materials',[])[int(ids[0])] if ids[0]>=0 else {}
    p=m.get('pbrMetallicRoughness',{}); tex=p.get('baseColorTexture')
    # Unsupported maps/vertex colours/extensions must not masquerade as equivalence.
    if any(k in m for k in ('normalTexture','occlusionTexture','emissiveTexture','extensions')) or 'metallicRoughnessTexture' in p or any(k.startswith('COLOR_') for mesh in g['meshes'] for prim in mesh['primitives'] for k in prim['attributes']):
        return None,'additional material channels or vertex colours unsupported'
    if m.get('alphaMode','OPAQUE')!='OPAQUE' or p.get('extensions'):
        return None,'non-opaque or extended material unsupported'
    raw_factor=p.get('baseColorFactor',[1,1,1,1])
    if type(raw_factor)!=list or not all(type(x) in (int,float) for x in raw_factor):
        raise ValueError('base colour factor')
    factor=np.asarray(raw_factor,dtype=np.float64)
    if factor.shape!=(4,) or not np.isfinite(factor).all() or np.any((factor<0)|(factor>1)):
        raise ValueError('base colour factor')
    material={'factor':factor.tolist(),'metallic':p.get('metallicFactor',1),'roughness':p.get('roughnessFactor',1),
              'doubleSided':m.get('doubleSided',False),'emissive':m.get('emissiveFactor',[0,0,0])}
    if not all(type(material[k]) in (int,float) and np.isfinite(material[k]) and 0<=material[k]<=1 for k in ('metallic','roughness')) or type(material['doubleSided'])!=bool:
        raise ValueError('invalid material parameters')
    if not isinstance(material['emissive'],list) or len(material['emissive'])!=3 or not all(type(x) in (int,float) and np.isfinite(x) and 0<=x<=1 for x in material['emissive']):
        raise ValueError('invalid emissive factor')
    if tex is None:
        return dict(factor=factor,material=material,image=None,wrap=[10497,10497]),None
    if tex.get('texCoord',0)!=0 or tex.get('extensions') or not np.isfinite(asset['uv']).all():
        return None,'base colour requires finite TEXCOORD_0 with no transform'
    t=g['textures'][tex['index']]
    if t.get('extensions'):
        return None,'extended texture source unsupported'
    sampler=g.get('samplers',[])[t['sampler']] if 'sampler' in t else {}
    wrap=[sampler.get('wrapS',10497),sampler.get('wrapT',10497)]
    if any(x not in (10497,33071,33648) for x in wrap):
        return None,'unsupported wrap mode'
    im=g['images'][t['source']]; view=g['bufferViews'][im['bufferView']]
    offset=asset['start']+view.get('byteOffset',0)
    with Image.open(io.BytesIO(asset['data'][offset:offset+view['byteLength']])) as image:
        expected=asset['admission']['images'][t['source']]
        if image.size!=(expected['width'],expected['height']) or max(image.size)>4096 or getattr(image,'n_frames',1)!=1:
            raise ValueError('decoded image header disagreement')
        if image.format not in ('PNG','JPEG','WEBP'):
            raise ValueError('unsupported image decoder')
        pixels=np.array(image.convert('RGBA'),dtype=np.uint8)
    material['sampler']={'wrap':wrap,'mag':sampler.get('magFilter'),'min':sampler.get('minFilter')}
    return dict(factor=factor,material=material,image=pixels,wrap=wrap),None


def srgb_linear(value):
    return np.where(value<=.04045,value/12.92,((value+.055)/1.055)**2.4)


def sample_color(app,uv):
    if app['image'] is None:
        return np.broadcast_to(app['factor'][:3],(len(uv),3)).copy()
    image=app['image']; h,w=image.shape[:2]
    coords=uv*np.array([w,h])-.5
    lower=np.floor(coords).astype(np.int64); frac=coords-lower
    def wrap(i,n,mode):
        if mode==33071: return np.clip(i,0,n-1)
        if mode==10497: return i%n
        k=i%(2*n); return np.where(k<n,k,2*n-1-k)
    out=np.zeros((len(uv),3))
    for dx,dy in ((0,0),(1,0),(0,1),(1,1)):
        x=wrap(lower[:,0]+dx,w,app['wrap'][0]); y=wrap(lower[:,1]+dy,h,app['wrap'][1])
        weight=(frac[:,0] if dx else 1-frac[:,0])*(frac[:,1] if dy else 1-frac[:,1])
        out+=srgb_linear(image[y,x,:3]/255.)*weight[:,None]
    return out*app['factor'][:3]


def texture_metric(a,b):
    if a['image'] is None or b['image'] is None:
        return None
    h,w=np.minimum(a['image'].shape[:2],b['image'].shape[:2])
    def resize(x):
        return np.asarray(Image.fromarray(x).resize((int(w),int(h)),Image.Resampling.BILINEAR),dtype=np.uint8)
    x,y=resize(a['image']),resize(b['image']); absolute=squared=0.
    for row in range(0,h,128):
        delta=(x[row:row+128].astype(np.float64)-y[row:row+128])/255.
        absolute+=float(np.abs(delta).sum()); squared+=float(np.square(delta).sum())
    mse=squared/x.size
    return {'resolution':[int(w),int(h)],'mae':absolute/x.size,
            'psnrDb':float(-10*np.log10(mse)) if mse else None,'identical':mse==0}
