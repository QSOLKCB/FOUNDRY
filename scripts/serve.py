#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Loopback-only static laboratory server. Never serve a worktree recursively."""
import argparse
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path, PurePosixPath
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
ALLOWED = frozenset({
    "index.html",
    "foundry/index.html", "foundry/style.css", "foundry/app.js",
    "foundry/compare.html", "foundry/lab.css", "foundry/lab.js",
    "foundry/lab-budget.js", "foundry/lab-evidence.js",
    "foundry/armature.html", "foundry/armature.css", "foundry/armature.js",
    "foundry/rig-format.js", "foundry/rig-author.js", "foundry/rig-pose.js",
    "foundry/lod.html", "foundry/lod.css", "foundry/lod.js", "foundry/lod-policy.js",
    "sdk/manifest.js", "sdk/runtime.js", "sdk/builder.js", "sdk/three.js",
    "examples/sdk/index.html", "examples/sdk/app.js", "examples/sdk/consumer.js",
    "foundry/glb.js", "foundry/profiles.js", "foundry/model.js",
    "foundry/model-bounds.js", "foundry/preview-resources.js",
    "foundry/demo.js", "foundry/catalog.js",
    "docs/images/foundry-banner.svg",
    "vendor/three/build/three.module.min.js",
    "vendor/three/build/three.core.min.js",
    "vendor/three/examples/jsm/loaders/GLTFLoader.js",
    "vendor/three/examples/jsm/utils/BufferGeometryUtils.js",
    "vendor/three/LICENSE",
})


def public_path(url, root=ROOT):
    path = unquote(urlsplit(url).path)
    if not path.startswith("/") or "\\" in path or "\x00" in path:
        return None
    if path in ("/", "/index.html"):
        path = "/index.html"
    elif path in ("/foundry", "/foundry/"):
        path = "/foundry/index.html"
    relative = path[1:]
    if relative not in ALLOWED or any(part in (".", "..") for part in relative.split("/")):
        return None
    target = root / PurePosixPath(relative)
    # Reject every symlink, even one resolving inside the checkout.
    if any((root / PurePosixPath(*PurePosixPath(relative).parts[:i])).is_symlink()
           for i in range(1, len(PurePosixPath(relative).parts) + 1)):
        return None
    if not target.is_file() or not target.resolve().is_relative_to(root.resolve()):
        return None
    return target


class FoundryHandler(SimpleHTTPRequestHandler):
    def send_head(self):
        if urlsplit(self.path).path == "/foundry":
            self.send_response(308)
            self.send_header("Location", "/foundry/")
            self.end_headers()
            return None
        if public_path(self.path) is None:
            self.send_error(404)
            return None
        return super().send_head()

    def translate_path(self, path):
        target = public_path(path)
        return str(target) if target else str(ROOT / ".not-served")

    def end_headers(self):
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        super().end_headers()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", args.port), FoundryHandler) as server:
        print(f"FOUNDRY: http://127.0.0.1:{server.server_port}/ (Ctrl-C to stop)", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
