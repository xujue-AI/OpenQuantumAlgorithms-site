#!/usr/bin/env python3
"""Fresh-output exporter for bounded local heat-bath KMS circuits and checks."""
from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
from pathlib import Path
import platform
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
REPOSITORY = (ROOT / "src/openquantum/simulation/local_kms_sampler.py").is_file()
sys.path.insert(0, str(ROOT / "src" if REPOSITORY else HERE))

from qiskit import qasm3
if REPOSITORY:
    from openquantum.simulation.local_kms_sampler import (
        Case, METHOD_ID, build_local_update, build_preparation, choose_rounds,
        make_schedule, resource_record, validate_case,
    )
else:
    from local_kms_sampler import (
        Case, METHOD_ID, build_local_update, build_preparation, choose_rounds,
        make_schedule, resource_record, validate_case,
    )


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def generate(output: Path, sizes: tuple[int, ...] = (1, 2, 3, 12), *,
             validate: bool = True) -> dict:
    if output.exists() or not output.parent.is_dir():
        raise ValueError("output must be absent beneath an existing parent")
    if not sizes or len(sizes) > 4 or len(set(sizes)) != len(sizes):
        raise ValueError("one to four distinct bounded sizes required")
    started = time.monotonic()
    cases = tuple(Case(n, choose_rounds(n), 20261118 + n) for n in sizes)
    expected = {"qiskit": "2.6.2", "numpy": "2.5.4", "scipy": "1.18.1"}
    versions = {name: importlib.metadata.version(name) for name in expected}
    if sys.version_info[:2] != (3, 12) or versions != expected:
        raise ValueError("Python 3.12 and the exact locked numerical environment required")
    output.mkdir()
    payload = {"schema": "openquantum.local_kms_sampler.v1", "method": METHOD_ID,
               "model": {"hamiltonian": "(sum_i Z_i + sum_i Z_i Z_(i+1))/4",
                         "beta": "2 log(2), exact expression", "input": "all-zero reset input",
                         "channel": "uniform random-scan local heat-bath",
                         "classical_choices": "random.Random(MT19937); one uniform site per round",
                         "scope": "diagonal commuting chain, no general Fourier-filter/truncated-KMS reproduction"},
               "environment": {"python": platform.python_version(), "packages": versions,
                               "python_binary_sha256": sha(Path(sys.executable).resolve()),
                               "lock_sha256": sha((ROOT if REPOSITORY else HERE) / "requirements-lock.txt"),
                               "device": "CPU", "seed_base": 20261118},
               "cases": [], "total_elapsed_seconds": None,
               "numeric_angle_certificate": False, "physical_accuracy_certificate": False,
               "general_noncommuting_sampler": False}
    source_paths = ((ROOT / "src/openquantum/simulation/local_kms_sampler.py") if REPOSITORY
                    else HERE / "local_kms_sampler.py", Path(__file__))
    payload["source_sha256"] = {path.name: sha(path) for path in source_paths}
    revision = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip() if REPOSITORY else None
    matches_head = REPOSITORY
    if REPOSITORY:
        for path in source_paths:
            try:
                saved = subprocess.check_output(
                    ["git", "show", f"{revision}:{path.relative_to(ROOT)}"],
                    cwd=ROOT, stderr=subprocess.DEVNULL)
            except subprocess.CalledProcessError:
                matches_head = False
                continue
            matches_head = matches_head and saved == path.read_bytes()
    payload["source_commit"] = revision if matches_head else None
    payload["source_parent_commit"] = revision if REPOSITORY and not matches_head else None
    payload["source_provenance_note"] = "source_commit requires exact selected Git blob equality; otherwise source hashes alone bind selected source"
    for path in source_paths:
        (output / path.name).write_bytes(path.read_bytes())
    (output / "LICENSE.txt").write_bytes((ROOT / "LICENSE" if REPOSITORY else HERE / "LICENSE.txt").read_bytes())
    (output / "requirements-lock.txt").write_bytes(((ROOT if REPOSITORY else HERE) / "requirements-lock.txt").read_bytes())
    for case in cases:
        circuit = build_preparation(case)
        qasm = qasm3.dumps(circuit)
        if len(qasm.encode()) > 8 * 1024**2:
            raise ValueError("QASM payload exceeds 8 MiB")
        filename = f"n{case.n}-preparation.qasm"
        (output / filename).write_text(qasm)
        case_record = {"n_system": case.n, "rounds": case.rounds,
                       "seed": case.seed, "schedule": list(make_schedule(case)),
                       "source_file": filename, "source_sha256": sha(output / filename),
                       "resources": resource_record(case, circuit),
                       "validation": validate_case(case) if validate and case.n <= 3 else {
                           "performed": False, "reason": "validation explicitly disabled" if not validate
                           else "source generation beyond independent dense bound"}}
        payload["cases"].append(case_record)
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    figure = build_local_update(2, 0).draw(output="mpl", fold=40)
    figure.savefig(output / "local-update.svg", bbox_inches="tight", metadata={"Date": None})
    plt.close(figure)
    payload["total_elapsed_seconds"] = time.monotonic() - started
    (output / "results.json").write_text(json.dumps(payload, indent=2) + "\n")
    files = sorted(path for path in output.iterdir() if path.is_file())
    manifest = {"schema": "openquantum.source-artifacts.v1",
                "files": {path.name: {"bytes": path.stat().st_size, "sha256": sha(path)} for path in files}}
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    checked = [item["validation"] for item in payload["cases"]
               if "maximum_all_matrix_units_entry_error" in item["validation"]]
    return {"status": "bounded commuting KMS source and finite checks completed" if checked else "source generation only",
            "cases": len(cases), "source_files": len(files),
            "validated_cases": len(checked),
            "maximum_numerical_entry_error": max((item["maximum_all_matrix_units_entry_error"]
                                                  for item in checked), default=None)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--sizes", type=int, nargs="+", default=[1, 2, 3, 12])
    parser.add_argument("--no-validation", action="store_true")
    args = parser.parse_args()
    print(json.dumps(generate(args.output_dir, tuple(args.sizes), validate=not args.no_validation), sort_keys=True))
