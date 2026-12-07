# SPDX-License-Identifier: Apache-2.0
import copy
import io
import json
import struct
import subprocess
import sys
import tempfile
import hashlib
import shutil
import unittest
from pathlib import Path
import numpy as np
from PIL import Image
from af002.assets import decode_admitted, digest, sample_color, node_matrix, texture_metric
from af002.geometry import BVH, surface, sample, silhouettes
from af002.compare import compare, DEFAULT, canonical, validate


def synthetic(triangles=None, *, uv=None, normals=None, translation=None, image=None, flip_uv=False):
    if triangles is None:
        triangles=np.array([[[0.,0.,0.],[1.,0.,0.],[0.,1.,0.]],[[1.,0.,0.],[1.,1.,0.],[0.,1.,0.]]])
    triangles=np.asarray(triangles,dtype=np.float32)
    raw=bytearray(); views=[]; accessors=[]
    def view(data):
        while len(raw)%4: raw.append(0)
        views.append({'buffer':0,'byteOffset':len(raw),'byteLength':len(data)});raw.extend(data)
        return len(views)-1
    def attr(data,kind):
        data=np.asarray(data,dtype='<f4');width={'VEC3':3,'VEC2':2}[kind];data=data.reshape(-1,width)
        a={'bufferView':view(data.tobytes()),'componentType':5126,'count':len(data),'type':kind}
        if kind=='VEC3': a.update(min=data.min(axis=0).tolist(),max=data.max(axis=0).tolist())
        accessors.append(a);return len(accessors)-1
    attrs={'POSITION':attr(triangles,'VEC3')}
    if uv is not None:
        coords=np.asarray(uv,dtype=np.float32)
        if flip_uv: coords=1-coords
        attrs['TEXCOORD_0']=attr(coords,'VEC2')
    if normals is not None: attrs['NORMAL']=attr(normals,'VEC3')
    g={'asset':{'version':'2.0'},'scene':0,'scenes':[{'nodes':[0]}], 'nodes':[{'mesh':0}],
       'meshes':[{'primitives':[{'attributes':attrs}]}], 'accessors':accessors,'bufferViews':views}
    if translation is not None: g['nodes'][0]['translation']=translation
    image_reports=[]
    if image is not None:
        stream=io.BytesIO();Image.fromarray(image).save(stream,format='PNG')
        g['images']=[{'bufferView':view(stream.getvalue()),'mimeType':'image/png'}]
        g['textures']=[{'source':0}];g['materials']=[{'pbrMetallicRoughness':{'baseColorTexture':{'index':0}}}]
        g['meshes'][0]['primitives'][0]['material']=0
        image_reports=[{'width':image.shape[1],'height':image.shape[0]}]
    g['buffers']=[{'byteLength':len(raw)}]
    raw.extend(b'\0'*(-len(raw)%4));j=json.dumps(g,separators=(',',':')).encode();j+=b' '*(-len(j)%4)
    data=struct.pack('<III',0x46546c67,2,28+len(j)+len(raw))+struct.pack('<II',len(j),0x4e4f534a)+j+struct.pack('<II',len(raw),0x004e4942)+raw
    report={'sha256':digest(data),'bytes':len(data),'triangles':len(triangles),'images':image_reports}
    return bytes(data),report


def model(*args,**kw):
    return decode_admitted(*synthetic(*args,**kw))


def oracle(point,triangle):
    # Independent projection and three constrained segment candidates.
    a,b,c=triangle;u=b-a;v=c-a;n=np.cross(u,v);nn=n@n
    p=point-n*((point-a)@n)/nn
    coeff=np.linalg.lstsq(np.column_stack((u,v)),p-a,rcond=None)[0]
    options=[]
    if min(coeff)>=-1e-13 and coeff.sum()<=1+1e-13: options.append(p)
    for x,y in ((a,b),(b,c),(c,a)):
        d=y-x;options.append(x+d*np.clip(((point-x)@d)/(d@d),0,1))
    return min(np.linalg.norm(point-x) for x in options)


def profile():
    p=copy.deepcopy(DEFAULT);p.update(samples=256,resolution=64,views=[[0,0],[45,30]])
    return p


class GeometryTests(unittest.TestCase):
    def test_bvh_oracle(self):
        rng=np.random.default_rng(8);tri=rng.normal(size=(73,3,3));points=rng.normal(size=(120,3))
        _,_,valid=surface(tri);tree=BVH(tri,valid);d,ids,w,_=tree.query(points)
        brute=np.array([min(oracle(p,t) for t in tri) for p in points])
        np.testing.assert_allclose(d,brute,rtol=1e-10,atol=1e-10)
        np.testing.assert_allclose(np.linalg.norm(points-np.einsum('ij,ijk->ik',w,tri[ids]),axis=1),d,atol=1e-12)
        np.testing.assert_allclose(w.sum(axis=1),1,atol=1e-12)

    def test_sampling_area_and_replay(self):
        tri=np.array([[[0.,0.,0.],[1,0,0],[0,1,0]],[[3.,0.,0.],[5,0,0],[3,2,0]]]);a,_,v=surface(tri)
        first=sample(tri,a,v,10000,2);second=sample(tri,a,v,10000,2)
        for x,y in zip(first,second): np.testing.assert_array_equal(x,y)
        self.assertLess(abs(np.mean(first[1]==1)-.8),.02)

    def test_identity_repeatability(self):
        a=model();r=compare(a,a,profile());self.assertEqual(r['numericalDisposition'],'PASS')
        self.assertEqual(canonical(r),canonical(compare(a,a,profile())))
        self.assertLess(r['directions'][0]['distanceM']['maximum'],1e-12)
        self.assertEqual(r['checks']['silhouette']['value'],1.)

    def test_translation_common_frame_and_pivot(self):
        a=model();b=model(translation=[0,0,.1]);p=profile();p['frame']={'mode':'source-height','targetHeightM':2}
        r=compare(a,b,p);self.assertEqual(r['numericalDisposition'],'FAIL')
        self.assertAlmostEqual(r['directions'][0]['distanceM']['mean'],.2,places=12)
        self.assertAlmostEqual(r['checks']['pivot']['value'],.2)
        self.assertEqual(r['checks']['bounds']['status'],'FAIL')

    def test_reversed_winding_and_missing_surface(self):
        a=model();t=a['triangles'];b=model(t[:,::-1]);r=compare(a,b,profile())
        self.assertEqual(r['checks']['faceNormals']['status'],'FAIL');self.assertAlmostEqual(r['checks']['faceNormals']['value'],180)
        r=compare(a,model(t[:1]),profile());self.assertEqual(r['checks']['area']['status'],'FAIL');self.assertEqual(r['checks']['silhouette']['status'],'FAIL')

    def test_retriangulation_and_scale(self):
        a=model();t=np.array([[[0,0,0],[1,0,0],[1,1,0]],[[0,0,0],[1,1,0],[0,1,0]]])
        r=compare(a,model(t),profile());self.assertEqual(r['numericalDisposition'],'PASS')
        self.assertEqual(compare(a,model(t*2),profile())['checks']['bounds']['status'],'FAIL')

    def test_degenerate_candidate(self):
        a=model();t=a['triangles'];r=compare(a,model(np.concatenate((t,t[:1]*0))),profile())
        self.assertEqual(r['degenerateFaces'],[0,1]);self.assertEqual(r['checks']['degeneracy']['status'],'FAIL')

    def test_normals_missing_block(self):
        a=model();n=np.tile([0.,0.,1.],(6,1));r=compare(a,model(normals=n),profile())
        self.assertEqual(r['checks']['authoredNormals']['status'],'NOT RUN');self.assertEqual(r['numericalDisposition'],'NOT RUN')
        self.assertEqual(compare(model(normals=n),model(normals=-n),profile())['checks']['authoredNormals']['status'],'FAIL')

    def test_uv_fault_and_texture_metric(self):
        t=model()['triangles'];uv=t[:,:,:2];im=np.zeros((8,8,4),np.uint8);im[:,:4,0]=255;im[:,4:,2]=255;im[:,:,3]=255
        a=model(uv=uv,image=im);b=model(uv=uv,image=im,flip_uv=True);r=compare(a,b,profile())
        self.assertEqual(r['checks']['texture']['status'],'PASS');self.assertEqual(r['checks']['surfaceColor']['status'],'FAIL')
        self.assertEqual(compare(a,a,profile())['numericalDisposition'],'PASS')

    def test_envelope_coverage_and_profile_rejection(self):
        p=profile();p['envelopes']=[{'name':'full','min':[-1,-1,-1],'max':[2,2,2],'yRegion':[-1,2]},{'name':'empty','min':[0,3,0],'max':[2,4,2],'yRegion':[3,4]}]
        r=compare(model(),model(),p);self.assertEqual(r['advisoryEnvelopes'][0][0]['coverage'],1);self.assertIsNone(r['advisoryEnvelopes'][0][1]['coverage'])
        p['samples']=100001
        with self.assertRaises(ValueError): validate(p)
        p=profile();del p['thresholds']['boundsM']
        with self.assertRaises(ValueError): validate(p)

    def test_matrix_contract_and_identity(self):
        np.testing.assert_allclose(node_matrix({'translation':[1,2,3]})[:3,3],[1,2,3])
        with self.assertRaises(ValueError): node_matrix({'rotation':[0,0,0,0]})
        data,report=synthetic();report['sha256']='0'*64
        with self.assertRaises(ValueError): decode_admitted(data,report)


    def test_texture_sampling_wrap_and_linear_colour(self):
        image=np.array([[[255,0,0,255],[0,0,255,255]]],np.uint8)
        app={'image':image,'factor':np.ones(4),'wrap':[10497,33071]}
        np.testing.assert_allclose(sample_color(app,np.array([[.25,.5],[.75,.5],[1.25,.5],[0.,.5]])),
                                   [[1,0,0],[0,0,1],[1,0,0],[.5,0,.5]],atol=1e-12)
        app['wrap']=[33648,33071]
        np.testing.assert_allclose(sample_color(app,np.array([[1.25,.5],[-.25,.5]])),[[0,0,1],[1,0,0]],atol=1e-12)
        app['wrap']=[33071,33071]
        np.testing.assert_allclose(sample_color(app,np.array([[-1,.5],[2,.5]])),[[1,0,0],[0,0,1]],atol=1e-12)

    def test_unsupported_material_blocks_not_run(self):
        a=model();b=model();b['material'][1]=1
        r=compare(a,b,profile());self.assertEqual(r['checks']['surfaceColor']['status'],'NOT RUN')
        self.assertEqual(r['numericalDisposition'],'NOT RUN')


class CLITests(unittest.TestCase):
    def test_cli_admission_hash_receipt_and_fail_closed(self):
        # Native Bun is mandatory in public CI. A missing executable is failure,
        # not a silently skipped integration test.
        self.assertIsNotNone(shutil.which('bun'))
        root=Path(__file__).resolve().parents[2]
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp);a=folder/'a.glb';b=folder/'b.glb';receipt=folder/'receipt.json';p=folder/'profile.json'
            data,_=synthetic();a.write_bytes(data);b.write_bytes(data);p.write_text(json.dumps(profile()))
            cmd=[sys.executable,str(root/'scripts/equivalence.py'),str(a),str(b),'--profile',str(p),'--receipt',str(receipt)]
            result=subprocess.run(cmd,cwd=root,capture_output=True,text=True,timeout=90)
            self.assertEqual(result.returncode,0,result.stderr)
            raw=receipt.read_bytes();r=json.loads(raw);seal=r.pop('receiptSha256')
            self.assertEqual(seal,hashlib.sha256(canonical(r)).hexdigest())
            self.assertEqual(r['source']['sha256'],digest(data));self.assertEqual(r['candidate']['sha256'],digest(data))
            self.assertEqual(r['numericalDisposition'],'PASS');self.assertEqual(r['visualReview'],'NOT RUN')
            self.assertTrue(all(x['status']=='PASS' for x in r['admission']))
            self.assertEqual(subprocess.run(cmd,cwd=root,capture_output=True,timeout=90).returncode,1)
            self.assertEqual(receipt.read_bytes(),raw)
            self.assertEqual(a.read_bytes(),data);self.assertEqual(b.read_bytes(),data)
            new=folder/'invalid.json';cmd[-1]=str(new);b.write_bytes(b'invalid')
            self.assertEqual(subprocess.run(cmd,cwd=root,capture_output=True,timeout=90).returncode,1)
            self.assertFalse(new.exists())
            b.write_bytes(data)
            self.assertEqual(subprocess.run(cmd+['--revenant'],cwd=root,capture_output=True,timeout=90).returncode,1)
            self.assertFalse(new.exists())


if __name__=='__main__': unittest.main()
