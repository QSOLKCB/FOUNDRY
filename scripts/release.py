#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""AF-010 release candidate tooling; never tags, pushes, deploys or publishes."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import zipfile
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from af010 import distribution as d
from af010 import lifecycle as l


def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='command',required=True)
    s=sub.add_parser('build');s.add_argument('archive',type=Path)
    for name in ('verify','unpack'):
        s=sub.add_parser(name);s.add_argument('archive',type=Path);s.add_argument('--sha256',required=True)
        if name=='unpack':s.add_argument('output',type=Path)
    s=sub.add_parser('prepare');s.add_argument('output',type=Path)
    s=sub.add_parser('finish');s.add_argument('work',type=Path);s.add_argument('archive',type=Path);s.add_argument('output',type=Path);s.add_argument('--prepared-sha256',required=True);s.add_argument('--archive-sha256',required=True)
    for name in ('review-template','approve'):
        s=sub.add_parser(name);s.add_argument('work',type=Path)
        for pin in ('trust','archive','prepared','lifecycle'):s.add_argument('--'+pin+'-sha256',required=True)
    a=p.parse_args()
    try:
        if a.command=='build':r=d.build(a.archive)
        elif a.command=='verify':r=d.verify(a.archive,a.sha256)
        elif a.command=='unpack':r=d.unpack(a.archive,a.sha256,a.output)
        elif a.command=='prepare':r=l.prepare(a.output)
        elif a.command=='finish':r=l.finish(a.work,a.prepared_sha256,a.archive,a.archive_sha256,a.output)
        else:
            from af010.approval import dossier,write_template,approve
            body=dossier(a.work,a.trust_sha256,a.archive_sha256,a.prepared_sha256,a.lifecycle_sha256)
            r=write_template(a.work,body) if a.command=='review-template' else approve(a.work,body)
        print(json.dumps(r,indent=2));return 0
    except KeyboardInterrupt:
        print('AF-010: cancelled; incomplete evidence retained',file=sys.stderr);return 130
    except (OSError,ValueError,RuntimeError,KeyError,TypeError,ImportError,zipfile.BadZipFile,subprocess.SubprocessError) as e:
        print('AF-010: '+str(e),file=sys.stderr)
        if isinstance(e,subprocess.CalledProcessError) and e.stderr:
            print(e.stderr.decode(errors='replace')[-2000:] if isinstance(e.stderr,bytes) else str(e.stderr)[-2000:],file=sys.stderr)
        return 1


if __name__=='__main__':sys.exit(main())
