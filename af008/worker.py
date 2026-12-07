# SPDX-License-Identifier: Apache-2.0
"""Bounded subprocess bridge to existing AF-001/002/003 contracts."""
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile

from .store import ROOT, MAX_RECORD, require, decode, read_json


def run(args, *, data=None, timeout):
    # Child and descendants share a fresh process group. On cancellation or
    # timeout terminate the entire group (including Blender), not just Python.
    env = {**os.environ, 'OMP_NUM_THREADS':'1', 'OPENBLAS_NUM_THREADS':'1',
           'MKL_NUM_THREADS':'1', 'NUMBA_NUM_THREADS':'1'}
    with tempfile.TemporaryFile() as output:
        p = subprocess.Popen(args, cwd=ROOT, env=env, start_new_session=True,
                             stdin=subprocess.PIPE if data is not None else subprocess.DEVNULL,
                             stdout=output, stderr=subprocess.DEVNULL)
        try:
            p.communicate(data, timeout=timeout)
        except BaseException:
            try:
                os.killpg(p.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            p.wait()
            raise
        output.seek(0)
        raw = output.read(MAX_RECORD+1)
        require(len(raw)<=MAX_RECORD, 'worker output budget')
        return p.returncode, raw


def inspect(data, kind, timeout):
    code, raw = run(['bun', str(ROOT/'scripts/catalogue_inspect.js'), kind], data=data, timeout=timeout)
    require(code==0, 'asset admission failed')
    return decode(raw)


def numerical(op, source, candidate, output, plan, profile, timeout):
    output = Path(output)
    plan_path, profile_path = output.parent/'plan.json', output.parent/'profile.json'
    from .store import canonical
    plan_path.write_bytes(canonical(plan)); profile_path.write_bytes(canonical(profile))
    args = [sys.executable, str(ROOT/'scripts/optimisation.py')]
    if op=='compare':
        args += ['assess', str(source), str(candidate), '--receipt', str(output)]
        receipt = output
    else:
        args += ['sweep', str(source), str(output)]
        receipt = output/'sweep.json'
    args += ['--plan',str(plan_path),'--profile',str(profile_path)]
    code, _ = run(args, timeout=timeout)
    require(code in (0,2), 'numerical worker failed')
    return code, read_json(receipt)
