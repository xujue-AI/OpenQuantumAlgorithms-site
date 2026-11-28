#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Generate a new immutable bounded pilot bundle; no deployment or hardware job."""
from __future__ import annotations
import argparse
from collections import Counter
from dataclasses import asdict, is_dataclass
from fractions import Fraction
import hashlib
import importlib.metadata
import json
import math
from pathlib import Path
import re
import shutil
import subprocess
import sys

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE / "src"))
import numpy as np
from qiskit import QuantumCircuit, QuantumRegister
from qiskit.quantum_info import Statevector
from openquantum.stochastic_oracle_arithmetic import gradient_oracle, lower_standard, lowering_bound, dumps_standard
from openquantum.stochastic_oracle_sampler import SamplerSpec, preparation, grover, qpe_circuit, complete_trial, _inverse_qft
from openquantum.stochastic_oracle_sampling import EstimatorSpec, GradientOracleSpec, ControllerSpec, mean_plan, phase_probabilities, run_chain
from openquantum import stochastic_oracle_reference as reference


def serial(value):
    if is_dataclass(value): return serial(asdict(value))
    if isinstance(value, dict): return {str(k): serial(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)): return [serial(v) for v in value]
    if isinstance(value, np.ndarray): return serial(value.tolist())
    if isinstance(value, np.generic): return serial(value.item())
    if isinstance(value, Fraction): return str(value)
    if isinstance(value, float) and not math.isfinite(value):
        return "-inf" if value == -math.inf else "inf" if value == math.inf else "nan"
    return value


def save_json(path, value):
    path.write_text(json.dumps(serial(value), indent=2, sort_keys=True, allow_nan=False) + "\n")


def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()


def analytic_phase_law(width):
    size = 1 << width
    ys = np.arange(size, dtype=float)
    law = (3 / (8 * size**2)) * (1 / np.sin(np.pi * (1 / 3 - ys / size))**2
                                  + 1 / np.sin(np.pi * (2 / 3 - ys / size))**2)
    return law / math.fsum(map(float, law))


def gate_lines(circuit, wire_names):
    lines = [f"gphase({float(circuit.global_phase)!r});"]
    for item in circuit.data:
        name = item.operation.name
        if name not in {"x", "y", "z", "h", "s", "sdg", "t", "tdg", "p", "ry", "rz", "cx", "ccx"}:
            raise ValueError("Compact export needs standard literal unitary gates")
        params = item.operation.params
        symbol = name + ("(" + ", ".join(repr(float(p)) for p in params) + ")" if params else "")
        arguments = ", ".join(wire_names[circuit.find_bit(q).index] for q in item.qubits)
        lines.append(symbol + " " + arguments + ";")
    return lines


def compact_program(a, cq, phase_bits):
    """Executable OpenQASM 3 loop program with real lowered gate definitions."""
    n = a.num_qubits
    names_a = [f"q{i}" for i in range(n)]
    names_cq = [f"q{i}" for i in range(n + 1)]
    out = ['OPENQASM 3.0;', 'include "stdgates.inc";']
    out += ["gate actual_A " + ", ".join(names_a) + " {"]
    out += ["  " + v for v in gate_lines(a, names_a)] + ["}"]
    out += ["gate actual_CQ " + ", ".join(names_cq) + " {"]
    out += ["  " + v for v in gate_lines(cq, names_cq)] + ["}"]
    out += [f"qubit[{n}] data;", f"qubit[{phase_bits}] phase;", f"bit[{phase_bits}] result;", "reset data;", "reset phase;"]
    data = [f"data[{i}]" for i in range(n)]
    out.append("actual_A " + ", ".join(data) + ";")
    for bit in range(phase_bits): out.append(f"h phase[{bit}];")
    for bit in range(phase_bits):
        out.append(f"for int iteration_{bit} in [0:{(1 << bit) - 1}] {{")
        out.append("  actual_CQ " + ", ".join([*data, f"phase[{bit}]"]) + ";")
        out.append("}")
    iqft = QuantumCircuit(phase_bits)
    _inverse_qft(iqft, list(range(phase_bits)))
    out += gate_lines(iqft, [f"phase[{i}]" for i in range(phase_bits)])
    for bit in range(phase_bits): out.append(f"result[{bit}] = measure phase[{bit}];")
    return "\n".join(out) + "\n"


def resource_summary(runs, arithmetic, estimator):
    """Inclusive compositional standard-gate workload; physical mapping OPEN."""
    templates, totals = {}, []
    gradient = gradient_oracle(arithmetic)
    gradient_bound = lowering_bound(gradient, arithmetic.max_operations)
    for run in runs:
        operations = 0
        for row in run["work"]["records"]:
            kind = row["kind"]
            if kind in {"full_gradient", "classical_component_sample"}:
                operations += 2 * gradient_bound
            if kind != "quantum_mean": continue
            pair = (row["x_code"], row["reference_code"])
            if pair not in templates:
                source = SamplerSpec(x_code=pair[0], reference_code=pair[1], arithmetic=arithmetic)
                a, cq = preparation(source), grover(source, controlled=True)
                templates[pair] = {"x_code": pair[0], "reference_code": pair[1],
                    "A_source_operations": len(a.data), "CQ_source_operations": len(cq.data),
                    "A_standard_operations": lowering_bound(a, arithmetic.max_operations),
                    "CQ_standard_operations": lowering_bound(cq, arithmetic.max_operations),
                    "gradient_calls_per_A": 4, "gradient_calls_per_CQ": 8,
                    "qualification": "pinned noaux_v24 gatewise composition, no optimization or native synthesis"}
            t = templates[pair]
            r, reps = row["plan"]["phase_bits"], row["plan"]["repetitions"]
            qft = 2 * r + 5 * r * (r - 1) // 2 + 3 * (r // 2)
            operations += reps * (t["A_standard_operations"] + ((1 << r) - 1) * t["CQ_standard_operations"] + qft)
        work = run["work"]
        # Input/index preparation, full-gradient and seed/value readout, QPE
        # resets/readout are charged in addition to the unitary template work.
        operations += sum(work[k] for k in ("classical_input_x_gates", "classical_index_x_gates",
            "classical_index_h_gates", "reset_qubits", "gradient_readout_bits", "seed_readout_bits", "qpe_clock_measurements"))
        totals.append({"seed": run["seed"], "status": run["status"], "primitive_operations_with_resets_and_readout": operations,
                       "oracle_calls": work["oracle_calls"], "maximum_live_qubits": work["maximum_live_qubits"],
                       "CPU_seconds": run["cpu_seconds"], "wall_seconds": run["wall_seconds"]})
    observed = Counter()
    for run in runs:
        observed.update({k:v for k,v in run["work"].items() if k != "records"})
    observed["maximum_live_qubits"] = max(r["work"]["maximum_live_qubits"] for r in runs)
    return {"scope": "finite whole-run standard-gate composition including stopped work", "observed_work_totals": dict(observed),
            "gradient_standard_operations": gradient_bound, "templates": list(templates.values()), "runs": totals,
            "mean_primitive_operations_including_aborts": sum(v["primitive_operations_with_resets_and_readout"] for v in totals) / len(totals),
            "aggregate_oracle_calls": sum(v["oracle_calls"] for v in totals),
            "quantum_gate_work_simulated_expanded": False, "native_Clifford_T_synthesis_executed": False,
            "surface_code_baseline": "frozen existing project baseline; this new workload has not been synthesized or mapped",
            "physical_resource_estimated": False,
            "exclusions": ["native rotation/Toffoli realization, layout, scheduling, factories and surface-code physical cost remain open",
                "CPU time is the actual local ideal simulator/controller time, not hardware feed-forward latency",
                "no generic N,d component access, QRAM or large-instance quantum speedup is claimed"]}


def notebook_source():
    import nbformat as nbf
    book = nbf.v4.new_notebook()
    book.metadata.update({"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                          "language_info": {"name": "python", "version": "3.12.14"}})
    book.cells = [
        nbf.v4.new_markdown_cell("# Capped stochastic-oracle sampling\n\nA reproducible scalar pilot of Sidford–Zhang Algorithms 1/3 inside QSVRG-LMC. Source circuits have real same-index arithmetic. The default high-precision runs use a checked clean-subspace simulator; geometric tails abort. This notebook makes no uncapped unbiasedness, continuous mixing or physical resource claim."),
        nbf.v4.new_code_cell("from pathlib import Path\nimport sys, json\nbase = Path.cwd()\nif not (base / 'code/src').is_dir():\n    choices = [p / 'assets/generated/optimization/stochastic-oracle-sampling' for p in [base, *base.parents]]\n    base = next(p for p in choices if (p / 'code/src').is_dir())\nsys.path.insert(0, str(base / 'code/src'))\nfrom openquantum.stochastic_oracle_sampling import run_chain, mean_plan, EstimatorSpec\nfrom openquantum.stochastic_oracle_sampler import SamplerSpec, qpe_circuit\nfrom openquantum.stochastic_oracle_reference import exact_phase_weights\nfrom qiskit.quantum_info import Statevector\nimport numpy as np\nprint('Expected raw 2-bit AE weights:', [str(x) for x in exact_phase_weights()])"),
        nbf.v4.new_code_cell("source = SamplerSpec()\nqc = qpe_circuit(source, 2)\nsv = Statevector.from_instruction(qc)\nweights = sv.probabilities(qargs=list(range(source.num_qubits, qc.num_qubits)))\nprint(weights)\nassert np.max(abs(weights - np.array([1,6,3,6])/16)) < 2e-9"),
        nbf.v4.new_code_cell("for level in range(3):\n    print(level, mean_plan(.5, 1.5*2**(-3*level/4)/10, EstimatorSpec()))\nresult = run_chain(2026111800)\nprint(result['status'], result['abort_reason'], result['final_x'])\nprint('Charged gradient queries:', result['work']['oracle_calls'])"),
        nbf.v4.new_code_cell("saved = json.loads((base / 'experiment.json').read_text())\nref = saved['independent_reference']\nprint('Exact finite-law diagnostics (floating evaluation):', ref['diagnostics'])\nprint('Absorbing failure mass:', ref['failure_mass'])\nfrom collections import Counter\nprint('All prescribed outcomes:', Counter(r['abort_reason'] or r['status'] for r in saved['runs']))"),
        nbf.v4.new_markdown_cell("The geometric cap is an algorithmic abort, distinct from physical failure. Report the subprobability law and conditional finite-grid diagnostics together. Fixed-point rounding, QPE/median approximation, finite random levels, numerical law evaluation, finite chain length and domain exits remain separate. An atomic grid law has infinite KL against the continuous Gaussian target. The exact-terminal comparator is a different method and is not used by this notebook.")]
    return book


def figures(out, source, runs, finite):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    (out / "figures").mkdir()
    # This drawing contains actual source-backed blocks; their complete
    # primitive definitions accompany it in the standard circuit exports.
    data, clock = QuantumRegister(source.num_qubits, "data"), QuantumRegister(2, "phase")
    overview = QuantumCircuit(data, clock)
    overview.append(preparation(source).to_gate(label="A: four gradient calls"), list(data))
    overview.h(clock)
    cq = grover(source, controlled=True).to_gate(label="CQ: includes clock Z")
    for bit in range(2):
        for _ in range(1 << bit): overview.append(cq, [*data, clock[bit]])
    _inverse_qft(overview, list(range(source.num_qubits, source.num_qubits + 2)))
    drawing = overview.draw(output="mpl", fold=-1)
    drawing.savefig(out / "figures/circuit-overview.svg", bbox_inches="tight")
    drawing.savefig(out / "figures/circuit-overview.png", bbox_inches="tight", dpi=120)
    plt.close(drawing)
    points = np.asarray(finite["grid"]["points"])
    completed = [r["final_x"] for r in runs if r["status"] == "completed"]
    empirical = np.array([completed.count(x) / len(completed) for x in points]) if completed else np.zeros_like(points)
    fig, ax = plt.subplots(figsize=(7, 3.8))
    ax.plot(points, finite["target"]["conditional_bin_distribution"], "o-", label="Rounded Gaussian target, conditional")
    ax.plot(points, finite["conditional_distribution"], "s-", label="Capped four-step reference, conditional")
    ax.bar(points, empirical, width=.24, alpha=.35, label=f"{len(completed)}/{len(runs)} completed prescribed runs")
    ax.set(xlabel="Grid point", ylabel="Conditional probability",
           title=f"All failures retained; reference failure mass {finite['failure_mass']:.3f}")
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(out / "figures/finite-chain.svg")
    fig.savefig(out / "figures/finite-chain.png", dpi=150)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--seed-start", type=int, default=2026111800)
    parser.add_argument("--seed-count", type=int, default=32)
    parser.add_argument("--source-base-commit", help="Declared source-origin commit for an isolated reviewed download; snapshots remain separately hashed")
    args = parser.parse_args()
    if sys.version_info[:3] != (3, 12, 14): raise SystemExit("Use the pinned Python 3.12.14 runtime")
    if not 1 <= args.seed_count <= 64 or not 0 <= args.seed_start < 2**63 - 64: raise SystemExit("Seed cap exceeded")
    lock = next(p / "requirements-lock.txt" for p in [CODE, *CODE.parents] if (p / "requirements-lock.txt").is_file())
    if args.source_base_commit:
        if not re.fullmatch(r"[0-9a-f]{40}", args.source_base_commit): raise ValueError("Source-origin commit needs 40 lowercase hex characters")
        commit, commit_scope = args.source_base_commit, "declared_source_base_only_snapshots_hashed"
    else:
        observed = subprocess.run(["git", "rev-parse", "HEAD"], cwd=lock.parent, capture_output=True, text=True)
        if observed.returncode:
            raise ValueError("Isolated regeneration requires --source-base-commit from the reviewed origin manifest")
        commit, commit_scope = observed.stdout.strip(), "base_checkout_only_uncommitted_source_snapshots_hashed"
    out = args.output.resolve()
    if out.exists(): raise SystemExit("Refusing to overwrite a prior bundle")
    out.mkdir(parents=True)
    (out / "circuits").mkdir()
    arithmetic, estimator, controller = GradientOracleSpec(), EstimatorSpec(), ControllerSpec()
    source = SamplerSpec(arithmetic=arithmetic)
    grad = lower_standard(gradient_oracle(arithmetic), arithmetic)
    a, cq = lower_standard(preparation(source), arithmetic), lower_standard(grover(source, controlled=True), arithmetic)
    for label, circuit in [("gradient", grad), ("sampler-A", a), ("controlled-Q", cq)]:
        (out / "circuits" / f"{label}.qasm3").write_text(dumps_standard(circuit, arithmetic))
    checks = []
    for width in (2, 3):
        qc = qpe_circuit(source, width)
        state = Statevector.from_instruction(qc)
        actual = state.probabilities(qargs=list(range(source.num_qubits, qc.num_qubits)))
        expected = reference.qpe_amplitude_probabilities(.75, width)
        error = float(np.max(abs(actual - expected)))
        if error > 2e-9: raise ValueError("Expanded source disagrees with independent phase law")
        lowered = lower_standard(qc, arithmetic)
        (out / "circuits" / f"qpe-phase{width}.qasm3").write_text(dumps_standard(lowered, arithmetic))
        full = lower_standard(complete_trial(source, width), arithmetic)
        (out / "circuits" / f"complete-qpe-phase{width}.qasm3").write_text(dumps_standard(full, arithmetic))
        checks.append({"phase_bits": width, "x_code": source.x_code, "reference_code": source.reference_code,
                       "arithmetic": asdict(arithmetic), "probabilities": actual.tolist(),
                       "expected_probabilities": expected.tolist(), "max_error": error,
                       "source_num_qubits": qc.num_qubits, "expanded_source_simulated": True})
    for level in range(estimator.max_level + 1):
        plan = mean_plan(.5, 1.5 * 2**(-3 * level / 4) / 10, estimator)
        law = phase_probabilities(source.x_code, source.reference_code, arithmetic, plan.phase_bits)
        expected = analytic_phase_law(plan.phase_bits)
        error = float(np.max(abs(law - expected)))
        checks.append({"phase_bits": plan.phase_bits, "x_code": source.x_code, "reference_code": source.reference_code,
                       "arithmetic": asdict(arithmetic), "probabilities": law.tolist(), "expected_probabilities": expected.tolist(),
                       "max_error": error, "source_num_qubits": source.num_qubits + plan.phase_bits,
                       "expanded_source_simulated": False, "observed_single_law_TV": float(np.sum(abs(law - expected)) / 2)})
        (out / "circuits" / f"compact-phase{plan.phase_bits}.qasm3").write_text(compact_program(a, cq, plan.phase_bits))
    runs = [run_chain(seed, controller, arithmetic, estimator) for seed in range(args.seed_start, args.seed_start + args.seed_count)]
    provider = reference.make_capped_published_wrapper_provider(b=estimator.batch_factor, level_cap=estimator.max_level)
    grid = reference.FiniteGridSpec(arithmetic.x_bits, arithmetic.fractional_bits)
    finite = reference.finite_chain_reference(grid, controller.eta, controller.steps, controller.initial_x, controller.epoch,
        gradient_law_provider=provider, gradient_backend_label="independent_capped_scalar_SZ23_Algorithm1_3")
    moments = reference.capped_published_wrapper_reference(1., 0., b=estimator.batch_factor, level_cap=estimator.max_level)
    resource = resource_summary(runs, arithmetic, estimator)
    admission_examples = [
        {"label": "domain_exit", "run": run_chain(3, ControllerSpec(steps=1, eta=.5, initial_x=1.5))},
        {"label": "arithmetic_source_cap", "run": run_chain(1, ControllerSpec(steps=1), GradientOracleSpec(max_operations=1))},
        {"label": "sampler_source_cap", "run": run_chain(1, ControllerSpec(steps=2), GradientOracleSpec(value_bits=13))},
        {"label": "controlled_template_cap", "run": run_chain(1, ControllerSpec(steps=2), GradientOracleSpec(max_operations=21_574))},
        {"label": "phase_precision_cap", "run": run_chain(1, ControllerSpec(steps=2), estimator=EstimatorSpec(max_phase_bits=2))},
        {"label": "decoding_precision_cap", "run": run_chain(1, ControllerSpec(steps=2), estimator=EstimatorSpec(post_bits=1))},
        {"label": "oracle_operation_cap", "run": run_chain(1, ControllerSpec(steps=1), estimator=EstimatorSpec(max_oracle_calls=3))},
    ]
    figures(out, source, runs, finite)
    settings = {"arithmetic": asdict(arithmetic), "estimator": asdict(estimator), "controller": asdict(controller),
                "seed_start": args.seed_start, "seed_count": args.seed_count}
    save_json(out / "experiment.json", {"schema": "openquantum.stochastic_oracle_experiment.v1", "settings": settings,
              "runs": runs, "independent_reference": finite, "finite_estimator_moments": moments,
              "primitive_law_checks": checks, "resource_summary": resource,
              "admission_examples": admission_examples,
              "retained_outcomes": dict(Counter(r["abort_reason"] or r["status"] for r in runs)),
              "limitations": ["Scalar bounded-support primitive, not a generic multivariate implementation",
                 "QPE exact-math failure allocation is distinct from floating CPU-law observations",
                 "geometric/precision/operation/domain caps do not preserve the uncapped unbiasedness theorem",
                 "no physical estimate, native synthesis, formal proof or quantum advantage claim"]})
    import nbformat
    nbformat.write(notebook_source(), out / "stochastic_oracle_sampling.ipynb")
    source_files = {
        "src/openquantum": ["stochastic_oracle_arithmetic.py", "stochastic_oracle_sampler.py", "stochastic_oracle_sampling.py", "stochastic_oracle_reference.py", "phase_safe_qasm.py"],
        "scripts": ["generate_stochastic_oracle_sampling.py", "verify_stochastic_oracle_sampling_saved.py"],
        "tests": ["test_stochastic_oracle_arithmetic.py", "test_stochastic_oracle_sampler.py", "test_stochastic_oracle_sampling.py", "test_stochastic_oracle_reference.py", "test_stochastic_oracle_saved.py"],
    }
    for folder, names in source_files.items():
        (out / "code" / folder).mkdir(parents=True, exist_ok=True)
        for name in names:
            shutil.copy2(CODE / folder / name, out / "code" / folder / name)
    (out / "code/src/openquantum/__init__.py").write_text('"""Reviewed reproducible stochastic-oracle pilot source package."""\n')
    (out / "README.md").write_text('''# Reproduce the bounded stochastic-oracle pilot

Use Python 3.12.14 and a private virtual environment installed from
`code/requirements-lock.txt`. All original implementation sources use MIT;
Qiskit 2.6.2 uses Apache-2.0. This packet contains no deployment configuration,
private development plans or remote compute credentials.

From a reviewed packet, regenerate into a NEW directory (prior packets are
never overwritten):

```sh
PYTHONPATH=code/src python -B code/scripts/generate_stochastic_oracle_sampling.py --output ../new-run --source-base-commit BASE_COMMIT_FROM_REVIEWED_ORIGIN
```

The declared base commit is source-origin metadata, not evidence that the
generated implementation was committed. Individual source hashes bind it.

Inspect an untrusted saved packet without executing its Python snapshots:

```sh
python -B code/scripts/verify_stochastic_oracle_sampling_saved.py . --expected-manifest-sha256 REVIEWED_SHA256 --skip-reference
```

Obtain REVIEWED_SHA256 from a separately trusted published handoff; hashing
the same untrusted manifest does not establish provenance. This command
replays transcripts, source counts and hash closure. For full finite-law
replay, select a separately trusted source installation OUTSIDE this packet:

```sh
PYTHONPATH=TRUSTED_SOURCE/src python -B code/scripts/verify_stochastic_oracle_sampling_saved.py . --expected-manifest-sha256 REVIEWED_SHA256
```

The reader verifies that trusted reference's bytes against the source pin
before execution; it does not import the packet's producer or initializer.
The notebook intentionally executes the reviewed implementation. Its normal
working directory is the packet root. High-precision runs use a verified
clean-subspace simulator; geometric and precision caps can abort. General
unbiasedness, continuous mixing, formal proofs and physical resource mapping
remain open. All 32 prescribed outputs and seven separate stopped examples
are retained; supplements are excluded from the default ensemble.
''')
    shutil.copy2(lock, out / "code/requirements-lock.txt")
    environment = {"python_version": ".".join(map(str, sys.version_info[:3])),
        "packages": {p: importlib.metadata.version(p) for p in ("qiskit", "numpy", "scipy", "nbformat", "nbclient", "matplotlib", "pytest", "jupyter-book")},
        "requirements_lock_sha256": sha(out / "code/requirements-lock.txt")}
    files = {p.relative_to(out).as_posix(): {"sha256": sha(p), "bytes": p.stat().st_size} for p in sorted(out.rglob("*")) if p.is_file()}
    save_json(out / "manifest.json", {"schema": "openquantum.stochastic_oracle_bundle.v1", "files": files, "environment": environment,
        "source_commit": {"base_commit": commit, "scope": commit_scope},
        "settings": settings, "demo_qasm": "circuits/complete-qpe-phase2.qasm3", "publication_complete": False})
    print(json.dumps({"bundle": str(out), "manifest_sha256": sha(out / "manifest.json"),
                      "outcomes": dict(Counter(r["abort_reason"] or r["status"] for r in runs)),
                      "finite_failure_mass": finite["failure_mass"], "diagnostics": finite["diagnostics"]}, sort_keys=True))


if __name__ == "__main__": main()
