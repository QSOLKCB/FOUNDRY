# SPDX-License-Identifier: Apache-2.0
"""Native filesystem/receipt tests with an explicitly injected inspection worker."""
import copy
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from af008 import catalogue as c, store as s, worker


def task(path, **extra):
    return dict(operation='inspect',kind='static',source=str(path),category='prop',
                origin='original synthetic fixture',author=None,licence=None,licenceStatus='UNKNOWN') | extra


def spec(*items):
    return {'format':'foundry.catalogue-batch.v1','items':list(items)}


def inspect(data, kind, timeout):
    if data.startswith(b'bad'):raise ValueError('synthetic admission failure')
    m=dict.fromkeys(c.METRICS,0)
    m.update(triangles=4,vertices=4,bytes=len(data),primitives=1,bufferViewBytes=12)
    return {'format':'foundry.catalogue-inspection.v1','sha256':s.digest(data),'kind':kind,
            'metrics':m,'pixels':0,'texturePixels':0,'rig':None,'runtime':{'bun':'TEST-DOUBLE'}}


def eq(a,b,status='PASS',profile=None):
    # Test-double receipt shape only, not actual numerical evidence.
    checks={k:{'status':'PASS'} for k in ('bounds','pivot','area','degeneracy','surfaceP95','surfaceMaximum',
                                        'faceNormals','authoredNormals','silhouette','material','texture','surfaceColor')}
    return s.seal({'format':'foundry.equivalence.v1','source':{'sha256':a},'candidate':{'sha256':b},
                   'numericalDisposition':status,'checks':checks,'admission':[{'status':'PASS'},{'status':'PASS'}],
                   'profile':profile,'profileSha256':s.digest(s.canonical(profile))})


class CatalogueTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);self.store=s.Store.create(self.root/'catalogue')
        self.a=self.root/'a.glb';self.a.write_bytes(b'original fixture A')
        self.b=self.root/'b.glb';self.b.write_bytes(b'original fixture B')
        self.bad=self.root/'bad.glb';self.bad.write_bytes(b'bad fixture')
        self.project=c.default_project()
        p=patch.object(worker,'inspect',side_effect=inspect);self.ins=p.start();self.addCleanup(p.stop)

    def create(self,name,*items):
        return c.create_job(self.store,name,spec(*items),self.project)

    def test_mixed_batch_deduplication_and_order(self):
        self.create('mixed',task(self.a),task(self.bad),task(self.a,category='enemy',origin='second provenance'),task(self.root/'missing.glb'),task(self.b))
        r=c.run_job(self.store,'mixed')
        self.assertEqual(r['counts'],{'COMPLETE':3,'REJECTED':0,'FAILED':2,'CORRUPT':0})
        rows=c.search(self.store)['entries']
        self.assertEqual([e['entryId'] for e in rows],['mixed:000:00','mixed:002:00','mixed:004:00'])
        self.assertEqual(rows[0]['sha256'],rows[1]['sha256'])
        self.assertEqual(rows[0]['inspectionSha256'],rows[1]['inspectionSha256'])
        self.assertEqual(c.search(self.store,category='enemy')['entries'],[rows[1]])
        self.assertEqual(c.search(self.store,query='second provenance')['entries'],[rows[1]])
        self.assertEqual(c.search(self.store,query='b.glb')['entries'],[rows[2]])
        self.assertEqual([x['status'] for x in c.job_status(self.store,'mixed')['items']],['COMPLETE','FAILED','COMPLETE','FAILED','COMPLETE'])
        self.assertEqual(c.search(self.store,licence='UNKNOWN',budget='PASS',role='source')['matched'],3)
        self.assertEqual(c.audit(self.store)['issues'],[])
        self.assertTrue(self.bad.exists()) # malformed original never deleted

    def test_restart_uses_snapshot_not_mutable_original_and_retains_receipt(self):
        self.create('resume',task(self.a),task(self.b))
        r=c.run_job(self.store,'resume',1);self.assertEqual(r['remaining'],1)
        p=self.store.job('resume')/'item-000.json';old=p.read_bytes()
        self.b.write_bytes(b'changed after capture')
        r=c.run_job(self.store,'resume');self.assertEqual(r['processedThisRun'],1)
        self.assertEqual(p.read_bytes(),old)
        rows=c.search(self.store)['entries']
        self.assertEqual(rows[1]['sha256'],s.digest(b'original fixture B'))
        self.assertEqual(c.run_job(self.store,'resume')['processedThisRun'],0)
        self.assertEqual(self.b.read_bytes(),b'changed after capture')

    def test_cancellation_leaves_pending_and_resumes(self):
        self.create('cancel',task(self.a),task(self.b))
        c.run_job(self.store,'cancel',1)
        with patch.object(worker,'inspect',side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):c.run_job(self.store,'cancel')
        self.assertEqual(c.audit(self.store)['pending'],['cancel:001'])
        self.assertEqual(c.run_job(self.store,'cancel')['counts']['COMPLETE'],2)

    def test_corrupt_record_does_not_hide_unrelated_completed_entries(self):
        self.create('corrupt',task(self.a),task(self.b),task(self.a))
        c.run_job(self.store,'corrupt',2)
        path=self.store.job('corrupt')/'item-000.json'
        path.write_bytes(b'{"bad":true}')
        r=c.run_job(self.store,'corrupt')
        self.assertEqual(r['counts']['CORRUPT'],1);self.assertEqual(r['counts']['COMPLETE'],2)
        result=c.search(self.store)
        self.assertEqual([x['entryId'] for x in result['entries']],['corrupt:001:00','corrupt:002:00'])
        self.assertEqual(len(result['issues']),1)
        self.assertEqual(path.read_bytes(),b'{"bad":true}')
        self.assertTrue(c.audit(self.store)['issues'])
        with self.assertRaises(ValueError):c.export_local(self.store,['corrupt:000:00'],self.root/'invalid-export')

    def test_corrupt_object_and_incomplete_job_detected_without_deletion(self):
        self.create('bytes',task(self.a));c.run_job(self.store,'bytes')
        sha=s.digest(self.a.read_bytes());self.store.object_path(sha).write_bytes(b'changed')
        self.store.new_job('interrupted')
        orphan=self.store.put(b'orphan from cancelled job')
        report=c.audit(self.store)
        self.assertTrue(report['issues']);self.assertIn(orphan,report['unreferencedObjects'])
        self.assertEqual(report['deleted'],0);self.assertEqual(self.store.get(orphan),b'orphan from cancelled job')
        self.assertTrue(self.a.exists())
        self.assertEqual(c.search(self.store)['entries'],[])

    def test_selected_export_is_deterministic_and_public_blocked(self):
        self.create('export',task(self.a),task(self.a,licenceStatus='RESTRICTED'))
        c.run_job(self.store,'export')
        ids=['export:001:00','export:000:00']
        out=self.root/'exported';r=c.export_local(self.store,ids,out)
        self.assertEqual([e['entryId'] for e in r['entries']],list(reversed(ids)))
        s.unseal(r)
        self.assertEqual(len({x['sha256'] for x in r['objects']}),len(r['objects']))
        for item in r['objects']:
            raw=(out/item['path']).read_bytes();self.assertEqual(s.digest(raw),item['sha256'])
        r2=c.export_local(self.store,list(reversed(ids)),self.root/'exported-2')
        self.assertEqual(r,r2)
        with self.assertRaises(FileExistsError):c.export_local(self.store,ids,out)
        with self.assertRaises(ValueError):c.export_local(self.store,ids,self.root/'public','public')
        self.assertFalse((self.root/'public').exists())

    def test_profile_pin_budget_and_lock(self):
        self.project['optimisation']['budget']['triangles']=3
        self.project['optimisation']['targets']=[{'triangles':3,'dimension':512}]
        self.create('budget',task(self.a));c.run_job(self.store,'budget')
        self.assertEqual(c.search(self.store,budget='FAIL')['entries'][0]['budgetIssues'],['triangles'])
        with self.store.lock():
            with self.assertRaises(ValueError):
                with self.store.lock():pass
        with patch.object(c,'implementation',return_value={'changed':'yes'}):
            with self.assertRaises(ValueError):c.run_job(self.store,'budget')
        p=copy.deepcopy(self.project);p['optimisation']['repeat']=True
        with self.assertRaises(ValueError):c.validate_project(p)
        with self.assertRaises(ValueError):c.create_job(self.store,'../outside',spec(task(self.a)),self.project)

    def test_historical_promotion_is_not_approval(self):
        a,b=map(lambda p:s.digest(p.read_bytes()),(self.a,self.b))
        receipt=self.root/'promotion.json'
        body={'format':'foundry.promotion.v1','sourceSha256':a,'candidateSha256':b,
              'freshEquivalence':eq(a,b),
              'review':{'sourceSha256':a,'candidateSha256':b,'visual':{'status':'PASS'},'intendedUse':{'status':'PASS'}},
              'disposition':'redistribution'}
        receipt.write_bytes(s.canonical(s.seal(body)))
        self.create('historic',task(self.a,operation='register-promotion',candidate=str(self.b),promotionReceipt=str(receipt)))
        self.assertEqual(c.run_job(self.store,'historic')['counts']['COMPLETE'],1)
        e=c.search(self.store,role='promoted-record')['entries'][0]
        self.assertEqual(e['scope'],'local-only');self.assertEqual(e['reviewDisposition'],'RECORDED PROMOTION (HISTORICAL)')
        with self.assertRaises(ValueError):c.export_local(self.store,[e['entryId']],self.root/'public','public')

    def test_comparison_receipt_and_rejected_candidate(self):
        # Inject the existing worker boundary, not a numerical PASS claim.
        a,b=map(lambda p:s.digest(p.read_bytes()),(self.a,self.b))
        def numerical(op,src,candidate,output,plan,profile,timeout):
            self.assertEqual(src.read_bytes(),self.a.read_bytes())
            self.assertEqual(candidate.read_bytes(),self.b.read_bytes())
            return 2,s.seal({'format':'foundry.optimisation-assessment.v1','sourceSha256':a,'plan':plan,
                'assessment':{'candidateSha256':b,'metrics':inspect(candidate.read_bytes(),'static',timeout)['metrics'],
                              'budgetIssues':[],'eligible':False,'equivalence':eq(a,b,'FAIL',profile)}})
        # This source-level orchestration test needs no AF-002 dependencies.
        validate=c.validate_project
        with patch.object(c,'validate_project',side_effect=lambda p,numerical=False:validate(p,False)),patch.object(worker,'numerical',side_effect=numerical):
            self.create('comparison',task(self.a,operation='compare',candidate=str(self.b)))
            r=c.run_job(self.store,'comparison')
        self.assertEqual(r['counts']['REJECTED'],1)
        self.assertEqual(c.search(self.store,role='rejected')['entries'][0]['sha256'],b)
        self.assertEqual(c.search(self.store,role='derived')['entries'],[])

    def test_subprocess_timeout_kills_group(self):
        import sys
        with self.assertRaises(subprocess.TimeoutExpired):
            worker.run([sys.executable,'-c','import time;time.sleep(10)'],timeout=.1)

    def test_optimisation_trial_inventory_and_worker_failure_are_independent(self):
        a,b=map(lambda p:s.digest(p.read_bytes()),(self.a,self.b))
        def sweep(op,src,candidate,output,plan,profile,timeout):
            output.mkdir();(output/'pending').mkdir()
            (output/'pending'/'t01-r01.glb').write_bytes(self.b.read_bytes())
            row={'id':'t01-r01','target':plan['targets'][0],'repeat':1,'asset':'pending/t01-r01.glb','eligible':True,'candidateSha256':b,
                 'metrics':inspect(self.b.read_bytes(),'static',timeout)['metrics'],'budgetIssues':[],
                 'equivalence':eq(a,b,profile=profile)}
            return 0,s.seal({'format':'foundry.optimisation-sweep.v1','sourceSha256':a,'plan':plan,'profile':profile,'profileSha256':s.digest(s.canonical(profile)),'selected':'t01-r01','trials':[row]})
        validate=c.validate_project
        with patch.object(c,'validate_project',side_effect=lambda p,numerical=False:validate(p,False)),patch.object(worker,'numerical',side_effect=[subprocess.TimeoutExpired('test',1),]):
            self.create('sweep',task(self.a,operation='optimise'),task(self.b))
            r=c.run_job(self.store,'sweep')
            self.assertEqual(r['counts']['FAILED'],1);self.assertEqual(r['counts']['COMPLETE'],1)
        with patch.object(c,'validate_project',side_effect=lambda p,numerical=False:validate(p,False)),patch.object(worker,'numerical',side_effect=sweep):
            self.create('generated',task(self.a,operation='optimise'))
            self.assertEqual(c.run_job(self.store,'generated')['counts']['COMPLETE'],1)
        e=c.search(self.store,role='derived')['entries'][0]
        self.assertEqual(e['sha256'],b);self.assertEqual(e['trialId'],'t01-r01');self.assertEqual(self.store.get(b),self.b.read_bytes())
        self.assertEqual(c.audit(self.store)['issues'],[])

    def test_missing_mandatory_pair_checks_cannot_be_a_successful_entry(self):
        a,b=map(lambda p:s.digest(p.read_bytes()),(self.a,self.b))
        def numerical(op,src,candidate,output,plan,profile,timeout):
            malformed=s.seal({'format':'foundry.equivalence.v1','source':{'sha256':a},'candidate':{'sha256':b},'numericalDisposition':'PASS','profile':profile,'profileSha256':s.digest(s.canonical(profile))})
            return 0,s.seal({'format':'foundry.optimisation-assessment.v1','sourceSha256':a,'plan':plan,
                'assessment':{'candidateSha256':b,'metrics':inspect(candidate.read_bytes(),'static',timeout)['metrics'],
                              'budgetIssues':[],'eligible':True,'equivalence':malformed}})
        validate=c.validate_project
        with patch.object(c,'validate_project',side_effect=lambda p,numerical=False:validate(p,False)),patch.object(worker,'numerical',side_effect=numerical):
            self.create('incomplete',task(self.a,operation='compare',candidate=str(self.b)),task(self.a))
            result=c.run_job(self.store,'incomplete')
        self.assertEqual(result['counts']['FAILED'],1)
        self.assertEqual([e['entryId'] for e in c.search(self.store)['entries']],['incomplete:001:00'])
