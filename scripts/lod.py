#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Static local LOD generation and fresh assessment. Exit 2: rejected family."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from af003.engine import read_json
from af006.engine import evaluate


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('command',choices=['generate','assess'])
    p.add_argument('source',type=Path)
    p.add_argument('output',type=Path)
    p.add_argument('--candidate',type=Path,action='append')
    p.add_argument('--plan',type=Path,default=ROOT/'profiles/lod-default.json')
    p.add_argument('--profile',type=Path,default=ROOT/'profiles/equivalence-default.json')
    a=p.parse_args()
    try:
        if (a.command=='assess') != bool(a.candidate):
            raise ValueError('assess requires ordered --candidate paths; generate accepts none')
        r=evaluate(a.source,a.output,read_json(a.plan,16384),read_json(a.profile,16384),a.candidate)
        print(json.dumps({'receiptSha256':r['receiptSha256'],'numericalDisposition':r['numericalDisposition'],
                          'failedLevels':r['failedLevels'],'levels':[
                              {'index':x['index'],'metrics':x.get('metrics'),'issues':x.get('budgetIssues'),'error':x.get('error')} for x in r['levels']]},indent=2))
        return 0 if r['numericalDisposition']=='PASS' else 2
    except (OSError,ValueError,RuntimeError,TypeError,KeyError,subprocess.SubprocessError) as e:
        print('AF-006: '+str(e),file=sys.stderr);return 1


if __name__=='__main__': sys.exit(main())
