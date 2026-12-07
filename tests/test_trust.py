# SPDX-License-Identifier: Apache-2.0
import hashlib
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from scripts.serve import open_public, public_relative
from af009.package import build, verify, source_inventory
from af008.store import canonical


class TrustTests(unittest.TestCase):
    def test_descriptor_public_open_and_traversal(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'foundry').mkdir();(root/'foundry/glb.js').write_bytes(b'original')
            with open_public('foundry/glb.js',root) as f:self.assertEqual(f.read(),b'original')
            (root/'foundry/glb.js').unlink();(root/'secret').write_bytes(b'private')
            (root/'foundry/glb.js').symlink_to(root/'secret')
            with self.assertRaises(OSError):open_public('foundry/glb.js',root)
            (root/'foundry/glb.js').unlink();os.mkfifo(root/'foundry/glb.js')
            with self.assertRaises(ValueError):open_public('foundry/glb.js',root)
            (root/'foundry/glb.js').unlink();(root/'foundry').rmdir()
            (root/'elsewhere').mkdir();(root/'elsewhere/glb.js').write_bytes(b'private')
            (root/'foundry').symlink_to(root/'elsewhere',target_is_directory=True)
            with self.assertRaises(OSError):open_public('foundry/glb.js',root)
        for url in ('/../index.html','/foundry/%2e%2e/index.html','/foundry/%252e%252e/index.html',
                    '/.git/config','/objects/abcd','/jobs/private/job.json','//foreign/index.html',
                    'http://foreign/index.html','/foundry%5cglb.js','/%00'):
            self.assertIsNone(public_relative(url),url)

    def test_package_exact_tree_repeatability_and_tamper(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp);root=folder/'repo';root.mkdir()
            def git(*args):subprocess.run(['git',*args],cwd=root,check=True,capture_output=True)
            git('init');git('config','user.email','test@example.invalid');git('config','user.name','Fixture')
            (root/'index.html').write_bytes(b'original');(root/'private.txt').write_bytes(b'not in public package')
            git('add','.');git('commit','-m','fixture')
            allowed={'index.html'}
            a,b=folder/'a',folder/'b'
            ra=build(a,root=root,allowed=allowed);rb=build(b,root=root,allowed=allowed)
            self.assertEqual(ra,rb);self.assertEqual((a/'manifest.json').read_bytes(),(b/'manifest.json').read_bytes())
            self.assertFalse((a/'private.txt').exists())
            self.assertEqual(verify(a,allowed=allowed,expected=ra['manifestSha256'])['files'],2)
            source=source_inventory(root);self.assertEqual(source['files']['index.html']['sha256'],hashlib.sha256(b'original').hexdigest())
            (a/'index.html').write_bytes(b'changed!')
            with self.assertRaises(ValueError):verify(a,allowed=allowed,expected=ra['manifestSha256'])
            (a/'index.html').write_bytes(b'original');(a/'private.txt').write_bytes(b'extra')
            with self.assertRaises(ValueError):verify(a,allowed=allowed)
            (root/'index.html').write_bytes(b'changed')
            with self.assertRaises(ValueError):build(folder/'dirty',root=root,allowed=allowed)
            self.assertFalse((folder/'dirty').exists())

    def test_gate_failure_timeout_and_status_cannot_be_success(self):
        from af009.evidence import run_gate, disposition, QUICK
        import sys
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp);(out/'logs').mkdir()
            ok=run_gate('ok',[sys.executable,'-c','print("hello")'],out,5)
            bad=run_gate('bad',[sys.executable,'-c','raise SystemExit(7)'],out,5)
            timeout=run_gate('timeout',[sys.executable,'-c','import time;time.sleep(10)'],out,.1)
            self.assertEqual(ok['status'],'PASS');self.assertEqual(bad['status'],'FAIL');self.assertEqual(bad['exitCode'],7)
            self.assertEqual(timeout['status'],'FAIL');self.assertEqual(timeout['reason'],'TimeoutError')
            rows=[{**ok,'name':k} for k in QUICK]
            self.assertEqual(disposition('quick',20,rows,{}),'PASS')
            rows[0]={**bad,'name':QUICK[0]}
            self.assertEqual(disposition('quick',20,rows,{}),'FAIL')
            rows[0]['status']='PASS'
            with self.assertRaises(ValueError):disposition('quick',20,rows,{})
            with self.assertRaises(ValueError):disposition('quick',20,rows[:-1],{})

    def test_repository_pin_policy(self):
        from af009.evidence import policy
        self.assertEqual(policy()['status'],'PASS')

    def test_catalogue_worker_output_is_bounded_during_execution(self):
        import sys
        from unittest.mock import patch
        from af008 import worker
        with patch.object(worker,'MAX_RECORD',1024):
            with self.assertRaisesRegex(ValueError,'worker output budget'):
                worker.run([sys.executable,'-c','import sys,time;sys.stdout.write("x"*100000);sys.stdout.flush();time.sleep(10)'],timeout=3)
        code,data=worker.run([sys.executable,'-c','import sys;sys.stdout.buffer.write(sys.stdin.buffer.read())'],data=b'bounded',timeout=3)
        self.assertEqual((code,data),(0,b'bounded'))

    def test_missing_success_receipt_cannot_pass_semantic_gate(self):
        from af009.evidence import gate_evidence
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp);(out/'logs').mkdir()
            with self.assertRaises(OSError):gate_evidence(out,'inspection',{},1000)
            (out/'logs/inspection.log').write_text('{"format":"foundry.trust-inspection.v1","status":"PASS","requested":1000,"completed":1,"failuresRejected":1}')
            with self.assertRaises(ValueError):gate_evidence(out,'inspection',{},1000)
