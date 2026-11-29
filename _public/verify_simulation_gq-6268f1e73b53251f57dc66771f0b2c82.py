#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Replay the original inverse-GQSP study with separate fresh diagnostics.

The unchanged, authenticated original reader recomputes every source, word,
count, conditional physical model and small full-unitary check. Its original
companion authentication and four exact QASM checks are repeated here. Only
the 22 computed numerical diagnostics use their original numerical guards
instead of requiring historical JSON bytes. No old scalar is copied into the
fresh report; no native synthesis, phase fitting or large state simulation runs.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import stat
import sys
import tempfile
import time
from types import ModuleType

ROOT = Path(__file__).resolve().parents[1]
MAX_PACKET_BYTES = 16 * 1024 * 1024
MAX_TECHNICAL_BYTES = 64 * 1024
MAX_COMPANION_FILES = 16
MAX_SECONDS = 180
READER_NAME = 'scripts/verify_simulation_gqsp_inverse_physical_saved.py'
SOURCE_PINS = {
    READER_NAME: (18329, '5d74721fdca79056cf2c32565e99d30d3b8a66502e9fcc943e13b539e857ca13'),
    'src/openquantum/phase_safe_qasm.py': (11172, '2c82a55b1053bfac9ca89c03724b3a1f9cebe04d4d540e6c6d8d0e72fb37343a'),
    'src/openquantum/scalable_instrument_reconstruction.py': (4999, '26e3527e4c46bb39c3c2e05e37bc0e6d88dece7dd3e422416269f00a27fa5100'),
    'src/openquantum/scalable_instrument_replay.py': (25723, '947274996179d94595339afaf261030c346ba999b284d408068d026ed7e2a163'),
}
REPLAY_ROLES = {'verifier': READER_NAME,
    'phase_exporter': 'src/openquantum/phase_safe_qasm.py',
    'reconstruction': 'src/openquantum/scalable_instrument_reconstruction.py',
    'word_replay': 'src/openquantum/scalable_instrument_replay.py'}
ORIGINAL_SOURCE_ROLES = {
    'inverse_compiler': 'src/openquantum/simulation/gqsp_phase_generation.py',
    'signal_generator': 'src/openquantum/simulation/gqsp.py',
    'instrument_compiler': 'src/openquantum/scalable_instrument_resources.py',
    'physical_model': 'src/openquantum/scalable_instrument_model.py',
    'baseline_macro_source': 'src/openquantum/instrument_resources.py',
    'lock': 'requirements-lock.txt'}
LOGICAL = ROOT/'assets/generated/simulation/gqsp-phase-generation'
PHYSICAL = ROOT/'assets/generated/simulation/gqsp-phase-generation-physical'
COMPANION = ROOT/'assets/generated/simulation/gqsp-phase-generation-physical-verified'
LOGICAL_SHA = 'b43335588215fe4d0dbaf1001d0b382f36152f4e79e8bc51da873e57de2ee202'
STUDY_SHA = 'e4606f44508c35eb0c949eb0343d74780985b4e95cfee94fb1bcfc325e734205'
PHYSICAL_SHA = 'faced20e093eca318373b764f4f2d3d0ee8090b34d2b8e74b5399375bd0bbf37'
REPORT_SHA = 'b28d51cac988ca4373118f8f9aff08f9fb98662164e733017be895ebe12b3c56'
COMPANION_SHA = '91dec5178ffdeba1a55db103b63ca53cff611eabdd26e453ed89a0d674285bba'
TECHNICAL_SHA = '65ad49bd7346d8b150c1aafc06cf0d232d0e1b00f90cc6271b63b8c8b24fe8df'
QASM_NAMES = frozenset(('accepted-compiled.qasm', 'unconditional-compiled.qasm',
                        'accepted-size-n8-compiled.qasm', 'accepted-size-n64-compiled.qasm'))
E_NAME = 'guarded_replayed_operator_error_upper_estimate'
G_NAME = 'guarded_numerical_operator_error_upper_estimate'
S_NAME = 'small_full_unitary_error'
SIZES = (1, 2, 4, 8, 16, 32, 64)


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _digest(raw):
    return hashlib.sha256(raw).hexdigest()


def _stamp(s):
    return (s.st_dev, s.st_ino, s.st_mode, s.st_nlink, s.st_size,
            s.st_mtime_ns, s.st_ctime_ns)


def _ordinary_bytes(path, maximum=MAX_PACKET_BYTES):
    path = Path(path).absolute()
    _require('..' not in path.parts, 'input traversal refused')
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
    parent = os.open(path.anchor, flags | os.O_DIRECTORY)
    fd = None
    try:
        for part in path.parts[1:-1]:
            child = os.open(part, flags | os.O_DIRECTORY, dir_fd=parent)
            os.close(parent)
            parent = child
        before = os.stat(path.name, dir_fd=parent, follow_symlinks=False)
        _require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
                 and 0 <= before.st_size <= maximum, 'bounded ordinary input required')
        fd = os.open(path.name, flags, dir_fd=parent)
        _require(_stamp(os.fstat(fd)) == _stamp(before), 'input changed before admission')
        chunks, size = [], 0
        while True:
            block = os.read(fd, min(65536, maximum + 1 - size))
            if not block:
                break
            chunks.append(block)
            size += len(block)
            _require(size <= maximum, 'input byte bound exceeded')
        _require(_stamp(os.fstat(fd)) == _stamp(before)
                 and _stamp(os.stat(path.name, dir_fd=parent, follow_symlinks=False)) == _stamp(before),
                 'input changed during admission')
        return b''.join(chunks), _stamp(before)
    finally:
        if fd is not None:
            os.close(fd)
        os.close(parent)


def _json(raw):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            _require(key not in result, 'duplicate JSON key')
            result[key] = value
        return result
    def nonfinite(_):
        raise ValueError('nonfinite JSON number')
    return json.loads(raw, object_pairs_hook=unique, parse_constant=nonfinite)


def _parse_technical(raw):
    _require(type(raw) is bytes and 0 < len(raw) <= MAX_TECHNICAL_BYTES,
             'technical JSON must fit the 64 KiB byte bound before decoding')
    value = _json(raw)
    _require(type(value) is dict, 'technical JSON object required')
    return value


def _pinned(path, expected, snapshots, expected_bytes=None):
    path = Path(path).absolute()
    raw, stamp = _ordinary_bytes(path)
    _require(_digest(raw) == expected and (expected_bytes is None or len(raw) == expected_bytes),
             'independent retained-file identity differs: ' + path.name)
    snapshots[path] = (raw, stamp)
    return raw


def _packet_names(path):
    path = Path(path).absolute()
    _require(path.is_dir() and not path.is_symlink(), 'ordinary packet directory required')
    names = set()
    for item in path.iterdir():
        if item.name == '__pycache__':
            _require(item.is_dir() and not item.is_symlink(), 'ordinary runtime cache required')
            continue
        _require(item.is_file() and not item.is_symlink(), 'flat ordinary packet required')
        names.add(item.name)
    return names


def _authenticate_packet(path, manifest_sha256, snapshots, closed):
    path = Path(path).absolute()
    manifest = _json(_pinned(path/'manifest.json', manifest_sha256, snapshots))
    rows = manifest.get('files')
    _require(type(rows) is list and 1 <= len(rows) <= 40, 'bounded packet roster required')
    names, payloads, total = {'manifest.json'}, {}, 0
    for row in rows:
        _require(type(row) is dict and set(row) == {'name', 'bytes', 'sha256'}, 'canonical payload row required')
        name = row['name']
        _require(type(name) is str and name not in ('.', '..') and Path(name).name == name
                 and name not in names, 'distinct flat payload name required')
        _require(type(row['bytes']) is int and 0 <= row['bytes'] <= MAX_PACKET_BYTES,
                 'bounded payload byte count required')
        raw = _pinned(path/name, row['sha256'], snapshots, row['bytes'])
        names.add(name)
        payloads[name] = raw
        total += len(raw)
    _require(total == manifest['payload_bytes'] and total <= MAX_PACKET_BYTES,
             'packet payload budget differs')
    _require(_packet_names(path) == names, 'packet membership differs')
    closed[path] = names
    return manifest, payloads


def _guard(snapshots, closed):
    for path, (before, stamp) in snapshots.items():
        now, now_stamp = _ordinary_bytes(path)
        _require(now == before and now_stamp == stamp, 'source/input changed across original replay: ' + path.name)
    for path, names in closed.items():
        _require(_packet_names(path) == names, 'original packet membership changed across replay')


def _row_policy(retained, physical):
    _require(retained.get('schema') == 'openquantum.gqsp.inverse_saved_verification.v1', 'original technical schema required')
    _require(physical.get('schema') == 'openquantum.gqsp.inverse_physical.v2', 'original physical schema required')
    rows = physical['records'] + physical['accepted_output_size_scaling']
    _require(len(physical['records']) == 2 and len(rows) == 9
             and len(retained['records']) == 9, 'exact nine-row inverse study required')
    policy = []
    for index, row in enumerate(rows):
        n = (1 if index < 2 else SIZES[index-2])
        mode = 'unconditional' if index == 1 else 'accepted'
        name = 'diagonal-plus-i' if index < 2 else 'coupled-size-n' + str(n)
        pointer = '/records/' + str(index) if index < 2 else '/accepted_output_size_scaling/' + str(index-2)
        compiled = row['actual_compilation']
        identity = {'case_name': name, 'data_qubits': n, 'output_mode': mode,
                    'retained_report_json_pointer': pointer,
                    'authenticated_containing_report_sha256': REPORT_SHA,
                    'source_signature_sha256': compiled['source_signature_sha256'],
                    'compiled_signature_sha256': compiled['compiled_signature_sha256']}
        _require(row['case_name'] == name and row['output_mode'] == mode
                 and row['source_budget']['data_qubits'] == n, 'original row identity differs')
        for key, value in identity.items():
            _require(type(retained['records'][index][key]) is type(value)
                     and retained['records'][index][key] == value, 'retained row identity differs: ' + key)
        A = compiled['operator_error_allowance']
        R = compiled[G_NAME]
        _require(type(A) is float and math.isfinite(A) and 1e-9 <= A <= .1
                 and A == row['source_budget']['synthesis_operator_allowance'], 'original synthesis allowance differs')
        _require(type(R) is float and math.isfinite(R) and 0 <= R <= A
                 and compiled['per_matrix_frobenius_guard'] == 1e-12, 'original guarded compilation budget differs')
        policy.append({'identity': identity, 'allowance': A, 'recorded_total': R,
                       'small_reference': row[S_NAME], 'data_qubits': n})
    return policy


def _computed_paths(policy):
    paths = set()
    for index, row in enumerate(policy):
        prefix = '/records/' + str(index)
        paths.update((prefix + '/saved_replay_receipt/' + E_NAME,
                      prefix + '/saved_replay_receipt/' + G_NAME))
        if row['data_qubits'] <= 2:
            paths.add(prefix + '/' + S_NAME)
    _require(len(paths) == 22, 'exact 22 computed positions required')
    return paths


def _check_metrics(technical, policy):
    _require(type(technical.get('records')) is list and len(technical['records']) == 9,
             'exact nine technical rows required')
    for index, row in enumerate(policy):
        current = technical['records'][index]
        _require(type(current) is dict, 'technical row object required')
        for key, value in row['identity'].items():
            _require(type(current.get(key)) is type(value) and current[key] == value,
                     'technical row identity differs: ' + key)
        E = current['saved_replay_receipt'][E_NAME]
        G = current['saved_replay_receipt'][G_NAME]
        _require(type(E) is float and math.isfinite(E) and 0 <= E <= row['allowance'],
                 'fresh replayed operator estimate exceeds the original allowance')
        _require(type(G) is float and math.isfinite(G)
                 and G == max(row['recorded_total'], E) and G <= row['allowance'],
                 'guarded summary must be the exact original-R/fresh-E maximum')
        S = current[S_NAME]
        if row['data_qubits'] <= 2:
            _require(type(S) is float and math.isfinite(S) and 0 <= S <= row['allowance']
                     and math.isclose(S, row['small_reference'], abs_tol=1e-12, rel_tol=1e-9),
                     'small unitary error failed the original allowance/isclose guards')
        else:
            _require(S is None, 'larger-row full-unitary simulation claim changed')


def _compare_technical(fresh, retained, original_physical_report):
    """Check arithmetic and exact fields; genuine original replay is required by the caller."""
    policy = _row_policy(retained, original_physical_report)
    _check_metrics(retained, policy)
    _check_metrics(fresh, policy)
    allowed = _computed_paths(policy)
    changes = []
    def walk(current, prior, pointer):
        _require(type(current) is type(prior), 'technical JSON type differs: ' + pointer)
        if pointer in allowed:
            if current != prior:
                changes.append({'path': pointer, 'fresh': current, 'retained': prior})
        elif type(current) is dict:
            _require(set(current) == set(prior), 'technical JSON keys differ: ' + pointer)
            for key in sorted(current):
                walk(current[key], prior[key], pointer + '/' + key.replace('~', '~0').replace('/', '~1'))
        elif type(current) is list:
            _require(len(current) == len(prior), 'technical JSON list length differs: ' + pointer)
            for index, (a, b) in enumerate(zip(current, prior, strict=True)):
                walk(a, b, pointer + '/' + str(index))
        else:
            _require(current == prior, 'noncomputed technical value differs: ' + pointer)
    walk(fresh, retained, '')
    return changes


def _load_original(raw):
    module = ModuleType('_openquantum_authenticated_inverse_saved_reader')
    module.__file__ = str(ROOT/READER_NAME)
    sys.modules[module.__name__] = module
    exec(compile(raw, str(ROOT/READER_NAME), 'exec'), module.__dict__)
    _check_original_import_origins(require_model=False)
    return module


def _check_original_import_origins(*, require_model=True):
    origins = {'openquantum.phase_safe_qasm': REPLAY_ROLES['phase_exporter'],
        'openquantum.scalable_instrument_reconstruction': REPLAY_ROLES['reconstruction'],
        'openquantum.scalable_instrument_replay': REPLAY_ROLES['word_replay'],
        'openquantum.simulation.gqsp_phase_generation': ORIGINAL_SOURCE_ROLES['inverse_compiler'],
        'openquantum.simulation.gqsp': ORIGINAL_SOURCE_ROLES['signal_generator'],
        'openquantum.scalable_instrument_resources': ORIGINAL_SOURCE_ROLES['instrument_compiler'],
        'openquantum.scalable_instrument_model': ORIGINAL_SOURCE_ROLES['physical_model'],
        'openquantum.instrument_resources': ORIGINAL_SOURCE_ROLES['baseline_macro_source']}
    for name, filename in origins.items():
        # The original counted estimator imports this authenticated source lazily.
        if name == 'openquantum.scalable_instrument_model' and not require_model and name not in sys.modules:
            continue
        _require(name in sys.modules and Path(sys.modules[name].__file__).resolve() == ROOT/filename,
                 'original imported source origin differs: ' + name)


def _new_output(path, original_packets):
    path = Path(path)
    _require('..' not in path.parts, 'output traversal refused')
    path = path.absolute()
    _require(not path.exists() and path.parent.is_dir(), 'fresh output directory required')
    _require(all(not item.is_symlink() for item in (path,) + tuple(path.parents)), 'output symlink ancestor refused')
    _require(all(not path.is_relative_to(packet) for packet in original_packets)
             and not path.is_relative_to(ROOT/'src') and not path.is_relative_to(ROOT/'scripts'),
             'output must not overlap original packets or source directories')
    return path


def verify_portable(*, logical_packet=LOGICAL, logical_manifest_sha256=LOGICAL_SHA,
                    study_sha256=STUDY_SHA, physical_packet=PHYSICAL,
                    physical_manifest_sha256=PHYSICAL_SHA, report_sha256=REPORT_SHA,
                    companion_dir=COMPANION, companion_manifest_sha256=COMPANION_SHA,
                    output_dir=None, max_seconds=MAX_SECONDS):
    _require(type(max_seconds) in (int, float) and math.isfinite(max_seconds)
             and 0 < max_seconds <= MAX_SECONDS, 'global deadline must be in (0,180] seconds')
    started = time.monotonic()
    def tick():
        _require(time.monotonic()-started <= max_seconds, 'portable inverse verifier deadline exceeded')
    _require((logical_manifest_sha256, study_sha256, physical_manifest_sha256, report_sha256,
              companion_manifest_sha256) == (LOGICAL_SHA, STUDY_SHA, PHYSICAL_SHA, REPORT_SHA, COMPANION_SHA),
             'this replay requires the independent original study/packet/report pins')
    _require(companion_dir is not None, 'canonical companion is required')
    logical, physical, companion = map(lambda value: Path(value).absolute(),
                                      (logical_packet, physical_packet, companion_dir))
    snapshots, closed = {}, {}
    for name, (size, sha) in SOURCE_PINS.items():
        _pinned(ROOT/name, sha, snapshots, size)
    self_path = Path(__file__).resolve()
    self_raw, self_stamp = _ordinary_bytes(self_path)
    snapshots[self_path] = (self_raw, self_stamp)
    _, logical_files = _authenticate_packet(logical, LOGICAL_SHA, snapshots, closed)
    _, physical_files = _authenticate_packet(physical, PHYSICAL_SHA, snapshots, closed)
    _, companion_files = _authenticate_packet(companion, COMPANION_SHA, snapshots, closed)
    _require(_digest(logical_files['study.json']) == STUDY_SHA
             and _digest(physical_files['physical-resources.json']) == REPORT_SHA
             and _digest(companion_files['verification.json']) == TECHNICAL_SHA,
             'original study/report/technical identity differs')
    original = _json(physical_files['physical-resources.json'])
    retained = _parse_technical(companion_files['verification.json'])
    for role, filename in ORIGINAL_SOURCE_ROLES.items():
        _pinned(ROOT/filename, original['source_hashes'][role], snapshots)
    _require(set(retained['current_replay_source_hashes']) == set(REPLAY_ROLES), 'replay source roles differ')
    for role, filename in REPLAY_ROLES.items():
        _require(retained['current_replay_source_hashes'][role] == SOURCE_PINS[filename][1], 'original replay source pin differs')
    _compare_technical(retained, retained, original)
    _guard(snapshots, closed)
    tick()
    saved_path = list(sys.path)
    temporary = None
    try:
        reader = _load_original(snapshots[ROOT/READER_NAME][0])
        if output_dir is None:
            base = Path(tempfile.gettempdir()).resolve(strict=True)
            temporary = tempfile.TemporaryDirectory(prefix='inverse-gqsp-portable-', dir=base)
            destination = _new_output(Path(temporary.name)/'fresh', (logical, physical, companion))
        else:
            destination = _new_output(output_dir, (logical, physical, companion))
        tick()
        raw_result = reader.verify(logical_packet=logical, logical_manifest_sha256=LOGICAL_SHA,
            study_sha256=STUDY_SHA, physical_packet=physical, physical_manifest_sha256=PHYSICAL_SHA,
            report_sha256=REPORT_SHA, output_dir=destination,
            companion_dir=None, companion_manifest_sha256=None)
        _check_original_import_origins(require_model=True)
        tick()
        _require(raw_result['status'] == 'passed_saved_inverse_gqsp_physical_replay'
                 and raw_result['rows'] == 9 and raw_result['corrected_qasm_files'] == 4
                 and raw_result['phase_solver_calls'] == 0
                 and raw_result['native_grid_synthesis_calls'] == 0 and raw_result['native_qdk_calls'] == 0,
                 'unchanged original reader completion/scope differs')
        fresh_snapshots, fresh_closed = {}, {}
        manifest_raw, _ = _ordinary_bytes(destination/'manifest.json')
        fresh_manifest, fresh_files = _authenticate_packet(destination, _digest(manifest_raw),
                                                          fresh_snapshots, fresh_closed)
        _require(fresh_manifest['max_files'] == MAX_COMPANION_FILES
                 and fresh_manifest['max_output_bytes'] == MAX_PACKET_BYTES
                 and len(fresh_manifest['files']) <= MAX_COMPANION_FILES, 'original fresh companion caps differ')
        fresh_raw = fresh_files['verification.json']
        fresh = _parse_technical(fresh_raw)
        _require(raw_result['technical_verification_sha256'] == _digest(fresh_raw), 'genuine fresh technical identity differs')
        qasm = {}
        for name in sorted(QASM_NAMES):
            _require(fresh_files[name] == companion_files[name], 'original exact corrected-QASM check differs: ' + name)
            qasm[name] = _digest(fresh_files[name])
        changes = _compare_technical(fresh, retained, original)
        _guard(fresh_snapshots, fresh_closed)
        _guard(snapshots, closed)
        tick()
        metrics = [{'row': i, 'data_qubits': record['data_qubits'],
                    'fresh': {E_NAME: record['saved_replay_receipt'][E_NAME],
                              G_NAME: record['saved_replay_receipt'][G_NAME], S_NAME: record[S_NAME]},
                    'retained': {E_NAME: retained['records'][i]['saved_replay_receipt'][E_NAME],
                                 G_NAME: retained['records'][i]['saved_replay_receipt'][G_NAME],
                                 S_NAME: retained['records'][i][S_NAME]}}
                   for i, record in enumerate(fresh['records'])]
        return {'status': 'passed_portable_inverse_gqsp_saved_replay', 'rows': 9,
            'corrected_qasm_files': 4, 'corrected_qasm_sha256': qasm,
            'allowed_computed_positions': 22, 'observed_differences': changes,
            'fresh_and_retained_metrics': metrics,
            'retained_technical_sha256': TECHNICAL_SHA, 'fresh_technical_sha256': _digest(fresh_raw),
            'original_technical_bytes_equal': fresh_raw == companion_files['verification.json'],
            'original_reader_sha256': SOURCE_PINS[READER_NAME][1], 'portable_entry_sha256': _digest(self_raw),
            'original_unaccelerated_source_replay_executed': True,
            'original_per_word_total_small_unitary_and_model_checks_executed': True,
            'source_and_original_packet_guards_unchanged': True,
            'canonical_companion_authentication_and_exact_qasm_repeated': True,
            'phase_solver_calls': 0, 'native_grid_synthesis_calls': 0, 'native_qdk_calls': 0,
            'large_state_simulation_performed': False, 'original_packets_modified': False,
            'source_and_synthesis_formal_interval_certificate': False,
            'historical_technical_identity_renewed': False,
            'hardware_formal_or_publication_acceptance_renewed': False,
            'seconds': time.monotonic()-started}
    finally:
        sys.path[:] = saved_path
        if temporary is not None:
            temporary.cleanup()
        _guard(snapshots, closed)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--logical-packet', type=Path, default=LOGICAL)
    parser.add_argument('--logical-manifest-sha256', required=True)
    parser.add_argument('--study-sha256', required=True)
    parser.add_argument('--physical-packet', type=Path, default=PHYSICAL)
    parser.add_argument('--physical-manifest-sha256', required=True)
    parser.add_argument('--report-sha256', required=True)
    parser.add_argument('--companion-dir', type=Path, default=COMPANION)
    parser.add_argument('--companion-manifest-sha256', required=True)
    parser.add_argument('--output-dir', type=Path)
    parser.add_argument('--max-seconds', type=float, default=MAX_SECONDS)
    print(json.dumps(verify_portable(**vars(parser.parse_args())), sort_keys=True, allow_nan=False))


if __name__ == '__main__':
    main()
