# SPDX-License-Identifier: Apache-2.0
import importlib.util
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("serve", ROOT / "scripts/serve.py")
serve = importlib.util.module_from_spec(spec)
spec.loader.exec_module(serve)


class ServerPolicy(unittest.TestCase):
    def test_palette_entry(self):
        name = "sdk/palette.js"
        self.assertEqual(serve.public_relative("/" + name), name)
        self.assertEqual(serve.public_path("/" + name), ROOT / name)
        with serve.open_public(name) as f:
            self.assertEqual(f.read(), (ROOT / name).read_bytes())

    def test_only_allowlisted_files(self):
        for relative in serve.ALLOWED:
            self.assertEqual(serve.public_path("/" + relative), ROOT / relative)
        self.assertEqual(serve.public_path("/"), ROOT / "index.html")
        self.assertEqual(serve.public_path("/foundry/"), ROOT / "foundry/index.html")
        for path in ("/.git/config", "/private-assets/source.glb", "/foundry-local/a.glb",
                     "/vendor/", "/foundry/%2e%2e/README.md", "/%00", "/foundry/../index.html",
                     "/foundry\\app.js", "/scripts/serve.py"):
            self.assertIsNone(serve.public_path(path), path)

    def test_symlink_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "target").write_text("secret")
            (root / "index.html").symlink_to(root / "target")
            self.assertIsNone(serve.public_path("/", root))
            (root / "index.html").unlink()
            (root / "index.html").write_text("original")
            self.assertEqual(serve.public_path("/", root), root / "index.html")


if __name__ == "__main__":
    unittest.main()
