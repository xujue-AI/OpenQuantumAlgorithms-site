#!/usr/bin/env python3
"""Generate or verify source-bound H2 compilation and surface-code estimates.

Use saved words for deterministic replay.  --compile-words performs a bounded
native one-qubit compilation catalogue, not a large circuit compilation.
--case-dir relocates the authenticated fixed H2 example; it does not authorize
applying that example's confidence certificate to a different source.
"""
from __future__ import annotations

import argparse
import csv
from fractions import Fraction
import hashlib
from importlib import import_module, metadata
import json
from pathlib import Path
import platform
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from openquantum.h2_surface_resources import (
    BUDGETS, PROFILE, compiled_ledger, compile_rz_words, distillation_weight_counts,
    native_qasm, operational_factory, physical_ledger, qdk_model_points, ratio, read_json, source_catalog,
)

DEFAULT_CASE = ROOT / "assets/generated/simulation/qubitization-h2-energy-20261120/primary/cases/h2-b10-r45"
DEFAULT_OUTPUT = ROOT / "assets/generated/h2-surface-resources"
# Bind complete parsed inputs, including primitive order, trial preparation,
# remaps, readout destinations and the certificate's premises.  Canonical JSON
# permits harmless whitespace changes when relocating this finite example.
AUTHENTICATED_SOURCE_SHA256 = {
    "workload": "1c7ab14fffe13c01e20e747f6f8534db2bdf8f3ba520ee904ecf5b54ca3ebb3d",
    "certificate": "ff6ef596f8d80eb28538ad94a1717d180f0b0f6d50701cfa4b8b3182047a9d7b",
}


def canonical_sha256(value):
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    return hashlib.sha256(raw).hexdigest()


def file_pin(path):
    digest, count = hashlib.sha256(), 0
    with path.open("rb") as stream:
        while data := stream.read(1024**2):
            digest.update(data)
            count += len(data)
    return {"bytes": count, "sha256": digest.hexdigest()}


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n")


def software_provenance():
    files = {}
    for package, modules in {
        "qiskit": ["qiskit.synthesis.discrete_basis.ross_selinger", "qiskit._accelerate"],
        "qdk": ["qdk.qre.models.factories._round_based", "qdk.qre.models.qec._surface_code"],
    }.items():
        base = Path(import_module(package).__file__).parent
        for name in modules:
            try:
                path = Path(import_module(name).__file__)
            except ModuleNotFoundError:
                continue
            files[package + "/" + path.relative_to(base).as_posix()] = file_pin(path)
    distribution = metadata.distribution("qdk")
    for name in distribution.files or ():
        if name.suffix in {".so", ".dylib", ".dll"} and str(name).startswith("qdk/"):
            files[str(name)] = file_pin(Path(distribution.locate_file(name)))
    return {
        "python": platform.python_version(),
        "python_executable": file_pin(Path(sys.executable).resolve()),
        "qiskit": metadata.version("qiskit"), "qdk": metadata.version("qdk"),
        "qiskit_license": "Apache-2.0", "qdk_license": "MIT",
        "installed_source_and_backend_files": files,
        "qdk_release_git_commit_attested": False,
        "compiler": "Qiskit builtin Ross-Selinger gridsynth_rz; captured words checked independently",
    }


def pareto(points):
    selected = []
    for point in sorted((p for p in points if p["feasible_at_declared_allocation"]),
                        key=lambda p: (p["physical_qubits"], p["quantum_protocol_runtime_ns"])):
        if not selected or point["quantum_protocol_runtime_ns"] < selected[-1]["quantum_protocol_runtime_ns"]:
            selected.append(point)
    return selected


def source_failure(certificate, workload):
    if any(canonical_sha256(value) != AUTHENTICATED_SOURCE_SHA256[name]
           for name, value in (("workload", workload), ("certificate", certificate))):
        raise ValueError("Only the authenticated fixed H2 source and certificate are admitted")
    bound = certificate["median_failure_bound"]
    if (bound["trials"] != workload["trials"]
            or certificate["phase_bits"] != workload["phase_bits"]
            or certificate["admitted_initial_basis"] != workload["initial_basis"]):
        raise ValueError("Source certificate and current source parameters differ")
    return Fraction(*bound["failure_upper"])


def recovery_observation(workload):
    from qubitized_energy.certificates import decode_energy_interval
    from qubitized_energy.controller import recover_records
    repetitions, offset = workload["trials"], workload["n_data"] + workload["n_index"]
    # Deliberately reverse-sorted folded records exercise the worst sort count.
    folded = [min(z, 2**(workload["phase_bits"]-1)) for z in range(repetitions-1, -1, -1)]
    records = [(z << offset) | (z % (1 << offset)) for z in folded]
    start = time.monotonic()
    result = recover_records(records, workload, workload["alpha_fraction"],
                             workload["identity_fraction"], decode_energy_interval)
    return {
        "wall_seconds_observed": time.monotonic()-start,
        "record_count": result["record_count"],
        "all_wire_bits": result["all_wire_record_bits_retained"],
        "comparisons": result["insertion_sort_comparisons"],
        "moves": result["insertion_sort_moves"],
        "median_folded_word": result["median_folded_word"],
        "discarded_records": result["discarded_or_postselected_records"],
        "scope": "Synthetic deterministic recovery fixture; no quantum samples or energy-confidence acceptance",
    }


def write_tables(output, report, points):
    with (output / "physical-points.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["distance", "physical_qubits", "quantum_days", "factory_qubits",
                         "qdk_pipeline_ns", "charged_pipeline_ns", "quantum_fault_bound", "feasible"])
        for p in points:
            writer.writerow([p["distance"], p["physical_qubits"], p["quantum_protocol_runtime_days"],
                             p["factory"]["physical_qubits"], p["factory"]["pipeline_time_ns"],
                             p["factory"]["charged_pipeline_time_ns"],
                             float(Fraction(*p["quantum_fault_union_bound"])),
                             p["feasible_at_declared_allocation"]])
    frontier = pareto(points)
    text = ["| Distance | Physical qubits | Quantum protocol days | Factory qubits | Conditional failure upper |",
            "| ---: | ---: | ---: | ---: | ---: |"]
    for p in frontier:
        failure = Fraction(*p["whole_output_failure_upper"])
        upper = -(-failure.numerator * 10**8 // failure.denominator)
        text.append(f'| {p["distance"]} | {p["physical_qubits"]:,} | '
                    f'{p["quantum_protocol_runtime_days"]:,.3f} | '
                    f'{p["factory"]["physical_qubits"]:,} | '
                    f'{upper // 10**8}.{upper % 10**8:08d} |')
    (output / "summary-table.md").write_text("\n".join(text) + "\n")
    if frontier:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        plt.rcParams["svg.hashsalt"] = "openquantum-h2-resources-v1"
        fig, ax = plt.subplots(figsize=(6.4, 3.6))
        ax.plot([p["physical_qubits"] for p in frontier],
                [p["quantum_protocol_runtime_days"] for p in frontier], "o-", color="#315b80")
        ax.set_xlabel("Physical qubits")
        ax.set_ylabel("Worst-case quantum protocol days")
        ax.set_title("H₂: serialized surface-code model")
        ax.grid(alpha=.2)
        fig.tight_layout()
        fig.savefig(output / "qubit-time-frontier.svg", metadata={"Date": None})
        plt.close(fig)


def verify_saved(output, workload, certificate, workload_pin, certificate_pin):
    report, _ = read_json(output / "report.json")
    if (report["source_workload"] != workload_pin
            or report["source_certificate"] != certificate_pin):
        raise ValueError("Saved report input pins differ from the current source or certificate")
    failure = source_failure(certificate, workload)
    words, _ = read_json(output / "native-words.json")
    compiled = compiled_ledger(source_catalog(workload), words)
    retained, _ = read_json(output / "compiled-ledger.json")
    if compiled != retained:
        raise ValueError("Saved compiled ledger differs from current source and words")
    points, _ = read_json(output / "physical-points.json")
    synthesis = Fraction(*compiled["whole_output_synthesis_tv_upper"])
    for point in points:
        retained_factory = point["factory"]
        factory = operational_factory({
            "qdk_candidate_index": retained_factory["qdk_candidate_index"],
            "pipeline_time_ns": retained_factory["pipeline_time_ns"],
            "physical_qubits": retained_factory["physical_qubits"],
            "accepted_state_error_bound": retained_factory["qdk_reported_error_rate"],
        }, point["distance"])
        if factory != retained_factory:
            raise ValueError("Saved operational factory arithmetic differs")
        current = physical_ledger(compiled, point["distance"], point["factory"])
        for key in current:
            if current[key] != point[key]:
                raise ValueError("Saved physical arithmetic differs: " + key)
        total = failure + synthesis + Fraction(*point["quantum_fault_union_bound"]) + Fraction(*point["factory_availability_union_bound"]) + BUDGETS["classical_recovery"]
        if ratio(total) != point["whole_output_failure_upper"]:
            raise ValueError("Saved whole-output confidence arithmetic differs")
    manifest, _ = read_json(output / "manifest.json")
    for name, expected in manifest["files"].items():
        if file_pin(output / name) != expected:
            raise ValueError("Generated resource artifact changed: " + name)
    print(json.dumps({"saved_verified": True, "signed_gate_cases": len(compiled["signed_case_certificates"]),
                      "physical_points": len(points), "new_native_calls": 0}))


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--case-dir", type=Path, default=DEFAULT_CASE)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--words", type=Path)
    parser.add_argument("--compile-words", action="store_true")
    parser.add_argument("--verify-saved", action="store_true")
    parser.add_argument("--distances", default=",".join(map(str, range(3, 50, 2))))
    args = parser.parse_args()
    workload_path = args.case_dir / "source/workload.json"
    workload, workload_pin = read_json(workload_path)
    certificate, certificate_pin = read_json(args.case_dir / "certificate.json")
    failure = source_failure(certificate, workload)
    if args.verify_saved:
        verify_saved(args.output_dir, workload, certificate, workload_pin, certificate_pin)
        return
    output = args.output_dir
    output.mkdir(parents=True, exist_ok=True)
    catalog = source_catalog(workload)
    if args.compile_words:
        words = compile_rz_words(catalog)
        native_calls = len(words["words"])
    else:
        path = args.words or output / "native-words.json"
        words, _ = read_json(path)
        native_calls = 0
    compiled = compiled_ledger(catalog, words)
    if not compiled["synthesis_budget_satisfied"]:
        raise ValueError("Saved native words do not meet this source's synthesis allocation")
    distances = tuple(int(x) for x in args.distances.split(","))
    points = qdk_model_points(compiled, ROOT / ".cache/h2-resource-factories", distances)
    synthesis = Fraction(*compiled["whole_output_synthesis_tv_upper"])
    for point in points:
        total = failure + synthesis + Fraction(*point["quantum_fault_union_bound"]) + Fraction(*point["factory_availability_union_bound"]) + BUDGETS["classical_recovery"]
        point["whole_output_failure_upper"] = ratio(total)
        point["whole_output_target_satisfied"] = total <= Fraction(*certificate["failure_requested"])
    report = {
        "schema": "openquantum.h2.surface_resources.v1",
        "source_workload": workload_pin, "source_certificate": certificate_pin,
        "source_dimensions": {"data": workload["n_data"], "labels": workload["n_index"],
                              "clocks": workload["phase_bits"], "source_width": workload["width"],
                              "fresh_trials": workload["trials"]},
        "source_failure_upper": ratio(failure),
        "source_energy_error_upper": certificate["energy_error_upper"],
        "profile": PROFILE, "failure_allocation": {k: ratio(v) for k, v in BUDGETS.items()},
        "native_word_calls_this_generation": native_calls,
        "native_word_catalogue_size": len(words["words"]),
        "native_macro_points_this_generation": sum(p["native_macro_estimate_executed"] for p in points),
        "searched_code_distances": list(distances),
        "synthesis_output_tv_upper": ratio(synthesis),
        "compiled_t_count": compiled["compiled_t_occurrences"],
        "raw_source_operations": catalog["primitive_operations"],
        "source_rotations": catalog["rotations"],
        "physical_model_feasible_points": sum(p["feasible_at_declared_allocation"] for p in points),
        "pareto_point_count": len(pareto(points)),
        "classical_recovery_observation": recovery_observation(workload),
        "software": software_provenance(),
        "source_files": {"src/openquantum/h2_surface_resources.py": file_pin(ROOT / "src/openquantum/h2_surface_resources.py"),
                         "scripts/generate_h2_resources.py": file_pin(Path(__file__))},
        "assumptions": [
            "Frozen de99 physical parameters; separate declared error allocation; one serialized just-in-time factory",
            "Whole-device code exposure during every active, idle, reset and factory-wait macro",
            "Local Clifford frames and the required parity/injection axes use the declared macro/controller costs",
            "Two-logical-round factory geometry/time from QDK; internal Clifford, initialization and logical measurement schedule is represented by that unit model",
            "Raw states use explicit parallel reset/H/physical-T preparation and encoded injection; reset bit-flip and H/T Pauli-depolarizing rates are 1e-4, yielding a derived exact T/ZT mixture",
            "Raw preparation batches, factory patch-cycle/init/readout exposure, outer feedback and controller actions are charged; factory/QEC decoding is conditional on the stated model",
            "Classical recovery failure is at most its declared 0.00005 allowance; CPU timing is a separate observation, not a physical bound",
            "Synthetic reverse-sorted recovery records do not claim quantum sampling or accuracy acceptance",
        ],
        "modelled_hardware_not_experimental_validation": True,
        "source_molecular_input_error_excluded_at_declared_boundary": True,
        "old_equal_0_001_allocation_refusal_preserved": True,
        "factory_catalogue_is_not_an_exhaustive_architecture_search": True,
    }
    write_json(output / "native-words.json", words)
    write_json(output / "compiled-ledger.json", compiled)
    write_json(output / "physical-points.json", points)
    write_json(output / "report.json", report)
    accepted, bad = distillation_weight_counts()
    write_json(output / "distillation-patterns.json", {"input_patterns": 32768,
               "accepted_by_weight": accepted, "accepted_bad_by_weight": bad,
               "model": "Independent Z faults; four-bit syndrome-zero acceptance, odd parity logicalZ"})
    (output / "native-workload.qasm").write_text(native_qasm(workload, words))
    write_tables(output, report, points)
    files = {p.relative_to(output).as_posix(): file_pin(p)
             for p in sorted(output.rglob("*")) if p.is_file() and p.name != "manifest.json"}
    write_json(output / "manifest.json", {"schema": "openquantum.h2.resource_manifest.v1", "files": files})
    print(json.dumps({"native_words": len(words["words"]), "native_macro_points": report["native_macro_points_this_generation"],
                      "feasible_points": report["physical_model_feasible_points"], "pareto_points": report["pareto_point_count"],
                      "compiled_t_count": report["compiled_t_count"]}))


if __name__ == "__main__":
    main()
