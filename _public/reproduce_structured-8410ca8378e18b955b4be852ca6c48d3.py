#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Portable temporary layout for the separately preserved structured-Dyson runner.

This adapter authenticates the exact raw runner, compiles a fresh namespace and
replaces only that namespace's tempfile reference with a local delegating proxy.
Only its literal source-test mkdtemp call changes directory. CLI arguments,
source/version/runtime guards, scientific code and all caps remain unchanged.
The preserved runner's earlier science acceptance is not transferred here.
"""
import hashlib
import json
import os
from pathlib import Path
import stat
import tempfile
import types

RAW_RUNNER = 'reproduce_structured_dyson.py'
RAW_RUNNER_BYTES = 20723
RAW_RUNNER_SHA256 = '5c8d72f6ede2c392141a55a4facca60b5c106b8b12c1a4441ec1032523f9c886'
SOURCE_TEST_PREFIX = 'structured-dyson-source-tests-'
SOURCE_TEST_DIRECTORY = '/private/tmp'
MAX_ADAPTER_SOURCE_BYTES = 64 * 1024


def _pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def _capture(path, cap=MAX_ADAPTER_SOURCE_BYTES):
    path = Path(path)
    before = path.lstat()
    if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1 or before.st_size > cap:
        raise ValueError('Bounded ordinary single-link runner source required')
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        opened = os.fstat(fd)
        keys = ('st_dev', 'st_ino', 'st_mode', 'st_nlink', 'st_size', 'st_mtime_ns', 'st_ctime_ns')
        if any(getattr(before, key) != getattr(opened, key) for key in keys):
            raise ValueError('Runner source changed before capture')
        with os.fdopen(fd, 'rb', closefd=False) as stream:
            raw = stream.read(cap + 1)
        after = os.fstat(fd)
        if len(raw) != before.st_size or any(
                getattr(before, key) != getattr(after, key) for key in keys):
            raise ValueError('Runner source changed during capture')
    finally:
        os.close(fd)
    if any(getattr(before, key) != getattr(path.lstat(), key) for key in keys):
        raise ValueError('Runner source path changed after capture')
    return raw


def capture_preserved_runner(path):
    """Read/hash the old runner; this function imports or executes none of it."""
    raw = _capture(path)
    if _pin(raw) != {'bytes': RAW_RUNNER_BYTES, 'sha256': RAW_RUNNER_SHA256}:
        raise ValueError('Preserved structured-Dyson runner identity differs')
    return raw


class LocalTempfileLayout:
    """Delegate unchanged APIs; redirect only the exact pinned keyword call."""
    def __init__(self, original=tempfile):
        self._original = original
        self.redirects = []

    def __getattr__(self, name):
        return getattr(self._original, name)

    def mkdtemp(self, *args, **kwargs):
        actual = kwargs
        if (not args and set(kwargs) == {'prefix', 'dir'}
                and kwargs['prefix'] == SOURCE_TEST_PREFIX
                and kwargs['dir'] == SOURCE_TEST_DIRECTORY):
            parent = Path(self._original.gettempdir()).resolve()
            if not stat.S_ISDIR(parent.lstat().st_mode):
                raise ValueError('Resolved platform temporary directory required')
            actual = dict(kwargs)
            actual['dir'] = str(parent)
            self.redirects.append({
                'requested_directory': SOURCE_TEST_DIRECTORY,
                'resolved_parent_context_sha256': hashlib.sha256(str(parent).encode()).hexdigest(),
                'prefix_unchanged': SOURCE_TEST_PREFIX,
                'scope': 'Temporary test-layout substitution only',
            })
        return self._original.mkdtemp(*args, **actual)


def authenticated_runner_namespace(path=None):
    """Compile exact bytes only when explicitly called for a fresh invocation."""
    path = Path(__file__).resolve().with_name(RAW_RUNNER) if path is None else Path(path)
    raw = capture_preserved_runner(path)
    namespace = types.ModuleType('_openquantum_preserved_structured_dyson_runner')
    namespace.__file__ = str(path.resolve())
    # __name__ is a fresh non-main namespace, so the raw CLI entry is not run.
    exec(compile(raw, str(path.resolve()), 'exec'), namespace.__dict__)
    if namespace.tempfile is not tempfile:
        raise ValueError('Preserved runner tempfile binding differs')
    local = LocalTempfileLayout(tempfile)
    namespace.tempfile = local
    if capture_preserved_runner(path) != raw:
        raise ValueError('Preserved runner changed during namespace construction')
    return namespace, local, path


def main():
    """Forward the unchanged CLI to the guarded raw runner with local layout."""
    own_path = Path(__file__).resolve()
    own_before = _pin(_capture(own_path))
    runner, local, raw_path = authenticated_runner_namespace()
    code = runner.main()
    capture_preserved_runner(raw_path)
    if _pin(_capture(own_path)) != own_before:
        raise ValueError('Portable layout adapter source changed during invocation')
    print(json.dumps({
        'schema': 'openquantum.structured_dyson.portable_test_layout.v1',
        'raw_runner_pin': {'bytes': RAW_RUNNER_BYTES, 'sha256': RAW_RUNNER_SHA256},
        'layout_adapter_pin': own_before,
        'literal_test_directory_redirects': len(local.redirects),
        'actual_inner_exit': code,
        'global_tempfile_monkeypatch': False,
        'arguments_caps_or_scientific_source_changed': False,
        'historical_science_or_source_acceptance_transferred': False,
        'scope': 'New temporal layout-adapter invocation; raw result retains its own source/runtime checks',
    }, sort_keys=True))
    return code


if __name__ == '__main__':
    raise SystemExit(main())
