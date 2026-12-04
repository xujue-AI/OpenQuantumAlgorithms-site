#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Check frozen windowed-QPE body reports without a quantum SDK or native call.

External manifest and archive digests are mandatory. Independently frozen native-report,
body-QASM and authoring-source digests prevent a freshly rewritten manifest
from conferring execution evidence. Checks verify a retained conditional model,
not physical correctness, synthesis accuracy or complete algorithm confidence.
"""
from __future__ import annotations

import argparse
from collections import Counter
from fractions import Fraction
import hashlib
import io
import json
import math
from pathlib import Path, PurePosixPath
import re
import stat
import time
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = "openquantum.windowed_qpe_physical_body_saved.v1"
WINDOWS = ("uniform", "sine", "kaiser")
REPORT_SHA = {
    "uniform": "9b11c8d77618964ef6a7ba9e860c9c5ff417d325449bca9b1e670a640465d533",
    "sine": "0ae3662f739e887fb596d1e357f081fba05d7611bbe4a3784eb1a22e05054be4",
    "kaiser": "e51a2ee6bf1543d4486812bde30555790f6e2a63f34899544da85df0acedf8fb",
}
BODY_SHA = {
    "uniform": "fc2187c080eab7a24075c9af39d58007bbcbf01f39932ca0cfb4f51dc13d49eb",
    "sine": "f3c75574072f3a0156c166152e22a2e9c0ccf4cea584646d28d45b60bb2dbc57",
    "kaiser": "af54ad3c14f2e726471cd3605b9cf7076fc50407a92378ffe1c48939738da0d8",
}
SOURCE_SHA = {
    "src/openquantum/windowed_qpe.py": "6f90af35031587d2b022b76fe26a9326211901bcc7d44ad4c67989a1d72a6afa",
    "src/openquantum/qft_qpe.py": "6a991e019ef166c8b023fa4e4701749e912f921c96e845bee085040ea57a40ab",
    "src/openquantum/resource_estimation.py": "1e5342f83432e4db1b1593e31fd793b462ec7a577ee5835c79bdaa5f74c37c8b",
    "scripts/generate_windowed_qpe.py": "eda6702bb92152e0763b78df66baf38d23821d9e31200a50d8e41e6c1fd44bea",
}
LOCK_SHA = "6a74e5959e5b64c95e820aad7032b4240747cb92541878ea72c9cc55b86a3088"
EXCLUSIONS = [
    "physical initial encoding/reset faults and time",
    "complete classical median/controller latency and fault budget",
    "gate-level routed/idle/factory interface certification",
    "concrete phase-preserving synthesis certificate and hardware phase-confidence theorem",
]
CODE = tuple(SOURCE_SHA) + (
    "src/openquantum/__init__.py", "src/openquantum/grover.py",
    "scripts/verify_windowed_qpe_physical_body_saved.py",
    "tests/test_windowed_qpe.py", "tests/test_windowed_qpe_generator.py",
    "tests/test_windowed_qpe_physical_body_saved.py", "requirements-lock.txt", "LICENSE",
)
FILES = {"README.md", "summary.md", "run-summary.json", "study.json", "references.bib"}
FILES |= {"code/" + name for name in CODE}
FILES |= {f"{window}-{suffix}" for window in WINDOWS for suffix in (
    "body-physical.json", "body-for-static-qdk.qasm", "primitive.qasm", "source.qasm", "logical.json")}
ALL_FILES = FILES | {"manifest.json", "download.zip"}
MAX_BYTES = 8 * 1024 * 1024
SHA = re.compile(r"[0-9a-f]{64}\Z")


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _json(raw):
    def pairs(items):
        result = {}
        for key, value in items:
            _require(key not in result, "Duplicate JSON key")
            result[key] = value
        return result
    def reject(value):
        raise ValueError("Nonfinite JSON constant: " + value)
    return json.loads(raw, object_pairs_hook=pairs, parse_constant=reject)


def _digest(raw):
    return hashlib.sha256(raw).hexdigest()


def _name(name):
    _require(type(name) is str and name and "\\" not in name, "Invalid packet member name")
    path = PurePosixPath(name)
    _require(not path.is_absolute() and str(path) == name
             and all(part not in {".", "..", ""} for part in path.parts), "Unsafe packet member path")
    return path


def _read(root, name, check):
    path = root / _name(name)
    for candidate in (path, *path.parents):
        if candidate == root.parent:
            break
        _require(not candidate.is_symlink(), "Symlink in packet member path")
    check()
    before = path.stat()
    _require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and before.st_size <= MAX_BYTES,
             "Member is not a bounded single-link regular file")
    with path.open("rb") as handle:
        raw = handle.read(MAX_BYTES + 1)
    after = path.stat()
    _require((before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns)
             == (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns), "Member changed during read")
    _require(len(raw) == before.st_size <= MAX_BYTES, "Member byte cap exceeded")
    return raw


def _qasm(raw, *, resets):
    lines = raw.decode("ascii").splitlines()
    _require(lines[:4] == ["OPENQASM 3.0;", 'include "stdgates.inc";', "bit[6] c;", "qubit[7] q;"],
             "Unexpected primitive QASM header")
    body = lines[4:]
    _require(body[-6:] == [f"c[{i}] = measure q[{i}];" for i in range(6)], "Phase readout map changed")
    counts, reset_wires, seen = Counter(), set(), set()
    for line in body[:-6]:
        reset = re.fullmatch(r"reset q\[([0-6])\];", line)
        if reset:
            wire = int(reset.group(1))
            _require(resets and wire not in seen and wire not in reset_wires, "Reset was omitted, duplicated or moved after wire use")
            reset_wires.add(wire)
            counts["reset"] += 1
            continue
        match = re.fullmatch(r"(h|x|ry|rz|cx)(?:\(([0-9e.+*/pi -]+)\))? q\[([0-6])\](?:, q\[([0-6])\])?;", line)
        _require(match is not None, "Unexpected primitive QASM statement")
        gate, angle, first, second = match.groups()
        _require((angle is not None) == (gate in {"ry", "rz"})
                 and (second is not None) == (gate == "cx"), "Primitive QASM arity changed")
        wires = {int(first)} if second is None else {int(first), int(second)}
        _require(gate != "cx" or len(wires) == 2, "Degenerate CX")
        _require(not resets or wires <= reset_wires, "Wire used before its initial reset")
        seen |= wires
        counts[gate] += 1
    _require(reset_wires == (set(range(7)) if resets else set()), "Initial reset accounting changed")
    counts["measure"] = 6
    return dict(counts)


def _finite(value, *, positive=False):
    return type(value) in (int, float) and math.isfinite(value) and (value > 0 if positive else value >= 0)


def _close(actual, expected, label):
    _require(_finite(actual) and math.isclose(actual, expected, rel_tol=2e-14, abs_tol=1e-15),
             "Saved model arithmetic differs: " + label)


def _median_tail(trials, failure):
    return sum((Fraction(math.comb(trials, k)) * failure ** k * (1 - failure) ** (trials - k)
                for k in range((trials + 1) // 2, trials + 1)), Fraction())


def _report(window, data):
    raw = data[f"{window}-body-physical.json"]
    _require(_digest(raw) == REPORT_SHA[window], "Frozen native report pin differs")
    report = _json(raw)
    body = data[f"{window}-body-for-static-qdk.qasm"]
    complete = data[f"{window}-primitive.qasm"]
    _require(_digest(body) == BODY_SHA[window] == report["qasm_sha256"]
             and report["qasm3"].encode() == body, "Frozen body QASM differs")
    filtered = b"\n".join(line for line in complete.split(b"\n") if not line.startswith(b"reset q["))
    _require(filtered == body, "Body differs from complete trial after exactly the initial resets")
    body_counts, full_counts = _qasm(body, resets=False), _qasm(complete, resets=True)
    _require(report["source_gate_counts"] == body_counts == report["decomposed_gate_counts"], "Body gate ledger differs")
    logical = _json(data[f"{window}-logical.json"])
    expected_ops = 425 if window == "uniform" else 544
    _require(sum(full_counts.values()) == expected_ops and sum(body_counts.values()) == expected_ops - 7,
             "Complete/body operation accounting differs")
    _require(logical["primitive_operations_per_trial"] == expected_ops and logical["fixed_phase_example"] == .3,
             "Logical task differs")
    _require(report["status"] == "computed_conditional_model"
             and report["resource_estimate_kind"] == "conditional_mean_fit_resource_projection"
             and report["scope"] == "computed conditional logical-zero-entry body projection, not the full reset/controller instrument",
             "Body-only model scope changed")
    _require(report["qdk_version"] == "1.34.0" and report["qiskit_version"] == "2.6.2"
             and report["audited_source_commit"] == "81de0d2e5347e1e9f10e05066320fffdb3b7058c",
             "Estimator identity differs")
    _require(report["physical_profile"] == {"gate_time_ns": 100, "measurement_time_ns": 500,
             "name": "illustrative-p-1e-4", "physical_error_rate": .0001}, "Physical profile changed")
    _require(report["additional_exclusions"] == EXCLUSIONS
             and report["complete_trial_initial_resets_excluded_from_native_projection"] == 7,
             "Body exclusions changed")
    trials = {"uniform": 5, "sine": 7, "kaiser": 111}[window]
    contract = report["window_output_contract"]
    _require(contract["window"] == window and contract["phase_bits"] == 6 and contract["target_qubits"] == 1
             and contract["radius_bins"] == 16 and contract["radius_exact"] == "1/4"
             and contract["odd_fresh_trials"] == trials
             and contract["beta"] == (4.0 if window == "kaiser" else None), "Window task changed")
    _require(logical["primitive_gate_counts"] == full_counts and logical["contract"] == contract
             and logical["all_trials_primitive_operations"] == trials * expected_ops
             and logical["all_trials_resets"] == 7 * trials
             and logical["all_trials_phase_readouts"] == 6 * trials
             and logical["all_trials_target_preparations"] == trials
             and logical["all_trials_source_base_calls"] == 63 * trials,
             "Complete logical workload changed")
    constant = {"uniform": Fraction(1), "sine": Fraction(2), "kaiser": Fraction(98, 9)}[window]
    bad = constant / 30 + Fraction(1, 10000)
    _require(contract["peak_amplitude_constant_exact"] == str(constant)
             and contract["ideal_single_failure_upper_exact"] == str(constant / 30)
             and contract["per_trial_failure_upper_exact"] == str(bad), "Window tail allocation changed")
    selected = next(r for r in range(1, 502, 2) if _median_tail(r, bad) <= Fraction(49, 30000))
    _require(selected == trials, "Smallest exact median allocation changed")
    _close(contract["median_failure_upper"], float(_median_tail(trials, bad)), "exact median tail")
    _require(contract["statistical_failure_allowance"] == 49 / 30000
             and contract["physical_failure_allowance"] == 1 / 600
             and contract["total_failure_target"] == 1 / 300
             and contract["window_numeric_tv_allowance"] == 1e-5
             and contract["synthesis_output_tv_allowance"] == 9e-5, "Conditional output allocation changed")
    _require(report["budget"] == {"executions": trials, "physical_failure_probability": 1 / 600,
             "synthesis_model_error_per_execution": 9e-5}, "Repeated-output budget changed")
    for container, key in ((contract, "actual_synthesis_certificate"), (contract, "hardware_confidence_certified"),
                           (report["synthesis"], "actual_synthesis_sequence_generated"),
                           (report["synthesis"], "instance_approximation_certificate_verified")):
        _require(container.get(key) is False, "Saved projection acquired an unsupported certificate")
    rotations = 219 if window == "uniform" else 282
    _require(report["canonical_gate_counts"] == {"MEAS_Z": 6, "RZ": rotations, "T": 15}, "Canonical trace ledger changed")
    synthesis = report["synthesis"]
    _require(synthesis["num_arbitrary_rotations"] == rotations and synthesis["fixed_num_ts_per_rotation"] == 17,
             "Mean-fit rotation model changed")
    _close(synthesis["model_error_per_rotation"], 2 ** ((4.86 - 17) / .53), "rotation mean fit")
    _close(synthesis["model_error_per_execution"], rotations * synthesis["model_error_per_rotation"], "whole body mean fit")
    points = report["pareto_points"]
    _require(len(points) == (3 if window == "kaiser" else 4), "Saved Pareto membership changed")
    for point in points:
        distance = point["data_code_distance"]
        _require(type(distance) is int and distance > 0 and distance % 2 == 1, "Invalid code distance")
        properties = point["model_properties"]
        _require(properties["ALGORITHM_COMPUTE_QUBITS"] == 7 and properties["LOGICAL_COMPUTE_QUBITS"] == 23,
                 "Algorithm/PSSPC workspace conflated")
        _require(point["peak_physical_qubits"] == properties["PHYSICAL_COMPUTE_QUBITS"] + properties["PHYSICAL_FACTORY_QUBITS"],
                 "Factory/data physical space changed")
        _require(_finite(point["runtime_per_execution_ns"], positive=True), "Invalid model runtime")
        _close(point["serial_runtime_all_executions_ns"], trials * point["runtime_per_execution_ns"], "serial repetitions")
        _close(point["physical_failure_union_bound_all_executions"], trials * point["physical_failure_model_per_execution"], "fault union")
        _close(point["qdk_combined_error_score_per_execution"], point["physical_failure_model_per_execution"]
               + point["synthesis_model_error_per_execution"], "QDK combined score")
        _require(point["physical_failure_union_bound_all_executions"] <= 1 / 600
                 and point["synthesis_model_error_per_execution"] <= 9e-5, "Conditional model budget exceeded")
    return {"window": window, "fresh_trials": trials, "full_operations_per_trial": expected_ops,
            "body_operations_per_trial": expected_ops - 7, "omitted_initial_resets_all_trials": 7 * trials,
            "saved_pareto_points": len(points)}


def verify_saved_bundle(bundle: Path, expected_manifest_sha256: str, expected_archive_sha256: str,
                        *, max_seconds: int = 15):
    _require(type(expected_manifest_sha256) is str and SHA.fullmatch(expected_manifest_sha256), "An external manifest SHA256 is required")
    _require(type(expected_archive_sha256) is str and SHA.fullmatch(expected_archive_sha256), "An external archive SHA256 is required")
    _require(type(max_seconds) is int and 1 <= max_seconds <= 60, "Verifier deadline must be 1..60 seconds")
    started = time.monotonic()
    def check():
        _require(time.monotonic() - started < max_seconds, "Saved verifier deadline exceeded")
    bundle = Path(bundle).absolute()
    _require(bundle.is_dir() and not bundle.is_symlink(), "Packet root must be an ordinary directory")
    found = set()
    allowed_dirs = {str(parent) for name in ALL_FILES for parent in PurePosixPath(name).parents if str(parent) != "."}
    for path in bundle.rglob("*"):
        check()
        _require(not path.is_symlink(), "Packet contains a symlink")
        name = path.relative_to(bundle).as_posix()
        if path.is_dir():
            _require(name in allowed_dirs, "Unexpected packet directory")
        else:
            found.add(name)
    _require(found == ALL_FILES, "Packet membership is not closed")
    manifest_raw = _read(bundle, "manifest.json", check)
    _require(_digest(manifest_raw) == expected_manifest_sha256, "External manifest pin differs")
    manifest = _json(manifest_raw)
    _require(manifest.get("schema") == SCHEMA and manifest.get("scope") == "saved_conditional_body_projection"
             and set(manifest.get("files", {})) == FILES, "Unexpected packet schema or file map")
    data = {}
    for name, pin in manifest["files"].items():
        _require(type(pin) is dict and set(pin) == {"bytes", "sha256"} and type(pin["bytes"]) is int
                 and 0 <= pin["bytes"] <= MAX_BYTES and type(pin["sha256"]) is str and SHA.fullmatch(pin["sha256"]),
                 "Malformed payload pin")
        raw = _read(bundle, name, check)
        _require(len(raw) == pin["bytes"] and _digest(raw) == pin["sha256"], "Payload pin differs: " + name)
        data[name] = raw
    _require(sum(map(len, data.values())) <= MAX_BYTES, "Expanded payload exceeds byte cap")
    for name, digest in SOURCE_SHA.items():
        _require(_digest(data["code/" + name]) == digest, "Frozen authoring source differs")
    _require(_digest(data["code/requirements-lock.txt"]) == LOCK_SHA, "Frozen authoring environment differs")
    study = _json(data["study.json"])
    _require(study["phase"] == .3 and study["predeclared_windows"] == list(WINDOWS)
             and study["native_body_projection_requested"] is True, "Saved study task differs")
    provenance = study["source_provenance"]
    _require(provenance["source_sha256"] == SOURCE_SHA and provenance["requirements_lock_sha256"] == LOCK_SHA
             and provenance["hardware_execution"] is False, "Authoring provenance changed")
    cases = [_report(window, data) for window in WINDOWS]
    run = _json(data["run-summary.json"])
    _require(run["schema"] == SCHEMA and run["status"] == "passed" and run["exit_code"] == 0
             and run["both_eofs"] is True and run["source_pins_match_postflight"] is True
             and run["observed_descendants_remaining"] == [] and run["native_body_queries"] == 3
             and run["hardware_executed"] is False and run["hard_resource_certificate"] is False,
             "Retained invocation outcome changed")
    _require(_finite(run["elapsed_seconds"], positive=True) and run["elapsed_seconds"] < 180
             and type(run["sampled_peak_tree_rss_bytes"]) is int
             and 0 < run["sampled_peak_tree_rss_bytes"] < 4 * 1024 ** 3, "Retained sampled job bounds changed")
    for key in ("complete_reset_instrument_priced", "concrete_synthesis_certificate", "hardware_phase_confidence_certified"):
        _require(run[key] is False, "Saved job acquired an unsupported completeness claim")
    archive_raw = _read(bundle, "download.zip", check)
    _require(_digest(archive_raw) == expected_archive_sha256, "External archive pin differs")
    with zipfile.ZipFile(io.BytesIO(archive_raw)) as archive:
        members = archive.infolist()
        names = [member.filename for member in members]
        _require(len(names) == len(set(names)) and set(names) == FILES | {"manifest.json"}, "Archive membership differs")
        _require(sum(member.file_size for member in members) <= MAX_BYTES, "Expanded archive exceeds byte cap")
        for member in members:
            _name(member.filename)
            _require(not member.is_dir() and not stat.S_ISLNK(member.external_attr >> 16), "Unsafe archive member")
            expected = manifest_raw if member.filename == "manifest.json" else data[member.filename]
            _require(archive.read(member) == expected, "Archive/payload bytes differ")
            check()
    return {"status": "passed_saved_windowed_qpe_body_checks", "manifest_sha256": expected_manifest_sha256,
            "download_sha256": _digest(archive_raw), "payload_files": len(FILES), "cases": cases,
            "native_estimation_queries_replayed": 0, "quantum_sdk_imported": False,
            "complete_reset_instrument_priced": False, "hardware_phase_confidence_certified": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle", type=Path, default=ROOT / "assets/generated/windowed-qpe-physical-body")
    parser.add_argument("--manifest-sha256", required=True)
    parser.add_argument("--archive-sha256", required=True)
    parser.add_argument("--max-seconds", type=int, default=15)
    args = parser.parse_args()
    print(json.dumps(verify_saved_bundle(args.bundle, args.manifest_sha256, args.archive_sha256,
                                       max_seconds=args.max_seconds),
                     sort_keys=True, allow_nan=False), flush=True)


if __name__ == "__main__":
    main()
