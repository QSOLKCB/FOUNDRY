#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Native Blender LOD chain; retain evidence even when preservation blocks it."""
import argparse
import copy
from pathlib import Path
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from af006.engine import evaluate, DEFAULT
from af003.engine import publish, canonical
from scripts.smoke_optimisation import fixture, smoke_profile


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--receipt',type=Path,required=True)
    args=p.parse_args()
    if args.receipt.resolve().is_relative_to(ROOT):
        raise ValueError('evidence outside checkout')
    plan=copy.deepcopy(DEFAULT)
    plan['levels'][0]['budget'].update(triangles=512,dimension=512)
    plan['levels'][1]['budget'].update(triangles=128,dimension=512)
    with tempfile.TemporaryDirectory() as tmp:
        folder=Path(tmp);source=folder/'grid.glb';fixture(source,32)
        original=source.read_bytes()
        out=folder/'family'
        r=evaluate(source,out,plan,smoke_profile())
        publish(args.receipt,canonical(r)+b'\n')
        if source.read_bytes()!=original or r['numericalDisposition']!='PASS' or not (out/'manifest.json').is_file():
            raise RuntimeError('native Blender family blocked; inspect retained assessment')
        for row in r['levels'][1:]:
            if not row['eligible'] or not (out/row['asset']).is_file():
                raise RuntimeError('missing eligible generated level')


if __name__=='__main__':main()
