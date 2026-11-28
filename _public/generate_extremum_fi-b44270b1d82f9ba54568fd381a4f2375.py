#!/usr/bin/env python3
"""Bounded literal-oracle minimum/maximum finding demonstration and size study."""
from __future__ import annotations

import argparse
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

import matplotlib
matplotlib.use("Agg")
matplotlib.rcParams["svg.hashsalt"] = "openquantum-extremum-finding-v1"
import matplotlib.pyplot as plt
import numpy as np
import qiskit
from qiskit import QuantumCircuit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from openquantum import extremum_finding as ef

SOURCE_PATHS = ("src/openquantum/extremum_finding.py", "scripts/generate_extremum_finding.py",
                "tests/test_extremum_finding.py", "requirements-lock.txt", "LICENSE")


def jsonable(value):
    if isinstance(value, Fraction):
        return {"numerator": str(value.numerator), "denominator": str(value.denominator),
                "float": float(value)}
    if isinstance(value, dict):
        return {str(key): jsonable(item) for key, item in value.items()}
    if isinstance(value, (tuple, list)):
        return [jsonable(item) for item in value]
    return value


def dump(path: Path, value):
    path.write_text(json.dumps(jsonable(value), indent=2, sort_keys=True)+"\n")


def source_provenance(snapshot: dict[str, bytes]) -> dict:
    paths = SOURCE_PATHS
    if any((ROOT/name).read_bytes() != payload for name, payload in snapshot.items()):
        raise RuntimeError("Source changed during extremum generation")
    hashes = {name: {"bytes": len(snapshot[name]),
                     "sha256": hashlib.sha256(snapshot[name]).hexdigest()} for name in paths}
    revision = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT,
                              capture_output=True, text=True, timeout=5)
    head = revision.stdout.strip() if revision.returncode == 0 else None
    committed = bool(head)
    for name in paths[:3]:
        previous = subprocess.run(["git", "show", f"HEAD:{name}"], cwd=ROOT,
                                  capture_output=True, timeout=5)
        committed &= previous.returncode == 0 and previous.stdout == (ROOT/name).read_bytes()
    binary = Path(sys.executable).resolve()
    return {"source_commit": head if committed else None,
            "checkout_base_commit": head, "source_files": hashes,
            "source_unchanged_during_computation": True,
            "qasm_phase_export": "explicit OpenQASM3 gphase for every nonzero numeric circuit.global_phase; no optional importer round-trip claimed",
            "uncommitted_source_scope": not committed,
            "python_version": sys.version, "python_executable_name": Path(sys.executable).name,
            "resolved_python_sha256": hashlib.sha256(binary.read_bytes()).hexdigest(),
            "qiskit_version": qiskit.__version__, "numpy_version": np.__version__,
            "device": "CPU ideal statevector; no hardware/GPU job",
            "upstream": [{"package": "Qiskit", "license": "Apache-2.0", "version": qiskit.__version__,
                          "repository": "https://github.com/Qiskit/qiskit"},
                         {"package": "NumPy", "license": "BSD-3-Clause", "version": np.__version__,
                          "repository": "https://github.com/numpy/numpy"},
                         {"package": "Matplotlib", "license": "PSF-based", "version": matplotlib.__version__,
                          "repository": "https://github.com/matplotlib/matplotlib"}]}


def macro_trial(table, threshold=1, mode="minimum"):
    """Display grouping only; the published execution QASM remains literal."""
    circuit = QuantumCircuit(table.num_qubits, table.num_qubits)
    circuit.reset(range(table.num_qubits))
    if table.index_bits:
        circuit.h(range(table.index_bits))
    oracle = ef.build_phase_oracle(table, threshold, mode)
    diffusion = ef.build_diffusion(table)
    circuit.append(oracle.to_gate(label="actual lookup + compare + uncompute"), range(table.num_qubits))
    circuit.append(diffusion.to_gate(label="positive uniform reflection"), range(table.num_qubits))
    circuit.measure(range(table.num_qubits), range(table.num_qubits))
    return circuit


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=ROOT/"assets/generated/optimization/extremum-finding")
    parser.add_argument("--values", default="3,1,0,2")
    parser.add_argument("--failure-budget", type=float, default=.05)
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--budget-units", type=int)
    parser.add_argument("--repeats", type=int)
    args = parser.parse_args()
    snapshot = {name: (ROOT/name).read_bytes() for name in SOURCE_PATHS}
    load_started = time.perf_counter()
    table = ef.ValueTable(tuple(int(value) for value in args.values.split(",")))
    load_seconds = time.perf_counter()-load_started
    if table.size > ef.MAX_EXACT_ITEMS or table.num_qubits > ef.MAX_SIMULATED_WIRES:
        parser.error("demo exceeds independent exact-rank/statevector limits; use module generator separately")
    output = args.output_dir.resolve()
    output.mkdir(parents=True, exist_ok=True)
    started = time.perf_counter()
    budget = ef.query_budget(table.size) if args.budget_units is None else args.budget_units
    rank_reference = ef.exact_rank_output(table.size, budget)
    runs = {}
    worst_error = 0.
    modes = ("minimum", "maximum")
    for mode in modes:
        result = ef.run_extremum(table, mode=mode, seed=args.seed, failure_budget=args.failure_budget,
                                 budget_units=budget, repeats=args.repeats)
        ordering = sorted(range(table.size), key=lambda i: (table.values[i] if mode == "minimum" else -table.values[i], i))
        result["independent_classical_optimum_index"] = ordering[0]
        result["sampled_return_hit"] = result["returned_index"] == ordering[0]
        result["independent_rank_output_reference"] = rank_reference
        result["repeated_finite_failure_probability"] = rank_reference["failure_probability"]**len(result["runs"])
        result["prior_source_envelope"] = ef.policy_source_envelope(table, mode=mode,
            repeats=len(result["runs"]), budget_units=budget)
        for threshold in range(table.size):
            marked = [i for i in range(table.size) if table.better(i, threshold, mode)]
            for j in range(math_ceil(ef.span_levels(table.size)[-1])):
                actual = ef.ideal_trial_probabilities(table, threshold, j, mode)
                p = ef.exact_marked_probability(table.size, len(marked), j)
                reference = np.zeros_like(actual)
                for index in range(table.size):
                    reference[index] = float(p/len(marked)) if index in marked else float((1-p)/(table.size-len(marked)))
                worst_error = max(worst_error, float(np.max(np.abs(actual-reference))))
        timing = {key: result.pop(key) for key in (
            "host_validation_wall_seconds", "ideal_kernel_validation_wall_seconds",
            "offline_unique_kernel_compilation_wall_seconds")}
        dump(output/f"{mode}-host-timing.json", {
            **timing, "scope": "CPU validation/compilation wall time from this producer; not quantum runtime or a hardware controller certificate"})
        runs[mode] = result
        dump(output/f"{mode}-run.json", result)
    if worst_error > 5e-12:
        raise RuntimeError("actual controlled search laws disagree with independent rational reference")
    threshold = min(1, table.size-1)
    (output/"complete-trial.qasm").write_text(ef.qasm3_text(ef.build_trial(table, threshold, 1)))
    (output/"comparison-oracle.qasm").write_text(ef.qasm3_text(ef.build_phase_oracle(table, threshold)))
    (output/"literal-lookup.qasm").write_text(ef.qasm3_text(ef.build_lookup(table)))
    figure = macro_trial(table, threshold).draw("mpl", fold=40)
    figure.savefig(output/"circuit.svg", bbox_inches="tight", metadata={"Date": None})
    plt.close(figure)
    tiny = QuantumCircuit(3)
    ef._ccx(tiny, 0, 1, 2)
    figure = tiny.draw("mpl", fold=40)
    figure.savefig(output/"literal-toffoli.svg", bbox_inches="tight", metadata={"Date": None})
    plt.close(figure)
    scaling = []
    for n in (1, 2, 3, 4, 5, 6, 8):
        size = 1 << n
        larger = ef.ValueTable(tuple((5*i+3) % size for i in range(size)), value_bits=n)
        generated = ef.build_trial(larger, size//2, 1)
        (output/f"generated-n{n}-one-iterate.qasm").write_text(ef.qasm3_text(generated))
        row = {"index_bits": n, "items": size, "value_bits": n,
               "generation_only": True, "simulation_performed": False,
               "one_trial_actual_ledger": ef.source_ledger(generated),
               "whole_policy_source_envelope": ef.policy_source_envelope(larger)}
        # Generation rows are never relabeled as successful larger searches.
        row["larger_search_output_validated"] = False
        scaling.append(row)
    dump(output/"scaling.json", scaling)
    figure, axes = plt.subplots(1, 2, figsize=(9, 3.2))
    for mode, ax in zip(modes, axes):
        counts = np.zeros(table.size)
        for record in runs[mode]["records"]:
            counts[record["outcome_index"]] += 1
        ax.bar(range(table.size), counts)
        ax.set_title(f"{mode}: all modeled readouts")
        ax.set_xlabel("Index (including unsuccessful trials)")
        ax.set_ylabel("Recorded modeled outcomes")
    figure.tight_layout()
    figure.savefig(output/"modeled-readouts.svg", bbox_inches="tight", metadata={"Date": None})
    plt.close(figure)
    summary = {"kind": "explicit-table-extremum-finding",
               "table": table.metadata(), "query_budget_units": budget,
               "worst_actual_vs_rational_probability_entry_error": worst_error,
               "finite_rank_failure_probability": rank_reference["failure_probability"],
               "exact_rank_reference_states": rank_reference["states_visited"],
               "default_minimum": {key: runs["minimum"][key] for key in (
                   "returned_index", "returned_value", "sampled_return_hit", "query_units",
                   "phase_oracle_calls", "classical_value_queries", "measured_preparations",
                   "unique_simulated_kernels", "primitive_operations", "ideal_failure_bound")},
               "default_maximum": {key: runs["maximum"][key] for key in (
                   "returned_index", "returned_value", "sampled_return_hit", "query_units",
                   "phase_oracle_calls", "classical_value_queries", "measured_preparations",
                   "unique_simulated_kernels", "primitive_operations", "ideal_failure_bound")},
               "host_generation_validation_wall_seconds": time.perf_counter()-started,
               "classical_table_parse_validation_wall_seconds": load_seconds,
               "hardware_shots": False, "native_resource_query": False,
               "formal_proof_reproduced": False, "physical_resources": None,
               "comparison_scope": "actual finite ideal circuit laws and modeled adaptive records; no hardware/input-free advantage"}
    dump(output/"summary.json", summary)
    dump(output/"provenance.json", source_provenance(snapshot))
    for relative in ("src/openquantum/extremum_finding.py", "scripts/generate_extremum_finding.py",
                     "tests/test_extremum_finding.py", "requirements-lock.txt", "LICENSE"):
        (output/Path(relative).name).write_bytes(snapshot[relative])
    (output/"README.md").write_text(
        "# Explicit-table quantum extremum finding\n\n"
        "The two run JSON files retain every initial/uniform/Grover modeled readout and its source cost. "
        "Complete QASM uses literal Clifford+T gates, reset and all-wire readout. "
        "Volatile host timings are separate from the byte-stable seeded scientific run records. "
        "Explicit OpenQASM3 gphase retains a nonzero circuit global phase; no optional-importer round-trip is claimed. The circuit figure "
        "groups actual copied subcircuits for display only. Scaling QASM files are generated source, "
        "not validated larger search outputs.\n\n"
        "Reproduce from the full source package in its locked Python3.12 environment:\n\n"
        "```bash\npython scripts/generate_extremum_finding.py --output-dir fresh-output\n"
        "pytest tests/test_extremum_finding.py\n```\n\n"
        "The integer table is loaded explicitly; its enumeration can already reveal the classical optimum. "
        "No quantum advantage is claimed. Surface-code routing/factories/controller latency remain "
        "separate from the complete source count.\n")
    print(json.dumps(jsonable(summary), indent=2))


def math_ceil(value: Fraction) -> int:
    return -(-value.numerator//value.denominator)


if __name__ == "__main__":
    main()
