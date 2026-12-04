#!/usr/bin/env python3
"""Fresh bounded thermal fixed-point examples, reference checks and source ledgers.

No old angle-consumer/monitor protocol, physical estimator or literal sampling
population is invoked. Output directories must not already exist. Snapshots
are for inspection; standalone scientific replay is not claimed.
"""
from __future__ import annotations

import argparse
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

from qiskit import qasm3
from openquantum.simulation.thermal_fixed_point import (
    build_thermal_fixed_point, build_thermal_fixed_point_trial,
    lower_thermal_fixed_point, numerical_check, observable_workload,
)

OWNED = (
    "src/openquantum/simulation/thermal_fixed_point.py",
    "scripts/generate_thermal_fixed_point.py",
    "src/openquantum/simulation/thermal_filter.py",
    "src/openquantum/simulation/lcu.py",
    "src/openquantum/fixed_point_amplification.py", "requirements-lock.txt", "LICENSE",
)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False)+"\n")


def environment(source_hashes):
    return {"python": platform.python_version(), "interpreter": Path(sys.executable).name,
            "packages": {p: importlib.metadata.version(p) for p in ("qiskit", "numpy", "scipy")},
            "device": "CPU", "seed": None, "transpiler_seed": 7,
            "source_base_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
            "source_sha256": source_hashes, "source_commit_is_full_source_certificate": False,
            "exact_source_hashes_bind_new_uncommitted_authoring": True,
            "threads_declared": 1, "hardware_execution": False,
            "scientific_scope": "fresh thermal fixed-point checks only; no pass2/helper/monitor protocol"}


def macro_svg(core):
    """Original register macro of the defined circuit; QASM expands every box."""
    n, m, r = core.metadata["n_system"], core.metadata["n_index"], core.metadata["rounds"]
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="920" height="286" viewBox="0 0 920 286">
<rect width="920" height="286" rx="12" fill="#fafbfc"/>
<g font-family="Arial,sans-serif" fill="#1e293b"><text x="24" y="32" font-size="18">Known-input thermal fixed-point trial</text>
<text x="24" y="57" font-size="12">Original macro of emitted gates; all register phases and access expand in the QASM.</text>
<text x="20" y="111" font-size="14">System ({n})</text><text x="20" y="158" font-size="14">Reference ({n})</text>
<text x="20" y="205" font-size="14">Labels ({m})</text></g>
<g stroke="#64748b" stroke-width="1.5"><path d="M145 106 H894 M145 153 H894 M145 200 H894"/></g>
<g fill="#e2e8f0" stroke="#64748b"><rect x="155" y="85" width="70" height="139" rx="5"/>
<rect x="248" y="85" width="92" height="139" rx="5"/><rect x="364" y="85" width="292" height="139" rx="5"/>
<rect x="680" y="179" width="91" height="45" rx="5"/><rect x="680" y="132" width="91" height="43" rx="5"/>
<rect x="794" y="85" width="95" height="44" rx="5"/></g>
<g font-family="Arial,sans-serif" fill="#0f172a" font-size="14" text-anchor="middle">
<text x="190" y="147">Reset all</text><text x="294" y="136">Preparation A</text><text x="294" y="160" font-size="12">Bell + LCU</text>
<text x="510" y="126">{r} phase-matched rounds</text><text x="510" y="152">Sgood, A†, Szero, A, global π</text>
<text x="510" y="180" font-size="12">Szero acts on the complete known input</text>
<text x="726" y="207">Herald 0</text><text x="726" y="158" font-size="12">Reset ref.</text>
<text x="841" y="111">Pauli readout</text></g>
<text x="24" y="257" font-family="Arial,sans-serif" font-size="12" fill="#475569">Every failed branch runs the full trial. Reference reset is unconditioned. Literal shot population is unexecuted.</text>
</svg>'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--source-only-n", type=int, choices=(3, 4), default=3)
    parser.add_argument("--max-seconds", type=int, default=120)
    args = parser.parse_args()
    if not 1 <= args.max_seconds <= 180:
        parser.error("max-seconds must be one to 180")
    if platform.python_version_tuple()[:2] != ("3", "12"):
        raise RuntimeError("the recorded environment requires Python 3.12")
    target = args.output_dir.resolve()
    if target.exists():
        raise FileExistsError("fresh output directory required; retained evidence is never regenerated")
    start = time.perf_counter()
    source_hashes = {name: digest(ROOT/name) for name in OWNED}
    target.mkdir(parents=True, exist_ok=False)
    (target/"sources").mkdir()
    (target/"circuits").mkdir()
    for name in OWNED:
        path = target/"sources"/name
        path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT/name, path)
    cases = [
        ("n1-default", ((.6,"Z"),(.4,"X")), 1.25, 6, .1),
        ("n1-imaginary", ((.3,"Y"),(.2,"Z")), 1., 4, .1),
        ("n2-noncommuting", ((.2,"ZZ"),(.15,"XI"),(.15,"IX"),(.1,"ZI"),(.1,"IZ")), .75, 4, .1),
    ]
    records = []
    for name, terms, beta, degree, delta in cases:
        if time.perf_counter()-start > args.max_seconds:
            raise TimeoutError("fresh generation exceeded its cumulative deadline")
        core = build_thermal_fixed_point(terms, beta, degree, delta)
        lowered_core = lower_thermal_fixed_point(core)
        (target/"circuits"/f"{name}-coherent.qasm").write_text(qasm3.dumps(lowered_core))
        checks = numerical_check(terms, beta, degree, delta)
        workload = observable_workload(terms, beta, degree, delta)
        trial_records = []
        for coefficient, label in workload["observable_terms"]:
            trial = build_thermal_fixed_point_trial(terms, beta, degree, delta, label)
            lowered = lower_thermal_fixed_point(trial)
            counts = dict(lowered.count_ops())
            text = qasm3.dumps(lowered)
            (target/"circuits"/f"{name}-{label}-trial.qasm").write_text(text)
            trial_records.append({"Pauli_label": label, "observable_coefficient": coefficient,
                                  "logical_qubits": trial.num_qubits, "classical_bits": trial.num_clbits,
                                  "primitive_counts": counts, "primitive_operations": len(lowered.data),
                                  "dependency_depth": lowered.depth(), "source_operations": len(trial.data),
                                  "qasm_sha256": hashlib.sha256(text.encode()).hexdigest(),
                                  "qasm_scope": "complete measured trial; global phase omitted by QASM is not a controlled oracle specification",
                                  "max_total_group_operations": len(lowered.data)*workload["accepted_samples_per_group"]*
                                                               workload["max_complete_attempts_per_accepted_sample"]})
        workload["complete_population_primitive_operations"] = sum(t["max_total_group_operations"] for t in trial_records)
        records.append({"case": name, "parameters": {"terms": terms,"beta": beta,"degree": degree,"delta": delta},
                        "schedule": core.metadata, "numerical_checks": checks, "workload": workload,
                        "measured_trials": trial_records})
        if name == "n1-default":
            (target/"circuit.svg").write_text(macro_svg(core))
    n = args.source_only_n
    terms = tuple((.1, "I"*i+"Z"+"I"*(n-i-1)) for i in range(n))
    large = build_thermal_fixed_point_trial(terms, .5, 2, .2, "Z")
    lowered_large = lower_thermal_fixed_point(large)
    (target/"circuits"/f"n{n}-source-only-trial.qasm").write_text(qasm3.dumps(lowered_large))
    source_only = {"n_system": n, "logical_qubits": large.num_qubits,
                   "primitive_counts": dict(lowered_large.count_ops()), "primitive_operations": len(lowered_large.data),
                   "source_operations": len(large.data), "numerical_check_performed": False,
                   "source_generation_only": True, "parameters": {"terms": terms,"beta": .5,"degree": 2,"delta": .2}}
    if time.perf_counter()-start > args.max_seconds:
        raise TimeoutError("generation elapsed above deadline; partial output remains a failure record")
    if source_hashes != {name: digest(ROOT/name) for name in OWNED}:
        raise RuntimeError("a selected source changed during the fresh run")
    result = {"schema": "openquantum.thermal_fixed_point.v1", "status": "bounded_numerical_components_checked",
              "environment": environment(source_hashes), "cases": records, "source_only": source_only,
              "runtime_wall_seconds": time.perf_counter()-start, "max_wall_seconds": args.max_seconds,
              "literal_shots_drawn": 0, "synthesis_executed": False, "physical_estimator_executed": False,
              "floating_realization_certified": False, "whole_hardware_confidence_certified": False,
              "full_general_Gibbs_algorithm": False}
    write_json(target/"results.json", result)
    (target/"README.md").write_text(
        "# Fresh bounded thermal fixed-point results\n\n"
        "Three small actual circuits are compared with independent matrix Taylor/eigh and 2x2 phase references. "
        "The larger circuit is source generation only. Exact-rational analytic promises concern ideal Taylor/LCU access; "
        "floating phases and coefficients have numerical checks, not interval certificates. "
        "QASM trials include every reset, label herald, unconditioned reference discard and system readout. "
        "The plotted macro groups defined circuits, which expand in the QASM. No shots, synthesis, physical estimates "
        "or old once-only protocol ran. Full populations and costs are projections under the explicit ideal promises.\n\n"
        "Source snapshots and the lock/license are inspectable. Scientific standalone replay of this packet has not "
        "been executed; repository replay uses the generator with a distinct absent output directory.\n")
    (target/"UPSTREAM-LICENSES.md").write_text(
        "# Original implementation and exact upstream dependencies\n\n"
        "The thermal wrapper, rational bounds, reference checks, resource accounting and macro figure are original "
        "project MIT sources. Yoder, Low and Chuang's phase schedule is cited through "
        "DOI 10.1103/PhysRevLett.113.210501 and arXiv:1409.3305; no paper prose or figure is copied.\n\n"
        "The recorded lock uses Python 3.12.14, Qiskit 2.6.2 (Apache-2.0, source commit "
        "0c26a5a158c4d62b2b303a8c2f3c6eb2b14653b4), NumPy 2.5.4 (main project BSD-3-Clause; "
        "distribution component notices apply) and SciPy 1.18.1 (BSD-3-Clause and component notices, source commit "
        "e4e854eaa8f18d807cd3496028e257e36caa93cc). These are the previously recorded project distribution identities, "
        "not claims about latest versions. Qiskit supplies circuits and tiny quantum-info references; NumPy supplies "
        "independent matrix Taylor/eigenvalue references. SciPy is imported by the existing thermal-filter dependency. "
        "The packet copies original project source, not upstream package distributions.\n")
    files = sorted(p for p in target.rglob("*") if p.is_file())
    total = sum(p.stat().st_size for p in files)
    if total > 8*1024*1024:
        raise ValueError("fresh output exceeds its eight-MiB payload cap")
    manifest = {"schema": "openquantum.thermal_fixed_point_manifest.v1", "self_excluded": True,
                "payload_bytes": total, "files": {str(p.relative_to(target)): {"bytes":p.stat().st_size,"sha256":digest(p)} for p in files}}
    write_json(target/"manifest.json", manifest)
    print(json.dumps({"status": result["status"], "cases_checked": len(records), "source_only_n": n,
                      "payload_bytes": total, "manifest_sha256": digest(target/"manifest.json"),
                      "runtime_wall_seconds": result["runtime_wall_seconds"]}, sort_keys=True))


if __name__ == "__main__":
    main()
