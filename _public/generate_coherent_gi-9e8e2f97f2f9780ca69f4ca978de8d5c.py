#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Bounded fresh producer for the Pauli square-root/Gaussian Gibbs extension."""
from __future__ import annotations

from dataclasses import asdict
import argparse
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SOURCE = ROOT/"src/openquantum/simulation/coherent_gibbs_general.py"
REPOSITORY = SOURCE.is_file()
sys.path.insert(0, str(ROOT/"src" if REPOSITORY else HERE))
if REPOSITORY:
    from openquantum.simulation.coherent_gibbs_general import (
        GeneralGibbsSpec, amplification_round_schedule, build_coherent,
        build_trial, fixed_time_star, lower, observable_workload, plan, validate,
    )
else:
    from coherent_gibbs_general import (
        GeneralGibbsSpec, amplification_round_schedule, build_coherent,
        build_trial, fixed_time_star, lower, observable_workload, plan, validate,
    )
from qiskit import qasm3


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def generate(output):
    output = Path(output)
    if output.exists() or output.is_symlink():
        raise ValueError("producer requires an absent output directory")
    checked = [
        (GeneralGibbsSpec(), 0), (GeneralGibbsSpec(), 1),
        (GeneralGibbsSpec(((.4, "Y"), (-.3, "Z"))), 0),
        (GeneralGibbsSpec(((.3, "XY"), (-.2, "ZI"), (.4, "IX"))), 0),
        (GeneralGibbsSpec(((0., "I"),), beta=2), 0),
    ]
    source_only = [
        (GeneralGibbsSpec(((.4, "ZII"), (.3, "IXX"), (.2, "YYI")), beta=.3), 0),
        (GeneralGibbsSpec(((.4, "ZIII"), (.2, "IXIX"), (.2, "YYII")), beta=.2), 0),
    ]
    output.mkdir(parents=True, exist_ok=False)
    started, cpu = time.monotonic(), time.process_time()
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip() if REPOSITORY else None
    paths = [SOURCE if REPOSITORY else HERE/"coherent_gibbs_general.py",
             ROOT/"src/openquantum/simulation/coherent_gibbs.py" if REPOSITORY else HERE/"coherent_gibbs.py",
             HERE/"generate_coherent_gibbs_general.py"]
    identity = {}
    for path in paths:
        raw = path.read_bytes()
        relative = path.relative_to(ROOT).as_posix() if REPOSITORY else path.name
        blob = subprocess.run(["git", "show", f"{head}:{relative}"], cwd=ROOT, capture_output=True) if REPOSITORY else None
        identity[relative] = {"bytes": len(raw), "sha256": sha(raw), "matches_HEAD": blob is not None and blob.returncode == 0 and blob.stdout == raw}
        (output/path.name).write_bytes(raw)
    for name, source in (("requirements-lock.txt", ROOT/"requirements-lock.txt" if REPOSITORY else HERE/"requirements-lock.txt"),
                         ("LICENSE.txt", ROOT/"LICENSE" if REPOSITORY else HERE/"LICENSE.txt")):
        (output/name).write_bytes(source.read_bytes())
    rows = []
    for index, (spec, rounds) in enumerate(checked+source_only):
        if time.monotonic()-started > 150:
            raise TimeoutError("internal 150-second producer deadline exceeded")
        name = f"case-{index:02d}-n{spec.n}-r{rounds}"
        body = lower(build_coherent(spec, rounds))
        trial = lower(build_trial(spec, rounds))
        for suffix, circuit in (("coherent", body), ("trial", trial)):
            raw = qasm3.dumps(circuit).encode()
            if len(raw) > 8*1024*1024:
                raise ValueError("one QASM exceeds eight MiB")
            (output/f"{name}-{suffix}.qasm").write_bytes(raw)
        row = {"id": name, "parameters": asdict(spec), "plan": plan(spec),
               "amplification_rounds": rounds, "source_total_wires": body.num_qubits,
               "coherent_primitives": len(body.data), "trial_primitives": len(trial.data),
               "complete_trial_counts": dict(trial.count_ops()),
               "global_phase_radians": float(body.global_phase),
               "qasm_scope": "complete measured trials; recorded phase supplements exporter, not a controlled-oracle certificate",
               "validation": validate(spec, rounds) if index < len(checked) else {"status": "source_only_no_state_or_channel_simulation"},
               "plain_workload": observable_workload(spec)}
        try:
            row["random_amplification_workload"] = observable_workload(spec, randomized_amplification=True)
            row["software_choice_audit"] = amplification_round_schedule(spec, attempts=32)
        except ValueError as error:
            row["random_amplification_workload"] = {"status": "bounded_materialization_refused", "reason": str(error)}
        rows.append(row)
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fixture = checked[3][0]
    figure = fixed_time_star(fixture, 0, .25).draw("mpl", fold=45)
    figure.savefig(output/"pauli-star-source.svg", bbox_inches="tight")
    plt.close(figure)
    result = {
        "schema": "openquantum.general_pauli_coherent_gibbs.v1", "date": "2026-11-18",
        "observed_source_HEAD": head, "source_identity": identity,
        "selected_source_blobs_match_HEAD": all(pin["matches_HEAD"] for pin in identity.values()),
        "environment": {"python": platform.python_version(), "platform": platform.platform(),
                        "packages": {p: importlib.metadata.version(p) for p in ("qiskit", "numpy", "scipy", "matplotlib")},
                        "threads": {p: os.environ.get(p) for p in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "NUMEXPR_NUM_THREADS")},
                        "device": "CPU", "seed": 20261118, "shots": 0},
        "work": {"checked_cases": len(checked), "source_only_cases": len(source_only),
                 "wall_seconds": time.monotonic()-started, "CPU_seconds": time.process_time()-cpu,
                 "internal_wall_limit_seconds": 150, "external_wall_limit_seconds": 180,
                 "hard_peak_memory_certified": False},
        "records": rows,
        "source_figure": {"terms_q0_first": fixture.terms, "term_index": 0, "signed_time": .25},
        "scope": {"actual_general_Pauli_square_root_access": True,
                  "ideal_bounds_conditional_on_exact_coefficients_angles_reflections": True,
                  "original_paper_precision_complexity_adopted": False,
                  "source_loading_rounding_certificate": False, "synthesis_certificate": False,
                  "physical_resources_estimated": False, "formal_proof_reproduced": False,
                  "quantum_advantage_claim": False},
    }
    (output/"results.json").write_text(json.dumps(result, indent=2, allow_nan=False)+"\n")
    (output/"README.md").write_text(
        "# General Pauli coherent Gibbs access\n\n"
        "Original Pauli projector/star construction, Gaussian coefficient preparation, binary-clock signed Strang access, full inverse/known-input amplification and measured/reset trials. "
        "Five tiny cases have independent noncommuting matrix references; two larger cases only emit source. "
        "Uniform analytic ideal-access bounds retain Gaussian mass/alias/tail/PF and accepted normalization. "
        "Source rounding, actual Clifford+T synthesis, physical faults and the original optimized precision complexity remain unverified. "
        "No shots or hardware benchmark ran.\n\n"
        "All source and payload identities are bound in results/manifest; a nonmatching HEAD is reported honestly. "
        "New replay requires a fresh directory and its own bounded execution.\n")
    files = {path.name: {"bytes": path.stat().st_size, "sha256": sha(path.read_bytes())}
             for path in sorted(output.iterdir()) if path.is_file()}
    if sum(pin["bytes"] for pin in files.values()) > 64*1024*1024:
        raise ValueError("final artifact payload exceeds 64 MiB (post-write check)")
    (output/"manifest.json").write_text(json.dumps({"schema": "openquantum.general_pauli_gibbs_manifest.v1", "files": files}, indent=2)+"\n")
    return {"output": str(output), "checked_cases": len(checked), "source_only_cases": len(source_only),
            "wall_seconds": result["work"]["wall_seconds"], "CPU_seconds": result["work"]["CPU_seconds"],
            "payload_bytes": sum(pin["bytes"] for pin in files.values()), "shots": 0}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(generate(args.output_dir), allow_nan=False))


if __name__ == "__main__":
    main()
