#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Fresh, bounded finite-filter KMS circuit/source/reference generation.

Default grid: three diagonal chains n=1,2,3 with exact population contracts;
one nonzero-G qubit, delta=1/1024 and R=81920 (stream only, 4x4 channel powers);
two n=12 generation-only examples with two sweeps. No long density simulation,
shot sampling, synthesis, estimator, monitor, install or legacy pass2 call.
"""

from __future__ import annotations

import argparse
from fractions import Fraction
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
ADJACENT = (Path(__file__).parent / "finite_jump_kms.py").is_file()
if ADJACENT:
    sys.path.insert(0, str(Path(__file__).parent))
    import finite_jump_kms as fk
else:
    sys.path.insert(0, str(ROOT / "src"))
    from openquantum.simulation import finite_jump_kms as fk

THREAD_KEYS = ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
               "VECLIB_MAXIMUM_THREADS", "NUMEXPR_NUM_THREADS")
EXPECTED = {"numpy": "2.5.4", "scipy": "1.18.1", "qiskit": "2.6.2"}


def _hash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(65536), b""):
            digest.update(block)
    return digest.hexdigest()


def _write(path: Path, value: object) -> None:
    with path.open("x", encoding="utf8") as target:
        json.dump(value, target, indent=2, sort_keys=True, allow_nan=False)
        target.write("\n")


def _parameters(kind: str, n: int, sweeps: int, delta: Fraction, initial: str) -> dict:
    value = {"kind": kind, "n_system": n, "n_environment": 1,
             "beta_definition": fk.BETA_DEFINITION, "delta": fk.rational_record(delta),
             "sweeps": sweeps, "initial_product_state": initial,
             "output": "all system Z bits; one Z or mean-Z",
             "environment": "explicit zero initialization and reset before/after every site step",
             "postselection": "none; every environment outcome retained"}
    if kind == "ising":
        model = fk.default_ising(n)
        value.update({"fields_quarter_units": model.fields, "bonds_quarter_units": model.bonds,
                      "frequency_cutoff_Omega_twice": model.frequency_bound_twice,
                      "proposals": "X_j/sqrt(n)", "coherent_correction": "exactly zero"})
    else:
        value.update({"Hamiltonian": "sum_j (3 Z_j + 4 X_j)/5",
                      "proposals": "Z_j/(2 sqrt(n))", "frequency_cutoff_Omega": 2,
                      "filter_at_frequencies": {"minus2": "1", "zero": "1/4", "plus2": "1/16"},
                      "coherent_correction": "sum_j -(27/2176) Y_j/n"})
    return value


def _source_truth(closure: dict[str, Path], *, require_head: bool,
                  expected_commit: str | None) -> dict:
    """Read selected Git blobs; no clean-whole-worktree or native-origin claim."""
    if ADJACENT:
        if require_head or expected_commit is not None:
            raise RuntimeError("adjacent snapshots cannot claim a repository HEAD pin")
        return {"source_commit": None, "selected_sources_match_HEAD": False,
                "selection_mode": "adjacent immutable snapshots; no borrowed Git ancestry",
                "selected_HEAD_blobs": {}}
    try:
        commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT,
                                         text=True, timeout=5, stderr=subprocess.DEVNULL).strip()
    except (subprocess.SubprocessError, FileNotFoundError):
        if require_head or expected_commit is not None:
            raise RuntimeError("a source-pinned run requires readable local HEAD")
        return {"source_commit": None, "selected_sources_match_HEAD": False,
                "selection_mode": "bound filesystem snapshots; Git HEAD unavailable",
                "selected_HEAD_blobs": {}}
    if expected_commit is not None and commit != expected_commit:
        raise RuntimeError("current HEAD differs from the declared source commit")
    relative = {"finite_jump_kms.py": "src/openquantum/simulation/finite_jump_kms.py",
                "generate_finite_jump_kms.py": "scripts/generate_finite_jump_kms.py",
                "test_finite_jump_kms.py": "tests/test_finite_jump_kms.py",
                "requirements-lock.txt": "requirements-lock.txt", "LICENSE.txt": "LICENSE"}
    if require_head and set(closure) != set(relative):
        raise RuntimeError("pinned source closure requires module, CLI, test, lock and license")
    records = {}
    for name, path in closure.items():
        source_path = relative[name]
        blob = subprocess.check_output(["git", "rev-parse", f"{commit}:{source_path}"],
                                       cwd=ROOT, text=True, timeout=5, stderr=subprocess.DEVNULL).strip()
        data = subprocess.check_output(["git", "cat-file", "blob", blob],
                                       cwd=ROOT, timeout=5, stderr=subprocess.DEVNULL)
        selected_hash = _hash(path)
        head_hash = hashlib.sha256(data).hexdigest()
        matches = path.resolve() == (ROOT / source_path).resolve() and selected_hash == head_hash
        records[name] = {"repository_path": source_path, "git_blob_sha1": blob,
                         "HEAD_blob_sha256": head_hash, "selected_file_sha256": selected_hash,
                         "selected_bytes_and_origin_match_HEAD": matches}
    all_match = all(row["selected_bytes_and_origin_match_HEAD"] for row in records.values())
    if require_head and not all_match:
        raise RuntimeError("selected source files are not the exact committed HEAD blobs")
    return {"source_commit": commit, "selected_sources_match_HEAD": all_match,
            "selection_mode": "canonical selected repository files, individually compared to Git blobs",
            "selected_HEAD_blobs": records}


def _raw_matrices(kind: str, n: int, sweeps: int, delta: Fraction,
                  check: dict) -> dict:
    """Retain additional bounded reconstructions, not producer-attested scalars.

    These are separately counted calls after the scalar checks. The largest
    saved matrix is the 16x16 joint state of a two-sweep four-qubit circuit.
    No long gate stream is evolved and no n=12 reference is constructed.
    """
    if not 1 <= n <= fk.MAX_DENSE_SYSTEM:
        raise ValueError("raw numerical matrices stop at three systems")
    import numpy as np
    from qiskit.quantum_info import DensityMatrix
    from scipy.linalg import expm

    def matrix(array) -> dict:
        if array.ndim != 2 or max(array.shape) > 16 or array.dtype != np.dtype("complex128"):
            raise ValueError("raw matrix shape/dtype is outside the saved bounded contract")
        if not np.isfinite(array).all():
            raise ValueError("raw matrix contains nonfinite entries")
        return {"shape": list(array.shape), "dtype": str(array.dtype),
                "entries_real_imag": [[[float(value.real), float(value.imag)] for value in row]
                                      for row in array]}

    d = 1 << n
    actual_sweep = np.eye(d * d, dtype=complex)
    reference_sweep = np.eye(d * d, dtype=complex)
    blocks = []
    if kind == "ising":
        model = fk.default_ising(n)
        for site in range(n):
            actual = fk._operator_kraus(n, fk.ising_jump_operations(model, site, delta))
            reference = fk.independent_ising_kraus(model, site, delta)
            blocks.append({"site": site, "actual_Kraus": [matrix(k) for k in actual],
                           "reference_Kraus": [matrix(k) for k in reference]})
            actual_sweep = fk._channel(actual) @ actual_sweep
            reference_sweep = fk._channel(reference) @ reference_sweep
        initial = np.zeros((d, d), complex)
        initial[0, 0] = 1
        sigma = np.diag([float(p) for p in fk.exact_gibbs(model)]).astype(complex)
        operations = fk.preparation_operations(model, 2, delta=delta)
        continuous = None
    elif kind == "tilted" and n == 1:
        actual = fk._operator_kraus(1, fk.tilted_jump_operations(1, 0, delta))
        reference = fk.independent_tilted_kraus(delta)
        blocks.append({"site": 0, "actual_Kraus": [matrix(k) for k in actual],
                       "reference_Kraus": [matrix(k) for k in reference["kraus"]],
                       "reference_filtered_L": matrix(reference["jump"]),
                       "reference_nonzero_G": matrix(reference["G"]),
                       "reference_continuous_generator": matrix(reference["generator"])})
        actual_sweep = fk._channel(actual)
        reference_sweep = fk._channel(reference["kraus"])
        initial = np.full((2, 2), 0.5, complex)
        sigma = reference["Gibbs"]
        operations = fk.preparation_operations(1, 2, kind="tilted", delta=delta, initial="plus")
        continuous = (expm(float(delta) * sweeps * reference["generator"])
                      @ initial.reshape(-1, order="F")).reshape((d, d), order="F")
    else:
        raise ValueError("the raw tilted reference is fixed to one system")
    actual_endpoint = (np.linalg.matrix_power(actual_sweep, sweeps)
                       @ initial.reshape(-1, order="F")).reshape((d, d), order="F")
    reference_endpoint = (np.linalg.matrix_power(reference_sweep, sweeps)
                          @ initial.reshape(-1, order="F")).reshape((d, d), order="F")
    reference_r2 = (np.linalg.matrix_power(reference_sweep, 2)
                    @ initial.reshape(-1, order="F")).reshape((d, d), order="F")
    circuit = fk._circuit(n, operations).remove_final_measurements(inplace=False)
    actual_joint = DensityMatrix.from_label("1" * (n + 1)).evolve(circuit).data
    reference_joint = np.kron(np.diag([1, 0]).astype(complex), reference_r2)
    actual_r2 = actual_joint[:d, :d] + actual_joint[d:, d:]
    raw_endpoint_error = float(np.max(np.abs(actual_endpoint - reference_endpoint)))
    raw_reset_error = float(np.max(np.abs(actual_joint - reference_joint)))
    if abs(raw_endpoint_error - check["powered_endpoint_entry_error"]) > 1e-12:
        raise ArithmeticError("raw endpoint arrays disagree with scalar check")
    if abs(raw_reset_error - check["two_sweep_actual_reset_joint_entry_error"]) > 1e-12:
        raise ArithmeticError("raw R2 joint arrays disagree with scalar check")
    result = {"schema": "openquantum.finite_jump_kms_raw_matrices.v1",
              "basis": "Qiskit little-endian system bits; environment is highest wire",
              "complex_format": "each entry is [real, imaginary] binary64",
              "clipping_symmetrization_or_renormalization": False,
              "site_blocks": blocks, "initial_system_density": matrix(initial),
              "Gibbs_density": matrix(sigma), "actual_powered_endpoint": matrix(actual_endpoint),
              "reference_powered_endpoint": matrix(reference_endpoint),
              "actual_R2_joint_density": matrix(actual_joint),
              "reference_R2_joint_density": matrix(reference_joint),
              "actual_R2_reduced_system": matrix(actual_r2),
              "reference_R2_reduced_system": matrix(reference_r2),
              "raw_arrays_match_reported_endpoint_and_reset_errors": True,
              "long_gate_stream_evolved": False,
              "additional_work_after_scalar_check": {
                  "Operator_constructions": n if kind == "ising" else 1,
                  "DensityMatrix_two_sweep_evolutions": 1,
                  "reduced_channel_powers": 3,
                  "continuous_4x4_exponentials": 0 if kind == "ising" else 1,
                  "independent_Kraus_reconstructions": n if kind == "ising" else 1,
                  "independent_2x2_eigensolves": 0 if kind == "ising" else 1,
                  "correction_2x2_exponentials": 0 if kind == "ising" else 1,
                  "standardlib_fixed_spectral_factor_constructions": 0 if kind == "ising" else 2}}
    if continuous is not None:
        result["reference_continuous_endpoint"] = matrix(continuous)
    return result


def _environment() -> dict:
    if sys.version_info[:2] != (3, 12):
        raise RuntimeError("the locked Python 3.12 environment is required")
    versions = {name: importlib.metadata.version(name) for name in EXPECTED}
    if versions != EXPECTED:
        raise RuntimeError("used package versions disagree with the lock")
    if any(os.environ.get(key) != "1" for key in THREAD_KEYS):
        raise RuntimeError("all documented numeric thread limits must be 1")
    return {"python_version": platform.python_version(), "used_packages": versions,
            "python_resolved_binary_sha256": _hash(Path(sys.executable).resolve()),
            "numeric_thread_limits_requested": {key: os.environ[key] for key in THREAD_KEYS},
            "backend": "CPU", "device": platform.machine(), "random_seed": None,
            "shots_performed": False}


def _figure(path: Path) -> None:
    """Original flat drawing of the actual fixed one-sweep primitive stream."""
    operations = fk.preparation_operations(1, 1, kind="tilted", delta=Fraction(1, 1024), initial="plus")
    width, x0, gap = 1050, 100, 44
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="240" viewBox="0 0 {width} 240">',
             '<rect width="1050" height="240" fill="#fff"/>',
             '<text x="24" y="25" font-family="sans-serif" font-size="17">One complete fixed nonzero-G sweep: actual primitive operations</text>']
    for wire, y in ((0, 85), (1, 155)):
        parts.append(f'<path d="M75 {y}H1020" stroke="#333" fill="none"/>')
        parts.append(f'<text x="20" y="{y + 4}" font-family="sans-serif" font-size="13">q{wire}</text>')
    for column, op in enumerate(operations):
        x = x0 + gap * column
        if op.name == "cx":
            cy, ty = 85 + 70 * op.qubits[0], 85 + 70 * op.qubits[1]
            parts.extend((f'<path d="M{x} {cy}V{ty}" stroke="#222"/>',
                          f'<circle cx="{x}" cy="{cy}" r="4" fill="#222"/>',
                          f'<circle cx="{x}" cy="{ty}" r="9" fill="#fff" stroke="#222"/>',
                          f'<path d="M{x - 7} {ty}h14 M{x} {ty - 7}v14" stroke="#222"/>'))
        else:
            y = 85 + 70 * op.qubits[0]
            label = {"ry": "RY", "reset": "0", "measure": "M"}.get(op.name, op.name.upper())
            parts.extend((f'<rect x="{x - 15}" y="{y - 15}" width="30" height="30" fill="#eef3ff" stroke="#334d79"/>',
                          f'<text x="{x}" y="{y + 4}" text-anchor="middle" font-family="sans-serif" font-size="11">{label}</text>'))
    parts.append('<text x="24" y="215" font-family="sans-serif" font-size="12">RY parameters and repeated sweeps are retained in the exact exported source; M is the system Z readout.</text></svg>')
    path.write_text("\n".join(parts) + "\n", encoding="utf8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--source-only", action="store_true")
    parser.add_argument("--n", type=int, default=12)
    parser.add_argument("--kind", choices=("ising", "tilted"), default="ising")
    parser.add_argument("--sweeps", type=int, default=2)
    parser.add_argument("--max-seconds", type=int, default=150)
    parser.add_argument("--require-head-source", action="store_true")
    parser.add_argument("--expected-source-commit")
    args = parser.parse_args()
    if not 1 <= args.max_seconds <= 150:
        parser.error("max-seconds must lie in [1,150]")
    if args.expected_source_commit is not None and (len(args.expected_source_commit) != 40
            or any(character not in "0123456789abcdef" for character in args.expected_source_commit)):
        parser.error("expected-source-commit must be a full lower-case Git SHA1")
    if args.require_head_source and args.expected_source_commit is None:
        parser.error("require-head-source needs the exact expected-source-commit")
    started = time.monotonic()
    environment = _environment()
    module_path = Path(fk.__file__).resolve()
    closure = {"finite_jump_kms.py": module_path,
               "generate_finite_jump_kms.py": Path(__file__).resolve(),
               "requirements-lock.txt": (Path(__file__).parent if ADJACENT else ROOT) / "requirements-lock.txt",
               "LICENSE.txt": Path(__file__).parent / "LICENSE.txt" if ADJACENT else ROOT / "LICENSE"}
    test_path = Path(__file__).parent / "test_finite_jump_kms.py" if ADJACENT else ROOT / "tests/test_finite_jump_kms.py"
    if test_path.is_file():
        closure["test_finite_jump_kms.py"] = test_path
    source_preflight = _source_truth(closure, require_head=args.require_head_source,
                                    expected_commit=args.expected_source_commit)
    args.output_dir.mkdir(parents=False, exist_ok=False)
    source = args.output_dir / "source"
    source.mkdir()
    for name, path in closure.items():
        shutil.copyfile(path, source / name)
    results = {"method": "Ding-Li-Lin finite-filter KMS bounded spectral-access specializations",
               "beta_definition": fk.BETA_DEFINITION, "environment": environment,
               "source_base_commit": source_preflight["source_commit"],
               "source_preflight": source_preflight,
               "require_head_source": args.require_head_source,
               "expected_source_commit": args.expected_source_commit,
               "source_sha256": {name: _hash(source / name) for name in closure}, "cases": [],
               "general_noncommuting_H_completed": False, "uniform_efficient_mixing_claimed": False,
               "physical_or_advantage_result": False}

    def deadline() -> None:
        if time.monotonic() - started > args.max_seconds:
            raise TimeoutError("bounded generation/check deadline exceeded; partial files are preserved")

    if args.source_only:
        model = fk.default_ising(args.n) if args.kind == "ising" else args.n
        delta = Fraction(1, 4) if args.kind == "ising" else Fraction(1, 16)
        initial = "zero" if args.kind == "ising" else "plus"
        record = fk.write_streamed_preparation(args.output_dir / "generation-only.qasm.gz", model, args.sweeps,
                                              kind=args.kind, delta=delta, initial=initial)
        results["cases"].append({"kind": args.kind, "n": args.n, "sweeps": args.sweeps,
                                 "parameters": _parameters(args.kind, args.n, args.sweeps, delta, initial),
                                 "generation": record, "scientific_checks": "unperformed"})
    else:
        for n in (1, 2, 3):
            deadline()
            model = fk.default_ising(n)
            contract = fk.exact_population_contract(model)
            record = fk.write_streamed_preparation(args.output_dir / f"ising-n{n}.qasm.gz", model, contract["sweeps"],
                                                  repetitions=contract["repetitions"])
            check = fk.check_ising(model, contract["sweeps"])
            results["cases"].append({"kind": "ising", "n": n, "fields_quarter_units": model.fields,
                                     "bonds_quarter_units": model.bonds, "delta": fk.rational_record(Fraction(1, 4)),
                                     "parameters": _parameters("ising", n, contract["sweeps"], Fraction(1, 4), "zero"),
                                     "contract": contract, "generation": record, "check": check,
                                     "raw_matrices": _raw_matrices("ising", n, contract["sweeps"], Fraction(1, 4), check)})
        deadline()
        contract = fk.tilted_ideal_contract()
        record = fk.write_streamed_preparation(args.output_dir / "tilted-n1-full.qasm.gz", 1, contract["sweeps"],
                                              kind="tilted", delta=Fraction(1, 1024), initial="plus",
                                              repetitions=contract["repetitions"])
        check = fk.check_tilted(contract["sweeps"], Fraction(1, 1024))
        results["cases"].append({"kind": "tilted", "n": 1,
                                 "parameters": _parameters("tilted", 1, contract["sweeps"], Fraction(1, 1024), "plus"),
                                 "contract": contract, "generation": record, "check": check,
                                 "raw_matrices": _raw_matrices("tilted", 1, contract["sweeps"], Fraction(1, 1024), check)})
        for kind in ("ising", "tilted"):
            deadline()
            model = fk.default_ising(12) if kind == "ising" else 12
            record = fk.write_streamed_preparation(args.output_dir / f"{kind}-n12-source-only.qasm.gz", model, 2,
                                                  kind=kind, initial="zero" if kind == "ising" else "plus")
            results["cases"].append({"kind": kind, "n": 12, "sweeps": 2, "generation": record,
                                     "parameters": _parameters(kind, 12, 2, Fraction(1, 4), "zero" if kind == "ising" else "plus"),
                                     "scientific_checks": "unperformed"})
        _figure(args.output_dir / "one-sweep-circuit.svg")
    deadline()
    source_postflight = _source_truth(closure, require_head=args.require_head_source,
                                     expected_commit=args.expected_source_commit)
    same_source = source_preflight == source_postflight and all(
        _hash(source / name) == _hash(path) for name, path in closure.items())
    if args.require_head_source and not same_source:
        raise RuntimeError("source HEAD/blobs/snapshots changed during the pinned producer")
    results["source_postflight"] = source_postflight
    results["source_head_and_selected_bytes_unchanged"] = same_source
    results["source_revision_kind"] = ("exact canonical committed source matched pinned HEAD before/after"
        if args.require_head_source else "selected source/snapshot facts recorded; no whole-worktree assertion")
    results["generation_wall_seconds"] = time.monotonic() - started
    results["maximum_seconds"] = args.max_seconds
    _write(args.output_dir / "results.json", results)
    (args.output_dir / "README.md").write_text(
        "# Finite-filter KMS bounded evidence\n\n"
        "Original explicit primitive circuits and independent small references.\n"
        "Gzip members contain the full emitted QASM, not symbolic loops.\n"
        "The long tilted stream is emitted; only its one-step channel powers and\n"
        "two-step reset circuit are simulated. Exact logical-model bounds exclude\n"
        "numeric angle certification, synthesis and physical faults.\n"
        "Full small actual/reference Kraus, powered endpoints and R2 joint states\n"
        "are retained as raw complex matrices. Their extra reconstruction work\n"
        "is separately counted; no clipping or renormalization is performed.\n"
        "The n12 records are generation only. No shots or physical estimates ran.\n",
        encoding="utf8")
    (args.output_dir / "UPSTREAM-LICENSES.md").write_text(
        "# Original sources and pinned dependencies\n\n"
        "The project module, CLI and original circuit drawing are MIT licensed.\n"
        "No paper figures or author code are copied. Method reference: Ding, Li\n"
        "and Lin, Communications in Mathematical Physics 406,67 (2025),\n"
        "DOI 10.1007/s00220-025-05235-3; arXiv 2404.05998v4, Eqs.2.33,3.2--3.4.\n\n"
        "Used locked packages: Qiskit 2.6.2, Apache-2.0, existing cited source\n"
        "commit 0c26a5a158c4d62b2b303a8c2f3c6eb2b14653b4; SciPy 1.18.1,\n"
        "BSD-3-Clause, existing cited source commit\n"
        "e4e854eaa8f18d807cd3496028e257e36caa93cc; NumPy 2.5.4, BSD-3-Clause.\n"
        "NumPy's installed version is recorded; no new Git-revision or transitive\n"
        "native-package origin certificate is asserted. Exact dependency lock\n"
        "and source snapshots accompany this packet. Existing bibliography keys\n"
        "are frontier_thermal_kms_2025, sim_qiskit_262 and sim_scipy_1181.\n",
        encoding="utf8")
    members = sorted(path for path in args.output_dir.rglob("*") if path.is_file())
    if sum(path.stat().st_size for path in members) > 16 * 1024 * 1024:
        raise ValueError("closed compressed artifact payload exceeded 16 MiB")
    manifest = {"schema": "openquantum.finite_jump_kms_artifacts.v1",
                "files": {str(path.relative_to(args.output_dir)): {"bytes": path.stat().st_size, "sha256": _hash(path)}
                          for path in members}, "self_excluded": "manifest.json"}
    _write(args.output_dir / "manifest.json", manifest)
    print(json.dumps({"cases": len(results["cases"]), "wall_seconds": results["generation_wall_seconds"],
                      "manifest_sha256": _hash(args.output_dir / "manifest.json"),
                      "scientific_checks": "unperformed" if args.source_only else "bounded independent checks passed",
                      "physical_resources": "uncomputed", "shots_performed": False}, sort_keys=True))


if __name__ == "__main__":
    main()
