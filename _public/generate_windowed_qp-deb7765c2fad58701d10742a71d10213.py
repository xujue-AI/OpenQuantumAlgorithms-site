#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Generate/check explicit uniform, sine and Kaiser windowed-QPE companions.

Native QDK body projections are opt-in. They price logical-zero-entry bodies,
not the complete reset/controller protocol. No native estimate runs by default.
"""
from __future__ import annotations

import argparse
import csv
from dataclasses import replace
import hashlib
import importlib.metadata
import json
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from qiskit import qasm3
from qiskit.quantum_info import DensityMatrix, Statevector

from openquantum.qft_qpe import phase_product_example
from openquantum.resource_estimation import SurfaceCodeProfile, estimate_circuit_resources
from openquantum.windowed_qpe import (
    WINDOWS, WindowOutputContract, build_product_trial, build_window_preparation,
    build_windowed_qpe, checked_distribution, lower_windowed_qpe, median_phase,
    primitive_ledger, reference_distribution, window_amplitudes,
)

plt.rcParams["svg.hashsalt"] = "openquantum-windowed-qpe"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n")


def save_svg(figure, path):
    figure.savefig(path, bbox_inches="tight", metadata={"Date": None})
    plt.close(figure)


def provenance():
    sources = ["src/openquantum/windowed_qpe.py", "src/openquantum/qft_qpe.py",
               "src/openquantum/resource_estimation.py", "scripts/generate_windowed_qpe.py"]
    versions = {name: importlib.metadata.version(name) for name in ("qiskit", "numpy", "matplotlib", "qdk")}
    expected = {"qiskit": "2.6.2", "numpy": "2.5.4", "matplotlib": "3.11.2", "qdk": "1.34.0"}
    if sys.version_info[:2] != (3, 12) or versions != expected:
        raise RuntimeError("Use Python3.12 and the pinned repository environment")
    revision = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True)
    dirty = subprocess.run(["git", "status", "--porcelain", "--", *sources], cwd=ROOT, capture_output=True, text=True)
    return {"python": platform.python_version(), "device": "CPU", "system": platform.system(),
            "machine": platform.machine(), "hardware_execution": False,
            "versions": versions,
            "source_base_commit": revision.stdout.strip() if revision.returncode == 0 else None,
            "owned_source_dirty": bool(dirty.stdout) if dirty.returncode == 0 else None,
            "source_commit_is_full_source_certificate": False,
            "source_sha256": {name: sha(ROOT / name) for name in sources},
            "requirements_lock_sha256": sha(ROOT / "requirements-lock.txt"),
            "simulation": "bounded deterministic statevector and independent finite Fourier laws",
            "classical_sampling": "independent seeded NumPy count samples from checked ideal probabilities",
            "transpiler_seed": 7, "transpiler_optimization_level": 0}


def generate_case(contract, phase, simulate, seed):
    started = time.perf_counter()
    trial = build_product_trial(contract, phase)
    lowered = lower_windowed_qpe(trial)
    ledger = primitive_ledger(trial, contract)
    observation = {"simulation_performed": False, "classical_sampling_performed": False,
                   "all_supported_generator_inputs_validated": False}
    if simulate:
        access, preparation = phase_product_example(contract.target_qubits, phase)
        coherent = build_windowed_qpe(contract.phase_bits, access, preparation,
                                      contract.window, beta=contract.beta)
        actual = checked_distribution(coherent, contract.phase_bits)
        expected = reference_distribution(phase, contract.phase_bits, contract.window, beta=contract.beta)
        probability_error = float(np.max(abs(actual - expected)))
        weights = window_amplitudes(contract.phase_bits, contract.window, beta=contract.beta)
        clock = Statevector.from_instruction(build_window_preparation(contract.phase_bits, contract.window,
                                                                       beta=contract.beta)).data
        loader_error = float(np.max(abs(clock - weights)))
        lowered_coherent = lower_windowed_qpe(coherent)
        lowered_state = Statevector.from_instruction(lowered_coherent).data
        lowering_error = float(np.max(abs(lowered_state - Statevector.from_instruction(coherent).data)))
        # Start from a dirty coherent input and execute the literal ideal resets,
        # rather than treating logical-zero entry as the reset implementation.
        density = DensityMatrix.from_label("+" * trial.num_qubits).evolve(trial.remove_final_measurements(inplace=False))
        reset_probabilities = density.probabilities(qargs=list(range(contract.phase_bits)))
        reset_error = float(np.max(abs(reset_probabilities - expected)))
        if max(probability_error, loader_error, lowering_error, reset_error) > 3e-11:
            raise RuntimeError("The bounded circuit/window/lowering reference check failed")
        labels = np.arange(len(actual)) / len(actual)
        distance = abs((labels - phase + .5) % 1 - .5)
        single_failure = float(actual[distance > float(contract.radius) + 1e-14].sum())
        if single_failure > float(contract.per_trial_failure_upper) + 3e-11:
            raise RuntimeError("The observed ideal tail exceeds the conditional analytic bound")
        outputs = np.random.default_rng(seed).choice(len(actual), size=contract.repetitions, p=actual)
        decoded = median_phase([int(value) for value in outputs], contract.phase_bits)
        observation.update(simulation_performed=True, classical_sampling_performed=True,
                           seed=seed, output_probabilities=actual.tolist(), window_amplitudes=weights.tolist(),
                           maximum_probability_reference_error=probability_error,
                           maximum_complex_clock_error=loader_error, maximum_lowering_state_error=lowering_error,
                           maximum_dirty_input_reset_probability_error=reset_error,
                           actual_initial_reset_density_check=True,
                           single_trial_failure_at_declared_radius=single_failure,
                           leakage_outside_two_grid_spacings=float(actual[distance > 2/len(actual) + 1e-14].sum()),
                           represented_fresh_trials=contract.repetitions,
                           recorded_phase_words=[int(value) for value in outputs], scalar_median=decoded,
                           absolute_median_error=abs(decoded-phase),
                           recorded_output_inside_conditional_radius=abs(decoded-phase) <= float(contract.radius),
                           sampling_scope="classical samples of the ideal checked law; no actual device shots or empirical confidence certification")
    ledger["fixed_phase_example"] = phase
    ledger["observation"] = observation
    ledger["generation_and_checks_wall_s"] = time.perf_counter() - started
    return trial, lowered, ledger


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--phase-bits", type=int, default=6)
    parser.add_argument("--target-qubits", type=int, default=1)
    parser.add_argument("--radius-bins", type=int, default=16)
    parser.add_argument("--phase", type=float, default=.3)
    parser.add_argument("--beta", type=float, default=4.)
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--no-sim", action="store_true")
    parser.add_argument("--no-scaling", action="store_true")
    parser.add_argument("--estimate", action="store_true")
    parser.add_argument("--native-cache-dir", type=Path)
    parser.add_argument("--replace-owned", action="store_true")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "assets/generated/windowed-qpe")
    args = parser.parse_args()
    if args.seed < 0 or args.seed > (1 << 32)-3:
        raise ValueError("Use a bounded nonnegative seed allowing three independent case streams")
    contracts = [WindowOutputContract(phase_bits=args.phase_bits, target_qubits=args.target_qubits,
                                     window=window, beta=args.beta, radius_bins=args.radius_bins) for window in WINDOWS]
    for contract in contracts:
        contract.validate_phase_promise(args.phase)
    if args.estimate and (args.phase_bits != 6 or args.target_qubits != 1 or args.no_sim
                         or args.native_cache_dir is None):
        raise ValueError("Native projections require the fixed m6/n1 checked grid and a fresh explicit private cache directory")
    output = args.output_dir.resolve()
    if output in (ROOT, ROOT / "src", ROOT / "scripts", ROOT / "algorithms"):
        raise ValueError("Use a dedicated new artifact directory")
    output.mkdir(parents=True, exist_ok=True)
    allowed = {"study.json", "scaling.csv", "summary.md", "windows.svg", "phase-distributions.svg",
               "source-scaling.svg", "circuit.svg", "demo-primitive.qasm", "windowed_qpe.py",
               "generate_windowed_qpe.py", "requirements-lock.txt", "LICENSE.txt", "manifest.json"}
    for window in WINDOWS:
        allowed.update({f"{window}-source.qasm", f"{window}-primitive.qasm", f"{window}-logical.json",
                        f"{window}-body-physical.json", f"{window}-body-for-static-qdk.qasm"})
    entries = list(output.iterdir())
    if entries and (not args.replace_owned or any(not p.is_file() or p.name not in allowed for p in entries)):
        raise ValueError("Existing output requires --replace-owned and only this producer's known files; frozen/unknown files are never removed")
    if args.estimate:
        cache = args.native_cache_dir.resolve()
        if cache == output or output in cache.parents or cache in output.parents or cache.exists():
            raise ValueError("Use a fresh private native cache outside public artifacts")
        cache.mkdir(parents=True)
    else:
        # Remove only optional files owned by this new producer when explicitly
        # replacing its own prior record; never leave an old native result stale.
        for window in WINDOWS:
            for suffix in ("body-physical.json", "body-for-static-qdk.qasm"):
                (output / f"{window}-{suffix}").unlink(missing_ok=True)
    start = time.perf_counter()
    study = {"schema_version": 1, "status": "bounded_windowed_qpe_study", "phase": args.phase,
             "source_provenance": provenance(), "predeclared_windows": list(WINDOWS),
             "predeclared_seed_streams": [args.seed + index for index in range(3)],
             "whole_three_output_failure_target": float(sum((c.total_failure_target for c in contracts))),
             "confidence_scope": "conditional ideal analytic median contract, not certified synthesized/hardware outputs",
             "native_body_projection_requested": args.estimate,
             "baseline": "frozen Grover/PSSPC reports unchanged; no physical improvement claim",
             "cases": []}
    for index, contract in enumerate(contracts):
        trial, lowered, record = generate_case(contract, args.phase, not args.no_sim, args.seed + index)
        (output / f"{contract.window}-source.qasm").write_text(qasm3.dumps(trial))
        (output / f"{contract.window}-primitive.qasm").write_text(qasm3.dumps(lowered))
        if args.estimate:
            body = lower_windowed_qpe(build_product_trial(contract, args.phase, initialize=False))
            (output / f"{contract.window}-body-for-static-qdk.qasm").write_text(qasm3.dumps(body))
            model = estimate_circuit_resources(body, budget=contract.body_resource_budget,
                    profile=SurfaceCodeProfile(), cache_dir=cache / contract.window,
                    use_graph=False, optimization_level=0, isolate_context=True)
            model["window_output_contract"] = contract.metadata()
            model["complete_trial_initial_resets_excluded_from_native_projection"] = trial.num_qubits
            model["scope"] = "computed conditional logical-zero-entry body projection, not the full reset/controller instrument"
            model["additional_exclusions"] = ["physical initial encoding/reset faults and time",
                    "complete classical median/controller latency and fault budget", "gate-level routed/idle/factory interface certification",
                    "concrete phase-preserving synthesis certificate and hardware phase-confidence theorem"]
            write_json(output / f"{contract.window}-body-physical.json", model)
            record["native_body_projection_performed"] = True
        else:
            record["native_body_projection_performed"] = False
        write_json(output / f"{contract.window}-logical.json", record)
        study["cases"].append(record)
        print(json.dumps({"window": contract.window, "checked": not args.no_sim,
                          "primitive_operations": record["primitive_operations_per_trial"],
                          "fresh_trials": contract.repetitions, "native_body_estimated": args.estimate}), flush=True)
    rows = []
    if not args.no_scaling:
        sizes = [(n, args.phase_bits) for n in (1, 2, 4, 8, 16)]
        sizes += [(args.target_qubits, bits) for bits in (6, 7, 8) if bits >= args.phase_bits]
        for n, bits in dict.fromkeys(sizes):
            for base in contracts:
                contract = replace(base, phase_bits=bits, target_qubits=n)
                trial = build_product_trial(contract, args.phase)
                record = primitive_ledger(trial, contract)
                rows.append({"window": contract.window, "target_qubits": n, "phase_bits": bits,
                             "phase_radius": float(contract.radius), "failure_target": float(contract.total_failure_target),
                             "fresh_trials": contract.repetitions, "logical_wires": trial.num_qubits,
                             "base_calls_per_trial": (1 << bits)-1,
                             "primitive_operations_per_trial": record["primitive_operations_per_trial"],
                             "all_trials_operations": record["all_trials_primitive_operations"],
                             "all_trials_resets": record["all_trials_resets"],
                             "all_trials_readouts": record["all_trials_phase_readouts"],
                             "arbitrary_rotations_per_trial": record["numeric_synthesis_rotation_count_per_trial"],
                             "operator_allowance_per_rotation": record["proposed_operator_allowance_per_rotation"],
                             "simulation_status": "generated/lowered only; this scaling row was not simulated",
                             "physical_status": "not a physical estimate"})
    if rows:
        with (output / "scaling.csv").open("w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
            writer.writeheader(); writer.writerows(rows)
        fig, axis = plt.subplots(figsize=(7, 3.5))
        for window in WINDOWS:
            selected = [row for row in rows if row["window"] == window and row["phase_bits"] == args.phase_bits]
            axis.plot([row["target_qubits"] for row in selected], [row["all_trials_operations"] for row in selected], marker="o", label=window)
        axis.set(xlabel="Target width n (fixed phase precision/confidence)", ylabel="All fresh-trial primitive operations")
        axis.legend(); axis.grid(alpha=.25)
        save_svg(fig, output / "source-scaling.svg")
    else:
        for name in ("scaling.csv", "source-scaling.svg"):
            (output / name).unlink(missing_ok=True)
    if not args.no_sim:
        fig, axes = plt.subplots(1, 2, figsize=(11, 3.5))
        for record in study["cases"]:
            observation = record["observation"]
            axes[0].plot(observation["window_amplitudes"], label=record["contract"]["window"])
            axes[1].plot(np.arange(len(observation["output_probabilities"])) / len(observation["output_probabilities"]),
                         observation["output_probabilities"], marker=".", label=record["contract"]["window"])
        axes[0].set(xlabel="Clock basis k", ylabel="Prepared amplitude")
        axes[1].set(xlabel="Phase readout y / 2^m", ylabel="Ideal circuit probability")
        axes[1].axvline(args.phase, color="black", linestyle=":", alpha=.5)
        for axis in axes:
            axis.legend(); axis.grid(alpha=.25)
        save_svg(fig, output / "phase-distributions.svg")
        fig, axis = plt.subplots(figsize=(7, 3.5))
        for record in study["cases"]:
            axis.plot(record["observation"]["window_amplitudes"], label=record["contract"]["window"])
        axis.set(xlabel="Clock basis k", ylabel="Prepared amplitude", title="Explicit nonnegative clock windows")
        axis.legend(); axis.grid(alpha=.25); save_svg(fig, output / "windows.svg")
    else:
        for name in ("windows.svg", "phase-distributions.svg"):
            (output / name).unlink(missing_ok=True)
    access, preparation = phase_product_example(1, args.phase)
    demo = lower_windowed_qpe(build_windowed_qpe(3, access, preparation, "sine", initialize=True, measure=True))
    (output / "demo-primitive.qasm").write_text(qasm3.dumps(demo))
    figure = demo.draw(output="mpl", fold=24, scale=.7)
    save_svg(figure, output / "circuit.svg")
    study["small_figure_scope"] = "m3/n1 sine circuit with every lowered reset, gate and readout; no m3 confidence claim"
    study["source_scaling_rows"] = rows
    study["generation_wall_s"] = time.perf_counter()-start
    write_json(output / "study.json", study)
    summary = ["| Window | Fresh trials | Primitive operations/trial | Ideal median error | Native body projection |",
               "|---|---:|---:|---:|---|"]
    for record in study["cases"]:
        observation = record["observation"]
        error = f"{observation['absolute_median_error']:.6g}" if observation["simulation_performed"] else "unexecuted"
        summary.append(f"| {record['contract']['window']} | {record['contract']['odd_fresh_trials']} | {record['primitive_operations_per_trial']} | {error} | {'computed conditional body only' if args.estimate else 'unexecuted'} |")
    (output / "summary.md").write_text("\n".join(summary) + "\n")
    shutil.copyfile(ROOT / "src/openquantum/windowed_qpe.py", output / "windowed_qpe.py")
    shutil.copyfile(Path(__file__), output / "generate_windowed_qpe.py")
    shutil.copyfile(ROOT / "requirements-lock.txt", output / "requirements-lock.txt")
    shutil.copyfile(ROOT / "LICENSE", output / "LICENSE.txt")
    files = [p for p in output.iterdir() if p.is_file() and p.name != "manifest.json"]
    total = sum(p.stat().st_size for p in files)
    if total > 32 << 20:
        raise RuntimeError("Output exceeds the declared 32 MiB artifact cap")
    write_json(output / "manifest.json", {"files": {p.name: {"bytes": p.stat().st_size, "sha256": sha(p)} for p in sorted(files)},
                "total_payload_bytes": total, "scientific_scope": study["confidence_scope"],
                "native_estimates_performed": args.estimate})
    print(json.dumps({"status": "completed", "cases": 3, "scaling_rows": len(rows), "payload_bytes": total,
                      "native_query_count": 3 if args.estimate else 0, "wall_s": time.perf_counter()-start}), flush=True)


if __name__ == "__main__":
    main()
