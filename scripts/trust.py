#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Exact-tree package and source inventory; no promotion, release or deployment."""
import argparse
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from af009.package import build, verify, source_inventory
from af008.store import outside, publish_record


def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='command',required=True)
    s=sub.add_parser('package');s.add_argument('output',type=Path)
    sub.add_parser('pages')
    s=sub.add_parser('verify-package');s.add_argument('folder',type=Path);s.add_argument('--sha256',required=True)
    s=sub.add_parser('source-inventory');s.add_argument('output',type=Path)
    a=p.parse_args()
    try:
        if a.command=='package':r=build(a.output)
        elif a.command=='pages':r=build(ROOT/'_site',pages=True)
        elif a.command=='verify-package':r=verify(a.folder,expected=a.sha256)
        else:r=publish_record(outside(a.output),source_inventory())
        print(json.dumps(r,indent=2));return 0
    except (OSError,ValueError,RuntimeError,TypeError,KeyError) as e:
        print('AF-009: '+str(e),file=sys.stderr);return 1


if __name__=='__main__':sys.exit(main())
