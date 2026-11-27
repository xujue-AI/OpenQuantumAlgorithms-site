#!/usr/bin/env python3
"""Generate one fresh bounded tuned-bath evidence bundle; never update old data."""
from __future__ import annotations

import argparse
from fractions import Fraction
import hashlib
import importlib.metadata
import json
import math
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import numpy as np
from scipy.linalg import expm
from qiskit import qasm2
from qiskit.quantum_info import DensityMatrix, Operator, partial_trace

from openquantum.simulation.bath_finite_contract import (
    bath_law, build_preparation, collision_circuit, exact_resource_counts,
    fraction_record, observable_budget, sample_schedule,
)


def encode(value):
    if isinstance(value, Fraction):
        return fraction_record(value)
    if isinstance(value, complex):
        return {"real": value.real, "imag": value.imag}
    if isinstance(value, np.ndarray):
        return encode(value.tolist())
    if isinstance(value, list):
        return [encode(x) for x in value]
    if isinstance(value, tuple):
        return [encode(x) for x in value]
    if isinstance(value, dict):
        return {key: encode(x) for key, x in value.items()}
    return value


def write_json(path, data):
    path.write_text(json.dumps(encode(data), indent=2, sort_keys=True) + "\n")


def independent_checks():
    """Independent dense Hamiltonian reference and all input matrix-unit checks."""
    x = np.array([[0, 1], [1, 0]], complex)
    z = np.diag([1, -1]).astype(complex)
    identity = np.eye(2)
    h = np.kron(identity, z) / 2 - np.kron(z, identity) / 2 + np.kron(x, x) / math.sqrt(3)
    reference = expm(-1j * math.pi * math.sqrt(3) / 2 * h)
    actual = Operator(collision_circuit()).data
    operator_error = float(np.max(np.abs(actual - reference)))
    channel_error = 0.0
    completeness_error = 0.0
    records = []
    for beta in ("0", "0.5", "1", "2", "8"):
        law = bath_law(beta)
        q = float(law.probability)
        kraus = []
        for e_in, weight in enumerate((1 - q, q)):
            for e_out in range(2):
                kraus.append(np.array([[math.sqrt(weight) * actual[s_out + 2 * e_out, s_in + 2 * e_in]
                                        for s_in in range(2)] for s_out in range(2)]))
        comp = sum(k.conj().T @ k for k in kraus)
        completeness_error = max(completeness_error, float(np.max(np.abs(comp - identity))))
        errors = []
        for a in range(2):
            for b in range(2):
                unit = np.zeros((2, 2), complex)
                unit[a, b] = 1
                output = sum(k @ unit @ k.conj().T for k in kraus)
                target = np.diag([q, 1 - q]) if a == b else np.zeros((2, 2))
                errors.append(float(np.max(np.abs(output - target))))
        channel_error = max(channel_error, max(errors))
        records.append({"beta": beta, "law": law.__dict__, "kraus": kraus,
                        "matrix_unit_entry_errors": errors, "budget": observable_budget(law)})
    joint_error = 0.0
    tiny = []
    for n in (1, 2, 3):
        for choices in ((0,) * n, tuple(j % 2 for j in range(n)), (1,) * n):
            circuit = build_preparation(n, choices, measure=False)
            # Start with all wires one: explicit initialization is exercised.
            start = np.zeros(1 << (n + 1), complex)
            start[-1] = 1
            output = DensityMatrix(start).evolve(circuit)
            expected_index = sum((1 - bit) << j for j, bit in enumerate(choices))
            expected = np.zeros_like(output.data)
            expected[expected_index, expected_index] = 1
            error = float(np.max(np.abs(output.data - expected)))
            joint_error = max(joint_error, error)
            tiny.append({"n_systems": n, "choices": choices, "joint_entry_error": error,
                         "reduced_state": partial_trace(output, [n]).data})
    if max(operator_error, channel_error, completeness_error, joint_error) > 1e-12:
        raise ValueError("Fixed independent numerical guard failed")
    return {"operator_entry_error": operator_error, "all_matrix_unit_channel_entry_error": channel_error,
            "kraus_completeness_entry_error": completeness_error, "tiny_joint_entry_error": joint_error,
            "reference_system_cap": 3, "operator_reference": reference, "operator_actual": actual,
            "laws_and_budgets": records, "tiny_preparations": tiny,
            "guard": 1e-12, "numerical_guard_is_certificate": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    output = args.output_dir.resolve()
    if output.exists():
        parser.error("Output directory must be absent; no old result may be overwritten")
    if not output.parent.is_dir():
        parser.error("Output parent must already exist")
    start = time.monotonic()
    source_paths = ("src/openquantum/simulation/bath_finite_contract.py",
                    "scripts/generate_bath_finite_contract.py", "tests/test_bath_finite_contract.py")
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    code_pins = {path: hashlib.sha256((ROOT / path).read_bytes()).hexdigest() for path in source_paths}
    snapshots = [subprocess.run(["git", "show", f"{head}:{path}"], cwd=ROOT, capture_output=True)
                 for path in source_paths]
    match = all(item.returncode == 0 and item.stdout == (ROOT / path).read_bytes()
                for path, item in zip(source_paths, snapshots))
    checks = independent_checks()
    output.mkdir()
    law = bath_law("1", 20)
    exports = []
    for n in (1, 2, 3, 4, 16, 64):
        choices = sample_schedule(n, law, 20261118 + n)
        circuit = build_preparation(n, choices)
        name = f"n{n}-thermal-trial.qasm"
        (output / name).write_text(qasm2.dumps(circuit) + "\n")
        counts = exact_resource_counts(n, choices)
        if counts["total"] != len(circuit.data) or any(int(circuit.count_ops().get(key, 0)) != value
              for key, value in counts.items() if key in {"x", "z", "h", "s", "cx", "reset", "measure"}):
            raise ValueError("Actual primitive stream disagrees with its accounting")
        export_error = None
        if n <= 3:
            replay = qasm2.loads((output / name).read_text()).remove_final_measurements(inplace=False)
            external = np.zeros(1 << (n + 1), complex)
            external[-1] = 1
            observed = DensityMatrix(external).evolve(replay).data
            expected = np.zeros_like(observed)
            expected_index = sum((1 - bit) << j for j, bit in enumerate(choices))
            expected[expected_index, expected_index] = 1
            export_error = float(np.max(np.abs(observed - expected)))
            if export_error > 1e-12:
                raise ValueError("Actual exported reset/preparation stream failed its guard")
        exports.append({"n_systems": n, "bath_bits": choices, "seed": 20261118 + n,
                        "source": name, "counts": counts,
                        "simulation": "actual_export_joint_density_checked" if n <= 3 else "generation_only",
                        "export_joint_entry_error": export_error,
                        "classical_draws": n, "uniform_bits_per_draw": law.bits})
    (output / "collision.qasm").write_text(qasm2.dumps(collision_circuit()) + "\n")
    (output / "collision.txt").write_text(str(collision_circuit().draw("text", fold=100)) + "\n")
    word = collision_circuit()
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1040 160" role="img" aria-label="Actual fourteen Clifford gates of the tuned full XX collision">',
           '<rect width="1040" height="160" fill="white"/>',
           '<text x="24" y="24" font-family="sans-serif" font-size="16">Tuned full-XX collision: actual Clifford word</text>',
           '<g stroke="#25334b" stroke-width="1.5" fill="white">',
           '<path d="M70 60H1020 M70 110H1020"/>']
    for index, item in enumerate(word.data):
        xx = 95 + 65 * index
        wires = [word.find_bit(q).index for q in item.qubits]
        if item.operation.name == "cx":
            yy, target = 60 + 50 * wires[0], 60 + 50 * wires[1]
            svg.extend([f'<path d="M{xx} {yy}V{target}"/>',
                        f'<circle cx="{xx}" cy="{yy}" r="4" fill="#25334b"/>',
                        f'<circle cx="{xx}" cy="{target}" r="10"/>',
                        f'<path d="M{xx-7} {target}H{xx+7} M{xx} {target-7}V{target+7}"/>'])
        else:
            yy = 60 + 50 * wires[0]
            svg.extend([f'<rect x="{xx-16}" y="{yy-14}" width="32" height="28" rx="3"/>',
                        f'<text x="{xx}" y="{yy+5}" text-anchor="middle" stroke="none" fill="#25334b" font-family="sans-serif" font-size="15">{item.operation.name.upper()}</text>'])
    svg.extend(['</g><g font-family="sans-serif" font-size="14" fill="#25334b"><text x="20" y="65">S q0</text><text x="20" y="115">E q1</text></g></svg>'])
    (output / "collision.svg").write_text("\n".join(svg) + "\n")
    source_dir = output / "sources"
    source_dir.mkdir()
    for relative in source_paths:
        shutil.copyfile(ROOT / relative, source_dir / Path(relative).name)
    shutil.copyfile(ROOT / "requirements-lock.txt", output / "requirements-lock.txt")
    shutil.copyfile(ROOT / "LICENSE", output / "LICENSE.txt")
    (output / "README.md").write_text(
        "# A new tuned full-XX finite collision\n\n"
        "This is a constant-pulse, independent-spin specialization, not the historical Gaussian/GL17 "
        "or interacting bath protocol. Each QASM is one fixed sampled schedule; the thermal density "
        "contract averages fresh independent ideal uniform-integer draws under the exact dyadic law. "
        "Seeded schedules do not certify an iid population.\n\n"
        "The 14-gate Clifford collision retains its global sign through an explicit X-Z-X-Z word. "
        "All input resets, bath X choices, bath discard/reset and final readouts are present. "
        "The exact finite-law Z bias and Hoeffding predicate use rational Taylor enclosures. "
        "Numerical Hamiltonian/channel/reset checks are separate diagnostics.\n\n"
        "Only n<=3 exports have actual joint-density checks. n=4,16,64 are generation only. "
        "The logical source has zero arbitrary rotations/T states; hardware faults, calibration, "
        "routing/reset/controller/idle time and physical resources are unmodeled. "
        "No sampling population, general paper mixing theorem or advantage was executed.\n\n"
        "Source snapshots and exact byte hashes are retained. source_commit is null if the selected "
        "source files were not in the recorded Git HEAD; this is not a successful commit claim. "
        "Run the repository producer only with its complete selected source tree and an absent "
        "output directory.\n\n"
        "Original project code is MIT licensed. Locked dependencies: Python 3.12.14; Qiskit 2.6.2 "
        "(Apache-2.0), NumPy 2.5.4 (BSD-3-Clause), SciPy 1.18.1 (BSD-3-Clause). "
        "The repository bibliography pins exact Qiskit/SciPy sources.\n")
    environment = {"python": platform.python_version(), "interpreter_contract": "locked Python 3.12 virtual environment",
                   "platform": platform.platform(), "backend": "CPU", "seed": 20261118,
                   "packages": {p: importlib.metadata.version(p) for p in ("qiskit", "numpy", "scipy")},
                   "lock_sha256": hashlib.sha256((ROOT / "requirements-lock.txt").read_bytes()).hexdigest()}
    write_json(output / "results.json", {"status": "executed_bounded_new_finite_collision",
        "scope": "tuned_constant_full_XX_independent_spins_finite_dyadic_bath_law",
        "source_commit": head if match else None, "git_head_at_execution": head,
        "selected_source_bytes_match_commit": match, "source_sha256": code_pins,
        "environment": environment, "parameters": {"system_h": "Z/2", "bath_h": "-Z/2",
        "full_coupling": "XX/sqrt(3)", "duration": "pi*sqrt(3)/2", "beta": "1", "bath_bits": 20},
        "checks": checks, "exports": exports, "exact_logical_contract": {
            "one_collision_replacement": True, "contraction_after_one_round": "0",
            "finite_pulse_and_splitting_error": "0 for the exact tuned logical model",
            "arbitrary_rotation_synthesis_required": False, "nonclifford_states": 0,
            "bernoulli_quantization_bias_enclosed_by_exact_rational_arithmetic": True},
        "exclusions": ["original Gaussian/GL17 pulse", "interacting-system mixing", "paper theorem reproduction",
            "analog calibration", "physical faults/reset/readout/controller/routing time", "physical resources",
            "literal sampling population", "independence certification for seeded PRNG"],
        "elapsed_seconds": time.monotonic() - start, "whole_hardware_accuracy_certified": False})
    files = sorted(p for p in output.rglob("*") if p.is_file())
    write_json(output / "manifest.json", {"schema": "openquantum.bath_finite_contract.v1",
        "files": {str(p.relative_to(output)): {"bytes": p.stat().st_size,
                   "sha256": hashlib.sha256(p.read_bytes()).hexdigest()} for p in files}})
    print(json.dumps({"output": str(output), "payload_files": len(files),
                      "source_commit": head if match else None, "git_head_at_execution": head,
                      "selected_source_bytes_match_commit": match,
                      "operator_entry_error": checks["operator_entry_error"],
                      "tiny_joint_entry_error": checks["tiny_joint_entry_error"]}))


if __name__ == "__main__":
    main()
