#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Fresh bounded exports and independent checks for centered local driving."""

from __future__ import annotations

import argparse
from dataclasses import asdict
import hashlib
import importlib.metadata
import json
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
REPOSITORY = (ROOT / "src/openquantum/simulation/local_driving.py").is_file()
sys.path.insert(0, str(ROOT/"src" if REPOSITORY else HERE))
if REPOSITORY:
    from openquantum.simulation import local_driving as ld
    from openquantum.simulation import local_driving_general as lg
else:
    import local_driving as ld
    import local_driving_general as lg
import numpy as np
from qiskit import qasm2


def jsonable(value):
    if isinstance(value, np.ndarray):
        return jsonable(value.tolist())
    if isinstance(value, np.generic):
        return jsonable(value.item())
    if isinstance(value, complex):
        return {"real": value.real, "imag": value.imag}
    if isinstance(value, dict):
        return {key: jsonable(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [jsonable(item) for item in value]
    return value


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path, value):
    path.write_text(json.dumps(jsonable(value), indent=2, allow_nan=False)+"\n")


def figure():
    return '''<svg xmlns="http://www.w3.org/2000/svg" width="900" height="215" viewBox="0 0 900 215">
<rect x="1" y="1" width="898" height="213" rx="10" fill="#fff" stroke="#334155"/>
<g font-family="sans-serif" fill="#17233b" font-size="14">
<text x="24" y="28">Original local-driving macro: complete excited-input Z trial</text>
<text x="24" y="83">system</text><text x="24" y="153">bath</text>
<path d="M85 78H870M85 148H870" stroke="#334155" stroke-width="2"/>
<rect x="100" y="59" width="65" height="38" fill="#f1f5f9" stroke="#334155"/><text x="110" y="83">reset</text>
<rect x="100" y="129" width="65" height="38" fill="#f1f5f9" stroke="#334155"/><text x="110" y="153">reset</text>
<rect x="200" y="49" width="557" height="132" rx="6" fill="none" stroke="#3b82f6" stroke-dasharray="5 4"/>
<text x="213" y="44" fill="#2563eb">repeat complete cycle K=128</text>
<rect x="220" y="59" width="130" height="38" fill="#eff6ff" stroke="#334155"/><text x="230" y="83">half rewind</text>
<rect x="375" y="59" width="205" height="108" fill="#eef2ff" stroke="#334155"/>
<text x="389" y="91">64 midpoint Strang steps</text><text x="389" y="118">free / complex XX / free</text>
<text x="389" y="145">all RZ, H and CX gates</text>
<rect x="600" y="59" width="130" height="38" fill="#eff6ff" stroke="#334155"/><text x="610" y="83">half rewind</text>
<rect x="610" y="129" width="110" height="38" fill="#f1f5f9" stroke="#334155"/><text x="620" y="153">discard/reset</text>
<rect x="790" y="59" width="70" height="38" fill="#fff7ed" stroke="#334155"/><text x="800" y="83">Z readout</text>
<text x="24" y="201">Boxes group emitted primitives; no opaque Hamiltonian or channel gate is appended.</text>
</g></svg>'''


def generate(output, *, simulate=True, n_system=1, steps=4, rounds=2):
    if type(simulate) is not bool:
        raise ValueError("simulate must be a boolean")
    ld._int(n_system, "n_system", ld.MAX_SYSTEMS)
    ld._int(steps, "steps", ld.MAX_STEPS)
    ld._int(rounds, "rounds", ld.MAX_ROUNDS)
    output = Path(output)
    if output.exists() or output.is_symlink():
        raise ValueError("output directory must be fresh and absent")
    if simulate:
        if (n_system, steps, rounds) != (1, 4, 2):
            raise ValueError("the simulated grid is fixed; source parameters require --no-sim")
        cases = [
            ("n1-beta1", ld.LocalDrivingSpec(), "excited"),
            ("n2-beta1", ld.LocalDrivingSpec(fields=(1.0, 1.25), steps=32, rounds=64), "excited"),
            ("n1-beta0", ld.LocalDrivingSpec(beta=0.0, steps=32, rounds=64), "excited"),
            ("n1-plus", ld.LocalDrivingSpec(steps=32, rounds=64), "plus"),
            ("n12-source-only", ld.LocalDrivingSpec(fields=tuple(1+j/64 for j in range(12)),
                                                   steps=4, rounds=2), "excited"),
            ("n2-interacting", lg.GeneralLocalDrivingSpec(), "plus"),
        ]
    else:
        cases = [(f"n{n_system}-source-only", ld.LocalDrivingSpec(
            fields=tuple(1+j/64 for j in range(n_system)), steps=steps, rounds=rounds), "excited")]
    output.mkdir(parents=True, exist_ok=False)
    started = time.perf_counter()
    records = []
    for name, spec, initial in cases:
        general = isinstance(spec, lg.GeneralLocalDrivingSpec)
        circuit = (lg.build_general_preparation if general else ld.build_preparation)(spec, initial=initial)
        qasm = qasm2.dumps(circuit)
        if len(qasm.encode()) > 8*1024*1024:
            raise ValueError("individual QASM exceeds 8 MiB")
        (output/f"{name}-preparation.qasm").write_text(qasm)
        (output/f"{name}-round.qasm").write_text(qasm2.dumps((lg.build_general_round if general else ld.build_round)(spec)))
        check = ((lg.general_finite_check if general else ld.finite_check)(spec, initial=initial)
                 if simulate and spec.n <= 2 else None)
        if check is not None:
            for key in ("max_round_unitary_entry_error", "all_Kraus_entry_error",
                        "all_matrix_unit_channel_entry_error", "actual_Kraus_completeness_error",
                        "actual_R2_reset_density_entry_error"):
                if check[key] > 1e-10:
                    raise AssertionError(f"independent finite check failed: {name}/{key}")
            if check["actual_Choi_min_eigenvalue"] < -1e-10:
                raise AssertionError("actual Choi positivity guard failed")
            if not general and max(site["recurrence_residual"] for site in check["sites"]) > 1e-10:
                raise AssertionError("analytic recurrence check failed")
        records.append({"case": name, "parameters": asdict(spec), "initial": initial,
                        "source_ledger": ld.primitive_ledger(circuit),
                        "observable_workload": (lg.general_observable_workload if general else ld.observable_workload)(spec, initial=initial),
                        "finite_check": check,
                        "scope": "finite_component_checked" if check is not None else "source_generation_only"})
    source_paths = {"local_driving.py": ROOT/"src/openquantum/simulation/local_driving.py",
                    "local_driving_general.py": ROOT/"src/openquantum/simulation/local_driving_general.py",
                    "generate_local_driving.py": HERE/"generate_local_driving.py",
                    "requirements-lock.txt": ROOT/"requirements-lock.txt", "LICENSE.txt": ROOT/"LICENSE"}
    if not REPOSITORY:
        source_paths = {name: HERE/name for name in source_paths}
    for name, path in source_paths.items():
        shutil.copyfile(path, output/name)
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip() if REPOSITORY else None
    dirty = bool(subprocess.check_output(["git", "status", "--porcelain", "--",
        "src/openquantum/simulation/local_driving.py", "src/openquantum/simulation/local_driving_general.py",
        "scripts/generate_local_driving.py"], cwd=ROOT, text=True)) if REPOSITORY else None
    report = {"method": "centered_Hahn_local_driving_bounded_Pauli_access",
              "source_commit": commit, "scientific_sources_dirty": dirty,
              "source_sha256": {name: sha(path) for name, path in source_paths.items()},
              "environment": {"python": platform.python_version(), "system": platform.system(),
                              "machine": platform.machine(), "backend": "CPU", "threads_requested": 1,
                              "packages": {name: importlib.metadata.version(name) for name in
                                           ("qiskit", "numpy", "scipy")}, "random_seed": None},
              "wall_seconds": time.perf_counter()-started, "cases": records,
              "scope": {"finite_reference_checks_executed": simulate,
                        "source_generation_executed": True, "shots_drawn": 0,
                        "full_long_gate_density_evolved": False,
                        "physical_resources_computed": False, "actual_synthesis_executed": False,
                        "continuum_and_general_mixing_certified": False,
                        "source_and_statistical_bias_combined_certified": False}}
    write_json(output/"results.json", report)
    if simulate:
        (output/"circuit.svg").write_text(figure())
    manifest = {p.name: {"bytes": p.stat().st_size, "sha256": sha(p)}
                for p in sorted(output.iterdir()) if p.is_file()}
    write_json(output/"manifest.json", {"schema": "openquantum.local_driving.bundle.v1", "files": manifest})
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--no-sim", action="store_true")
    parser.add_argument("--n-system", type=int, default=1)
    parser.add_argument("--steps", type=int, default=4)
    parser.add_argument("--rounds", type=int, default=2)
    args = parser.parse_args()
    report = generate(args.output_dir, simulate=not args.no_sim, n_system=args.n_system,
                      steps=args.steps, rounds=args.rounds)
    print(json.dumps({"status": report["method"], "cases": len(report["cases"]),
                      "wall_seconds": report["wall_seconds"]}))


if __name__ == "__main__":
    main()
