# SPDX-License-Identifier: Apache-2.0
"""Bounded subprocess bridge to existing AF-001/002/003 contracts."""
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import selectors
import time

from .store import ROOT, MAX_RECORD, MAX_ASSET, require, decode, read_json


def run(args, *, data=None, timeout):
    # Child and descendants share a fresh process group. On cancellation or
    # timeout terminate the entire group (including Blender), not just Python.
    env = {**os.environ, 'OMP_NUM_THREADS':'1', 'OPENBLAS_NUM_THREADS':'1',
           'MKL_NUM_THREADS':'1', 'NUMBA_NUM_THREADS':'1'}
    with tempfile.TemporaryFile() as input_file:
        if data is not None:
            require(type(data) is bytes and len(data)<=MAX_ASSET,'worker input budget')
            input_file.write(data);input_file.seek(0)
        p = subprocess.Popen(args, cwd=ROOT, env=env, start_new_session=True,
                             stdin=input_file if data is not None else subprocess.DEVNULL,
                             stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        deadline=time.monotonic()+timeout;raw=bytearray()
        try:
            with selectors.DefaultSelector() as selector:
                selector.register(p.stdout,selectors.EVENT_READ)
                while True:
                    remaining=deadline-time.monotonic()
                    if remaining<=0:raise subprocess.TimeoutExpired(args,timeout)
                    if not selector.select(min(remaining,1)):continue
                    block=os.read(p.stdout.fileno(),65536)
                    if not block:break
                    require(len(raw)+len(block)<=MAX_RECORD,'worker output budget')
                    raw.extend(block)
            p.wait(timeout=max(.001,deadline-time.monotonic()))
            return p.returncode, bytes(raw)
        except BaseException:
            try:
                os.killpg(p.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            p.wait()
            raise
        finally:
            p.stdout.close()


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
