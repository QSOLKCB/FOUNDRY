#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Real local Bun/Blender acceptance, using an original fixture only."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def run(args, **options):
    return subprocess.run(args, cwd=ROOT, check=True, text=True, timeout=660, **options)


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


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
        (args.evidence / "cli-smoke.json").write_text(json.dumps(record, indent=2) + "\n")
        print(result.stdout)


if __name__ == "__main__":
    main()
