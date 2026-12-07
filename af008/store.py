# SPDX-License-Identifier: Apache-2.0
"""Private content-addressed storage; immutable sealed records, no garbage collection."""
from contextlib import contextmanager
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import tempfile

ROOT = Path(__file__).resolve().parents[1]
MIB = 1024 * 1024
MAX_ASSET = 48 * MIB
MAX_RECORD = 4 * MIB
MAX_OBJECTS = 4096
MAX_STORAGE = 8 * 1024 * MIB
MAX_JOBS = 128
MAX_ITEMS = 64
MAX_CAPTURE = 512 * MIB
HEX = re.compile(r'[0-9a-f]{64}\Z')
SLUG = re.compile(r'[a-z0-9][a-z0-9_-]{0,63}\Z')


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def canonical(record):
    return json.dumps(record, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False).encode('utf-8')


def pairs(items):
    out = {}
    for key, value in items:
        require(key not in out, 'duplicate JSON key')
        out[key] = value
    return out


def decode(data):
    return json.loads(data, object_pairs_hook=pairs, parse_constant=lambda _: (_ for _ in ()).throw(ValueError('nonfinite JSON')))


def seal(body):
    require(type(body) is dict and 'receiptSha256' not in body, 'record body')
    return {**body, 'receiptSha256': digest(canonical(body))}


def unseal(record):
    require(type(record) is dict, 'record object')
    body = dict(record)
    claimed = body.pop('receiptSha256', None)
    require(claimed == digest(canonical(body)), 'record digest mismatch')
    return body


def ident(value):
    require(type(value) is str and HEX.fullmatch(value), 'invalid SHA-256')
    return value


def slug(value):
    require(type(value) is str and SLUG.fullmatch(value), 'invalid job name')
    return value


def read(path, limit=MAX_ASSET):
    # Nonblocking regular-file read, no final symlink, bounded even if changed.
    fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
    with os.fdopen(fd, 'rb') as f:
        before = os.fstat(f.fileno())
        require(stat.S_ISREG(before.st_mode) and 0 < before.st_size <= limit, 'bounded regular input required')
        data = f.read(before.st_size + 1)
        after = os.fstat(f.fileno())
        require(len(data) == before.st_size and
                (before.st_size, before.st_mtime_ns, before.st_ctime_ns) ==
                (after.st_size, after.st_mtime_ns, after.st_ctime_ns), 'input changed during read')
        return data


def read_json(path, limit=MAX_RECORD):
    return decode(read(path, limit))


def sync_directory(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def publish(path, data):
    """Exclusive complete-file publication, fsync before link and directory sync."""
    require(len(data) > 0, 'empty publication')
    temp = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, prefix='.stage-', delete=False) as f:
            temp = Path(f.name)
            f.write(data); f.flush(); os.fsync(f.fileno())
        os.link(temp, path)
        sync_directory(path.parent)
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)


def publish_record(path, body):
    record = seal(body)
    data = canonical(record)
    require(len(data) <= MAX_RECORD, 'record budget')
    publish(path, data)
    return record


def outside(path):
    path = Path(path).absolute()
    require(not path.resolve().is_relative_to(ROOT), 'private catalogue/output must be outside checkout')
    return path


def directory(path):
    require(path.is_dir() and not path.is_symlink(), 'invalid catalogue directory')
    return path


class Store:
    def __init__(self, root):
        self.root = outside(root)
        directory(self.root)
        # Do not follow substituted subdirectories.
        self.objects = directory(self.root / 'objects')
        self.jobs = directory(self.root / 'jobs')
        require(unseal(read_json(self.root/'catalogue.json')) ==
                {'format':'foundry.catalogue.v1'}, 'catalogue version')

    @classmethod
    def create(cls, root):
        root = outside(root)
        root.mkdir(mode=0o700, exist_ok=False)
        (root/'objects').mkdir(mode=0o700)
        (root/'jobs').mkdir(mode=0o700)
        publish(root/'lock', b'foundry\n')
        publish_record(root/'catalogue.json', {'format':'foundry.catalogue.v1'})
        sync_directory(root.parent)
        return cls(root)

    @contextmanager
    def lock(self):
        fd = os.open(self.root/'lock', os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK)
        try:
            require(stat.S_ISREG(os.fstat(fd).st_mode), 'catalogue lock file')
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise ValueError('catalogue busy; one worker at a time') from None
            yield
        finally:
            os.close(fd)

    def object_path(self, sha):
        return self.objects / ident(sha)

    def get(self, sha, limit=MAX_ASSET):
        data = read(self.object_path(sha), limit)
        require(digest(data) == sha, 'object digest mismatch '+sha)
        return data

    def object_inventory(self):
        result = {}
        for p in self.objects.iterdir():
            require(len(result) < MAX_OBJECTS, 'catalogue object count budget')
            s = p.lstat()
            require(stat.S_ISREG(s.st_mode), 'unexpected object file type')
            # Interrupted exclusive publication may leave a staging file.
            require(HEX.fullmatch(p.name) or p.name.startswith('.stage-'), 'unexpected object filename')
            result[p.name] = s.st_size
        require(sum(result.values()) <= MAX_STORAGE, 'catalogue storage budget')
        return result

    def put(self, data):
        require(type(data) is bytes and 0 < len(data) <= MAX_ASSET, 'object byte budget')
        sha = digest(data)
        target = self.object_path(sha)
        if target.exists() or target.is_symlink():
            require(self.get(sha) == data, 'existing object mismatch')
            return sha
        inventory = self.object_inventory()
        require(len(inventory) < MAX_OBJECTS and sum(inventory.values()) + len(data) <= MAX_STORAGE, 'catalogue storage budget')
        publish(target, data)
        return sha

    def job_dirs(self):
        result = []
        for p in self.jobs.iterdir():
            require(len(result) < MAX_JOBS, 'catalogue job count budget')
            slug(p.name); directory(p); result.append(p)
        return sorted(result, key=lambda p:p.name)

    def job(self, job):
        return directory(self.jobs/slug(job))

    def new_job(self, job):
        require(len(self.job_dirs()) < MAX_JOBS, 'job count budget')
        p = self.jobs/slug(job)
        p.mkdir(mode=0o700, exist_ok=False)
        sync_directory(self.jobs)
        return p
