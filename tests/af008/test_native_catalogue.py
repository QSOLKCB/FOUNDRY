# SPDX-License-Identifier: Apache-2.0
"""Real static GLBs, native Bun admission and AF-002/003 comparison."""
import copy
from pathlib import Path
import tempfile
import unittest

from af008 import catalogue as c, store as s
from scripts.smoke_optimisation import fixture, smoke_profile


def task(path, **extra):
    return dict(operation='inspect',kind='static',source=str(path),category='prop',origin='original grid',
                author='FOUNDRY',licence='Apache-2.0',licenceStatus='DECLARED') | extra


class NativeCatalogueTests(unittest.TestCase):
    def test_native_mixed_batch_and_actual_comparison(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);a=root/'original.glb';b=root/'reduced.glb';bad=root/'bad.glb'
            fixture(a,16);fixture(b,8);bad.write_bytes(b'bad')
            originals=(a.read_bytes(),b.read_bytes())
            store=s.Store.create(root/'catalogue')
            profile=c.default_project();profile['equivalence']=smoke_profile()
            profile['optimisation']['targets']=[{'triangles':128,'dimension':512}]
            items=[task(a),task(bad),task(a,operation='compare',candidate=str(b)),task(a)]
            c.create_job(store,'native',{'format':'foundry.catalogue-batch.v1','items':items},profile)
            r=c.run_job(store,'native')
            self.assertEqual(r['counts'],{'COMPLETE':3,'REJECTED':0,'FAILED':1,'CORRUPT':0})
            rows=c.search(store)['entries']
            self.assertEqual([x['role'] for x in rows],['source','source','derived','source'])
            derived=rows[2];self.assertEqual(derived['metrics']['triangles'],128)
            evidence=s.unseal(s.decode(store.get(derived['evidenceSha256'])))
            self.assertEqual(evidence['assessment']['equivalence']['numericalDisposition'],'PASS')
            self.assertEqual((a.read_bytes(),b.read_bytes()),originals)
            self.assertEqual(c.audit(store)['issues'],[])
            self.assertEqual(c.export_local(store,[derived['entryId']],root/'export')['scope'],'local-only')
