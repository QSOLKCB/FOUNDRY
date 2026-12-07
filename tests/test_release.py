# SPDX-License-Identifier: Apache-2.0
import io
import json
from pathlib import Path
import tempfile
import unittest
import zipfile
from af008.store import canonical,digest
from af010 import distribution as d
from af010.approval import template,validate_review,GATES


def payload():
    files={p:b'fixture\n' for p in d.REQUIRED}
    files['package.json']=b'{"version":"1.0.0"}'
    files[d.POLICY]=canonical({'format':'foundry.release-files.v1','files':sorted(files)})
    return files


class ReleaseTests(unittest.TestCase):
    def test_deterministic_zip_and_exact_extraction(self):
        files=payload();who={'head':'1'*40,'tree':'2'*40}
        a,m=d.zip_bytes(files,who);b,n=d.zip_bytes(dict(reversed(list(files.items()))),who)
        self.assertEqual(a,b);self.assertEqual(m,n)
        self.assertEqual(d.verify_bytes(a,digest(a)),(m,files))
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);archive=root/'release.zip';archive.write_bytes(a)
            out=root/'unpacked';self.assertEqual(d.unpack(archive,digest(a),out),m)
            for name,data in files.items():self.assertEqual((out/name).read_bytes(),data)
            with self.assertRaises(FileExistsError):d.unpack(archive,digest(a),out)
            self.assertFalse((out/'.git').exists())

    def test_archive_pin_trailing_bytes_and_unsafe_paths(self):
        raw,_=d.zip_bytes(payload(),{'head':'1'*40,'tree':'2'*40})
        with self.assertRaises(ValueError):d.verify_bytes(raw,'0'*64)
        with self.assertRaises(ValueError):d.verify_bytes(raw+b'extra',digest(raw+b'extra'))
        for path in ('../private.txt','/absolute.py','a\\b.py','a/.git/config.py','docs/evidence/private.json','asset.glb'):
            self.assertFalse(d.path_ok(path),path)
            with self.assertRaises(ValueError):d.zip_bytes({path:b'x'},{'head':'1'*40,'tree':'2'*40})
        stream=io.BytesIO()
        with zipfile.ZipFile(stream,'w') as z:z.writestr('../private.txt',b'x');z.writestr('distribution.json',b'{}')
        data=stream.getvalue()
        with self.assertRaises(ValueError):d.verify_bytes(data,digest(data))

    def test_manifest_policy_cannot_hide_payload(self):
        files=payload();files['extra.py']=b'private'
        raw,_=d.zip_bytes(files,{'head':'1'*40,'tree':'2'*40})
        with self.assertRaisesRegex(ValueError,'file policy mismatch'):d.verify_bytes(raw,digest(raw))
        files=payload();files['package.json']=b'{"version":"0.9.0-dev"}'
        raw,_=d.zip_bytes(files,{'head':'1'*40,'tree':'2'*40})
        with self.assertRaisesRegex(ValueError,'package version'):d.verify_bytes(raw,digest(raw))

    def test_explicit_review_mandatory_and_identity_bound(self):
        body={'head':'1'*40,'tree':'2'*40,'archiveSha256':'3'*64}
        review=template(body)
        with self.assertRaises(ValueError):validate_review(review,body)
        review.update(reviewer='TEST ONLY',decision='APPROVE EXACT TAG AND RELEASE')
        for gate in GATES:review['gates'][gate]={'status':'PASS','evidence':'synthetic unit test only'}
        self.assertEqual(validate_review(review,body),review)
        with self.assertRaises(ValueError):validate_review(review,{**body,'archiveSha256':'4'*64})
        review['gates']['visual']['status']='NOT RUN'
        with self.assertRaisesRegex(ValueError,'visual'):validate_review(review,body)
        del review['gates']['visual']
        with self.assertRaises(ValueError):validate_review(review,body)

    def test_native_git_build_reproducible_and_excludes_non_distribution_files(self):
        import subprocess
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);repo=root/'repo';repo.mkdir()
            for name,data in payload().items():
                path=repo/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(data)
            private=repo/'docs/evidence/historical.json';private.parent.mkdir(parents=True);private.write_bytes(b'{}')
            def git(*args):subprocess.run(['git',*args],cwd=repo,check=True,capture_output=True)
            git('init');git('config','user.name','Original fixture');git('config','user.email','fixture@example.invalid')
            git('add','.');git('commit','-m','fixture')
            a,b=root/'first.zip',root/'second.zip'
            ra=d.build(a,root=repo);rb=d.build(b,root=repo)
            self.assertEqual(ra,rb);self.assertEqual(a.read_bytes(),b.read_bytes())
            m=d.verify(a,ra['archiveSha256']);self.assertNotIn('docs/evidence/historical.json',m['files'])
            (repo/'README.md').write_bytes(b'changed')
            with self.assertRaises(ValueError):d.build(root/'dirty.zip',root=repo)
            self.assertFalse((root/'dirty.zip').exists())
