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
