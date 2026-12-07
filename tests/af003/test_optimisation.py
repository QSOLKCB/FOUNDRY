# SPDX-License-Identifier: Apache-2.0
import copy
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
from af003 import engine as e
from scripts.smoke_optimisation import fixture, smoke_profile

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'af002'))
from test_equivalence import synthetic, profile


def plan():
    return {'format':'foundry.optimisation-plan.v1','budget':dict(e.CAPS),
            'targets':[{'triangles':4,'dimension':512},{'triangles':2,'dimension':512}],
            'repeat':2,'timeoutSeconds':10}


def meshes():
    # Same square with 4 and 2 triangles; plus a missing-half fault.
    a,b,c,d,m=np.array([[0,0,0],[1,0,0],[1,1,0],[0,1,0],[.5,.5,0]])
    return [synthetic(t)[0] for t in ([ [a,b,m],[b,c,m],[c,d,m],[d,a,m] ],
                                      [[a,b,c],[a,c,d]],[[a,b,c]])]


def review(record):
    r=next(x for x in record['trials'] if x['id']==record['selected'])
    return {'format':'foundry.promotion-review.v1','sweepSha256':record['receiptSha256'],
            'sourceSha256':record['sourceSha256'],'candidateSha256':r['candidateSha256'],
            'equivalenceSha256':r['equivalence']['receiptSha256'],'profileSha256':record['profileSha256'],
            'reviewer':'TEST FIXTURE ONLY','visual':{'status':'PASS','evidence':'synthetic test only'},
            'intendedUse':{'status':'PASS','evidence':'synthetic test only'},
            'redistribution':{'status':'NOT RUN','evidence':'local test only','author':None,'source':None,'licence':None,'permissionEvidence':None},
            'scope':'local-only'}


class EngineTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.folder=Path(self.temp.name);self.a,self.b,self.bad=meshes()
        self.source=self.folder/'source.glb';self.source.write_bytes(self.a)
        exe=Path(sys.executable).resolve()
        with exe.open('rb') as f: binary=hashlib.file_digest(f,'sha256').hexdigest()
        self.backend=(exe,{'backend':'TEST-DOUBLE','binarySha256':binary})

    def run_sweep(self, outputs=None, p=None):
        outputs=iter(outputs or [self.a,self.a,self.b,self.b])
        def worker(exe,src,out,target,timeout):
            item=next(outputs)
            if isinstance(item,Exception):
                out.write_bytes(b'partial');raise item
            out.write_bytes(item)
        with patch.object(e,'blender_info',return_value=self.backend),patch.object(e,'transform',side_effect=worker):
            return e.sweep(self.source,self.folder/'run',p or plan(),profile())

    def test_planar_native_smoke_views(self):
        source=self.folder/'grid.glb';fixture(source)
        a=source.read_bytes();ar=e.admit(a)
        p=smoke_profile()
        self.assertEqual(len(p['views']),12)
        self.assertEqual(p['thresholds'],e.read_json(e.ROOT/'profiles/equivalence-default.json')['thresholds'])
        # Demonstrate the original false negative with the actual grid.
        old=e.read_json(e.ROOT/'profiles/equivalence-default.json')
        old.update(samples=p['samples'],resolution=p['resolution'])
        budget=plan();budget['budget']['triangles']=512
        for side in (16,8,4):
            candidate=self.folder/f'grid-{side}.glb';fixture(candidate,side)
            b=candidate.read_bytes();br=e.admit(b)
            result=e.assess(a,ar,b,br,budget,p)
            eq=result['equivalence']
            self.assertTrue(result['eligible'],eq['checks'])
            self.assertEqual(eq['checks']['silhouette']['status'],'PASS')
            self.assertTrue(all(row['union']>0 and row['iou']>=p['thresholds']['silhouetteMinIoU']
                                for row in eq['silhouettes']))
        old_eq=e.assess(a,ar,a,ar,budget,old)['equivalence']
        self.assertEqual(old_eq['checks']['silhouette']['status'],'NOT RUN')
        self.assertEqual([(r['yaw'],r['elevation']) for r in old_eq['silhouettes'] if r['iou'] is None],
                         [(90,0),(270,0)])
        # Corrected profile still rejects lost coverage, not just empty unions.
        decoded=e.decode_admitted(a,ar)
        bad=dict(decoded)
        for key in ('triangles','uv','normals','material'):
            bad[key]=decoded[key][:256]
        fault=e.compare(decoded,bad,p)
        self.assertEqual(fault['checks']['silhouette']['status'],'FAIL')
        self.assertEqual(fault['numericalDisposition'],'FAIL')

    def test_plan_bounds(self):
        for key,value in [('repeat',3),('timeoutSeconds',0),('targets',[])]:
            p=plan();p[key]=value
            with self.assertRaises(ValueError): e.validate_plan(p)
        p=plan();p['budget']['vertices']=True
        with self.assertRaises(ValueError): e.validate_plan(p)
        p=plan();p['targets'][1]=p['targets'][0]
        with self.assertRaises(ValueError): e.validate_plan(p)

    def test_selection_repeatability_and_promotion(self):
        record=self.run_sweep();self.assertEqual(record['selected'],'t02-r01')
        self.assertEqual([x['status'] for x in record['repeatability']],['IDENTICAL','IDENTICAL'])
        self.assertEqual(self.source.read_bytes(),self.a)
        e.unseal(record);rp=self.folder/'review.json';template=e.review_template(self.folder/'run',rp)
        self.assertEqual(template['visual']['status'],'NOT RUN')
        with self.assertRaises(ValueError): e.promote(self.source,self.folder/'run',rp,self.folder/'qualified')
        r=review(record);rp.write_text(json.dumps(r))
        out=self.folder/'qualified';result=e.promote(self.source,self.folder/'run',rp,out)
        self.assertEqual(result['disposition'],'local-only');self.assertEqual((out/'asset.glb').read_bytes(),self.b)
        self.assertEqual(e.read_json(out/'promotion.json'),result)
        with self.assertRaises(FileExistsError):e.promote(self.source,self.folder/'run',rp,out)
        self.assertEqual((out/'asset.glb').read_bytes(),self.b)

    def test_failure_timeout_missing_and_budget(self):
        record=self.run_sweep([subprocess.TimeoutExpired('test',1),subprocess.CalledProcessError(7,'test'),self.bad,self.a])
        self.assertIsNone(record['selected']); rows=record['trials']
        self.assertEqual(rows[0]['error'],'timeout');self.assertEqual(rows[1]['exitCode'],7)
        self.assertEqual(rows[2]['equivalence']['numericalDisposition'],'FAIL')
        self.assertIn('target triangles',rows[3]['budgetIssues'])
        self.assertFalse(list((self.folder/'run'/'pending').iterdir()))
        self.assertFalse(list((self.folder/'run').glob('.trial-*')))
        self.assertEqual(self.source.read_bytes(),self.a)

    def test_review_and_tamper(self):
        record=self.run_sweep(); r=review(record);rp=self.folder/'review.json';out=self.folder/'qualified'
        for change in [lambda x:x['visual'].update(status='NOT RUN'),lambda x:x.update(candidateSha256='0'*64),lambda x:x.update(scope='redistribution')]:
            bad=copy.deepcopy(r);change(bad);rp.write_text(json.dumps(bad))
            with self.assertRaises(ValueError): e.promote(self.source,self.folder/'run',rp,out)
            self.assertFalse(out.exists())
        rp.write_text(json.dumps(r)); candidate=self.folder/'run'/'pending'/'t02-r01.glb';candidate.write_bytes(self.bad)
        with self.assertRaises(ValueError):e.promote(self.source,self.folder/'run',rp,out)
        self.assertFalse(out.exists());candidate.write_bytes(self.b)
        # A valid digest is not an authenticated receipt; fresh comparison must block
        # a resealed fabricated PASS even with a matching fabricated review.
        forged=copy.deepcopy(record);row=next(x for x in forged['trials'] if x['id']==forged['selected'])
        br=e.admit(self.bad);metrics,_=e.inventory(self.bad,br)
        row['metrics']=metrics;row['candidateSha256']=e.digest(self.bad)
        eq=e.unseal(row['equivalence']);eq['candidate']['sha256']=e.digest(self.bad);row['equivalence']=e.sealed(eq)
        forged=e.sealed(e.unseal(record)|{'trials':forged['trials']})
        # Keep ranking consistent: one triangle is now the selected minimum.
        candidate.write_bytes(self.bad);(self.folder/'run'/'sweep.json').write_bytes(e.canonical(forged))
        rp.write_text(json.dumps(review(forged)))
        with self.assertRaisesRegex(ValueError,'fresh equivalence'):e.promote(self.source,self.folder/'run',rp,out)
        self.assertFalse(out.exists())

    def test_missing_normals_and_extended_budget_block(self):
        ar=e.admit(self.a);b=synthetic(normals=np.tile([0,0,1],(6,1)))[0]
        # Source has four triangles, candidate two; normals differ in presence.
        br=e.admit(b);p=plan();p['budget']['vertices']=1
        result=e.assess(self.a,ar,b,br,p,profile())
        self.assertIn('vertices',result['budgetIssues']);self.assertEqual(result['equivalence']['numericalDisposition'],'NOT RUN')
        self.assertFalse(result['eligible'])

    def test_source_mutation_and_exclusive_publication(self):
        def worker(exe,src,out,target,timeout):
            self.source.write_bytes(self.bad);out.write_bytes(self.b)
        with patch.object(e,'blender_info',return_value=self.backend),patch.object(e,'transform',side_effect=worker):
            with self.assertRaises(RuntimeError):e.sweep(self.source,self.folder/'run',plan(),profile())
        self.assertFalse((self.folder/'run'/'sweep.json').exists())
        path=self.folder/'exclusive';e.publish(path,b'a')
        with self.assertRaises(FileExistsError): e.publish(path,b'b')
        self.assertEqual(path.read_bytes(),b'a')

    def test_existing_assessment_no_overwrite(self):
        candidate=self.folder/'candidate.glb';candidate.write_bytes(self.b);path=self.folder/'assessment.json'
        result=e.assess_existing(self.source,candidate,path,plan(),profile())
        self.assertTrue(result['assessment']['eligible']);self.assertEqual(e.read_json(path),result)
        with self.assertRaises(FileExistsError):e.assess_existing(self.source,candidate,path,plan(),profile())
        with self.assertRaises(ValueError):e.assess_existing(self.source,candidate,self.folder/'wrong.json',plan(),profile(),revenant=True)

    def test_real_subprocess_timeout_and_failure(self):
        fake=self.folder/'fake-blender';target={'triangles':2,'dimension':512}
        fake.write_text('#!'+sys.executable+'\nimport time;time.sleep(2)\n');fake.chmod(0o700)
        with self.assertRaises(subprocess.TimeoutExpired):
            e.transform(fake,self.source,self.folder/'candidate.glb',target,.05)
        fake.write_text('#!'+sys.executable+'\nraise SystemExit(7)\n')
        with self.assertRaises(subprocess.CalledProcessError) as result:
            e.transform(fake,self.source,self.folder/'candidate.glb',target,2)
        self.assertEqual(result.exception.returncode,7)

    def test_all_extended_budgets_and_preview_limit(self):
        metrics=dict(e.CAPS);budget=dict(e.CAPS);report={'pixels':16*e.MIB,'texturePixels':16*e.MIB}
        self.assertEqual(e.budget_issues(metrics,budget,report),[])
        for key in budget:
            self.assertEqual(e.budget_issues(metrics|{key:budget[key]+1},budget,report),[key])
        self.assertEqual(e.budget_issues(metrics,budget,report|{'texturePixels':16*e.MIB+1}),['preview pixel budget'])


if __name__=='__main__': unittest.main()
