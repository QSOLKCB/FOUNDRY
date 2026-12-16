#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Real local Bun/Blender acceptance, using an original fixture only."""
import argparse
import hashlib
import json
import struct
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def run(args, **options):
    try:
        return subprocess.run(args, cwd=ROOT, check=True, text=True, timeout=660, **options)
    except subprocess.CalledProcessError as error:
        # Blender writes Python diagnostics to stdout as well as stderr.
        for output in (error.stdout, error.stderr):
            if output:
                print(output[-8192:], file=sys.stderr)
        raise


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def shared_mesh_fixture(path):
    """Original 8x8 triangulated grid, instanced twice with one mesh index."""
    side = 8
    positions = [(float(x), float(y), ((x * y) % 5) / 10)
                 for y in range(side + 1) for x in range(side + 1)]
    # Use encoded Float32 extrema, not Python double extrema.
    geometry = struct.pack("<" + "f" * (len(positions) * 3),
                           *(v for p in positions for v in p))
    encoded = struct.unpack("<" + "f" * (len(positions) * 3), geometry)
    indices = []
    for y in range(side):
        for x in range(side):
            a = y * (side + 1) + x
            b = a + 1
            c = a + side + 1
            d = c + 1
            indices.extend((a, b, c, b, d, c))
    index_bytes = struct.pack("<" + "H" * len(indices), *indices)
    binary = geometry + index_bytes
    definition = {
        "asset": {"version": "2.0", "generator": "FOUNDRY original shared mesh fixture"},
        "scene": 0, "scenes": [{"nodes": [0, 1]}],
        "nodes": [{"mesh": 0, "name": "Instance A"},
                  {"mesh": 0, "name": "Instance B", "translation": [12, 0, 0]}],
        "meshes": [{"primitives": [{"attributes": {"POSITION": 0}, "indices": 1}]}],
        "buffers": [{"byteLength": len(binary)}],
        "bufferViews": [{"buffer": 0, "byteLength": len(geometry)},
                        {"buffer": 0, "byteOffset": len(geometry), "byteLength": len(index_bytes)}],
        "accessors": [{"bufferView": 0, "componentType": 5126, "type": "VEC3",
                       "count": len(positions),
                       "min": [min(encoded[k::3]) for k in range(3)],
                       "max": [max(encoded[k::3]) for k in range(3)]},
                      {"bufferView": 1, "componentType": 5123, "type": "SCALAR",
                       "count": len(indices)}],
    }
    header = json.dumps(definition, separators=(",", ":")).encode()
    header += b" " * (-len(header) % 4)
    binary += b"\0" * (-len(binary) % 4)
    data = (struct.pack("<III", 0x46546C67, 2, 28 + len(header) + len(binary))
            + struct.pack("<II", len(header), 0x4E4F534A) + header
            + struct.pack("<II", len(binary), 0x004E4942) + binary)
    with path.open("xb") as output:
        output.write(data)


def shared_mesh_smoke(folder):
    source = folder / "shared.glb"
    output = folder / "shared-reduced.glb"
    pending = folder / "shared-reduced.pending.glb"
    profile = folder / "shared-budget.json"
    shared_mesh_fixture(source)
    profile.write_text(json.dumps({"triangles": 160, "dimension": 512,
                                   "images": 0, "bytes": 8388608}))
    original = hashlib.sha256(source.read_bytes()).hexdigest()
    run(["bun", "scripts/asset_foundry.js", "optimise", str(source), str(output), str(profile)],
        capture_output=True)
    record = json.loads(Path(str(pending) + ".json").read_text())
    before, after = record["before"], record["after"]
    require(before["triangles"] == 256 and before["primitives"] == 2, "shared fixture identity")
    require(0 < after["triangles"] <= 160 and after["primitives"] == 2,
            "both shared instances must survive actual reduction")
    require(before["sha256"] == original == hashlib.sha256(source.read_bytes()).hexdigest(),
            "shared source changed")
    require(after["sha256"] == hashlib.sha256(pending.read_bytes()).hexdigest(),
            "shared pending identity mismatch")
    require(not output.exists() and not after["budgetIssues"] and not after["previewIssues"]
            and record["equivalence"] == "NOT RUN", "shared output not quarantined")
    record.pop("pending", None)
    record.pop("requestedOutput", None)
    return record


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--evidence", type=Path, required=True)
    args = parser.parse_args()
    args.evidence.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as temp:
        source = Path(temp) / "source.glb"
        output = Path(temp) / "candidate.glb"
        pending = Path(temp) / "candidate.pending.glb"
        run(["bun", "scripts/write_fixture.js", str(source)])
        original = hashlib.sha256(source.read_bytes()).hexdigest()
        result = run(["bun", "scripts/asset_foundry.js", "optimise", str(source), str(output), "compact"], capture_output=True)
        record = json.loads(Path(str(pending) + ".json").read_text())
        require(record["before"]["sha256"] == original == hashlib.sha256(source.read_bytes()).hexdigest(), "source identity changed")
        require(record["after"]["sha256"] == hashlib.sha256(pending.read_bytes()).hexdigest(), "candidate identity mismatch")
        require(not output.exists() and record["equivalence"] == "NOT RUN" and not record["after"]["budgetIssues"], "unqualified output")
        require(not record["after"]["previewIssues"], "preview rejected")
        record.pop("pending", None)
        record.pop("requestedOutput", None)
        record["bun"] = run(["bun", "--version"], capture_output=True).stdout.strip()
        record["head"] = run(["git", "rev-parse", "HEAD"], capture_output=True).stdout.strip()
        record["fixture"] = "original tetrahedron; this is transformation plumbing, not numerical equivalence"
        record["sharedMeshRegression"] = shared_mesh_smoke(Path(temp))
        (args.evidence / "cli-smoke.json").write_text(json.dumps(record, indent=2) + "\n")
        print(result.stdout)


if __name__ == "__main__":
    main()
