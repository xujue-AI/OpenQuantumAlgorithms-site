#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Bounded portable replay of the unchanged selected structured-Dyson source.

The raw runner, source modules, saved QASM and numerical arrays stay exact.
Only six diagnosed degree-loader RY streams admit the observed one-ULP word
choice, at closed positions and with exact rational perturbation budgets.
Every original numerical replay check and invocation cap remains in force.
This is neither a floating-backend, synthesis, physical nor hardware certificate.
"""
from __future__ import annotations

import argparse
from collections import Counter
from decimal import Decimal
from fractions import Fraction
import hashlib
import json
import math
import os
from pathlib import Path
import resource
import signal
import stat
import sys
import time
import types

RAW_RUNNER_SHA256 = "5c8d72f6ede2c392141a55a4facca60b5c106b8b12c1a4441ec1032523f9c886"
RAW_RUNNER_BYTES = 20723
ROTATION_HELPER_SHA256 = "14de5f4622aab83317cad746a411945d31a16b8537398c2b5616d3280979c147"
MAX_SUPPORT_BYTES = 128 * 1024
MAX_REPORT_BYTES = 512 * 1024
ANGLE_ULP = Fraction(1, 1 << 52)
ZERO_PHASE_HEX = "0x0.0p+0"
NATIVE_NAMES = frozenset({"h", "x", "z", "s", "sdg", "t", "tdg", "cx", "ry", "rz", "p"})

# SHA, wire allocation, full primitive count and selected stream role.
PROGRAMS = {
    "one-k1-m2/Evolution": ("67e99fe5c771b323563350fc2e128cfc9cd407e8385c0a6ff6ac560b9e05aad6", 6, 1188, "primary"),
    "one-k1-m2/ControlledEvolution": ("60f7036a269a9b5a8b7999f4f2f9dd0208baebe8a057b4fedf1cfa75021b427c", 7, 1404, "primary"),
    "one-sort-k2-m2/Evolution": ("6469ff6b73d5c3e805269a20042911c55f113112b90c502a74d3665a6f5fc9d6", 9, 3848, "primary"),
    "one-sort-k2-m2/ControlledEvolution": ("a6eee0be2e24b630b799be39fafc789d9ee5b718b354b85614446c0469701190", 10, 4058, "primary"),
    "one-collision-k2-m1/Evolution": ("27e926ca02dd5c206f334b092fd59b3a2f62aaa093689caed03599094d2f2525", 6, 2316, "primary"),
    "one-collision-k2-m1/ControlledEvolution": ("fb94bc0436b64969b39f72c0ccf3d7da575139657f86fd3fceb2ee18ed59e620", 7, 2478, "primary"),
    "small-full-k1-m1/Evolution": ("b487e0a536ba15855c8aecd1f2585e36977732983396dbb12cb6978df9cf44b1", 5, 352, "primary"),
    "small-full-k1-m1/ControlledEvolution": ("6a06609a0dde98e46b92d1bb88c969209cab7f62d5e143f4e5add6092cfb028a", 6, 436, "primary"),
    "two-edge-k1-m1/Evolution": ("d13e99af56ae37fb128b1e325b0a70eedcfcdad83bff532040e703e247f23e34", 9, 1436, "primary"),
    "two-edge-k1-m1/ControlledEvolution": ("8f36aa7c0bc86aadaff320015a8ada623f50dd31029cc2b41d6f05636f1213c3", 10, 1673, "primary"),
    "zero-real-p1/consumer": ("616e7fe85ff06350ee7e50096ef115eb943a30d15bafbf08974f794a3d46f889", 10, 4060, "consumer"),
    "zero-real-p1/trial": ("71a7f43bc338f491478a7ca954f71bebc979848de2364cfc19e38cca0898cf39", 10, 4080, "trial"),
    "zero-imag-p1/consumer": ("1362befa0ba04e17f8d4c21745e4e2fd84c09e08481ee06913a3dcafcc0892e4", 10, 4061, "consumer"),
    "zero-imag-p1/trial": ("8c403e5130d50eaf14fa9d13359fd186faa945135ef062a6482cd946f618e193", 10, 4081, "trial"),
    "zero-real-p2/consumer": ("de45afc9d551530186b32941e0c41f05238124ae0e22d62b80b0817b9ddea463", 10, 8118, "consumer"),
    "zero-real-p2/trial": ("3e6207c466da12dd34045eb054a24c12f96b4750ebcb160fac6efe6bc545c311", 10, 8138, "trial"),
    "zero-imag-p2/consumer": ("39d0419e84a10e740e4ee71b311c72d164e4fc260420c424e436b5b709f927c2", 10, 8119, "consumer"),
    "zero-imag-p2/trial": ("272c6407ca6aa085215584f322d5454e0a9b48132afbdf69a2f06d85410173fd", 10, 8139, "trial"),
}
RY_SCOPE = {
    "one-k1-m2/Evolution": {"lines": (4, 184, 208, 388, 412, 592, 598, 778, 802, 982, 1006, 1186), "original_base_hex": "0x1.8eec7c9adc824p+0", "linux_base_hex": "0x1.8eec7c9adc825p+0", "budget": Fraction(3, 1 << 51)},
    "one-k1-m2/ControlledEvolution": {"lines": (4, 220, 244, 460, 484, 700, 706, 922, 946, 1162, 1186, 1402), "original_base_hex": "0x1.8eec7c9adc824p+0", "linux_base_hex": "0x1.8eec7c9adc825p+0", "budget": Fraction(3, 1 << 51)},
    "small-full-k1-m1/Evolution": {"lines": (4, 114, 122, 232, 240, 350), "original_base_hex": "0x1.8eec7c9adc824p+0", "linux_base_hex": "0x1.8eec7c9adc825p+0", "budget": Fraction(3, 1 << 52)},
    "small-full-k1-m1/ControlledEvolution": {"lines": (4, 142, 150, 288, 296, 434), "original_base_hex": "0x1.8eec7c9adc824p+0", "linux_base_hex": "0x1.8eec7c9adc825p+0", "budget": Fraction(3, 1 << 52)},
    "two-edge-k1-m1/Evolution": {"lines": (4, 443, 499, 938, 994, 1433), "original_base_hex": "0x1.8e1faa994b574p+0", "linux_base_hex": "0x1.8e1faa994b573p+0", "budget": Fraction(3, 1 << 52)},
    "two-edge-k1-m1/ControlledEvolution": {"lines": (4, 521, 577, 1094, 1150, 1667), "original_base_hex": "0x1.8e1faa994b574p+0", "linux_base_hex": "0x1.8e1faa994b573p+0", "budget": Fraction(3, 1 << 52)},
}


def _need(condition, message):
    if not condition:
        raise ValueError(message)


def _pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def _capture(path, cap=MAX_SUPPORT_BYTES):
    path = Path(path)
    before = path.lstat()
    _need(stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and before.st_size <= cap,
          "Bounded ordinary single-link support source required")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    keys = ("st_dev", "st_ino", "st_mode", "st_nlink", "st_size", "st_mtime_ns", "st_ctime_ns")
    with os.fdopen(fd, "rb") as stream:
        opened = os.fstat(stream.fileno())
        _need(all(getattr(before, key) == getattr(opened, key) for key in keys),
              "Support source changed before capture")
        raw = stream.read(cap + 1)
        after = os.fstat(stream.fileno())
    _need(len(raw) == before.st_size and all(getattr(before, key) == getattr(after, key) for key in keys)
          and all(getattr(before, key) == getattr(path.lstat(), key) for key in keys),
          "Support source changed during capture")
    return raw


def _load_support(path, name, expected_sha256, expected_bytes=None):
    raw = _capture(path)
    _need(_pin(raw)["sha256"] == expected_sha256
          and (expected_bytes is None or len(raw) == expected_bytes), "Support source anchor differs")
    module = types.ModuleType(name)
    module.__file__ = str(Path(path).resolve())
    exec(compile(raw, module.__file__, "exec"), module.__dict__)
    _need(_capture(path) == raw, "Support source changed during compilation")
    return module, raw


def _fraction(record):
    _need(type(record) is dict and set(record) == {"numerator", "denominator"}
          and type(record["numerator"]) is int and type(record["denominator"]) is int
          and record["denominator"] > 0, "Exact rational source audit required")
    return Fraction(record["numerator"], record["denominator"])


def _record_qasm(record, *, trial):
    """Independently join every literal operation, Float word and wire to QASM."""
    _need(type(record) is dict and type(record.get("n_qubits")) is int
          and 1 <= record["n_qubits"] <= 128, "Literal wire allocation required")
    q = record["n_qubits"]
    operations = record.get("operations")
    _need(type(operations) is list and 0 < len(operations) <= 200000
          and record.get("primitive_count") == len(operations), "Complete primitive inventory required")
    lines = ["OPENQASM 3.0;", 'include "stdgates.inc";', f"qubit[{q}] q;"]
    if trial:
        _need(record.get("n_clbits") == q and record.get("initialization_count") == q
              and record.get("readout_count") == q and record.get("trials_executed") == 0,
              "Complete unsampled reset/readout trial required")
        lines.append(f"bit[{q}] c;")
    counts = Counter()
    for operation in operations:
        _need(type(operation) is dict and operation.get("name") in NATIVE_NAMES | {"reset", "measure"},
              "Literal native operation required")
        name, wires, angle = operation["name"], operation.get("wires"), operation.get("angle")
        _need(type(wires) is list and len(wires) == (2 if name == "cx" else 1)
              and all(type(wire) is int and 0 <= wire < q for wire in wires)
              and len(set(wires)) == len(wires), "Exact operation wire/arity required")
        if name in {"ry", "rz", "p"}:
            _need(type(angle) is float and math.isfinite(angle) and operation.get("angle_hex") == angle.hex(),
                  "Literal operation Float word differs")
            text = format(Decimal.from_float(angle), "f")
            if "." not in text:
                text += ".0"
            head = f"{name}({text})"
        else:
            _need(angle is None and operation.get("angle_hex") is None,
                  "Discrete operation carries a parameter")
            head = name
        if name == "measure":
            _need(trial and operation.get("clbits") == wires, "Full matching classical readout required")
            lines.append(f"c[{wires[0]}] = measure q[{wires[0]}];")
        else:
            _need(name != "reset" or trial, "Unexpected coherent reset")
            _need(not trial or operation.get("clbits") == [], "Unexpected classical gate fields")
            lines.append(head + " " + ", ".join(f"q[{wire}]" for wire in wires) + ";")
        counts[name] += 1
    _need(record.get("gate_counts") == dict(sorted(counts.items())), "Exact full gate ledger differs")
    if trial:
        _need([op["name"] for op in operations[:q]] == ["reset"] * q
              and [op["wires"] for op in operations[:q]] == [[wire] for wire in range(q)]
              and [op["name"] for op in operations[-q:]] == ["measure"] * q
              and [op["wires"] for op in operations[-q:]] == [[wire] for wire in range(q)]
              and counts["reset"] == counts["measure"] == q,
              "Complete trial reset/readout chronology differs")
    return ("\n".join(lines) + "\n").encode("ascii")


def compare_literal_scope(original, replayed, *, label, expected_original_sha256,
                          record, expected_ledger, phase_hex, loader_context=None, helper=None):
    """Check closed Float alternatives, complete source audit and exact topology."""
    _need(label in PROGRAMS, "Selected literal program roster differs")
    expected_sha, wires, count, role = PROGRAMS[label]
    _need(expected_original_sha256 == expected_sha and _pin(original)["sha256"] == expected_sha,
          "Selected original QASM byte anchor differs")
    _need(phase_hex == ZERO_PHASE_HEX, "Positive-zero scalar phase required; no fitting")
    if role != "trial":
        _need(type(record.get("global_phase")) is float and record["global_phase"].hex() == ZERO_PHASE_HEX
              and record.get("global_phase_hex") == ZERO_PHASE_HEX, "Source scalar phase differs")
    _need(record.get("n_qubits") == expected_ledger.get("n_qubits") == wires
          and record.get("primitive_count") == expected_ledger.get("primitive_count") == count,
          "Selected complete wire/primitive ledger differs")
    _need(type(original) is bytes and type(replayed) is bytes and 0 < len(original) <= 16 << 20
          and 0 < len(replayed) <= 16 << 20 and _record_qasm(record, trial=role == "trial") == replayed,
          "Source record and complete literal QASM differ")
    before, after = original.splitlines(keepends=True), replayed.splitlines(keepends=True)
    _need(len(before) == len(after), "Literal line inventory differs")
    changed = tuple(number for number, pair in enumerate(zip(before, after), 1) if pair[0] != pair[1])
    if label not in RY_SCOPE:
        _need(not changed, "Strict selected stream literal bytes differ")
        return {"source_replay_exact_bytes": True, "literal_structure_equal": True,
                "changed_rotation_literals": 0, "all_changed_lines_checked": [],
                "rotation_operator_difference_upper_exact": "0", "operator_difference_budget_exact": "0",
                "global_scalar_phase_equal": True, "actual_circuit_ledger_equal": True,
                "frozen_original_sha256": expected_sha, "source_replay_sha256": _pin(replayed)["sha256"]}
    scope = RY_SCOPE[label]
    _need(not changed or changed == scope["lines"], "Changed positions are not the closed diagnosed RY roster")
    _need(type(loader_context) is dict, "Authenticated degree-loader context required")
    metadata = record.get("metadata")
    _need(type(metadata) is dict and metadata.get("config") == loader_context.get("config")
          and metadata.get("config_record") == json.dumps(loader_context["config"], sort_keys=True, separators=(",", ":"))
          and metadata.get("layout") == loader_context.get("layout") and metadata.get("stage") == "evolution"
          and metadata.get("controlled") is label.endswith("/ControlledEvolution"), "Exact source configuration/layout differs")
    degree = loader_context["layout"]["degree"]
    _need(type(degree) is list and len(degree) == 2, "Diagnosed two-bit degree register required")
    probabilities = tuple(_fraction(item) for item in loader_context["degree_probabilities"])
    _need(len(probabilities) == 4 and sum(probabilities, Fraction()) == 1
          and all(value >= 0 for value in probabilities), "Exact degree-loader probabilities differ")
    left, right = sum(probabilities[:2], Fraction()), sum(probabilities[2:], Fraction())
    audits = metadata.get("rotation_audits")
    _need(type(audits) is list and len(audits) <= record["primitive_count"], "Bounded source rotation audits required")
    indexed = {}
    for audit in audits:
        _need(type(audit) is dict and type(audit.get("index")) is int
              and 0 <= audit["index"] < count and audit["index"] not in indexed, "Unique source audit index required")
        indexed[audit["index"]] = audit
    bases = set()
    for line in scope["lines"]:
        index = line - 4
        audit, operation = indexed.get(index), record["operations"][index]
        _need(type(audit) is dict and audit.get("kind") == "loader" and audit.get("family") == "degree"
              and audit.get("slot") is None and audit.get("target_bit") == 1 and audit.get("prefix") == 0
              and _fraction(audit["left_mass"]) == left and _fraction(audit["right_mass"]) == right,
              "Diagnosed source loader mass/recipe differs")
        scale = _fraction(audit["scale"])
        _need(scale in (Fraction(1), Fraction(-1)) and type(audit.get("paired_inverse")) is bool
              and audit["paired_inverse"] == (scale == -1), "Source inverse/dyadic audit differs")
        base_hex = audit.get("base_float_hex")
        _need(base_hex in (scope["original_base_hex"], scope["linux_base_hex"]), "Unreviewed loader base Float word")
        base = float.fromhex(base_hex)
        _need(operation["name"] == "ry" and operation["wires"] == [degree[1]]
              and Fraction.from_float(operation["angle"]) == Fraction.from_float(base) * scale,
              "Source loader Float/axis/wire/scale join differs")
        original_angle = float(before[line - 1].split(b"(", 1)[1].split(b")", 1)[0])
        _need(Fraction.from_float(original_angle) == Fraction.from_float(float.fromhex(scope["original_base_hex"])) * scale,
              "Original loader word/polarity differs")
        bases.add(base_hex)
    _need(len(bases) == 1 and (not changed) == (bases == {scope["original_base_hex"]}),
          "Loader word choice is not coherent across all occurrences")
    if helper is None:
        helper, _ = _load_support(Path(__file__).resolve().with_name("portable_rotation_replay.py"),
                                  "_structured_dyson_rotation_certificate", ROTATION_HELPER_SHA256)
    comparison = helper.compare_flat_rotation_replay(original, replayed,
        expected_original_sha256=expected_sha, allowed_rotations=("ry",), max_operator_difference=scope["budget"])
    _need(comparison["changed_rotation_literals"] == len(changed)
          and Fraction(comparison["rotation_operator_difference_upper_exact"]) == len(changed) * ANGLE_ULP / 2,
          "Exact diagnosed perturbation sum differs")
    return {**comparison, "all_changed_lines_checked": list(changed),
            "closed_source_loader_lines": list(scope["lines"]), "source_loader_audit_joined": True,
            "global_scalar_phase_equal": True, "actual_circuit_ledger_equal": True,
            "closed_base_float_hex": next(iter(bases))}


def replay_portable(runner, rotations, asset, output):
    from structured_dyson import circuits, consumer, model
    from structured_dyson import reference as ref
    import numpy as np
    saved = runner.projection(asset)
    literal_program_comparisons = {}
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
            inventory = json.loads(saved['blobs'][case['selected_records']['inventory']]['utf8'])
            loader_context = {'config': case['config'],
                'layout': inventory['controlled_layout' if controlled else 'standalone_layout'],
                'degree_probabilities': inventory['degree_probabilities']}
            label = name + '/' + key
            original_blob = saved['blobs'][qasm_name]
            literal_program_comparisons[label] = compare_literal_scope(
                original_blob['utf8'].encode(), program.qasm().encode(), label=label,
                expected_original_sha256=original_blob['origin']['expanded_pin']['sha256'],
                record=program.record(), expected_ledger=case['programs'][key],
                phase_hex=program.global_phase_hex, loader_context=loader_context, helper=rotations)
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
        trial_record = trial.record()
        consumer_pin = runner.pin((json.dumps(program.record(), sort_keys=True, indent=2,
            allow_nan=False) + '\n').encode())
        _need(trial_record['consumer_record_pin'] == consumer_pin
              and trial_record['input_kind'] == row['input_kind']
              and trial_record['quadrature'] == row['quadrature'] and trial_record['power'] == row['power']
              and trial_record['all_workspace_outcomes_retained'] is True
              and trial_record['RNG_draws'] == trial_record['SDK_or_hardware_shots'] == 0,
              'Complete consumer/trial source identity differs')
        for text, suffix in [(program.qasm(), 'program.qasm'), (trial.qasm(), 'trial.qasm')]:
            is_trial = suffix == 'trial.qasm'
            label = row['name'] + ('/trial' if is_trial else '/consumer')
            original_blob = saved['blobs']['primary/consumers/' + row['name'] + '/' + suffix]
            literal_program_comparisons[label] = compare_literal_scope(
                original_blob['utf8'].encode(), text.encode(), label=label,
                expected_original_sha256=original_blob['origin']['expanded_pin']['sha256'],
                record=trial_record if is_trial else program.record(),
                expected_ledger={'n_qubits': row['program']['n_qubits'],
                    'primitive_count': row['program']['primitive_count']
                    + (2 * row['program']['n_qubits'] if is_trial else 0)},
                phase_hex=program.global_phase_hex, helper=rotations)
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
        retained = runner.array(saved['blobs'][name])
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
                            'fresh_array_pin': runner.pin(raw),
                            'retained_blob_pin': saved['blobs'][name]['origin']['expanded_pin']})
    _need(set(literal_program_comparisons) == set(PROGRAMS), 'Exact eighteen-program replay roster differs')
    return {'literal_program_comparisons': literal_program_comparisons,
        'literal_programs_compared': len(literal_program_comparisons),
        'primary_cases_executed': 5, 'primary_complete_clean_programs': 10,
        'fresh_arrays_compared': 30, 'comparisons': comparisons,
        'primary_diagnostics': diagnostics, 'consumer_diagnostics': consumer_diagnostics,
        'scaling_rows_numerically_replayed': 0, 'whole135_array_replay_claimed': False,
        'complete_same_workspace_consumers_executed': 4, 'trials_sampled': 0,
        'fresh_array_files': 30, 'fresh_array_output_bytes': emitted_bytes}, 0


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--asset-root', type=Path, required=True)
    parser.add_argument('--expected-python-sha256', required=True)
    parser.add_argument('--mode', choices=('replay',), required=True)
    parser.add_argument('--output', type=Path, required=True)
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
    own_path = Path(__file__).resolve()
    own_raw = _capture(own_path)
    report = {'schema': 'openquantum.structured_dyson.portable_selected_replay.v1',
        'mode': args.mode, 'historical_execution_authority_transferred': False,
        'native_resource_provider_calls': 0, 'QDK_GPU_remote_kernel_publication_calls': 0,
        'floating_backend_error_certified': False, 'physical_or_synthesis_acceptance': False,
        'portable_runner_source_pin': _pin(own_raw), 'raw_runner_replaced_or_modified': False,
        'source_or_saved_angle_words_modified': False, 'global_module_monkeypatch': False}
    finder = None
    code = 1
    try:
        runner_path = own_path.with_name('reproduce_structured_dyson.py')
        helper_path = own_path.with_name('portable_rotation_replay.py')
        runner, runner_raw = _load_support(runner_path, '_structured_dyson_preserved_raw_runner',
                                          RAW_RUNNER_SHA256, RAW_RUNNER_BYTES)
        rotations, helper_raw = _load_support(helper_path, '_structured_dyson_rotation_certificate',
                                              ROTATION_HELPER_SHA256)
        report['raw_runner_source_pin'] = _pin(runner_raw)
        report['rotation_helper_source_pin'] = _pin(helper_raw)
        _need(runner.UPDATE_CAP == 180_000_000, 'Original invocation update cap differs')
        fresh, snapshots, finder, guard = runner.setup(args.asset_root, args.expected_python_sha256)
        report['fresh_source_environment_metadata'] = fresh
        result, code = replay_portable(runner, rotations, args.asset_root, args.output)
        report['results'] = result
        report['compiled_source_imports'] = finder.receipts
        from structured_dyson import reference
        report['invocation_budget'] = reference.invocation_budget_record()
        guard.verify_source_tree(args.asset_root / 'source')
        if any(runner.pin(runner.capture(args.asset_root / 'source' / name)) != runner.pin(raw)
               for name, raw in snapshots.items()):
            raise ValueError('Source changed during reproduction')
        report['all20_original_source_inputs_unchanged'] = True
        report['post_python_file_pin'] = runner.pin(runner.capture(Path(sys.executable).resolve(), 64 * 1024 * 1024))
        if report['post_python_file_pin']['sha256'] != args.expected_python_sha256:
            raise ValueError('Interpreter file changed during reproduction')
        if any(name == 'qdk' or name.startswith('qdk.') for name in sys.modules):
            raise ValueError('Unrequested QDK import occurred')
        runner.projection(args.asset_root)
        _need(_capture(runner_path) == runner_raw and _capture(helper_path) == helper_raw
              and _capture(own_path) == own_raw, 'Replay support sources changed during invocation')
    except Exception as error:
        report['error'] = {'type': type(error).__name__, 'message': str(error)}
        if finder is not None:
            report['compiled_source_imports'] = finder.receipts
        code = 1
    report['actual_inner_exit'] = code
    report['wall_seconds'] = time.monotonic() - started
    report['scope'] = ('Fresh selected numeric replay with original thresholds and source/runtime/caps; '
        'six closed degree-loader RY Float alternatives have exact unconditional ideal-program perturbation bounds. '
        'Original bytes remain authenticated. No floating-backend, general-size, physical, synthesis or hardware acceptance follows.')
    encoded = (json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + '\n').encode()
    _need(len(encoded) <= MAX_REPORT_BYTES, 'Portable replay report exceeds its byte cap')
    (args.output / 'result.json').write_bytes(encoded)
    print(json.dumps({'mode': args.mode, 'actual_inner_exit': code,
        'result': str(args.output / 'result.json'), 'error': report.get('error')}))
    return code


if __name__ == '__main__':
    raise SystemExit(main())

