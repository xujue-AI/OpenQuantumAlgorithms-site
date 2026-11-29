#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Fresh bounded source tests, numerical replay and source-only generation.

Uses the published structured_dyson namespace without editing its immutable
source tree. Exact module and test bytes are captured before import and compiled
by a snapshot loader. Continuous-angle/NumPy diagnostics are not hardware,
floating-backend or fault-tolerant synthesis certificates.
"""
from __future__ import annotations

import argparse
from collections import Counter
from fractions import Fraction
import hashlib
import importlib.abc
import importlib.util
import json
import os
from pathlib import Path
import resource
import signal
import stat
import sys
import tempfile
import time
import types

GUARD_SHA = 'ae4d7125076004ad908785a9aebfaad0fd013b84f3a714ee9e8351d8c015e2ad'
READER_SHA = '072b6537b11ee0d8f863ba526a134d70557ee518c0898dc7512a0eecb6c6fa08'
SOURCE_MANIFEST_SHA = '8cc5c079e4214fe0c18b107da0b8243f0d6f46ce6b225a53259998382edff9be'
PROJECTION_MANIFEST_SHA = 'c5ca926d19b1a3a2669badf5ec2cfde58b792dc008260ff5204d690c7ef0d473'
LOCK_SHA = '6a74e5959e5b64c95e820aad7032b4240747cb92541878ea72c9cc55b86a3088'
VERSIONS = {'numpy': '2.5.4', 'scipy': '1.18.1', 'qiskit': '2.6.2',
            'matplotlib': '3.11.2', 'pytest': '9.2.0', 'pluggy': '1.7.0'}
UPDATE_CAP = 180_000_000
FILE_CAP = 16 * 1024 * 1024


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def capture(path, cap=FILE_CAP):
    before = path.lstat()
    if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1 or before.st_size > cap:
        raise ValueError('Bounded ordinary unlinked input required: ' + path.name)
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(descriptor, 'rb') as stream:
        opened = os.fstat(stream.fileno())
        if (opened.st_dev, opened.st_ino, opened.st_mode, opened.st_nlink, opened.st_size) != (before.st_dev, before.st_ino, before.st_mode, before.st_nlink, before.st_size):
            raise ValueError('Input changed before capture')
        raw = stream.read(cap + 1)
        after = os.fstat(stream.fileno())
    keys = ('st_dev', 'st_ino', 'st_mode', 'st_nlink', 'st_size', 'st_mtime_ns', 'st_ctime_ns')
    if len(raw) != before.st_size or any(getattr(before, key) != getattr(after, key) for key in keys):
        raise ValueError('Input changed during capture')
    return raw


def checked_module(name, raw, expected):
    if pin(raw)['sha256'] != expected:
        raise ValueError('External support-code anchor differs')
    module = types.ModuleType(name)
    sys.modules[name] = module
    exec(compile(raw, '<authenticated-' + name + '>', 'exec'), module.__dict__)
    return module


class SnapshotLoader(importlib.abc.Loader):
    def __init__(self, name, raw, filename, package, receipts, relative):
        self.name, self.raw, self.filename = name, raw, filename
        self.package, self.receipts = package, receipts
        self.relative = relative

    def create_module(self, spec):
        return None

    def exec_module(self, module):
        module.__file__ = self.filename
        if self.package:
            module.__path__ = [str(Path(self.filename).parent)]
        exec(compile(self.raw, self.filename, 'exec'), module.__dict__)
        self.receipts.append({'module': self.name, 'source_pin': pin(self.raw),
                              'source_relative': self.relative,
                              'compiled_captured_bytes': True})


class SnapshotFinder(importlib.abc.MetaPathFinder):
    def __init__(self, source_root, snapshots):
        self.sources = {}
        self.receipts = []
        for name, raw in snapshots.items():
            if name.startswith('src/structured_dyson/') and name.endswith('.py'):
                leaf = name.removeprefix('src/').removesuffix('.py')
                package = leaf.endswith('/__init__')
                fullname = leaf.removesuffix('/__init__').replace('/', '.')
                self.sources[fullname] = (raw, str(source_root / name), package, name)
            elif name.startswith('tests/test_') and name.endswith('.py'):
                self.sources[Path(name).stem] = (raw, str(source_root / name), False, name)

    def find_spec(self, fullname, path=None, target=None):
        if fullname in self.sources:
            raw, filename, package, relative = self.sources[fullname]
            loader = SnapshotLoader(fullname, raw, filename, package, self.receipts, relative)
            return importlib.util.spec_from_loader(fullname, loader, origin=filename, is_package=package)
        if fullname == 'structured_dyson' or fullname.startswith('structured_dyson.'):
            raise ModuleNotFoundError('Uncaptured structured_dyson module refused: ' + fullname)
        return None


def setup(asset, expected_python_sha):
    if not sys.dont_write_bytecode:
        raise ValueError('Launch Python with -B to preserve immutable source trees')
    if any(key == prefix or key.startswith(prefix + '.') for key in sys.modules
           for prefix in ('structured_dyson', 'numpy', 'scipy', 'qiskit', 'pytest', 'matplotlib', 'qdk')):
        raise ValueError('Fresh process before science/test imports required')
    for parent in [asset, asset / 'source', asset / 'source/src', asset / 'source/src/structured_dyson', asset / 'source/tests']:
        if not stat.S_ISDIR(parent.lstat().st_mode):
            raise ValueError('Ordinary input directories required')
    guard_raw = capture(asset / 'source_guard.py')
    guard = checked_module('_structured_public_source_guard', guard_raw, GUARD_SHA)
    fresh = guard.verify_current_source(asset,
        expected_source_manifest_sha256=SOURCE_MANIFEST_SHA,
        expected_python_sha256=expected_python_sha,
        expected_lock_sha256=LOCK_SHA, expected_versions=VERSIONS)
    manifest_raw = capture(asset / 'source-manifest.json')
    if pin(manifest_raw)['sha256'] != SOURCE_MANIFEST_SHA:
        raise ValueError('Source manifest differs')
    manifest = json.loads(manifest_raw)
    snapshots = {}
    for name, expected in manifest['files'].items():
        raw = capture(asset / 'source' / name)
        if pin(raw) != expected:
            raise ValueError('Source snapshot differs')
        snapshots[name] = raw
    finder = SnapshotFinder(asset / 'source', snapshots)
    sys.meta_path.insert(0, finder)
    os.environ['PYTEST_DISABLE_PLUGIN_AUTOLOAD'] = '1'
    os.environ['PYTHONDONTWRITEBYTECODE'] = '1'
    os.environ['STRUCTURED_DYSON_REFERENCE_MAX_UPDATES'] = str(UPDATE_CAP)
    for name in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS', 'VECLIB_MAXIMUM_THREADS'):
        os.environ[name] = '1'
    return fresh, snapshots, finder, guard


def projection(asset):
    reader = checked_module('_structured_public_saved_reader', capture(asset / 'reader.py'), READER_SHA)
    return reader.read_projection(asset, expected_manifest_sha256=PROJECTION_MANIFEST_SHA)


def tests(asset):
    import pytest
    temporary = Path(tempfile.mkdtemp(prefix='structured-dyson-source-tests-', dir='/private/tmp'))
    paths = sorted(str(path) for path in (asset / 'source/tests').glob('test_*.py'))
    if len(paths) != 6:
        raise ValueError('Exactly six archived test modules required')
    class Results:
        def __init__(self):
            self.collected = 0
            self.outcomes = Counter()

        def pytest_collection_finish(self, session):
            self.collected = len(session.items)

        def pytest_runtest_logreport(self, report):
            if report.when == 'call' or report.failed:
                self.outcomes[report.outcome + ':' + report.when] += 1
    results = Results()
    code = int(pytest.main(['-q', '-c', '/dev/null', '-p', 'no:cacheprovider',
                           '--import-mode=prepend', '--basetemp=' + str(temporary / 'pytest'), *paths],
                          plugins=[results]))
    return {'actual_pytest_exit': code, 'collected': results.collected,
            'outcomes': dict(results.outcomes), 'archived_modules': 6,
            'tests_executed_captured_original_bytes': True}, code


def array(blob):
    import numpy as np
    record = json.loads(blob['utf8'])
    shape = tuple(record['shape'])
    if len(shape) != 2 or min(shape) < 1 or shape[0] * shape[1] > 16384:
        raise ValueError('Selected array exceeds its declared bounded shape')
    values = record['values']
    if len(values) != shape[0] * shape[1] or any(len(pair) != 2 for pair in values):
        raise ValueError('Selected complex-array encoding differs')
    output = np.array([complex(re, im) for re, im in values], dtype=complex).reshape(shape)
    if not np.all(np.isfinite(output)):
        raise ValueError('Selected array is nonfinite')
    return output


def replay(asset, output):
    from structured_dyson import circuits, consumer, model
    from structured_dyson import reference as ref
    import numpy as np
    saved = projection(asset)
    fresh = {}
    diagnostics = []
    configurations = model.primary_configs()
    for case in saved['cases']:
        if case['mode'] != 'primary':
            continue
        name, config = case['name'], configurations[case['name']]
        for controlled in (False, True):
            key = 'ControlledEvolution' if controlled else 'Evolution'
            program = circuits.build_access(config, controlled=controlled)
            layout = model.layout(config, controlled=controlled)
            observed = ref.literal_clean_columns(program, config.n_data, control_wire=layout.control)
            target = ref.target_isometry(config, layout.n_qubits, control_wire=layout.control)
            explicit = ref.ReferenceLayout(layout.n_qubits, layout.data, layout.degree,
                layout.clocks, layout.term_registers, layout.traces, layout.helpers, layout.control)
            independent = ref.independent_clean_columns(config, explicit)
            source_error = ref.spectral_error(observed, independent, clean=True)
            if source_error >= 1e-10:
                raise ValueError('Constructed circuit differs from independent completion')
            row_error = ref.clean_isometry_metrics(observed, target,
                ref.clean_input_indices(config.n_data, layout.n_qubits, control_wire=layout.control))
            effect = row_error['leakage_effect']
            row_error['leakage_effect'] = {'shape': list(effect.shape),
                'values': [[float(value.real), float(value.imag)] for value in effect.reshape(-1)]}
            diagnostics.append({'case': name, 'program': key, 'wires': program.n_qubits,
                'primitives': program.primitive_count, 'program_pin': circuits.program_pin(program),
                'independent_completion_spectral_error': source_error,
                'continuous_isometry_metrics': row_error})
            prefix = 'primary/cases/' + name + '/arrays/' + key
            qasm_name = 'primary/cases/' + name + '/programs/' + key + '.qasm'
            if program.qasm() != saved['blobs'][qasm_name]['utf8']:
                raise ValueError('Fresh primitive QASM differs from selected source')
            fresh[prefix + '-observed.json'] = observed
            fresh[prefix + '-continuous-target.json'] = target
            if name == 'small-full-k1-m1':
                fresh['primary/cases/' + name + '/arrays/full-' +
                      ('controlled' if controlled else 'standalone') + '.json'] = ref.literal_operator(program)
    config = configurations['one-sort-k2-m2']
    consumer_diagnostics = []
    for row in saved['consumer_cases']:
        program = consumer.build_hadamard_consumer(config, input_kind='zero',
            quadrature=row['quadrature'], power=row['power'])
        state = ref.literal_columns(program, (0,))
        amplitude = ref.analytic_return_amplitude(config, passes=row['power'], input_kind='zero')
        target = np.zeros_like(state)
        d = 1 << config.n_data
        unitary = ref.continuous_target(config)
        data = np.zeros(d, dtype=complex)
        data[0] = 1
        for _ in range(row['power']):
            data = unitary @ data
        if row['quadrature'] == 'imag':
            data *= -1j
        target[:d, 0] = (np.eye(d, dtype=complex)[:, 0] + data) / 2
        control = model.layout(config, controlled=True).control
        target[(1 << control):(1 << control) + d, 0] = (np.eye(d, dtype=complex)[:, 0] - data) / 2
        observed_record = ref.all_sector_z_expectation(state, control)
        observed_mean = observed_record['expectation']
        expected_mean = amplitude.real if row['quadrature'] == 'real' else amplitude.imag
        difference = abs(observed_mean - expected_mean)
        if difference >= 1e-5:
            raise ValueError('Fresh complete consumer fringe differs from analytic target')
        prefix = 'primary/consumers/' + row['name'] + '/arrays/'
        fresh[prefix + 'observed-state.json'] = state
        fresh[prefix + 'target-state.json'] = target
        trial = consumer.build_hadamard_trial(program)
        for text, suffix in [(program.qasm(), 'program.qasm'), (trial.qasm(), 'trial.qasm')]:
            if text != saved['blobs']['primary/consumers/' + row['name'] + '/' + suffix]['utf8']:
                raise ValueError('Fresh complete consumer/trial QASM differs')
        consumer_diagnostics.append({'name': row['name'], 'power': row['power'],
            'quadrature': row['quadrature'], 'wires': program.n_qubits,
            'unitary_primitives': program.primitive_count, 'complete_trial_primitives': trial.primitive_count,
            'observed_fringe': observed_mean, 'analytic_fringe': expected_mean,
            'complete_state_measurement_record': observed_record,
            'fringe_discrepancy': difference, 'trials_sampled': 0})
    expected_names = {name for name in saved['blobs'] if '/arrays/' in name}
    if set(fresh) != expected_names or len(fresh) != 30:
        raise ValueError('Fresh array roster differs from all thirty selected arrays')
    comparisons = []
    emitted_bytes = 0
    for name in sorted(fresh):
        retained = array(saved['blobs'][name])
        if fresh[name].shape != retained.shape:
            raise ValueError('Fresh/retained array shape differs')
        residual = ref.max_entry_error(fresh[name], retained, clean=fresh[name].shape[1] <= 8)
        if residual >= 1e-11:
            raise ValueError('Fresh numerical array differs from the retained selected result: ' + name)
        raw = (json.dumps({'schema': 'openquantum.structured_dyson.fresh_complex_array.v1',
            'shape': list(fresh[name].shape), 'values': [[float(value.real), float(value.imag)]
            for value in fresh[name].reshape(-1)]}, separators=(',', ':'), allow_nan=False) + '\n').encode()
        emitted_bytes += len(raw)
        if len(raw) > 4 * 1024 * 1024 or emitted_bytes > 32 * 1024 * 1024:
            raise ValueError('Fresh array output byte cap exceeded')
        destination = output / 'fresh-arrays' / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(raw)
        comparisons.append({'name': name, 'shape': list(retained.shape),
                            'maximum_absolute_entry_residual': residual,
                            'fresh_array_file': str(destination.relative_to(output)),
                            'fresh_array_pin': pin(raw),
                            'retained_blob_pin': saved['blobs'][name]['origin']['expanded_pin']})
    return {'primary_cases_executed': 5, 'primary_complete_clean_programs': 10,
        'fresh_arrays_compared': 30, 'comparisons': comparisons,
        'primary_diagnostics': diagnostics, 'consumer_diagnostics': consumer_diagnostics,
        'scaling_rows_numerically_replayed': 0, 'whole135_array_replay_claimed': False,
        'complete_same_workspace_consumers_executed': 4, 'trials_sampled': 0,
        'fresh_array_files': 30, 'fresh_array_output_bytes': emitted_bytes}, 0


def generate(args):
    from structured_dyson import circuits, model
    config = model.Config(n_data=args.n_data, degree=args.degree, grid=args.grid,
        segments=args.segments, omega=Fraction(args.omega), g=Fraction(args.g),
        edge=Fraction(args.edge), t=Fraction(args.time))
    program = circuits.build_access(config, controlled=True)
    qasm = program.qasm().encode()
    raw = circuits.program_bytes(program)
    if len(qasm) + len(raw) > 32 * 1024 * 1024:
        raise ValueError('Generated source-output byte cap exceeded')
    (args.output / 'source.qasm').write_bytes(qasm)
    (args.output / 'source.json').write_bytes(raw)
    return {'config': config.record(), 'wires': program.n_qubits,
            'primitives': program.primitive_count, 'source_qasm': pin(qasm),
            'source_record': pin(raw), 'generation_only': True,
            'numerical_replay': False, 'source_wire_cap': 64, 'source_primitive_cap': 200000}, 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--asset-root', type=Path, required=True)
    parser.add_argument('--expected-python-sha256', required=True)
    parser.add_argument('--mode', choices=('tests', 'replay', 'generate'), required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--n-data', type=int, default=1)
    parser.add_argument('--degree', type=int, default=2)
    parser.add_argument('--grid', type=int, default=2)
    parser.add_argument('--segments', type=int, default=1)
    parser.add_argument('--omega', default='2')
    parser.add_argument('--g', default='1/5')
    parser.add_argument('--edge', default='0')
    parser.add_argument('--time', default='1/16')
    args = parser.parse_args()
    if args.asset_root.is_symlink():
        raise ValueError('Asset root must not be a symlink')
    args.asset_root = args.asset_root.resolve()
    if args.output.resolve().is_relative_to(args.asset_root):
        raise ValueError('Output must be outside the immutable transport tree')
    if args.output.exists() or args.output.is_symlink():
        raise ValueError('A fresh output directory is required')
    args.output.mkdir(parents=True)
    resource.setrlimit(resource.RLIMIT_CPU, (45, 45))
    signal.signal(signal.SIGALRM, signal.SIG_DFL)
    signal.alarm(60)
    started = time.monotonic()
    report = {'schema': 'openquantum.structured_dyson.fresh_public_reproduction.v1',
        'mode': args.mode, 'historical_execution_authority_transferred': False,
        'native_resource_provider_calls': 0, 'QDK_GPU_remote_kernel_publication_calls': 0,
        'floating_backend_error_certified': False, 'physical_or_synthesis_acceptance': False,
        'runner_source_pin': pin(capture(Path(__file__).resolve()))}
    finder = None
    code = 1
    try:
        fresh, snapshots, finder, guard = setup(args.asset_root, args.expected_python_sha256)
        report['fresh_source_environment_metadata'] = fresh
        result, code = tests(args.asset_root) if args.mode == 'tests' else replay(args.asset_root, args.output) if args.mode == 'replay' else generate(args)
        report['results'] = result
        report['compiled_source_imports'] = finder.receipts
        from structured_dyson import reference
        report['invocation_budget'] = reference.invocation_budget_record()
        guard.verify_source_tree(args.asset_root / 'source')
        if any(pin(capture(args.asset_root / 'source' / name)) != pin(raw) for name, raw in snapshots.items()):
            raise ValueError('Source changed during reproduction')
        report['all20_original_source_inputs_unchanged'] = True
        report['post_python_file_pin'] = pin(capture(Path(sys.executable).resolve(), 64 * 1024 * 1024))
        if report['post_python_file_pin']['sha256'] != args.expected_python_sha256:
            raise ValueError('Interpreter file changed during reproduction')
        if any(name == 'qdk' or name.startswith('qdk.') for name in sys.modules):
            raise ValueError('Unrequested QDK import occurred')
    except Exception as error:
        report['error'] = {'type': type(error).__name__, 'message': str(error)}
        if finder is not None:
            report['compiled_source_imports'] = finder.receipts
        code = 1
    report['actual_inner_exit'] = code
    report['wall_seconds'] = time.monotonic() - started
    (args.output / 'result.json').write_text(json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + '\n')
    print(json.dumps({'mode': args.mode, 'actual_inner_exit': code,
                     'result': str(args.output / 'result.json')}))
    return code


if __name__ == '__main__':
    raise SystemExit(main())
