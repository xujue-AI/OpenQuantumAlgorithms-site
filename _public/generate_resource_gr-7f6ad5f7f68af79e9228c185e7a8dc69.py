"""Generate the compact additive original-equality resource packet."""
from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import importlib.metadata
import importlib.util
import io
import json
from pathlib import Path
import shutil
import sys
import time

CODE_ROOT = Path(__file__).resolve().parents[1]
SOURCE = 'src/openquantum/resource_intakes_grover_equality.py'
SCRIPT = 'scripts/generate_resource_grover_equality.py'
TEST = 'tests/test_resource_intakes_grover_equality.py'
LIMIT = 400_000  # Below 0.4 MiB; expanded selected payload remains below 64 MiB.


def pin(path):
    raw = Path(path).read_bytes()
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def write_json(path, value):
    path.write_text(json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + '\n')


def addon():
    path = CODE_ROOT / SOURCE
    spec = importlib.util.spec_from_file_location('_grover_equality_resource_addon', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def generate(root, output):
    root, output = Path(root).resolve(), Path(output).resolve()
    if output.exists():
        raise ValueError('Use a new output directory; stopped resource packets are not overwritten')
    versions = {k: importlib.metadata.version(k) for k in ('numpy', 'qiskit', 'qdk')}
    if sys.version_info[:2] != (3, 12) or versions != {'numpy': '2.5.4', 'qiskit': '2.6.2', 'qdk': '1.34.0'}:
        raise ValueError('Use the pinned Python 3.12 package environment')
    module = addon()
    before = {rel: pin(root / rel) for rel in module.DEPENDENCIES}
    stopped = {'assets/generated/resource-baseline-20261125/amplification/manifest.json': pin(root / 'assets/generated/resource-baseline-20261125/amplification/manifest.json'),
               'fragments/resources/20261125/amplification-publication-map.json': pin(root / 'fragments/resources/20261125/amplification-publication-map.json')}
    source_pins = {rel: pin(CODE_ROOT / rel) for rel in (SOURCE, SCRIPT, TEST)}
    started = time.monotonic()
    rows = module.evaluate(root)
    externals = dict(before)
    for row in rows:
        externals.update(row['sources'])
    for rel in ('downloads/baseline-instrument-v5/manifest.json',
                'downloads/baseline-instrument-v5/code/conditional_model.py', 'requirements-lock.txt'):
        externals[rel] = pin(root / rel)
    book = {'schema': 'openquantum.grover_equality_full_records.v1', 'date': '2026-11-26',
            'kind': 'complete_original_program_with_conditional_native_setup_and_procedure_fidelity',
            'cases': rows, 'external_dependency_pins': externals, 'new_resource_source_pins': source_pins,
            'packages': versions, 'python': sys.version.split()[0],
            'source_and_resource_arithmetic_only': True, 'native_synthesis_calibration_population_calls': 0}
    raw = (json.dumps(book, sort_keys=True, separators=(',', ':'), allow_nan=False) + '\n').encode()
    if len(raw) >= 64 * 1024 * 1024:
        raise ValueError('Expanded selected record body exceeds unchanged 64 MiB cap')
    stream = io.BytesIO()
    with gzip.GzipFile(fileobj=stream, mode='wb', mtime=0) as archive:
        archive.write(raw)
    packed = stream.getvalue()
    if gzip.decompress(packed) != raw:
        raise RuntimeError('Lossless shared record-body round trip failed')
    output.mkdir(parents=True)
    (output / 'records.json.gz').write_bytes(packed)
    record_pin = {**pin(output / 'records.json.gz'), 'uncompressed_bytes': len(raw),
                  'uncompressed_sha256': hashlib.sha256(raw).hexdigest()}
    index, physical_csv = [], []
    for i, row in enumerate(rows):
        scenarios = []
        for scenario in row['physical_scenarios']:
            estimate = scenario['estimate']
            selected = min(estimate['pareto_points'], key=lambda p: p['peak_physical_qubits'], default=None)
            summary = {'physical_error_rate': scenario['physical_error_rate'],
                       'T_multiplier': scenario['T_multiplier'],
                       'feasible_points': len(estimate['all_feasible_points']),
                       'refused_candidates': len(estimate['refused_candidates']),
                       'minimum_area_Pareto_point': None if selected is None else {k: selected[k] for k in
                         ('data_code_distance', 'peak_physical_qubits', 'capped_trial_factory_runtime_given_T_demand_ns', 'reserved_machine_qubit_seconds')}}
            scenarios.append(summary)
            physical_csv.append({'id': row['id'], 'n': row['n'], 'p': row['task']['input']['known_success_fraction'],
                                 'physical_error_rate': scenario['physical_error_rate'], 'T_multiplier': scenario['T_multiplier'],
                                 'feasible_points': summary['feasible_points'],
                                 'peak_physical_qubits': '' if selected is None else selected['peak_physical_qubits'],
                                 'runtime_ns': '' if selected is None else selected['capped_trial_factory_runtime_given_T_demand_ns'],
                                 'physical_qubit_seconds': '' if selected is None else selected['reserved_machine_qubit_seconds']})
        index.append({'id': row['id'], 'n': row['n'], 'status': row['status'],
                      'original_report_pointer': row['task']['original_report_pointer'],
                      'p': row['task']['input']['known_success_fraction'],
                      'qubits': row['source']['qubits'], 'primitive_operations': row['source']['primitive_operations'],
                      'routed_primitive_operations': row['source']['routed_primitive_operations'],
                      'original_complete_attempts': row['complete_attempts'],
                      'native_setup_operations': row['task']['active_native_setup']['total_native_operations'],
                      'whole_workload_native_operations': row['postprocessing_decisions'],
                      'original_target_met': row['original_target_met'],
                      'original_statistical_confidence_accepted': False,
                      'full_record': {'path': 'records.json.gz', **record_pin, 'json_pointer': f'/cases/{i}'},
                      'physical_summary': scenarios})
    write_json(output / 'index.json', {'schema': 'openquantum.grover_equality_index.v1',
               'date': '2026-11-26', 'cases': index, 'external_dependency_pins': externals,
               'stopped35_pins_unchanged': stopped, 'full_record_body': record_pin})
    with (output / 'minimum-area.csv').open('w', newline='') as file:
        writer = csv.DictWriter(file, fieldnames=list(physical_csv[0]))
        writer.writeheader(); writer.writerows(physical_csv)
    for rel in (SOURCE, SCRIPT, TEST):
        target = output / 'code' / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(CODE_ROOT / rel, target)
    anchor = 'grover-equality-original-surface-baseline-20261126'
    fragment = f'({anchor})=\n### Conditional baseline for the original equality family\n\n'
    fragment += ('These ten preserved complete programs use uniform product preparation and\n'
                 'the actual all-positive unit-clause equality predicate. Their success\n'
                 'probability is $2^{-n}$, not a fixed $1/8$ family. The number of rounds\n'
                 'grows from 1 at $n=2$ to 50 at $n=12$, with $O(n2^{n/2})$ logical work.\n\n'
                 'The assessment preserves one original complete trial, including every\n'
                 'preparation/inverse, good/zero phase, scratch uncomputation, reset and\n'
                 'readout. It prices a separate implemented-procedure fidelity contract;\n'
                 'the original 0.01 witness-confidence target remains unproved. The mean\n'
                 'T-demand fit supplies neither actual rotation words nor a numerical\n'
                 'phase/floor certificate.\n\n'
                 'Active native setup is explicit: three source-derived scalar schedules,\n'
                 'bounded input/metadata work, and two 64-bit words per routed instruction\n'
                 'plus eight header words. These semantic operations use a conditional\n'
                 'frozen controller reaction slot, with common machine/factory holding and\n'
                 'idle exposure charged. Recorded CPU/wall observations and deadlines are\n'
                 'not used to infer work or calibrated latency. General source export,\n'
                 'plots and state diagnostics remain outside this bounded native service.\n\n'
                 'At physical error $10^{-4}$ and T-demand multiplier 1, the following\n'
                 'rows select the smallest peak-qubit retained Pareto point.\n\n'
                 '| n | p | Primitives | Native setup operations | Peak physical qubits | Reserved runtime (s) | Physical-qubit seconds |\n'
                 '| ---: | --- | ---: | ---: | ---: | ---: | ---: |\n')
    for item in index:
        p = next(x['minimum_area_Pareto_point'] for x in item['physical_summary'] if x['T_multiplier'] == 1 and x['physical_error_rate'] == .0001)
        vals = ('—', '—', '—') if p is None else (f"{p['peak_physical_qubits']:,}", f"{p['capped_trial_factory_runtime_given_T_demand_ns']/1e9:.6g}", f"{p['reserved_machine_qubit_seconds']:.6g}")
        fragment += '| ' + ' | '.join((str(item['n']), item['p'], f"{item['primitive_operations']:,}", f"{item['native_setup_operations']:,}", *vals)) + ' |\n'
    fragment += ('\nAll six physical/demand scenarios, admitted and refused candidates and\n'
                 'full source/setup/fidelity budgets are retained losslessly in the\n'
                 'shared gzip body. Original source and frozen v5 references are externally\n'
                 'pinned instead of duplicated. The n2 quantum source aliases the quarter\n'
                 'example; its named equality setup is assessed separately. Larger original\n'
                 'equality refusals and the earlier 35-case packet remain unchanged.\n')
    (output / 'chapter-fragment.md').write_text(fragment)
    write_json(output / 'publication-map.json', {'schema': 'openquantum.grover_equality_publication_map.v1',
               'date': '2026-11-26', 'authoritative_role_id': 'grover-exact-known-success-weighted',
               'scope': 'TEN original materialized decreasing-probability equality rows',
               'target': 'algorithms/grover/exact-known-success.md', 'anchor': anchor,
               'heading': 'Conditional baseline for the original equality family',
               'fragment': {'path': 'chapter-fragment.md', **pin(output / 'chapter-fragment.md')},
               'required_case_ids': [row['id'] for row in rows],
               'case_records': [{'id': item['id'], 'original_report_pointer': item['original_report_pointer'],
                                 'full_record': item['full_record']} for item in index],
               'original_confidence_claimed': False, 'source_target_trial_caps_substituted': False,
               'external_dependency_pins': externals, 'stopped35_unchanged': stopped})
    (output / 'README.md').write_text('''# Original Grover equality resource supplement — 26 November 2026

Ten original complete source programs: report /records/8..17, n2,3,4,5,6,7,8,9,10,12.
The original trial/target/cap/scientific packets are preserved. This is a conditional
full-procedure fidelity estimate with source-derived bounded native setup, not a
witness-confidence theorem. Source counts and source-specific native decisions are
charged on the same frozen machine/factory, including reserved idle/controller work.

`records.json.gz` is a single lossless JSON body containing every full case and all
candidate ledgers. `index.json` gives compressed/expanded pins and RFC6901 /cases/i
pointers. Repeated frozen descriptions share the compressed body; original source
programs and v5 bodies are exact external dependencies rather than duplicate assets.

Reproduce with the original frozen source checkout and locked Python 3.12 packages:

    python code/scripts/generate_resource_grover_equality.py --source-root ORIGINAL_CHECKOUT --output NEW_DIRECTORY

The copied addon resolves the same explicitly pinned original/v5 dependencies.
It runs source counting/resource arithmetic only; it never calls original phase
constructors, population/state simulation, synthesis or native calibration.
Public total/selected expanded caps remain unchanged. This additive inclusive
packet is limited to 400,000 bytes, below 0.4 MiB. No earlier packet is repinned.
''')
    if before != {rel: pin(root / rel) for rel in module.DEPENDENCIES}:
        raise RuntimeError('External frozen source changed during resource replay')
    if stopped != {rel: pin(root / rel) for rel in stopped}:
        raise RuntimeError('Stopped35 metadata changed during addon replay')
    files = {str(p.relative_to(output)): pin(p) for p in sorted(output.rglob('*')) if p.is_file()}
    manifest = {'schema': 'openquantum.grover_equality_manifest.v1', 'files': files,
                'source_pins': source_pins, 'external_dependency_pins': externals,
                'inclusive_byte_limit': LIMIT, 'selected_expanded_limit_bytes': 64 * 1024 * 1024,
                'native_or_population_calls': 0}
    write_json(output / 'manifest.json', manifest)
    total = sum(p.stat().st_size for p in output.rglob('*') if p.is_file())
    if total > LIMIT:
        raise ValueError(f'Inclusive additive packet {total} bytes exceeds unchanged {LIMIT}-byte cap')
    return {'cases': 10, 'manifest': pin(output / 'manifest.json'), 'inclusive_bytes': total,
            'expanded_record_bytes': len(raw), 'elapsed_seconds': time.monotonic() - started,
            'native_or_population_calls': 0, 'source_and_stopped35_pins_unchanged': True}


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--source-root', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(generate(args.source_root, args.output), sort_keys=True), flush=True)
