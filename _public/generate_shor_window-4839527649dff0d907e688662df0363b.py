#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Generate bounded original windowed-factoring evidence, with no RS/QDK job."""
from __future__ import annotations

from collections import Counter
from contextlib import contextmanager
import argparse
import csv
import hashlib
import importlib.metadata
import json
import math
import os
from pathlib import Path
import random
import sys
import tempfile
import time
import zipfile

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parents[1]
SOURCE_FILES = (
    "src/openquantum/windowed_factoring.py", "src/openquantum/shor.py",
    "src/openquantum/shor_ripple.py", "src/openquantum/phase_safe_qasm.py",
    "src/openquantum/__init__.py", "scripts/generate_shor_windowed.py",
    "scripts/verify_shor_windowed_saved.py",
    "tests/test_windowed_factoring.py", "requirements-lock.txt", "LICENSE",
    "tests/test_windowed_factoring_saved.py",
    "notebooks/shor_windowed.ipynb", "references/windowed-factoring.bib",
)
MAX_OUTPUT_FILES = 64
MAX_OUTPUT_BYTES = 16 * 1024 * 1024


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n")


def pins():
    return {name: {"bytes": (ROOT / name).stat().st_size, "sha256": sha(ROOT / name)}
            for name in SOURCE_FILES}


def authenticate(expected):
    for name, value in expected.items():
        path = ROOT / name
        if path.is_symlink() or not path.is_file() or path.stat().st_size != value["bytes"] or sha(path) != value["sha256"]:
            raise RuntimeError("Selected source changed: " + name)


def flat_counts(flat):
    counts = Counter(item.operation.name for item in flat.data)
    arbitrary = []
    for index, item in enumerate(flat.data):
        if item.operation.name != "p":
            continue
        theta = float(item.operation.params[0])
        multiple = round(theta / (math.pi / 4))
        if abs(theta - multiple * math.pi / 4) > 1e-12:
            arbitrary.append({"index": index, "angle": theta})
    return {"standard_basis_gate_counts": dict(sorted(counts.items())),
            "standard_basis_operations": len(flat.data),
            "dependency_depth": flat.depth(), "scalar_phase": float(flat.global_phase),
            "non_Clifford_T_lattice_phase_occurrences": arbitrary,
            "arbitrary_phase_synthesis_executed": False,
            "whole_fault_tolerant_estimate_executed": False,
            "native_rs_calls": 0, "native_qdk_calls": 0,
            "lowering_initially_zero_policy": False,
            "depth_is_physical_runtime": False}


@contextmanager
def observe_preprocessing(w):
    """Count original helper invocations; never replace their arithmetic."""
    original_exp, original_rows = w.exponent_multipliers, w.multiplication_rows
    counts = {"exponent_table_function_calls": 0, "modular_pow_calls": 0,
              "value_table_function_calls": 0, "modular_inverse_pow_calls": 0,
              "row_integer_multiplications": 0, "row_integer_moduli": 0,
              "row_constant_shifts": 0}
    def exp(*args, **kwargs):
        value = original_exp(*args, **kwargs)
        counts["exponent_table_function_calls"] += 1
        counts["modular_pow_calls"] += len(value)
        return value
    def rows(*args, **kwargs):
        value = original_rows(*args, **kwargs)
        counts["value_table_function_calls"] += 1
        if kwargs.get("inverse", False):
            counts["modular_inverse_pow_calls"] += len(args[1])
        counts["row_integer_multiplications"] += 2 * len(value)
        counts["row_integer_moduli"] += len(value)
        counts["row_constant_shifts"] += len(value)
        return value
    w.windowed_multiplier_gate.cache_clear()
    w.exponent_multipliers, w.multiplication_rows = exp, rows
    try:
        yield counts
    finally:
        w.exponent_multipliers, w.multiplication_rows = original_exp, original_rows


def confidence_and_trajectory(result, w, seed, failure=.005, cap=128):
    N, base, t = result["modulus"], result["base"], result["phase_bits"]
    recoveries = [w.recover_factors(y, t, N, base) for y in range(1 << t)]
    q = sum(p for p, row in zip(result["phase_probabilities"], recoveries) if row["factors"])
    # This pad is an explicitly conditional floating model, not an interval
    # proof of trigonometric probabilities or a sampler/compiler certificate.
    q_lower = max(0.0, q - 1e-10)
    repetitions = next((r for r in range(1, cap + 1) if (1 - q_lower)**r <= failure), None)
    if repetitions is None:
        return {"status": "no_confident_repetition_plan_at_cap", "success_probability": q,
                "conditional_success_lower": q_lower, "failure_target": failure,
                "maximum_repetitions": cap, "repetitions": None,
                "recoveries_by_outcome": recoveries, "native_calls": 0,
                "failure_bound_is_hardware_certificate": False,
                "floating_pad_is_formal_probability_certificate": False}
    rng = random.Random(seed)
    distribution = result["phase_probabilities"]
    normalizer = sum(distribution)
    normalized = [p / normalizer for p in distribution]
    words = rng.choices(range(1 << t), weights=normalized, k=repetitions)
    # Execute the actual decoder again on each sampled word. The all-outcome
    # map above is only the independent success-probability diagnostic.
    chosen = [w.recover_factors(y, t, N, base) for y in words]
    first_index = next((i for i, row in enumerate(chosen) if row["factors"]), None)
    first = chosen[first_index]["factors"] if first_index is not None else []
    gate_counts = {name: value * repetitions for name, value in result["source_counts"]["source_gate_counts"].items()}
    controller_totals = {field: sum(row[field] for row in chosen) for field in (
        "cf_integer_divisions", "cf_multiply_add_updates", "modular_multiplications",
        "gcd_integer_divisions", "divisor_verification_moduli")}
    worst_controller = {field: repetitions * max(row[field] for row in recoveries) for field in controller_totals}
    return {"status": "conditional_ideal_repetition_plan", "seed": seed,
            "success_probability": q, "conditional_success_lower": q_lower,
            "failure_target": failure, "maximum_repetitions": cap,
            "repetitions": repetitions, "conditional_all_miss_bound": (1 - q_lower)**repetitions,
            "phase_words": words, "classical_recoveries": chosen, "returned_factors": first,
            "recoveries_by_outcome": recoveries,
            "full_source_workload_counts": gate_counts,
            "full_source_workload_operations": result["source_counts"]["source_operations"] * repetitions,
            "controller_actual_trajectory_word_operations": controller_totals,
            "controller_componentwise_worst_case_counts": worst_controller,
            "first_success_scan_checks": first_index + 1 if first_index is not None else repetitions,
            "first_success_scan_worst_case_checks": repetitions,
            "all_sampled_words_actually_classically_decoded": True,
            "all_outcome_probability_diagnostic_work_is_separate": True,
            "all_outcome_diagnostic_word_operations": {
                field: sum(row[field] for row in recoveries) for field in controller_totals},
            "repetition_planner_is_bounded_classical_reference_not_generic_hardware_planner": True,
            "componentwise_controller_envelope_is_executable_program": False,
            "classical_shots_from_checked_ideal_law": True,
            "individual_gate_streams_reexecuted_for_each_sample": False,
            "physical_device_shots": 0, "physical_confidence_proof": False,
            "floating_pad_is_formal_probability_certificate": False,
            "excluded_from_physical_estimate": [
                "No physical estimate is executed at all in this packet",
                "Arbitrary phase synthesis and certified angle errors",
                "Factory/code-distance/routing/idle/fault provisioning",
                "Concrete CPU CF/modular arithmetic/gcd/selection latency and faults",
                "Random-base choice and general prime-power factoring prelude",
            ]}


def compare_baseline(N, base, t, w, output, name, compile_basis, simulate=True):
    from openquantum.shor_ripple import build_order_finding_circuit_ripple
    from qiskit import QuantumCircuit
    raw = build_order_finding_circuit_ripple(N, base, t, measure=True)
    circuit = QuantumCircuit(raw.num_qubits, t, name="PreparedBitwiseRipple")
    for wire in range(raw.num_qubits):
        circuit.reset(wire)
    circuit.compose(raw, inplace=True)
    source = w.count_source(circuit)
    validation = {"status": "not_requested", "full_complex_l2_error": None}
    if simulate:
        try:
            if t > 8:
                raise ValueError("Independent Fourier reference phase-bit cap exceeded")
            state, metrics = w.sparse_state(circuit)
            layout = w.order_layout(N, t)
            expected = w.independent_joint_reference(N, base, t, layout)
            keys = set(state) | set(expected)
            residual = math.sqrt(sum(abs(state.get(k, 0j) - expected.get(k, 0j))**2 for k in keys))
            if residual > 1e-11:
                raise AssertionError("Bitwise baseline does not match the independent full Fourier law")
            validation = {"status": "full_complex_sparse_reference_passed",
                          "full_complex_l2_error": residual, "sparse_metrics": metrics}
        except ValueError as error:
            validation = {"status": "refused_at_unchanged_cap", "reason": str(error),
                          "full_complex_l2_error": None}
    (output / (name + "-bitwise-baseline.qasm")).write_text(w.qasm_source(circuit))
    flat = {"status": "not_requested"}
    if compile_basis:
        try:
            lowered = w.lower_for_export(circuit)
            flat = {"status": "standard_basis_lowered", **flat_counts(lowered)}
            (output / (name + "-bitwise-baseline-lowered.qasm")).write_text(w.qasm_lowered(lowered))
        except ValueError as error:
            flat = {"status": "refused_at_unchanged_cap", "reason": str(error)}
    return {"same_modulus_base_phase_bits_and_zero_input_output": True,
            "source_counts": source, "basis_lowering": flat,
            "validation": validation, "global_phase_fit_used": False,
            "frozen_surface_code_baseline_changed": False,
            "comparison_is_physical_advantage_claim": False,
            "baseline_is_current_exact_source_snapshot_not_reused_old_native_price": True}


def run_case(N, base, t, ew, vw, backend, output, name, seed, compile_basis, w, simulate=True):
    start, cpu = time.monotonic(), time.process_time()
    with observe_preprocessing(w) as observed:
        circuit = w.build_order_finding_windowed(N, base, t, exponent_window=ew,
                                                value_window=vw, backend=backend)
    result = {"modulus": N, "base": base, "phase_bits": t,
              "case_name": name,
              "exponent_window": ew, "value_window": vw, "backend": backend,
              "total_qubits": circuit.num_qubits, "source_counts": w.count_source(circuit),
              "simulation": {"status": "not_requested"}}
    if simulate:
        try:
            if t > 8:
                raise ValueError("Independent Fourier reference phase-bit cap exceeded")
            result.update(w.validate_small_case(N, base, t, exponent_window=ew,
                                                value_window=vw, backend=backend))
            result["simulation"] = {"status": "full_complex_sparse_reference_passed"}
        except ValueError as error:
            result["simulation"] = {"status": "refused_at_unchanged_cap", "reason": str(error)}
    result["cold_single_source_preprocessing"] = {
        **observed, "helper_calls_observed": True,
        "integer_operator_counts_inferred_from_pinned_helper_expression": True,
        "compiler_diagnostic_work_included_in_these_counts": False,
        "processor_latency_or_fault_model_calibrated": False,
        "distinct_required_values_equal_actual_call_counts": False}
    (output / (name + "-source.qasm")).write_text(w.qasm_source(circuit))
    result["table_construction"] = w.table_ledger(N, base, t, ew, vw, backend)
    result["repetition_and_recovery"] = (confidence_and_trajectory(result, w, seed)
        if "phase_probabilities" in result else {"status": "unavailable_without_checked_phase_law",
            "success_probability": None, "repetitions": None})
    result["basis_lowering"] = {"status": "not_requested"}
    if compile_basis:
        try:
            flat = w.lower_for_export(circuit)
            result["basis_lowering"] = {"status": "standard_basis_lowered", **flat_counts(flat)}
            (output / (name + "-lowered.qasm")).write_text(w.qasm_lowered(flat))
        except ValueError as error:
            result["basis_lowering"] = {"status": "refused_at_unchanged_cap", "reason": str(error)}
    try:
        result["matched_bitwise_ripple_source"] = compare_baseline(N, base, t, w, output, name, compile_basis, simulate)
    except ValueError as error:
        result["matched_bitwise_ripple_source"] = {"status": "refused_at_unchanged_baseline_cap", "reason": str(error),
                                                   "comparison_is_physical_advantage_claim": False}
    result["host_observation"] = {"wall_seconds": time.monotonic() - start,
                                   "cpu_seconds": time.process_time() - cpu,
                                   "is_hardware_runtime": False}
    write_json(output / (name + ".json"), result)
    return result


def scaling(w, backend, ew, vw):
    rows = []
    # Genuine composites only. These are source materializations, not executed
    # factor-quality or physical-size scaling runs.
    for N in (15, 21, 35, 77, 255, 1023, 2047):
        n, t = (N - 1).bit_length(), 2 * (N - 1).bit_length()
        row = {"modulus": N, "base": 2, "n": n, "phase_bits": t,
               "exponent_window": ew, "value_window": vw, "backend": backend,
               "precision_convention": "2n phase bits; no generic factor-success theorem transferred",
               "simulation_executed": False, "physical_estimation_executed": False}
        try:
            circuit = w.build_order_finding_windowed(N, 2, t, exponent_window=ew,
                                                    value_window=vw, backend=backend)
            row.update(status="source_generated", source=w.count_source(circuit),
                       tables=w.table_ledger(N, 2, t, ew, vw, backend))
        except ValueError as error:
            row.update(status="refused_before_source_or_at_unchanged_source_cap", reason=str(error))
        rows.append(row)
    return rows


def figures(output, cases, w):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from qiskit import QuantumCircuit
    plt.rcParams["svg.hashsalt"] = "openquantum-windowed-stage-20261118"
    # The lookup is an actual N15 two-address-bit residue table, shown fully.
    gate = w.lookup_gate((0, 0, 1, 2), 5)
    circuit = QuantumCircuit(gate.num_qubits)
    circuit.compose(gate.definition, inplace=True)
    fig = circuit.draw(output="mpl", fold=50, idle_wires=True)
    fig.savefig(output / "small-N15-lookup.svg", metadata={"Date": None})
    fig.savefig(output / "small-N15-lookup.png", dpi=110)
    plt.close(fig)
    main = w.build_order_finding_windowed(15, 2, 4)
    fig = main.draw(output="mpl", fold=55, idle_wires=True)
    fig.savefig(output / "complete-N15-trial.svg", metadata={"Date": None})
    fig.savefig(output / "complete-N15-trial.png", dpi=110)
    plt.close(fig)
    checked = [case for case in cases if "phase_probabilities" in case]
    if not checked:
        return
    selected = [checked[0], checked[-1]] if len(checked) > 1 else checked
    fig, axes = plt.subplots(1, len(selected), figsize=(5 * len(selected), 3.1), squeeze=False)
    for ax, case in zip(axes[0], selected):
        p = case["phase_probabilities"]
        ax.bar(range(len(p)), p, color="#2563a5", width=.85)
        ax.set_title(f"N={case['modulus']}, t={case['phase_bits']}")
        ax.set_xlabel("phase word"); ax.set_ylabel("checked ideal probability")
        ax.grid(axis="y", alpha=.2)
    fig.tight_layout()
    fig.savefig(output / "phase-laws.svg", metadata={"Date": None})
    fig.savefig(output / "phase-laws.png", dpi=110)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, default=ROOT.parent / "artifacts")
    parser.add_argument("--no-compile", action="store_true")
    parser.add_argument("--no-scaling", action="store_true")
    parser.add_argument("--no-figures", action="store_true")
    parser.add_argument("--no-sim", action="store_true")
    parser.add_argument("--modulus", type=int)
    parser.add_argument("--base", type=int, default=2)
    parser.add_argument("--phase-bits", type=int)
    parser.add_argument("--exponent-window", type=int, default=2)
    parser.add_argument("--value-window", type=int, default=2)
    parser.add_argument("--backend", choices=["clean_and", "canonical_mcx"], default="clean_and")
    args = parser.parse_args()
    captured = pins()
    authenticate(captured)
    sys.path.insert(0, str(ROOT / "src"))
    from openquantum import windowed_factoring as w
    for module_name, relative in (
        ("openquantum", "src/openquantum/__init__.py"),
        ("openquantum.windowed_factoring", "src/openquantum/windowed_factoring.py"),
        ("openquantum.shor", "src/openquantum/shor.py"),
        ("openquantum.shor_ripple", "src/openquantum/shor_ripple.py"),
        ("openquantum.phase_safe_qasm", "src/openquantum/phase_safe_qasm.py"),
    ):
        module = sys.modules.get(module_name)
        if module is None or Path(module.__file__).resolve() != (ROOT / relative).resolve():
            raise RuntimeError("Loaded source does not match selected package path")
    authenticate(captured)
    if args.modulus is None and (args.base != 2 or args.phase_bits is not None):
        parser.error("Use --modulus for a custom base or phase register")
    if args.modulus is None:
        requests = [("N15-t4", 15, 2, 4, 7), ("N21-t4-diagnostic", 21, 2, 4, 8), ("N21-t6", 21, 2, 6, 9)]
    else:
        n = w.validate_instance(args.modulus, args.base)
        t = args.phase_bits if args.phase_bits is not None else 2 * n
        w.order_layout(args.modulus, t, args.exponent_window, args.value_window, args.backend)
        requests = [(f"N{args.modulus}-t{t}", args.modulus, args.base, t, 7)]
    output = args.output_dir.absolute()
    if output.exists() or output.is_symlink():
        parser.error("Choose a fresh nonexistent output directory; prior evidence is never overwritten")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.mkdir()
    result = {"schema": "openquantum.windowed_factoring_stage.v1",
              "source_bindings": captured,
              "runtime": {"python": sys.version.split()[0],
                          "packages": {name: importlib.metadata.version(name) for name in ("qiskit", "numpy", "matplotlib")}},
              "environment_lock_is_whole_environment_certificate": False,
              "stage_source_is_committed": False,
              "source_commit_is_full_implementation_certificate": False,
              "native_rs_calls": 0, "native_qdk_calls": 0,
              "hardware_shots": 0, "formal_proof_reproduced": False,
              "frozen_surface_code_baseline_changed": False}
    cases = []
    for name, N, base, t, seed in requests:
        cases.append(run_case(N, base, t, args.exponent_window, args.value_window,
                              args.backend, output, name, seed, not args.no_compile, w, not args.no_sim))
    result["cases"] = cases
    if not args.no_scaling:
        result["scaling_rows"] = scaling(w, args.backend, args.exponent_window, args.value_window)
        write_json(output / "scaling.json", result["scaling_rows"])
        with (output / "scaling.csv").open("w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["N", "n", "t", "status", "source_qubits", "source_operations"])
            for row in result["scaling_rows"]:
                writer.writerow([row["modulus"], row["n"], row["phase_bits"], row["status"],
                                 row.get("source", {}).get("total_qubits", ""), row.get("source", {}).get("source_operations", "")])
    if not args.no_figures:
        with tempfile.TemporaryDirectory(prefix="windowed-mpl-", dir=output.parent) as temp:
            previous = os.environ.get("MPLCONFIGDIR")
            os.environ["MPLCONFIGDIR"] = temp
            try:
                figures(output, cases, w)
            finally:
                if previous is None: os.environ.pop("MPLCONFIGDIR", None)
                else: os.environ["MPLCONFIGDIR"] = previous
    write_json(output / "results.json", result)
    lines = ["# Checked windowed modular exponentiation", "",
             "The circuit uses actual lookup masks, controlled target flips, ripple additions and inverse cleanup. No native RS/QDK estimate or hardware shot ran.", "",
             "| Case | Source wires | Complete source operations | Full complex residual | Fixed-instance q | Repetitions |", "|---|---:|---:|---:|---:|---:|"]
    for case in cases:
        confidence = case["repetition_and_recovery"]
        residual = f"{case['full_complex_l2_error']:.3g}" if "full_complex_l2_error" in case else "unexecuted/refused"
        q = f"{confidence['success_probability']:.9g}" if confidence.get("success_probability") is not None else "unavailable"
        lines.append(f"| N={case['modulus']}, t={case['phase_bits']} | {case['total_qubits']} | {case['source_counts']['source_operations']} | {residual} | {q} | {confidence['repetitions']} |")
    lines += ["", "N21/t4 retains zero success for this plain verified-CF decoder; its source is correct but its precision does not support a finite factor-success plan. N21/t6 is a separate explicitly declared higher-precision task, without changing a cap.", "",
              "Repetition plans are conditional on ideal IID laws and the stated floating padding premise. Their sampled transcripts are classical samples of checked ideal probabilities, not repeated gate-stream or physical executions.", "",
              "All source resets, access, lookup/unlookup, workspace, QFT and phase readout are counted. Classical table data and recovery operations are retained. Standard-basis lowering includes unsynthesized phase rotations, so complete surface-code costing remains unexecuted.", ""]
    (output / "summary.md").write_text("\n".join(lines))
    (output / "README.md").write_text("""# Original windowed-arithmetic evidence

The default clean-AND lookup allocates its extra predicate scratch explicitly. The source circuit contains only actual standard gates, including complete initial resets and phase readout. All native synthesis and physical-estimator call counts are zero.

Run `PYTHONPATH=code/src python code/scripts/generate_shor_windowed.py --output-dir NEW_EMPTY_DIRECTORY` from a fresh extracted package. Run `python -m pytest` from code/ using its own pyproject.toml. The complete environment lock and original MIT license are included.

The source stream and standard-basis lowerings preserve scalar phases. No optional QASM importer roundtrip was performed. Standard-basis p rotations are not certified Clifford+T words. Figures and explanations are original. Primary papers and exact source/package credits belong to the chapter; the paper's optimized QROM/coset/measurement-unlookup counts are not this circuit's costs.
""")
    for name in SOURCE_FILES:
        target = output / "code" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes((ROOT / name).read_bytes())
    (output / "code/pyproject.toml").write_bytes((ROOT / "pyproject.toml").read_bytes())
    authenticate(captured)
    files = [p for p in sorted(output.rglob("*")) if p.is_file()]
    if len(files) > MAX_OUTPUT_FILES - 2 or sum(p.stat().st_size for p in files) > MAX_OUTPUT_BYTES:
        raise RuntimeError("Bounded output admission exceeded; partial evidence is retained")
    manifest = {"schema": "openquantum.windowed_factoring_manifest.v1",
                "files": {p.relative_to(output).as_posix(): {"bytes": p.stat().st_size, "sha256": sha(p)} for p in files},
                "native_calls": 0, "quantum_hardware_execution": False}
    write_json(output / "manifest.json", manifest)
    with zipfile.ZipFile(output / "download.zip", "x", compression=zipfile.ZIP_DEFLATED) as z:
        for path in sorted(output.rglob("*")):
            if path.is_file() and path.name != "download.zip":
                info = zipfile.ZipInfo(path.relative_to(output).as_posix(), date_time=(1980, 1, 1, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED; info.external_attr = 0o100644 << 16
                z.writestr(info, path.read_bytes())
    authenticate(captured)
    retained = [p for p in output.rglob("*") if p.is_file()]
    if len(retained) > MAX_OUTPUT_FILES or sum(p.stat().st_size for p in retained) > MAX_OUTPUT_BYTES:
        raise RuntimeError("Complete retained output including archive exceeds cap")
    print(json.dumps({"status": "bounded_stage_generated", "cases": len(cases),
                      "files_before_archive": len(files) + 1,
                      "manifest_sha256": sha(output / "manifest.json"),
                      "archive_sha256": sha(output / "download.zip"), "native_calls": 0}))


if __name__ == "__main__":
    main()
