#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""AF-003 local sweep / explicit promotion. Exit 2 means no eligible trial."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from af003.engine import sweep, promote, read_json, assess_existing, review_template


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    subs=parser.add_subparsers(dest='command',required=True)
    s=subs.add_parser('sweep'); s.add_argument('source',type=Path); s.add_argument('output',type=Path)
    s.add_argument('--plan',type=Path,default=ROOT/'profiles/optimisation-default.json')
    s.add_argument('--profile',type=Path,default=ROOT/'profiles/equivalence-default.json')
    s.add_argument('--revenant',action='store_true')
    a=subs.add_parser('assess'); a.add_argument('source',type=Path); a.add_argument('candidate',type=Path)
    a.add_argument('--plan',type=Path,default=ROOT/'profiles/optimisation-default.json')
    a.add_argument('--profile',type=Path,default=ROOT/'profiles/equivalence-default.json')
    a.add_argument('--receipt',type=Path,required=True); a.add_argument('--revenant',action='store_true')
    t=subs.add_parser('review-template'); t.add_argument('run',type=Path); t.add_argument('output',type=Path)
    p=subs.add_parser('promote'); p.add_argument('source',type=Path); p.add_argument('run',type=Path)
    p.add_argument('review',type=Path); p.add_argument('output',type=Path)
    args=parser.parse_args()
    try:
        if args.command=='sweep':
            result=sweep(args.source,args.output,read_json(args.plan,16384),read_json(args.profile,16384),revenant=args.revenant)
            print(json.dumps({'receiptSha256':result['receiptSha256'],'selected':result['selected'],
                  'trials':[{'id':r['id'],'eligible':r['eligible'],'budgetIssues':r.get('budgetIssues'),
                             'numericalDisposition':r.get('equivalence',{}).get('numericalDisposition'),
                             'error':r.get('error')} for r in result['trials']]},indent=2))
            return 0 if result['selected'] else 2
        if args.command=='assess':
            result=assess_existing(args.source,args.candidate,args.receipt,read_json(args.plan,16384),read_json(args.profile,16384),revenant=args.revenant)
            row=result['assessment'];print(json.dumps({'receiptSha256':result['receiptSha256'],'eligible':row['eligible'],'budgetIssues':row['budgetIssues'],'numericalDisposition':row['equivalence']['numericalDisposition']},indent=2))
            return 0 if row['eligible'] else 2
        if args.command=='review-template':
            review_template(args.run,args.output);return 0
        result=promote(args.source,args.run,args.review,args.output)
        print(json.dumps({'receiptSha256':result['receiptSha256'],'disposition':result['disposition']},indent=2));return 0
    except (OSError,ValueError,RuntimeError,KeyError,TypeError,subprocess.SubprocessError) as e:
        print('AF-003: '+str(e),file=sys.stderr);return 1


if __name__=='__main__':
    sys.exit(main())
