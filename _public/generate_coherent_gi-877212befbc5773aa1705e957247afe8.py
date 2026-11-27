#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Fresh bounded coherent-Gibbs exports; scientific checks are tiny and explicit."""
from __future__ import annotations

import argparse
from dataclasses import asdict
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
SOURCE = ROOT / "src/openquantum/simulation/coherent_gibbs.py"
REPOSITORY = SOURCE.is_file()
sys.path.insert(0, str(ROOT/"src" if REPOSITORY else HERE))

from qiskit import qasm3
if REPOSITORY:
    from openquantum.simulation.coherent_gibbs import (
        CoherentGibbsSpec, build_coherent, build_trial, lower, observable_workload, validate,
    )
else:
    from coherent_gibbs import (
        CoherentGibbsSpec, build_coherent, build_trial, lower, observable_workload, validate,
    )


def digest(data):
    return hashlib.sha256(data).hexdigest()


def generate(output, include_large=True):
    output = Path(output)
    if output.exists() or output.is_symlink():
        raise ValueError("output must be a fresh absent directory")
    grid = [
        CoherentGibbsSpec(ticks=(1,), energy_bits=1, amplification_rounds=r)
        for r in (0, 1)
    ] + [CoherentGibbsSpec(amplification_rounds=r) for r in (0, 1)] + [
        CoherentGibbsSpec(ticks=(1,), energy_bits=1, method="gaussian_lcu", mesh_bits=3),
        CoherentGibbsSpec(method="gaussian_lcu", mesh_bits=3),
        CoherentGibbsSpec(method="gaussian_lcu", mesh_bits=3, amplification_rounds=1),
        CoherentGibbsSpec(method="gaussian_lcu", mesh_bits=4),
    ]
    source_only = [
        CoherentGibbsSpec(ticks=(1, 2, 3, 4), energy_bits=4),
        CoherentGibbsSpec(ticks=(1, 2, 3), energy_bits=3, method="gaussian_lcu", mesh_bits=3),
    ] if include_large else []
    output.mkdir(parents=True, exist_ok=False)
    started, cpu_started = time.monotonic(), time.process_time()
    selected_sources = [SOURCE if REPOSITORY else HERE/"coherent_gibbs.py", HERE/"generate_coherent_gibbs.py"]
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, check=True, text=True).stdout.strip() if REPOSITORY else None
    source_identity = {}
    head_matches = True
    for source in selected_sources:
        raw = source.read_bytes()
        relative = source.relative_to(ROOT).as_posix() if REPOSITORY else source.name
        old = subprocess.run(["git", "show", f"{head}:{relative}"], cwd=ROOT, capture_output=True) if REPOSITORY else None
        match = old is not None and old.returncode == 0 and old.stdout == raw
        source_identity[relative] = {"bytes": len(raw), "sha256": digest(raw), "matches_recorded_HEAD": match}
        head_matches = head_matches and match
        (output/source.name).write_bytes(raw)
    (output/"requirements-lock.txt").write_bytes((ROOT/"requirements-lock.txt" if REPOSITORY else HERE/"requirements-lock.txt").read_bytes())
    (output/"LICENSE.txt").write_bytes((ROOT/"LICENSE" if REPOSITORY else HERE/"LICENSE.txt").read_bytes())
    records = []
    for number, spec in enumerate(grid+source_only):
        if time.monotonic()-started > 150:
            raise TimeoutError("internal 150-second generation deadline exceeded")
        name = f"case-{number:02d}-{spec.method}-n{spec.n}-r{spec.amplification_rounds}"
        coherent = lower(build_coherent(spec))
        trial = lower(build_trial(spec))
        for suffix, circuit in (("coherent", coherent), ("trial", trial)):
            raw = qasm3.dumps(circuit).encode()
            if len(raw) > 3*1024*1024:
                raise ValueError("one QASM exceeds 3 MiB")
            (output/f"{name}-{suffix}.qasm").write_bytes(raw)
        checked = number < len(grid)
        record = {"id": name, "parameters": asdict(spec),
                  "coherent_primitives": len(coherent.data), "trial_primitives": len(trial.data),
                  "trial_counts": dict(trial.count_ops()),
                  "coherent_global_phase_radians": float(coherent.global_phase),
                  "trial_global_phase_radians": float(trial.global_phase),
                  "qasm_scope": "complete measured trials; stored phase supplements QASM, not a controlled-oracle certificate",
                  "validation": validate(spec) if checked else {"status": "source_only_no_state_or_channel_simulation"}}
        try:
            record["observable_workload"] = observable_workload(spec)
        except ValueError as error:
            record["observable_workload"] = {"status": "refused_finite_bias_or_workload_domain", "reason": str(error)}
        records.append(record)
    # The original tiny source drawing does not introduce a second simulation.
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    figure_specs = {"qpe-one-spin-source.svg": grid[0],
                    "gaussian-one-spin-source.svg": CoherentGibbsSpec(ticks=(1,), energy_bits=1, method="gaussian_lcu", mesh_bits=2)}
    for filename, fixture in figure_specs.items():
        figure = build_coherent(fixture).draw("mpl", fold=45)
        figure.savefig(output/filename, bbox_inches="tight")
        plt.close(figure)
    results = {
        "schema": "openquantum.coherent_gibbs_bounded.v1",
        "date": "2026-11-18", "observed_source_HEAD": head,
        "selected_sources_match_HEAD": head_matches,
        "source_identity": source_identity,
        "environment": {"python": platform.python_version(), "platform": platform.platform(),
                        "packages": {p: importlib.metadata.version(p) for p in ("qiskit", "numpy", "scipy", "matplotlib")},
                        "device": "CPU", "seed": 20261118, "random_shots": 0,
                        "threads": {p: os.environ.get(p) for p in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "NUMEXPR_NUM_THREADS")}},
        "work": {"checked_cases": len(grid), "source_only_cases": len(source_only),
                 "statevector_wire_cap": 14, "dense_system_cap": 2,
                 "wall_seconds": time.monotonic()-started, "CPU_seconds": time.process_time()-cpu_started,
                 "internal_wall_cap_seconds": 150, "external_wall_cap_seconds": 180,
                 "hard_peak_memory_certified": False},
        "records": records,
        "source_figures": {name: asdict(spec) for name, spec in figure_specs.items()},
        "scope": {"restricted_independent_projectors": True, "general_paper_algorithms_complete": False,
                  "full_complexity_guarantees_adopted": False, "physical_resources_computed": False,
                  "quantum_advantage_claim": False, "certified_synthesis": False, "formal_proof_reproduced": False},
    }
    (output/"results.json").write_text(json.dumps(results, indent=2, allow_nan=False)+"\n")
    (output/"README.md").write_text(
        "# Bounded coherent Gibbs circuits\n\n"
        "Original exact-grid QPE/Boltzmann rejection and independent-projector Gaussian Fourier-LCU circuits. "
        "The latter retains normalized finite quadrature and its Gibbs target bias. "
        "The eight small cases evolved the full bounded coherent source; larger cases only emitted source. "
        "No shots, actual Clifford+T synthesis, physical estimate or general-H complexity claim is included.\n\n"
        "The recorded source hashes define this run. HEAD correspondence is reported honestly if source edits were uncommitted. "
        "No old once-only protocol or evidence was reused.\n")
    files = {p.name: {"bytes": p.stat().st_size, "sha256": digest(p.read_bytes())}
             for p in sorted(output.iterdir()) if p.is_file()}
    if sum(v["bytes"] for v in files.values()) > 8*1024*1024:
        raise ValueError("total artifact payload exceeds 8 MiB")
    (output/"manifest.json").write_text(json.dumps({"schema": "openquantum.coherent_gibbs_manifest.v1", "files": files}, indent=2)+"\n")
    return {"output": str(output), "checked_cases": len(grid), "source_only_cases": len(source_only),
            "maximum_wire_count": max(spec.wires for spec in grid+source_only),
            "payload_bytes": sum(v["bytes"] for v in files.values()), "wall_seconds": results["work"]["wall_seconds"],
            "CPU_seconds": results["work"]["CPU_seconds"], "shots_drawn": 0}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--tiny-only", action="store_true")
    args = parser.parse_args()
    print(json.dumps(generate(args.output_dir, include_large=not args.tiny_only), allow_nan=False))


if __name__ == "__main__":
    main()
