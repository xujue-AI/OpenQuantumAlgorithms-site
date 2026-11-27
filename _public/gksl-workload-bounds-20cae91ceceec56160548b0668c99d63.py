#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Authenticate saved ideal GKSL workloads; stdlib only, no scientific replay."""
from __future__ import annotations

import argparse
import ast
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import re

MAX_BYTES = 20*1024*1024
MAX_OPERATIONS = 100000
SOURCE_PATHS = {
    "gksl_workload_bounds.py": "src/openquantum/simulation/gksl_workload_bounds.py",
    "gksl_collision.py": "src/openquantum/simulation/gksl_collision.py",
    "thermal_phase_export.py": "src/openquantum/simulation/thermal_phase_export.py",
    "generate_gksl_workload_bounds.py": "scripts/generate_gksl_workload_bounds.py",
    "test_gksl_workload_bounds.py": "tests/test_gksl_workload_bounds.py",
    "verify_gksl_workload_bounds_saved.py": "scripts/verify_gksl_workload_bounds_saved.py",
}
OPERATIONS = {"h", "x", "s", "sdg", "ry", "rz", "cx", "reset", "measure"}


def _require(predicate: bool, message: str) -> None:
    if not predicate:
        raise ValueError(message)


def _sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def _bounded_read(path: Path, expected: int, maximum: int) -> bytes:
    _require(type(expected) is int and 0 <= expected <= maximum
             and path.is_file() and not path.is_symlink() and path.stat().st_size == expected,
             "regular pre-read size must match bounded pin")
    with path.open("rb") as stream:
        raw = stream.read(expected+1)
    _require(len(raw) == expected and path.stat().st_size == expected,
             "bounded payload changed during read")
    return raw


def _json(raw: bytes) -> object:
    def closed_pairs(pairs):
        value = {}
        for key, item in pairs:
            _require(key not in value, "duplicate JSON member rejected")
            value[key] = item
        return value
    def reject_constant(value):
        raise ValueError("nonfinite JSON constant rejected")
    def finite_float(text):
        value = float(text)
        _require(math.isfinite(value), "nonfinite JSON number rejected")
        return value
    return json.loads(raw, object_pairs_hook=closed_pairs, parse_constant=reject_constant,
                      parse_float=finite_float)


def _integer(value: object, expected: int, message: str) -> None:
    _require(type(value) is int and value == expected, message)


def _r(value: dict) -> Fraction:
    _require(isinstance(value, dict) and set(value) == {"numerator_hex", "denominator_hex"}, "closed fraction record required")
    n, d = value["numerator_hex"], value["denominator_hex"]
    _require(isinstance(n, str) and isinstance(d, str) and max(len(n), len(d)) <= 4100, "fraction text cap exceeded")
    _require(re.fullmatch(r"-?0x[0-9a-f]+", n) is not None
             and re.fullmatch(r"0x[0-9a-f]+", d) is not None, "canonical hexadecimal fraction required")
    numerator, denominator = int(n, 16), int(d, 16)
    _require(denominator > 0 and max(abs(numerator).bit_length(), denominator.bit_length()) <= 16384,
             "bounded positive-denominator fraction required")
    result = Fraction(numerator, denominator)
    _require(n == hex(result.numerator) and d == hex(result.denominator), "reduced canonical fraction required")
    return result


def _ceil(value: Fraction) -> int:
    return -(-value.numerator//value.denominator)


def _sqrtceil(value: Fraction) -> int:
    root = math.isqrt(value.numerator//value.denominator)
    return root if root*root*value.denominator >= value.numerator else root+1


def _angle(text: str) -> float:
    """Validate a bounded real literal expression; no general QASM import."""
    _require(len(text) <= 128, "bounded angle expression required")
    def visit(node):
        if isinstance(node, ast.Constant) and type(node.value) in (float, int):
            value = float(node.value)
        elif isinstance(node, ast.Name) and node.id in ("pi", "tau"):
            value = getattr(math, node.id)
        elif isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            value = visit(node.operand)*(1 if isinstance(node.op, ast.UAdd) else -1)
        elif isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult, ast.Div)):
            left, right = visit(node.left), visit(node.right)
            if isinstance(node.op, ast.Add): value = left+right
            elif isinstance(node.op, ast.Sub): value = left-right
            elif isinstance(node.op, ast.Mult): value = left*right
            else: value = left/right
        else:
            raise ValueError("unsupported flat QASM angle expression")
        _require(math.isfinite(value), "finite flat QASM angle required")
        return value
    try:
        return visit(ast.parse(text, mode="eval").body)
    except (SyntaxError, OverflowError, ZeroDivisionError, RecursionError) as error:
        raise ValueError("invalid flat QASM angle expression") from error


def _flat_qasm(text: str) -> dict:
    lines = [line.partition("//")[0].strip() for line in text.splitlines()]
    lines = [line for line in lines if line]
    _require(lines[:2] == ["OPENQASM 3.0;", 'include "stdgates.inc";'], "closed flat QASM header required")
    widths, phases, counts, operations, angles, measured = {}, [], {}, [], [], []
    started = False
    for line in lines[2:]:
        declaration = re.fullmatch(r"(bit|qubit)\[([0-9]+)\] ([cq]);", line)
        if declaration:
            kind, width_text, register = declaration.groups()
            _require(not started and (kind, register) in (("bit", "c"), ("qubit", "q"))
                     and register not in widths and len(width_text) <= 2, "closed register declaration required")
            width = int(width_text)
            _require(1 <= width <= (12 if register == "c" else 14), "bounded register width required")
            widths[register] = width
            continue
        phase = re.fullmatch(r"gphase\((.+)\)[ \t]*;", line)
        if phase:
            _require(not started and not phases and _angle(phase.group(1)) == 0,
                     "only one explicit zero program phase is supported")
            phases.append(0.0)
            continue
        _require(set(widths) == {"c", "q"}, "registers must precede primitive operations")
        started = True
        _require(len(operations) < MAX_OPERATIONS, "flat QASM operation limit exceeded")
        single = re.fullmatch(r"(h|x|s|sdg|reset) q\[([0-9]+)\];", line)
        rotation = re.fullmatch(r"(ry|rz)\((.+)\) q\[([0-9]+)\];", line)
        controlled = re.fullmatch(r"cx q\[([0-9]+)\], q\[([0-9]+)\];", line)
        readout = re.fullmatch(r"c\[([0-9]+)\] = measure q\[([0-9]+)\];", line)
        if single:
            name, wire = single.groups(); wires = (int(wire),)
        elif rotation:
            name, angle, wire = rotation.groups(); wires = (int(wire),)
            angles.append((len(operations), name, _angle(angle).hex()))
        elif controlled:
            name, wires = "cx", tuple(int(wire) for wire in controlled.groups())
            _require(wires[0] != wires[1], "aliased primitive operands rejected")
        elif readout:
            classical, wire = (int(value) for value in readout.groups())
            name, wires = "measure", (wire,)
            _require(classical == wire and classical < widths["c"] and wire not in measured,
                     "one same-index system Z readout required")
            measured.append(wire)
        else:
            raise ValueError("unsupported statement outside closed flat QASM grammar")
        _require(all(0 <= wire < widths["q"] for wire in wires), "primitive qubit index out of range")
        _require(name == "measure" or not measured, "readout must be the terminal primitive block")
        counts[name] = counts.get(name, 0)+1
        operations.append((name, wires))
    _require(set(widths) == {"c", "q"} and sorted(measured) == list(range(widths["c"])),
             "complete system readout required")
    depth_by_wire = [0]*widths["q"]
    for name, wires in operations:
        depth = 1+max(depth_by_wire[wire] for wire in wires)
        for wire in wires: depth_by_wire[wire] = depth
    return {"counts": dict(sorted(counts.items())), "qubits": widths["q"], "bits": widths["c"],
            "phases": phases, "operations": operations, "angles": angles, "depth": max(depth_by_wire)}


def _counts(text: str) -> dict:
    return _flat_qasm(text)["counts"]


def _count_record(value: object) -> None:
    _require(isinstance(value, dict) and set(value) <= OPERATIONS
             and all(type(count) is int and count > 0 for count in value.values()), "strict primitive integer count record required")


def verify_saved(bundle: Path, manifest_sha256: str, source_root: Path | None = None) -> dict:
    _require(re.fullmatch(r"[0-9a-f]{64}", manifest_sha256) is not None, "trusted exact manifest digest required")
    _require(bundle.is_dir() and not bundle.is_symlink(), "regular bundle directory required")
    manifest_path = bundle/"manifest.json"
    _require(manifest_path.is_file() and not manifest_path.is_symlink() and manifest_path.stat().st_size <= 1024*1024, "bounded manifest required")
    manifest_bytes = _bounded_read(manifest_path, manifest_path.stat().st_size, 1024*1024)
    _require(_sha(manifest_bytes) == manifest_sha256, "manifest pin mismatch before payload parsing")
    manifest = _json(manifest_bytes)
    _require(isinstance(manifest, dict) and set(manifest) == {"schema", "payload_bytes", "files"}, "closed manifest required")
    _require(manifest.get("schema") == "openquantum.gksl_bound_manifest.v1", "wrong manifest schema")
    pins = manifest["files"]
    _require(isinstance(pins, dict) and 1 <= len(pins) <= 64, "bounded payload inventory required")
    entries = []
    for path in bundle.rglob("*"):
        _require(len(entries) < len(pins)+2, "extra inventory entry exceeds closed bundle")
        _require(not path.is_symlink() and (path.is_file() or path.is_dir()), "nonregular inventory rejected")
        entries.append(path)
    actual = {str(p.relative_to(bundle)) for p in entries if p.is_file()}
    _require(actual == set(pins)|{"manifest.json"}, "extra or missing payload")
    _require({str(p.relative_to(bundle)) for p in entries if p.is_dir()} == {"sources"}, "closed directory inventory required")
    payload, total = {}, 0
    for name, pin in pins.items():
        _require(isinstance(name, str) and isinstance(pin, dict) and set(pin) == {"bytes", "sha256"}
                 and re.fullmatch(r"[0-9a-f]{64}", pin.get("sha256", "")) is not None, "closed payload pin required")
        relative = Path(name)
        _require(not relative.is_absolute() and ".." not in relative.parts, "unsafe payload path")
        path = bundle/relative
        _require(path.is_file() and not path.is_symlink(), "regular payload required")
        _require(type(pin.get("bytes")) is int and 0 <= pin["bytes"] <= MAX_BYTES, "bounded payload size required")
        _require(total+pin["bytes"] <= MAX_BYTES, "bounded total payload required before read")
        raw = _bounded_read(path, pin["bytes"], MAX_BYTES); total += len(raw)
        _require(total <= MAX_BYTES and len(raw) == pin["bytes"] and _sha(raw) == pin["sha256"], "payload identity mismatch")
        payload[name] = raw
    _integer(manifest["payload_bytes"], total, "payload byte total mismatch")
    data = _json(payload["results.json"])
    _require(data.get("schema") == "openquantum.gksl_bound_generation.v1", "wrong result schema")
    _require(data.get("status") == "exact_ideal_workloads_and_actual_sources_generated"
             and isinstance(data.get("source_commit_at_start"), str)
             and re.fullmatch(r"[0-9a-f]{40}", data["source_commit_at_start"]) is not None,
             "original canonical source revision/status required")
    _require(data.get("selected_sources_match_commit") is True, "original source-pinned execution required")
    _require(data.get("source_angle_realization_certified") is False and data.get("synthesis_performed") is False
             and data.get("physical_resources_computed") is False and data.get("arbitrary_liouvillian_access_completed") is False
             and data.get("exact_ideal_bound_is_not_numeric_gate_certificate") is True, "source/synthesis/physical flags promoted")
    _require(_sha(payload["requirements-lock.txt"]) == data["lock_sha256"], "lock identity mismatch")
    verifier_name = "verify_gksl_workload_bounds_saved.py"
    current_verifier_path = Path(__file__).resolve()
    current_verifier = _bounded_read(current_verifier_path, current_verifier_path.stat().st_size, MAX_BYTES)
    historical_verifier = payload[f"sources/{verifier_name}"]
    for name, source_pin in data["source_files"].items():
        _require(name in SOURCE_PATHS, "unexpected source closure member")
        raw = payload[f"sources/{name}"]
        _require(isinstance(source_pin, dict) and set(source_pin) == {"bytes", "sha256"}
                 and type(source_pin["bytes"]) is int and len(raw) == source_pin["bytes"]
                 and _sha(raw) == source_pin["sha256"], "source snapshot mismatch")
        if source_root is not None:
            # The producer's checking-tool snapshot is authenticated above as
            # historical provenance. A later reviewed checker may supersede
            # it; all other source/helper correspondence stays exact.
            expected = current_verifier if name == verifier_name else raw
            _require(_bounded_read(source_root/SOURCE_PATHS[name], len(expected), MAX_BYTES) == expected,
                     "selected public source correspondence mismatch")
    _require(set(data["source_files"]) == set(SOURCE_PATHS), "complete producer/phase source closure required")
    if source_root is not None:
        for public_name, local_name in (("requirements-lock.txt", "requirements-lock.txt"), ("LICENSE.txt", "LICENSE")):
            raw = payload[public_name]
            _require(_bounded_read(source_root/local_name, len(raw), MAX_BYTES) == raw,
                     "selected public lock/license correspondence mismatch")
    phase_rows = _json(payload["phase-inventory.json"])
    _require(isinstance(phase_rows, list) and 1 <= len(phase_rows) <= 8, "bounded phase inventory required")
    phases = {}
    for phase in phase_rows:
        _require(isinstance(phase, dict) and isinstance(phase.get("case"), str) and phase["case"] not in phases,
                 "unique phase inventory cases required")
        phases[phase["case"]] = phase
    rows = data["cases"]
    _require(isinstance(rows, list) and 1 <= len(rows) <= 8, "bounded workload case count required")
    _require(_json(payload["logical-workloads.json"]) == [row["workload"] for row in rows], "logical workload duplication mismatch")
    names = set()
    for row in rows:
        case = row["case"]
        _require(isinstance(case, str) and re.fullmatch(r"[A-Za-z0-9_-]{1,64}", case) is not None and case not in names, "unique safe case identifier required")
        names.add(case); w = row["workload"]; model = w["model"]; n = model["n_system"]
        _require(w["schema"] == "openquantum.gksl_uniform_workload.v1", "wrong workload schema")
        parameter_names = {"hx", "hz", "coupling", "gamma_down", "gamma_up", "gamma_phi", "time"}
        _require(set(model) == parameter_names|{"n_system"} and set(w["canonical_binary64_parameters"]) == parameter_names,
                 "closed canonical parameter inventory required")
        _require(type(n) is int and 1 <= n <= 12, "bounded system width required")
        q = {}
        for key in ("hx", "hz", "coupling", "gamma_down", "gamma_up", "gamma_phi", "time"):
            value = model[key]
            _require(type(value) in (float, int) and math.isfinite(value) and abs(value) <= 20, "canonical finite model value required")
            _require(key in ("hx", "hz", "coupling") or value >= 0, "nonnegative rate/time required")
            q[key] = Fraction.from_float(float(value))
            _require(_r(w["canonical_binary64_parameters"][key]) == q[key], "canonical input witness mismatch")
        A = 2*(n*(abs(q["hx"])+abs(q["hz"])+q["gamma_down"]+q["gamma_up"]+q["gamma_phi"])+(n-1)*abs(q["coupling"]))
        exposure = q["time"]*A; ea = _r(w["epsilon_algorithm"]); es = _r(w["epsilon_sampling"])
        er = _r(w["epsilon_realization_reserved"]); et = _r(w["epsilon_total"]); eta = _r(w["sampling_failure"])
        _require(0 < ea < 1 and 0 < es < 1 and 0 <= er < 1 and 0 < et < 1 and 0 < eta < 1 and ea+er+es <= et, "invalid exact allocation")
        order, r = w["order"], w["steps"]
        _require(type(order) is int and order in (1, 2) and type(r) is int, "typed order/steps required")
        chosen = _sqrtceil(4*exposure**3/(9*ea)) if order == 2 else _ceil(3*exposure**2/(2*ea))
        _require(r == max(1, _ceil(exposure), chosen), "step selection witness mismatch")
        upper = 6*n+2+r*(66*n-6)
        _require(1 <= r <= 256 and upper <= 100000 and exposure <= r, "old source/proof domain exceeded")
        bound = 4*exposure**3/(9*r*r) if order == 2 else 3*exposure**2/(2*r)
        _require(_r(w["generator_diamond_norm_sum_bound"]) == A and _r(w["exposure"]) == exposure
                 and _r(w["global_ideal_channel_bound"]) == bound and _r(w["ideal_per_mean_bias_bound"]) == bound
                 and _r(w["ideal_state_trace_distance_bound"]) == bound/2 and bound <= ea, "exact norm/error witness mismatch")
        for flag in ("proof_domain_satisfied", "ideal_algorithm_bound_exact", "simultaneous_sampling_bound_exact"):
            _require(w[flag] is True, "exact ideal proof/sampling flag changed")
        target = 2*n/eta; power = target.numerator.bit_length()-target.denominator.bit_length()
        power += target.numerator > target.denominator << power
        preparations = _ceil(Fraction(25*power, 18)/(es*es))
        _require(1 <= preparations <= 10**9 and _r(w["ln2_upper_bound"]) == Fraction(25, 36), "simultaneous sampling witness mismatch")
        for key, expected in (("independent_complete_preparations", preparations), ("dyadic_log_power", power),
                              ("simultaneous_means", n), ("source_operation_upper_bound", upper),
                              ("logical_qubits", n+2), ("classical_bits", n), ("algorithm_retries", 0)):
            _integer(w[key], expected, "strict width/step/sampling integer witness mismatch")
        _require(isinstance(w["inputs"], list) and len(w["inputs"]) == n
                 and all(label in ("zero", "one", "plus", "plus_i") for label in w["inputs"]), "supported complete input record required")
        naive = _flat_qasm(payload[f"{case}.qasm"].decode())
        counts = naive["counts"]
        _require(naive["qubits"] == n+2 and naive["bits"] == n and naive["phases"] == [], "naive flat register/phase mismatch")
        prepared = [("reset", (wire,)) for wire in range(n+2)]
        for wire, label in enumerate(w["inputs"]):
            if label == "one": prepared.append(("x", (wire,)))
            elif label in ("plus", "plus_i"):
                prepared.append(("h", (wire,)))
                if label == "plus_i": prepared.append(("s", (wire,)))
        _require(naive["operations"][:len(prepared)] == prepared, "complete named input preparation prefix mismatch")
        _count_record(w["primitive_counts_per_preparation"])
        _count_record(w["primitive_counts_across_preparations"])
        _require(counts == w["primitive_counts_per_preparation"] and counts.get("measure") == n
                 and sum(counts.values()) <= upper, "actual naive QASM source counts mismatch")
        _integer(w["source_primitive_count"], sum(counts.values()), "strict source primitive total mismatch")
        _integer(w["dependency_depth"], naive["depth"], "flat source dependency depth mismatch")
        _require(w["primitive_counts_across_preparations"] == {k:v*preparations for k,v in counts.items()}, "whole preparation repetition counts mismatch")
        _integer(w["source_primitive_count_across_preparations"], sum(counts.values())*preparations, "whole repetition total mismatch")
        for flag in ("emitted_gate_accuracy_certified", "full_output_accuracy_certified", "source_angle_realization_certified",
                     "synthesis_performed_for_chosen_steps", "physical_resources_computed", "controlled_unitary_export_supported",
                     "arbitrary_liouvillian_access", "gibbs_mixing_claim", "postselection"):
            _require(w[flag] is False, "unsupported certification/control scope promoted")
        _require(w["emitted_angle_realization_bound"] is None and type(w["source_global_phase_radians"]) in (int, float)
                 and w["source_global_phase_radians"] == 0, "realization/phase scope changed")
        phase = phases[case]; aware = payload[f"{case}.phase-aware.qasm"]
        _require(type(phase["source_global_phase_radians"]) in (int, float) and phase["source_global_phase_radians"] == 0 and phase["custom_gate_scopes"] == []
                 and phase["controlled_unitary_export_supported"] is False, "flat instrument phase inventory mismatch")
        _require(phase["naive_qasm_sha256"] == _sha(payload[f"{case}.qasm"])
                 and phase["phase_aware_qasm_sha256"] == _sha(aware), "phase companion identity mismatch")
        companion = _flat_qasm(aware.decode())
        _require(companion["counts"] == counts and companion["qubits"] == n+2 and companion["bits"] == n
                 and companion["phases"] == [0.0] and companion["operations"] == naive["operations"]
                 and companion["angles"] == naive["angles"],
                 "phase companion changed flat primitive work or phase")
        _integer(row["shots_drawn"], 0, "unexecuted sampling integer scope changed")
        _require(row["source_materialized"] is True and row["repetition_population_executed"] is False
                 and row["numeric_checks_are_the_proof"] is False, "unexecuted sampling or numeric proof scope promoted")
        eligible = n <= 2 and r <= 64
        _require(row["numerical_check_performed"] is eligible, "tiny reference versus source-only scope changed")
        if eligible:
            _require(row["numeric_diagnostics_close_realization_gap"] is False, "numeric realization gap scope promoted")
    _require(names == set(phases), "phase inventory case closure mismatch")
    expected_payload = {"results.json", "logical-workloads.json", "phase-inventory.json", "README.md", "requirements-lock.txt", "LICENSE.txt"}
    expected_payload |= {f"sources/{name}" for name in SOURCE_PATHS}
    expected_payload |= {f"{case}{suffix}.qasm" for case in names for suffix in ("", ".phase-aware")}
    _require(set(pins) == expected_payload, "closed named payload inventory mismatch")
    return {"status": "saved_gksl_ideal_workload_identity_verified", "cases": len(rows),
            "payload_files": len(pins), "payload_bytes": total, "scientific_replay": False,
            "emitted_angle_or_hardware_certificate": False,
            "current_verifier_sha256": _sha(current_verifier),
            "historical_verifier_sha256": _sha(historical_verifier),
            "verifier_source_identity": {"status": "identical" if current_verifier == historical_verifier else "superseded"}}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle", type=Path, required=True)
    parser.add_argument("--manifest-sha256", required=True)
    parser.add_argument("--source-root", type=Path)
    args = parser.parse_args()
    print(json.dumps(verify_saved(args.bundle, args.manifest_sha256, args.source_root), sort_keys=True))


if __name__ == "__main__":
    main()
