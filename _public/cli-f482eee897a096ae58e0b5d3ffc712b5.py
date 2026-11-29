# SPDX-License-Identifier: MIT
"""Bounded source producer for conditioned multiproduct demonstrations."""
from __future__ import annotations

import argparse
import csv
from dataclasses import asdict
from fractions import Fraction
import gzip
import hashlib
from importlib import metadata
import json
import math
from pathlib import Path
import random
import sys
import time

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from qiskit import QuantumCircuit, qasm2

from . import core
from . import reference as ref

VERSIONS = {"qiskit": "2.6.2", "numpy": "2.5.4", "scipy": "1.18.1", "matplotlib": "3.11.2"}
PROFILE_EXPORT_GATE_CAP = 150_000
PROFILE_AGGREGATE_GATE_CAP = 500_000


def write_json(path, value):
    raw = (json.dumps(value, indent=2, sort_keys=True, allow_nan=False)+"\n").encode()
    if len(raw) > 32*1024*1024:
        raise ValueError("A scientific JSON output exceeds32MiB")
    with path.open("xb") as stream:
        stream.write(raw)


def pack_array(value):
    return {"shape": list(value.shape), "real": value.real.tolist(), "imag": value.imag.tolist()}


def write_arrays(path, values):
    raw = (json.dumps({name: pack_array(value) for name, value in values.items()},
                      sort_keys=True, separators=(",", ":"), allow_nan=False)+"\n").encode()
    if len(raw) > 32*1024*1024:
        raise ValueError("Complex-array output reservation exceeded")
    with path.open("xb") as stream:
        with gzip.GzipFile(fileobj=stream, mode="wb", mtime=0) as zipped:
            zipped.write(raw)


def environment():
    if tuple(sys.version_info[:3]) != (3, 12, 14):
        raise ValueError("Use the locked Python3.12.14 runtime")
    observed = {name: metadata.version(name) for name in VERSIONS}
    if observed != VERSIONS:
        raise ValueError("The source requires the pinned package versions")
    return {"python": ".".join(map(str, sys.version_info[:3])),
            "packages": observed, "device": "CPU",
            "physical_or_backend_interval_certificate": False}


def fresh_output(value):
    path = Path(value).expanduser().absolute()
    source = Path(__file__).resolve().parents[1]
    if path.resolve().is_relative_to(source.resolve()):
        raise ValueError("Use a fresh output outside the source tree")
    for parent in Path(__file__).resolve().parents:
        if (parent/"packet-manifest.json").is_file() and path.resolve().is_relative_to(parent):
            raise ValueError("Use a fresh output outside the immutable packet")
    path.mkdir(parents=True, exist_ok=False)
    return path


def source_identity():
    folder = Path(__file__).resolve().parent
    return {p.name: {"bytes": len(p.read_bytes()), "sha256": hashlib.sha256(p.read_bytes()).hexdigest()}
            for p in sorted(folder.glob("*.py"))}


def export_source(path, circuit):
    raw = qasm2.dumps(circuit)
    if len(raw.encode()) > 32*1024*1024:
        raise ValueError("QASM output exceeds32MiB")
    if abs(float(circuit.global_phase)) > 1e-15:
        raise ValueError("The measured QASM2 route refuses an omitted scalar")
    with path.open("x") as stream:
        stream.write(raw+"\n")
    imported = qasm2.loads(raw)
    if core.counts(imported)["primitive_actions"] != len(circuit.data):
        raise AssertionError("Measured/primitive QASM count roundtrip differs")
    return {"bytes": len((raw+"\n").encode()),
            "sha256": hashlib.sha256((raw+"\n").encode()).hexdigest(),
            "source_global_phase": "0; leading OAA minus is literal XZXZ",
            "primitive_count_roundtrip": True,
            "external_controlled_oracle_verified": False}


def case_configs():
    return [
        ("n1-order4", core.Config(n=1, order_terms=2)),
        ("n2-order4-two-segments", core.Config(n=2, order_terms=2, segments=2)),
        ("n2-order6", core.Config(n=2, order_terms=3)),
        ("n2-order8", core.Config(n=2, order_terms=4)),
        ("n2-order6-fixed-grid-L1", core.Config(n=2, order_terms=3, recipe="l1", support_max=6)),
        ("n2-order6-Chebyshev", core.Config(n=2, order_terms=3, recipe="chebyshev")),
        ("n2-order10-published", core.Config(n=2, order_terms=5)),
        ("n2-order10-exact-step-sum", core.Config(n=2, order_terms=5, recipe="step-sum")),
        ("n2-order12", core.Config(n=2, order_terms=6)),
    ]


def case_target(name):
    if "order10" in name:
        return Fraction(1, 1_000_000)
    if "order12" in name:
        return Fraction(1, 100_000_000)
    return Fraction(1, 100)


def classical_study(config, out):
    selected = core.draw_classical_schedules(config, 20261120, 32)
    theoretical = ref.reference_matrices(config)
    initial = ref.input_state(config)
    Z = ref.pauli_matrix(config.n, ((0, "Z"),))
    source_outcomes = []
    matrix_residual = 0.
    rng = random.Random(20261121)
    weight = float(Fraction(selected["absolute_estimator_weight"]))
    for index, (labels, sign) in enumerate(zip(selected["schedules"], selected["product_signs"])):
        circuit = core.build_classical_trajectory(config, labels)
        density = ref.direct_reset_density(circuit, config.n)
        U = np.eye(len(initial), dtype=complex)
        for label in labels:
            U = theoretical["branches"][label] @ U
        expected = U @ initial
        matrix_residual = max(matrix_residual, float(np.max(
            abs(density-np.outer(expected, expected.conj())))))
        probabilities = density.diagonal().real
        sample = rng.random()
        bitstring = len(probabilities)-1
        cumulative = 0.
        for word, probability in enumerate(probabilities):
            cumulative += float(probability)
            if sample < cumulative:
                bitstring = word
                break
        raw_z = 1 if not bitstring & 1 else -1
        source_outcomes.append({
            "trial": index, "labels": labels, "product_sign": sign,
            "full_readout_word": bitstring, "Z_outcome": raw_z,
            "signed_estimator_outcome": weight*sign*raw_z,
            "source_counts": core.counts(circuit),
            "source_Z_mean": float(np.trace(Z @ density).real),
        })
        if index < 4:
            export_source(out/f"classical-trial-{index:02d}.qasm", circuit)
    if matrix_residual > 5e-10:
        raise AssertionError("The complete signed-trajectory source failed its independent law")
    result = {
        "configuration": asdict(config), "selection": selected, "trials": source_outcomes,
        "independent_trajectory_density_residual": matrix_residual,
        "illustrative_signed_sample_mean": float(np.mean(
            [row["signed_estimator_outcome"] for row in source_outcomes])),
        "raw_estimates_clipped": False,
        "allocated_full_confidence_work_executed": False,
        "Born_draws": "Seeded software samples from numerical ideal circuit laws",
        "hardware_or_PRNG_independence_confidence": False,
        "prepared_signed_mixture_state": False,
    }
    write_json(out/"classical-study.json", result)
    return result


def diagram(config, path):
    n, *_ = config.checked()
    plan = core.prepare_data(config)
    q, work = plan["selector_qubits"], plan["work_qubits"]
    total = n+q+work
    B = core.build_segment(config)
    reflector = QuantumCircuit(total)
    core._append_reflector(reflector, list(range(n, n+q)), list(range(n+q, total)))
    circuit = QuantumCircuit(total, n)
    for wire in range(total):
        circuit.reset(wire)
    if config.input_kind == "plus-i":
        circuit.h(0); circuit.s(0)
    for _ in range(config.segments):
        circuit.append(B.to_gate(label=f"B: {sum(plan['steps'])} Strang steps"), range(total))
        circuit.append(reflector.to_gate(label="zero-index reflection"), range(total))
        circuit.append(B.inverse().to_gate(label="literal inverse B"), range(total))
        circuit.append(reflector.to_gate(label="zero-index reflection"), range(total))
        circuit.append(B.to_gate(label=f"B: {sum(plan['steps'])} Strang steps"), range(total))
        circuit.x(n); circuit.z(n); circuit.x(n); circuit.z(n)
        for wire in range(n, total):
            circuit.reset(wire)
    for wire in range(n):
        circuit.measure(wire, wire)
    fig = circuit.draw(output="mpl", fold=38)
    fig.savefig(path, bbox_inches="tight", metadata={"Date": None})
    plt.close(fig)
    coefficient = QuantumCircuit(q+work)
    core._append_prepare(coefficient, list(range(q)), list(range(q, q+work)), plan["weights"])
    fig = coefficient.draw(output="mpl", fold=38)
    fig.savefig(path.with_name("literal-coefficient-loader.svg"), bbox_inches="tight", metadata={"Date": None})
    plt.close(fig)


def figures(study, optimization, out):
    plt.rcParams["svg.hashsalt"] = "conditioned-mpf-v1"
    plt.rcParams["font.size"] = 10
    fig, ax = plt.subplots(figsize=(10.4, 4.0), layout="constrained")
    names = ["1q/4", "2q/4,r2", "2q/6", "2q/8", "2q/6,L1",
             "2q/6,Cheb", "2q/10,table", "2q/10,exact", "2q/12"]
    numerical = [max(row["checks"]["prepared_state_trace_distance"], 1e-16) for row in study]
    bounds = [max(float(Fraction(row["checks"]["ideal_error_contract"]["full_reset_channel_diamond_bound"])), 1e-16)
              for row in study]
    x = np.arange(len(names))
    ax.semilogy(x, numerical, "o-", label="Observed prepared-state distance")
    ax.semilogy(x, bounds, "s--", label="Conditional uniform channel bound")
    ax.set_xticks(x, names, rotation=15, ha="right")
    ax.set_ylabel("Error; distinct metrics"); ax.set_ylim(1e-16, .1)
    ax.grid(alpha=.2); ax.legend()
    fig.savefig(out/"operator-and-channel-errors.svg", metadata={"Date": None})
    plt.close(fig)
    fig, ax = plt.subplots(figsize=(7.4, 3.7), layout="constrained")
    orders = list(range(2, 7))
    source_cost = [sum(core.PUBLISHED_STEPS[m]) for m in orders]
    exact_cost = [optimization[str(m)]["step_sum"] for m in orders]
    x = np.arange(len(orders))
    ax.bar(x-.18, source_cost, .36, label="Published conditioning-capped support")
    ax.bar(x+.18, exact_cost, .36, label="Exact step-sum optimum")
    ax.set_xticks(x, [str(2*m) for m in orders])
    ax.set_xlabel("Formal approximation order"); ax.set_ylabel("Sum of selected Strang steps")
    ax.legend(); ax.grid(axis="y", alpha=.2)
    fig.savefig(out/"conditioning-and-integer-optimization.svg", metadata={"Date": None})
    plt.close(fig)
    diagram(core.Config(n=1, order_terms=2), out/"complete-small-circuit.svg")


def scaling(out):
    rows = []
    requests = [(n, m, r, fixed_accuracy) for n in (1, 2, 3, 4, 8, 16, 32)
                for m, r, fixed_accuracy in [(2, 1, False)]]
    requests += [(n, 3, 1, False) for n in (1, 2, 4, 8)]
    requests += [(2, 4, 1, False), (4, 4, 1, False)]
    requests += [(n, 2, 1, True) for n in (4, 8, 16, 32)]
    requests += [(8, 4, 1, True)]
    reserved = 0
    for n, m, r, fixed_accuracy in requests:
        config = core.Config(n=n, order_terms=m, segments=r)
        row = {"n": n, "order": 2*m, "fixed_accuracy_requested": fixed_accuracy,
               "simulation_executed": False, "source_generated": False}
        try:
            if fixed_accuracy:
                r, contract = core.selected_segments(config)
                config = core.Config(n=n, order_terms=m, segments=r)
            else:
                contract = core.error_contract(config)
            row["configuration"] = asdict(config)
            row["conditional_error_contract"] = contract
            row["conditional_target_1_100_met"] = contract["eligible"] and Fraction(
                contract["full_reset_channel_diamond_bound"]) <= Fraction(1, 100)
            plan = core.source_preflight(config)
            row["preflight"] = plan
            if plan["complete_primitive_actions"] > PROFILE_EXPORT_GATE_CAP:
                row["status"] = "run-profile150k-export-cap-refusal"
            elif reserved+plan["complete_primitive_actions"] > PROFILE_AGGREGATE_GATE_CAP:
                row["status"] = "run-profile500k-aggregate-cap-refusal"
            else:
                circuit = core.build_complete(config)
                name = f"n{n}-order{2*m}-r{r}-{'accuracy' if fixed_accuracy else 'fixed'}.qasm"
                export_source(out/name, circuit)
                row["source_file"] = name; row["counts"] = core.counts(circuit)
                row["source_generated"] = True; row["status"] = "generation-only"
                reserved += len(circuit.data)
        except ValueError as exc:
            row["status"] = "declared-bound-refusal"; row["reason"] = str(exc)
            row.setdefault("configuration", asdict(config))
        rows.append(row)
    write_json(out/"scaling.json", {"rows": rows, "aggregate_source_gates": reserved,
                                   "matrix_simulation_for_size_rows": False})
    with (out/"scaling.csv").open("x", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["n", "order", "segments", "fixed_accuracy", "status", "qubits",
                         "primitive_actions", "dependency_depth", "simulation_executed"])
        for row in rows:
            counts = row.get("counts", {})
            writer.writerow([row["n"], row["order"], row["configuration"]["segments"],
                row["fixed_accuracy_requested"], row["status"], counts.get("logical_qubits"),
                counts.get("primitive_actions"), counts.get("dependency_depth"), False])
    return rows


def manifest(out):
    files = {}
    for path in sorted(out.rglob("*")):
        if path.is_file() and path.name != "manifest.json":
            raw = path.read_bytes()
            files[path.relative_to(out).as_posix()] = {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}
    write_json(out/"manifest.json", {"schema": "conditioned-mpf-scientific-result-v1", "files": files})


def run(args):
    env = environment(); out = fresh_output(args.output)
    identity = source_identity()
    if args.source_only:
        config = core.Config(n=args.n, order_terms=args.order_terms, segments=args.segments,
                             time=args.time, recipe=args.recipe, support_max=args.support_max)
        circuit = core.build_complete(config)
        export_source(out/"complete-source.qasm", circuit)
        write_json(out/"source-only.json", {"configuration": asdict(config),
            "counts": core.counts(circuit), "ideal_error_contract": core.error_contract(config),
            "environment": env, "source_identity": identity,
            "source_generated": True, "simulation_executed": False})
        manifest(out)
        return {"source_generated": True, "simulation_executed": False,
                "primitive_actions": len(circuit.data)}
    # All numerical/source requests are predeclared before the first circuit.
    write_json(out/"predeclared-profile.json", {
        "cases": [{"name": name, "config": asdict(config),
                   "conditional_channel_error_target": str(case_target(name))}
                  for name, config in case_configs()],
        "reference_max_data": ref.MAX_REFERENCE_SYSTEM,
        "reference_max_total": ref.MAX_REFERENCE_TOTAL,
        "reference_work_cap": ref.MAX_REFERENCE_WORK,
        "export_gate_cap": PROFILE_EXPORT_GATE_CAP,
        "aggregate_export_gate_cap": PROFILE_AGGREGATE_GATE_CAP,
        "seed": 20261120,
    })
    optimization = {}
    for m in range(2, 7):
        _, record = core.optimize_step_sum(m)
        optimization[str(m)] = record
    _, l1 = core.optimize_l1(3, 6)
    write_json(out/"exact-integer-optimization.json", {"step_sum": optimization, "fixed_grid_l1_example": l1,
        "objectives_are_distinct": True, "paper_table_inputs_preserved": True})
    study = []
    arrays = {}
    for name, config in case_configs():
        checks, values = ref.check_case(config, include_reset_replay=(name in ("n1-order4", "n2-order4-two-segments")))
        target = case_target(name)
        conditional = Fraction(checks["ideal_error_contract"]["full_reset_channel_diamond_bound"])
        if conditional > target or checks["prepared_state_trace_distance"] >= float(target):
            raise AssertionError("The predeclared channel/state error target was not met")
        complete = core.build_complete(config)
        subdir = out/name; subdir.mkdir()
        exports = {"complete-trial": export_source(subdir/"complete-trial.qasm", complete),
                   "B": export_source(subdir/"B.qasm", core.build_segment(config)),
                   "OAA": export_source(subdir/"OAA.qasm", core.build_segment(config, amplified=True))}
        if config.segments == 1:
            exports["heralded-trial"] = export_source(subdir/"heralded-trial.qasm", core.build_complete(config, "lcu"))
        row = {"name": name, "configuration": asdict(config), "counts": core.counts(complete),
               "checks": checks, "resource_plan": core.resource_plan(config), "QASM": exports,
               "conditional_channel_error_target": str(target),
               "conditional_source_model_target_met": True,
               "prepared_input_numerical_target_met": True,
               "uniform_backend_or_physical_target_certified": False}
        write_json(subdir/"record.json", row)
        study.append(row)
        arrays.update({name+"/"+key: value for key, value in values.items()})
    write_arrays(out/"complete-operator-channel-arrays.json.gz", arrays)
    classical_study(core.Config(n=2, order_terms=3, segments=2), out)
    size_rows = scaling(out)
    figures(study, optimization, out)
    write_json(out/"study.json", {"environment": env, "source_identity": identity,
        "cases": study, "size_row_count": len(size_rows), "numerical_case_count": len(study),
        "physical_resources": None, "native_or_backend_interval_certificate": False,
        "Jupyter_kernel_executed": False, "publication_executed": False})
    manifest(out)
    return {"numerical_cases": len(study), "size_rows": len(size_rows),
            "size_sources_generated": sum(row["source_generated"] for row in size_rows),
            "maximum_source_reference_residual": max(max(
                row["checks"]["B_complete_clean_domain_residual"],
                row["checks"]["G_complete_clean_domain_residual"]) for row in study),
            "physical_or_kernel_or_publication_acceptance": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--output", required=True)
    parser.add_argument("--source-only", action="store_true")
    parser.add_argument("--n", type=int, default=2)
    parser.add_argument("--order-terms", type=int, default=3)
    parser.add_argument("--segments", type=int, default=1)
    parser.add_argument("--time", default="1/4")
    parser.add_argument("--recipe", choices=("published", "step-sum", "l1", "chebyshev"), default="published")
    parser.add_argument("--support-max", type=int, default=0)
    args = parser.parse_args()
    print(json.dumps(run(args), sort_keys=True))


if __name__ == "__main__":
    main()
