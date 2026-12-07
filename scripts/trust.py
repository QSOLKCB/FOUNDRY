#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Exact-tree package and source inventory; no promotion, release or deployment."""
import argparse
import json
from pathlib import Path
import sys
import subprocess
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
    s=sub.add_parser('run');s.add_argument('output',type=Path);s.add_argument('--mode',choices=['quick','full'],default='quick');s.add_argument('--cycles',type=int,default=20)
    s=sub.add_parser('verify-evidence');s.add_argument('folder',type=Path);s.add_argument('--sha256',required=True)
    a=p.parse_args()
    try:
        if a.command=='package':r=build(a.output)
        elif a.command=='pages':r=build(ROOT/'_site',pages=True)
        elif a.command=='verify-package':r=verify(a.folder,expected=a.sha256)
        elif a.command=='source-inventory':r=publish_record(outside(a.output),source_inventory())
        else:
            from af009.evidence import execute, verify_evidence
            record=execute(a.output,a.mode,a.cycles) if a.command=='run' else verify_evidence(a.folder,a.sha256)
            r={k:record[k] for k in ('head','tree','mode','cycles','status','receiptSha256')}
        print(json.dumps(r,indent=2));return 2 if r.get('status')=='FAIL' else 0
    except KeyboardInterrupt:
        print('AF-009: cancelled; incomplete evidence retained without success receipt',file=sys.stderr);return 130
    except (OSError,ValueError,RuntimeError,TypeError,KeyError,subprocess.SubprocessError) as e:
        print('AF-009: '+str(e),file=sys.stderr);return 1


if __name__=='__main__':sys.exit(main())
