#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def verify_file(item, prefix=None):
    relative = Path(item["destination"])
    path = ROOT / relative
    if relative.is_absolute() or ".." in relative.parts or not path.resolve().is_relative_to(ROOT):
        raise ValueError(f"invalid locked path: {relative}")
    if prefix and not path.resolve().is_relative_to(ROOT / prefix):
        raise ValueError(f"unexpected vendor path: {relative}")
    if any((ROOT / Path(*relative.parts[:i])).is_symlink() for i in range(1, len(relative.parts) + 1)):
        raise ValueError(f"locked symlink: {relative}")
    data = path.read_bytes()
    git_blob = hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()
    if len(data) != item["bytes"] or hashlib.sha256(data).hexdigest() != item["sha256"] or git_blob != item["gitBlobSha1"]:
        raise ValueError(f"identity mismatch: {relative}")
    return str(relative)


def main():
    lock = json.loads((ROOT / "vendor/lock.json").read_text())
    if lock["format"] != "foundry.vendor-lock.v1" or len(lock["donors"]) != 1:
        raise ValueError("unknown vendor lock")
    donor = lock["donors"][0]
    if donor["repository"] != "mrdoob/three.js" or donor["release"] != "r180" or donor["objectFormat"] != "sha1":
        raise ValueError("unexpected renderer pin")
    verified = [verify_file(item, "vendor") for item in donor["files"]]
    actual = sorted(str(p.relative_to(ROOT)) for p in (ROOT / "vendor").rglob("*") if p.is_file() and p.name != "lock.json")
    if sorted(verified) != actual or len(set(verified)) != len(verified):
        raise ValueError("vendor inventory mismatch")
    provenance = []
    for manifest in sorted((ROOT / "docs/provenance").glob("*.json")):
        record = json.loads(manifest.read_text())
        if record["format"] != "foundry.extraction.v1":
            raise ValueError("unknown provenance manifest")
        provenance.extend(verify_file(item) for item in record["files"])
    if not provenance or len(set(provenance)) != len(provenance):
        raise ValueError("missing or duplicated extraction records")
    print(f"Verified {len(verified)} vendor files and {len(provenance)} extracted/adapted files")


if __name__ == "__main__":
    main()
