# SPDX-License-Identifier: Apache-2.0
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from scripts.sdk_bundle import bundle, CORE, THREE


class SDKBundleTests(unittest.TestCase):
    def test_exact_allowlist_and_receipt(self):
        with tempfile.TemporaryDirectory() as t:
            for include in (False, True):
                out=Path(t)/str(include)
                receipt=bundle(out,include)
                expected=set(CORE+(THREE if include else ()))
                self.assertIn("sdk/palette.js", receipt["files"])
                self.assertEqual(set(receipt["files"]),expected)
                self.assertEqual({str(p.relative_to(out)) for p in out.rglob("*") if p.is_file()},expected|{"runtime-inventory.json"})
                for name,item in receipt["files"].items():
                    data=(out/name).read_bytes()
                    self.assertEqual(item,{"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest()})
                body=dict(receipt);seal=body.pop("payloadSha256")
                self.assertEqual(hashlib.sha256(json.dumps(body,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest(),seal)
                with self.assertRaises(FileExistsError):bundle(out,include)
