#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Local hash-bound comparison. Exit 0 numerical PASS, 2 FAIL/NOT RUN, 1 error."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from af002.assets import admit, decode_admitted, read_bounded, digest
from af002.compare import compare, validate, canonical
from af004.evidence import Measurements

BENCH=('b574078b3f8aac4ef7ea25d1000b83ebcca504f137003415d0560e8901f7d8fc',
       'cdb2310ab900c395093390e48da2b8a22f63b71364541a2c52edcf24ea9274a6')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path); parser.add_argument('candidate',type=Path)
    parser.add_argument('--profile',type=Path,default=ROOT/'profiles/equivalence-default.json')
    parser.add_argument('--receipt',type=Path,required=True)
    parser.add_argument('--revenant',action='store_true',help='require exact AF-BENCH-001 identities')
    parser.add_argument('--laboratory',action='store_true',help='write a local AF-004 measurement bundle instead of the plain receipt')
    args=parser.parse_args()
    try:
        if args.receipt.suffix.lower()!='.json' or args.receipt.exists() or args.receipt.is_symlink():
            raise ValueError('receipt must be a new JSON path')
        if args.laboratory and args.receipt.resolve().is_relative_to(ROOT):
            raise ValueError('laboratory evidence must remain outside the checkout')
        profile=validate(json.loads(read_bounded(args.profile,16384)))
        source,candidate=read_bounded(args.source),read_bounded(args.candidate)
        if args.revenant and (digest(source),digest(candidate))!=BENCH:
            raise ValueError('AF-BENCH-001 digest mismatch')
        ar,br=admit(source),admit(candidate)
        if not ar.get('admissionRuntime') or not br.get('admissionRuntime'):
            raise ValueError('missing admission runtime evidence')
        if ar['triangles']+br['triangles']>1_000_000:
            raise ValueError('combined comparison triangle budget')
        a,b=decode_admitted(source,ar),decode_admitted(candidate,br)
        observations=Measurements() if args.laboratory else None
        receipt=compare(a,b,profile,observe=observations)
        receipt['benchmark']='AF-BENCH-001' if args.revenant else None
        # Bind executed algorithm files, not a caller-supplied version string.
        paths=['af002/assets.py','af002/geometry.py','af002/compare.py','scripts/equivalence.py','scripts/equivalence_admit.js','foundry/glb.js']
        receipt['implementation']={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in paths}
        if observations is not None:
            receipt['implementation']['af004/evidence.py']=digest((ROOT/'af004/evidence.py').read_bytes())
        for key,args_ in [('gitHead',['git','rev-parse','HEAD']),('gitTree',['git','rev-parse','HEAD^{tree}'])]:
            try: receipt[key]=subprocess.check_output(args_,cwd=ROOT,text=True,stderr=subprocess.DEVNULL,timeout=5).strip()
            except (OSError,subprocess.SubprocessError): receipt[key]=None
        receipt['receiptSha256']=hashlib.sha256(canonical(receipt)).hexdigest()
        output=observations.bundle(receipt) if observations is not None else canonical(receipt)+b'\n'
        # Publish an entire receipt without replacing an existing path.
        temp=None
        try:
            with tempfile.NamedTemporaryFile(dir=args.receipt.parent,prefix='.foundry-receipt-',delete=False) as f:
                temp=Path(f.name); f.write(output); f.flush(); os.fsync(f.fileno())
            os.link(temp,args.receipt)
        finally:
            if temp is not None:
                temp.unlink()
        print(json.dumps({'receiptSha256':receipt['receiptSha256'],'numericalDisposition':receipt['numericalDisposition'],'checks':receipt['checks']},indent=2))
        return 0 if receipt['numericalDisposition']=='PASS' else 2
    except (OSError,ValueError,RuntimeError,subprocess.SubprocessError) as e:
        print('AF-002: '+str(e),file=sys.stderr);return 1


if __name__=='__main__':
    sys.exit(main())
