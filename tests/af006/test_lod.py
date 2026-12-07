# SPDX-License-Identifier: Apache-2.0
import copy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from af003 import engine as e
from af006 import engine as lod
from scripts.smoke_optimisation import fixture, smoke_profile


def plan():
    p=copy.deepcopy(lod.DEFAULT)
    p['levels'][0]['budget'].update(triangles=128,dimension=512)
    p['levels'][1]['budget'].update(triangles=32,dimension=512)
    return p


class LODTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.folder=Path(self.tmp.name)
        self.paths=[self.folder/f'grid-{n}.glb' for n in (16,8,4)]
        for path,side in zip(self.paths,(16,8,4)): fixture(path,side)
        self.original=[p.read_bytes() for p in self.paths]
        self.profile=smoke_profile()

    def test_ordered_plan_validation(self):
        self.assertEqual(lod.validate_plan(plan()),plan())
        for mutate in (
            lambda p:p['levels'][1]['budget'].update(triangles=129),
            lambda p:p['levels'][1]['budget'].update(bytes=8388609),
            lambda p:p['levels'][1].update(exitM=5),
            lambda p:p['levels'][0].update(exitM=6),
            lambda p:p.update(minDwellFrames=True),
            lambda p:p.update(maxSurfaceErrorM=float('nan')),
            lambda p:p.update(timeoutSeconds=0),
            lambda p:p.update(levels=[])):
            p=plan();mutate(p)
            with self.assertRaises(ValueError):lod.validate_plan(p)

    def test_actual_fresh_pairs_and_sealed_manifest(self):
        out=self.folder/'family'
        r=lod.evaluate(self.paths[0],out,plan(),self.profile,self.paths[1:])
        self.assertEqual(r['numericalDisposition'],'PASS',r)
        e.unseal(r)
        self.assertEqual([x['metrics']['triangles'] for x in r['levels']],[512,128,32])
        for row in r['levels'][1:]:
            for kind in ('original','adjacent'):
                self.assertTrue(e.numerical_pass(row[kind]['equivalence']))
        self.assertEqual(r['levels'][2]['adjacent']['equivalence']['source']['sha256'],r['levels'][1]['sha256'])
        self.assertEqual(r['levels'][2]['original']['equivalence']['source']['sha256'],r['sourceSha256'])
        raw=e.read_json(out/'manifest.json')
        self.assertEqual(e.digest(raw['payload'].encode()),raw['payloadSha256'])
        m=json.loads(raw['payload'])
        self.assertEqual(m['assessmentSha256'],r['receiptSha256'])
        self.assertEqual(m['disposition'],'local-preview-only')
        self.assertEqual(r['visualReview'],'NOT RUN')
        self.assertEqual([p.read_bytes() for p in self.paths],self.original)
        with self.assertRaises(FileExistsError):
            lod.evaluate(self.paths[0],out,plan(),self.profile,self.paths[1:])

    def test_budget_and_missing_surface_fail_closed(self):
        out=self.folder/'bad-order'
        r=lod.evaluate(self.paths[0],out,plan(),self.profile,[self.paths[2],self.paths[1]])
        self.assertEqual(r['numericalDisposition'],'FAIL')
        self.assertIn('strict triangle reduction',r['levels'][2]['budgetIssues'])
        self.assertFalse((out/'manifest.json').exists())
        # Same valid GLB structure but translated mesh, independently re-admitted.
        import struct
        b=self.original[2];n=struct.unpack_from('<I',b,12)[0]
        g=json.loads(b[20:20+n]);g['nodes'][0]['translation']=[.1,0,0]
        raw=b[28+n:];j=json.dumps(g,separators=(',',':')).encode();j+=b' '*(-len(j)%4)
        fault=self.folder/'shifted.glb'
        fault.write_bytes(struct.pack('<III',0x46546c67,2,28+len(j)+len(raw))+struct.pack('<II',len(j),0x4e4f534a)+j+struct.pack('<II',len(raw),0x004e4942)+raw)
        out=self.folder/'bad-surface'
        r=lod.evaluate(self.paths[0],out,plan(),self.profile,[self.paths[1],fault])
        self.assertEqual(r['numericalDisposition'],'FAIL')
        self.assertEqual(r['levels'][2]['original']['equivalence']['checks']['bounds']['status'],'FAIL')
        self.assertEqual(r['levels'][2]['adjacent']['equivalence']['checks']['bounds']['status'],'FAIL')
        self.assertFalse((out/'manifest.json').exists())

    def test_generation_uses_original_snapshot_and_preserves_source(self):
        outputs=iter(self.original[1:])
        def transform(exe,src,dst,target,timeout):
            self.assertEqual(src.read_bytes(),self.original[0])
            dst.write_bytes(next(outputs))
        exe=Path(sys.executable).resolve()
        with exe.open('rb') as f: sha=hashlib.file_digest(f,'sha256').hexdigest()
        with patch.object(e,'blender_info',return_value=(exe,{'backend':'TEST-DOUBLE','binarySha256':sha})),patch.object(e,'transform',side_effect=transform):
            r=lod.evaluate(self.paths[0],self.folder/'generated',plan(),self.profile)
        self.assertEqual(r['numericalDisposition'],'PASS')
        self.assertEqual(self.paths[0].read_bytes(),self.original[0])
        self.assertEqual(r['backend']['backend'],'TEST-DOUBLE')

    def test_invalid_input_and_source_frame_reject(self):
        p=copy.deepcopy(self.profile);p['frame']={'mode':'source-height','targetHeightM':1.8}
        with self.assertRaises(ValueError):
            lod.evaluate(self.paths[0],self.folder/'bad-frame',plan(),p,self.paths[1:])
        with self.assertRaises(ValueError):
            lod.evaluate(self.paths[0],self.folder/'missing',plan(),self.profile,[self.paths[1]])
        bad=self.folder/'invalid.glb';bad.write_bytes(b'broken')
        out=self.folder/'malformed'
        r=lod.evaluate(self.paths[0],out,plan(),self.profile,[bad,self.paths[2]])
        self.assertEqual(r['numericalDisposition'],'FAIL')
        self.assertFalse((out/'manifest.json').exists())

    def test_adjacent_only_error_blocks_individually_eligible_levels(self):
        import struct
        shifted=[]
        for data,z in zip(self.original[1:],(.00075,-.00075)):
            n=struct.unpack_from('<I',data,12)[0]
            g=json.loads(data[20:20+n]);g['nodes'][0]['translation']=[0,0,z]
            raw=data[28+n:];j=json.dumps(g,separators=(',',':')).encode();j+=b' '*(-len(j)%4)
            path=self.folder/f'shift-{z}.glb'
            path.write_bytes(struct.pack('<III',0x46546c67,2,28+len(j)+len(raw))+struct.pack('<II',len(j),0x4e4f534a)+j+struct.pack('<II',len(raw),0x004e4942)+raw)
            shifted.append(path)
        out=self.folder/'adjacent-only'
        r=lod.evaluate(self.paths[0],out,plan(),self.profile,shifted)
        self.assertTrue(e.numerical_pass(r['levels'][1]['original']['equivalence']))
        self.assertTrue(e.numerical_pass(r['levels'][2]['original']['equivalence']))
        self.assertEqual(r['levels'][2]['adjacent']['equivalence']['checks']['surfaceP95']['status'],'FAIL')
        self.assertEqual(r['numericalDisposition'],'FAIL')
        self.assertFalse((out/'manifest.json').exists())
