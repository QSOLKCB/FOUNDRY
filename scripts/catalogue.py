#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""AF-008 Asset Workshop. Private CLI; never serves or publishes assets."""
import argparse
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from af008.store import Store, read_json, outside, publish, canonical, MAX_ITEMS, require
from af008.catalogue import default_project, create_job, run_job, search, audit, export_local, validate_task, job_status, CATEGORIES, LICENCE, ROLES


def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest='command',required=True)
    s=sub.add_parser('init');s.add_argument('catalogue',type=Path)
    s=sub.add_parser('profile');s.add_argument('output',type=Path)
    s=sub.add_parser('batch-template');s.add_argument('output',type=Path);s.add_argument('files',nargs='+',type=Path);s.add_argument('--kind',choices=['static','rigged'],default='static');s.add_argument('--category',choices=CATEGORIES,default='other');s.add_argument('--origin',default='owner-supplied local asset')
    s=sub.add_parser('create');s.add_argument('catalogue',type=Path);s.add_argument('job');s.add_argument('batch',type=Path);s.add_argument('--profile',type=Path)
    s=sub.add_parser('run');s.add_argument('catalogue',type=Path);s.add_argument('job');s.add_argument('--max-items',type=int,default=MAX_ITEMS)
    s=sub.add_parser('search');s.add_argument('catalogue',type=Path);s.add_argument('--query',default='');s.add_argument('--category',choices=CATEGORIES);s.add_argument('--licence',choices=LICENCE);s.add_argument('--review');s.add_argument('--role',choices=ROLES);s.add_argument('--budget',choices=['PASS','FAIL']);s.add_argument('--limit',type=int,default=100)
    s=sub.add_parser('status');s.add_argument('catalogue',type=Path);s.add_argument('job')
    s=sub.add_parser('audit');s.add_argument('catalogue',type=Path)
    s=sub.add_parser('export');s.add_argument('catalogue',type=Path);s.add_argument('output',type=Path);s.add_argument('entries',nargs='+');s.add_argument('--scope',choices=['local-only','public'],default='local-only')
    a=p.parse_args()
    try:
        if a.command=='init':
            Store.create(a.catalogue);result={'format':'foundry.catalogue.v1'}
        elif a.command=='profile':
            result=default_project();publish(outside(a.output),canonical(result)+b'\n')
        elif a.command=='batch-template':
            require(1<=len(a.files)<=MAX_ITEMS,'batch count')
            items=[validate_task(dict(operation='inspect',kind=a.kind,source=str(path.absolute()),category=a.category,origin=a.origin,author=None,licence=None,licenceStatus='UNKNOWN')) for path in a.files]
            result={'format':'foundry.catalogue-batch.v1','items':items};publish(outside(a.output),canonical(result)+b'\n')
        else:
            store=Store(a.catalogue)
            with store.lock():
                if a.command=='create':
                    r=create_job(store,a.job,read_json(a.batch,256*1024),read_json(a.profile,32768) if a.profile else default_project())
                    result={'job':a.job,'receiptSha256':r['receiptSha256'],'items':len(r['items'])}
                elif a.command=='run':result=run_job(store,a.job,a.max_items)
                elif a.command=='search':result=search(store,query=a.query,category=a.category,licence=a.licence,review=a.review,role=a.role,budget=a.budget,limit=a.limit)
                elif a.command=='status':result=job_status(store,a.job)
                elif a.command=='audit':result=audit(store)
                else:
                    r=export_local(store,a.entries,a.output,a.scope)
                    result={'receiptSha256':r['receiptSha256'],'entries':len(r['entries']),'scope':r['scope']}
        print(json.dumps(result,indent=2,ensure_ascii=False))
        if a.command=='run' and (result['remaining'] or result['counts']['REJECTED'] or result['counts']['FAILED'] or result['counts']['CORRUPT']):return 2
        if a.command=='audit' and (result['issues'] or result['pending']):return 2
        if a.command=='search' and result['issues']:return 2
        if a.command=='status' and any(x['status']!='COMPLETE' for x in result['items']):return 2
        return 0
    except KeyboardInterrupt:
        print('AF-008: cancelled; committed items retained, rerun the same job to resume',file=sys.stderr);return 130
    except (OSError,ValueError,RuntimeError,KeyError,TypeError,ImportError) as error:
        print('AF-008: '+str(error),file=sys.stderr);return 1


if __name__=='__main__':sys.exit(main())
