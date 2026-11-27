# SPDX-License-Identifier: MIT
"""Independent finite QADMM capture verification, without producer or Qiskit imports.

The original project binary record format is decoded here independently.
Quantum prefixes use an explicit-matrix/bit-index NumPy engine; classical
references use direct SPD solves and matrix polynomials. Packet source is
authenticated data and is never executed. Valid partial captures remain
partial, and optimization success is separate from replay correctness.
"""
from __future__ import annotations

import argparse
import base64
from collections import Counter
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_EVEN, localcontext
from fractions import Fraction
import hashlib
import importlib.util
import io
import json
import math
from pathlib import Path, PurePosixPath
import platform
import re
import resource
import stat
import struct
import sys
import time
import zipfile
import zlib

import numpy as np

if __package__:
    from .optimization_qadmm_gate_engine import evolve
else:
    _engine_path = Path(__file__).with_name("optimization_qadmm_gate_engine.py")
    _engine_spec = importlib.util.spec_from_file_location("_qadmm_independent_gate_engine", _engine_path)
    _engine = importlib.util.module_from_spec(_engine_spec)
    sys.modules[_engine_spec.name] = _engine
    _engine_spec.loader.exec_module(_engine)
    evolve = _engine.evolve


CATALOGUE = (
    ("reset", 1, 0, 0), ("measure", 1, 1, 0), ("id", 1, 0, 0),
    ("h", 1, 0, 0), ("x", 1, 0, 0), ("y", 1, 0, 0), ("z", 1, 0, 0),
    ("s", 1, 0, 0), ("sdg", 1, 0, 0), ("t", 1, 0, 0), ("tdg", 1, 0, 0),
    ("sx", 1, 0, 0), ("rx", 1, 0, 1), ("ry", 1, 0, 1),
    ("rz", 1, 0, 1), ("p", 1, 0, 1), ("cx", 2, 0, 0),
    ("cy", 2, 0, 0), ("cz", 2, 0, 0), ("ch", 2, 0, 0),
    ("cp", 2, 0, 1), ("crx", 2, 0, 1), ("cry", 2, 0, 1),
    ("crz", 2, 0, 1), ("swap", 2, 0, 0), ("ccx", 3, 0, 0),
    ("cswap", 3, 0, 0),
)
PROGRAM_FIELDS = {"schema", "name", "qubits", "clbits", "global_phase_hex",
                  "record_encoding", "operation_count", "parameters_hex", "operations_base64"}
IDENTIFIER = re.compile(r"k0[0-7]-(?:y-(?:norm|entry-[01])|[sx]-(?:norm|entry-[01]-[01]))\Z")
MAX_ARCHIVE = 64 << 20
MAX_EXPANDED = 256 << 20
MAX_MEMBERS = 4096
MAX_PROGRAM_JSON = 2 << 20
MAX_OPERATIONS = 100_000
MAX_TOTAL_OPERATIONS = 4_000_000
MAX_SOURCE_TOTAL = 1 << 20
MAX_JSON_NODES = 8_000_000
MAX_OWN_RSS = 4 << 30
SELECTED = {"iterations": 8, "shots": 1 << 20, "seed": 17, "gamma": 1,
            "radius_x": 3, "radius_s": 3, "radius_y": 3, "polynomial_degree": 4,
            "target_error": 0.5, "failure_probability": 0.05,
            "numerical_prefix_premise": 1e-10, "psd_safe_padding": True}
C = np.array([[-1.0, 1.0], [1.0, -1.0]]) / 4
A = np.array([[[1.0, 0.0], [0.0, 0.0]], [[0.6, 0.0], [0.0, 0.8]]])
B = np.array([1.0, 1.4])
G = np.array([[1.0, 0.6], [0.6, 1.0]])


class VerificationError(ValueError):
    """Malformed data or an independent semantic join failed."""


@dataclass
class Budget:
    deadline: float
    nodes: int = 0
    expanded_bytes: int = 0
    operations: int = 0

    def check(self):
        if time.monotonic() >= self.deadline:
            raise VerificationError("Verifier cooperative wall cap reached")
        usage = resource.getrusage(resource.RUSAGE_SELF)
        peak = usage.ru_maxrss if sys.platform == "darwin" else usage.ru_maxrss * 1024
        if peak > MAX_OWN_RSS:
            raise VerificationError("Verifier observed own peak-RSS threshold exceeded")


def _integer(value, low, high, label):
    if type(value) is not int or not low <= value <= high:
        raise VerificationError(label + " must be a bounded non-Boolean integer")
    return value


def _real(value, label):
    if type(value) not in (int, float) or not math.isfinite(value) or abs(value) > 1e12:
        raise VerificationError(label + " must be a bounded finite real scalar")
    return float(value)


def _hex(value):
    if type(value) is not str or not 1 <= len(value) <= 40 or not value.isascii():
        raise VerificationError("Invalid bounded hex scalar")
    try:
        number = float.fromhex(value)
    except (ValueError, OverflowError) as error:
        raise VerificationError("Invalid hex scalar") from error
    if not math.isfinite(number) or abs(number) > 1e6 or number.hex() != value:
        raise VerificationError("Noncanonical/nonfinite hex scalar")
    return number


def _same(actual, expected, label, tolerance=2e-11):
    if isinstance(actual, np.ndarray):
        if actual.dtype.kind not in "iuf":
            raise VerificationError(label + " has a nonreal numeric dtype")
    else:
        stack = [actual]
        while stack:
            value = stack.pop()
            if type(value) in (list, tuple):
                stack.extend(value)
            elif type(value) not in (int, float):
                raise VerificationError(label + " contains a nonnumeric or Boolean scalar")
    left, right = np.asarray(actual, dtype=float), np.asarray(expected, dtype=float)
    if left.shape != right.shape or not np.all(np.isfinite(left)):
        raise VerificationError(label + " has invalid shape/nonfinite data")
    error = float(np.max(np.abs(left - right))) if left.size else 0.0
    if error > tolerance * max(1.0, float(np.max(np.abs(right))) if right.size else 0.0):
        raise VerificationError(f"{label} mismatch: {error:.6g}")
    return error


def _unique(pairs):
    value = {}
    for key, item in pairs:
        if key in value:
            raise VerificationError("Duplicate JSON key")
        value[key] = item
    return value


def _json(data, budget):
    def invalid_constant(value):
        raise VerificationError("Nonfinite JSON literal: " + value)
    try:
        value = json.loads(data, object_pairs_hook=_unique, parse_constant=invalid_constant)
    except (ValueError, RecursionError, UnicodeDecodeError) as error:
        raise VerificationError("Invalid bounded JSON") from error
    stack = [(value, 0)]
    while stack:
        item, depth = stack.pop()
        budget.nodes += 1
        if budget.nodes > MAX_JSON_NODES or depth > 64:
            raise VerificationError("JSON node/depth cap exceeded")
        if type(item) is dict:
            if any(type(key) is not str or len(key) > 256 for key in item):
                raise VerificationError("Invalid JSON object key")
            stack.extend((v, depth + 1) for v in item.values())
        elif type(item) is list:
            stack.extend((v, depth + 1) for v in item)
        elif type(item) is float and not math.isfinite(item):
            raise VerificationError("Nonfinite JSON value")
    return value


def _read(path, cap):
    if not stat.S_ISREG(path.lstat().st_mode) or path.stat().st_size > cap:
        raise VerificationError("Input is not a bounded regular file: " + str(path))
    data = path.read_bytes()
    if len(data) > cap:
        raise VerificationError("Input grew beyond its byte cap")
    return data


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _gunzip(data, cap):
    dec = zlib.decompressobj(16 + zlib.MAX_WBITS)
    try:
        plain = dec.decompress(data, cap + 1)
    except zlib.error as error:
        raise VerificationError("Invalid gzip data") from error
    if len(plain) > cap or dec.unconsumed_tail or not dec.eof or dec.unused_data:
        raise VerificationError("Gzip exceeds cap or contains trailing/extra members")
    return plain


def decode_program(compact, budget=None):
    """Decode the fixed u8x6/u16be records without using the producer codec."""
    if budget is None:
        budget = Budget(time.monotonic() + 30)
    if type(compact) is not dict or set(compact) != PROGRAM_FIELDS:
        raise VerificationError("Compact program field closure mismatch")
    if compact["schema"] != "openquantum.qadmm.literal-record-program.v2" or compact["record_encoding"] != "oqadmm-u8x6-u16be-v1":
        raise VerificationError("Unsupported compact record schema")
    name = compact["name"]
    if type(name) is not str or not 1 <= len(name) <= 96 or re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", name) is None:
        raise VerificationError("Invalid program name")
    nq = _integer(compact["qubits"], 1, 12, "qubits")
    nc = _integer(compact["clbits"], 1, nq, "clbits")
    count = _integer(compact["operation_count"], nq + nc, MAX_OPERATIONS, "operations")
    phase = _hex(compact["global_phase_hex"])
    params = compact["parameters_hex"]
    if (type(params) is not list or len(params) > 4096
            or any(type(p) is not str for p in params) or len(set(params)) != len(params)):
        raise VerificationError("Invalid unique parameter table")
    values = tuple(_hex(p) for p in params)
    encoded = compact["operations_base64"]
    if type(encoded) is not str or len(encoded) > 1_066_668:
        raise VerificationError("Invalid bounded base64 record payload")
    try:
        raw = base64.b64decode(encoded, validate=True)
    except (ValueError, base64.binascii.Error) as error:
        raise VerificationError("Invalid base64 payload") from error
    if len(raw) != 8 * count or base64.b64encode(raw).decode("ascii") != encoded:
        raise VerificationError("Record length/canonical base64 mismatch")
    budget.operations += count
    budget.expanded_bytes += len(raw)
    if budget.operations > MAX_TOTAL_OPERATIONS or budget.expanded_bytes > MAX_EXPANDED:
        raise VerificationError("Aggregate record cap exceeded")
    coherent, measured, counts = [], [], Counter()
    depth = [0] * nq
    used = set()
    for position, row in enumerate(struct.iter_unpack(">6BH", raw)):
        if position % 512 == 0:
            budget.check()
        opcode, q0, q1, q2, c0, reserved, param = row
        if opcode >= len(CATALOGUE) or reserved:
            raise VerificationError("Unknown opcode or nonzero reserved byte")
        gate, qa, ca, pa = CATALOGUE[opcode]
        wires = (q0, q1, q2)
        if any(q >= nq for q in wires[:qa]) or len(set(wires[:qa])) != qa or any(q != 255 for q in wires[qa:]):
            raise VerificationError("Invalid quantum wire arity/sentinel")
        if (ca and c0 >= nc) or (not ca and c0 != 255):
            raise VerificationError("Invalid classical wire/sentinel")
        if (pa and param >= len(values)) or (not pa and param != 65535):
            raise VerificationError("Invalid parameter index/sentinel")
        if pa and param not in used:
            if param != len(used):
                raise VerificationError("Parameter first-use order mismatch")
            used.add(param)
        if position < nq:
            if gate != "reset" or q0 != position:
                raise VerificationError("Initial reset envelope is incomplete")
        elif position >= count - nc:
            if gate != "measure" or c0 != position - (count - nc):
                raise VerificationError("Terminal readout envelope is incomplete")
            measured.append(q0)
        else:
            if gate in ("reset", "measure"):
                raise VerificationError("Interior nonunitary operation")
            coherent.append((gate, wires[:qa], (values[param],) if pa else ()))
        layer = max(depth[q] for q in wires[:qa]) + 1
        for q in wires[:qa]:
            depth[q] = layer
        counts[gate] += 1
    if len(used) != len(params) or len(set(measured)) != nc:
        raise VerificationError("Unused parameters or duplicate measured wires")
    return {"name": name, "qubits": nq, "clbits": nc, "global_phase": phase,
            "global_phase_hex": compact["global_phase_hex"], "operations": coherent,
            "complete_operations": count, "primitive_counts": dict(counts),
            "measured_qubits": measured, "dependency_depth": max(depth),
            "unsynthesized_rotation_operations": sum(counts[g] for g in ("rx", "ry", "rz", "p", "cp", "crx", "cry", "crz"))}


def load_capture(capture, manifest_sha256, archive_sha256, budget):
    manifest_data = _read(capture / "manifest.json", 2 << 20)
    archive_data = _read(capture / "packet.zip", MAX_ARCHIVE)
    if _sha(manifest_data) != manifest_sha256 or _sha(archive_data) != archive_sha256:
        raise VerificationError("External manifest/archive SHA256 differs")
    manifest = _json(manifest_data, budget)
    if type(manifest) is not dict or set(manifest) != {"schema", "files"} or manifest["schema"] != "openquantum.qadmm.packet.v4":
        raise VerificationError("Unexpected V4 manifest closure")
    files = manifest["files"]
    if type(files) is not dict or not 3 <= len(files) <= MAX_MEMBERS:
        raise VerificationError("Invalid manifest member count")
    payloads, total, source_total = {}, 0, 0
    with zipfile.ZipFile(io.BytesIO(archive_data)) as archive:
        members = archive.infolist()
        if len(members) != len(files) or len({i.filename for i in members}) != len(members):
            raise VerificationError("ZIP duplicate/member count mismatch")
        if {i.filename for i in members} != set(files):
            raise VerificationError("ZIP/manifest exact set mismatch")
        for info in members:
            budget.check()
            name = info.filename
            normal = PurePosixPath(name)
            if (normal.is_absolute() or normal.as_posix() != name or ".." in normal.parts or "\\" in name or "\x00" in name
                    or info.is_dir() or info.flag_bits & 1 or stat.S_IFMT(info.external_attr >> 16) != stat.S_IFREG):
                raise VerificationError("Unsafe/nonregular/encrypted ZIP member")
            entry = files[name]
            if type(entry) is not dict or set(entry) != {"bytes", "sha256", "role"}:
                raise VerificationError("Invalid manifest member record")
            expected_size = _integer(entry["bytes"], 0, 16 << 20, "member bytes")
            if info.file_size != expected_size:
                raise VerificationError("ZIP declared size differs from manifest")
            total += expected_size
            if total > MAX_EXPANDED:
                raise VerificationError("ZIP expanded byte cap exceeded")
            data = archive.read(info)
            if len(data) != expected_size or _sha(data) != entry["sha256"]:
                raise VerificationError("ZIP payload SHA/size mismatch: " + name)
            if entry["role"] == "source":
                if not name.startswith("sources/") or expected_size > 262144:
                    raise VerificationError("Source payload role/size invalid")
                source_total += expected_size
                if source_total > MAX_SOURCE_TOTAL:
                    raise VerificationError("Aggregate source byte cap exceeded")
            elif entry["role"] not in ("program", "qasm", "bootstrap", "study", "results"):
                raise VerificationError("Unknown packet member role")
            if name.startswith("sources/") and entry["role"] != "source":
                raise VerificationError("Source payload cannot evade its source byte cap")
            if entry["role"] in ("program", "qasm"):
                suffix = ".json.gz" if entry["role"] == "program" else ".qasm.gz"
                if not name.startswith("programs/") or not name.endswith(suffix):
                    raise VerificationError("Program/QASM role path mismatch")
            fixed_roles = {"bootstrap-inputs.json": "bootstrap", "study-plan.json": "study", "results.json": "results"}
            if entry["role"] in ("bootstrap", "study", "results") and fixed_roles.get(name) != entry["role"]:
                raise VerificationError("Fixed input/result role path mismatch")
            payloads[name] = data
    budget.expanded_bytes += total
    for name in ("bootstrap-inputs.json", "study-plan.json", "results.json"):
        if name not in payloads:
            raise VerificationError("Missing fixed input/result closure")
    result = _json(payloads["results.json"], budget)
    if result.get("schema") != "openquantum.qadmm.study-results.v4" or len(result.get("cases", [])) != 1:
        raise VerificationError("Unexpected selected study result")
    declared = result.get("source_pins")
    sources = {n[len("sources/"):]: _sha(v) for n, v in payloads.items() if n.startswith("sources/")}
    if type(declared) is not dict or declared != sources:
        raise VerificationError("Captured source SHA closure differs from declaration")
    study = _json(payloads["study-plan.json"], budget)
    _json(payloads["bootstrap-inputs.json"], budget)
    if result.get("study_plan_sha256") != _sha(payloads["study-plan.json"]):
        raise VerificationError("Study input SHA differs")
    prepath = capture / "results-prepackage.json"
    if prepath.exists():
        before = _json(_read(prepath, 2 << 20), budget)
        def without_maps(obj):
            clone = dict(obj)
            clone["cases"] = [dict(case, program_map={}) for case in obj["cases"]]
            return clone
        if without_maps(before) != without_maps(result):
            raise VerificationError("Prepackage/result scientific data differs")
        before_map = before["cases"][0].get("program_map")
        if before_map not in ({}, result["cases"][0].get("program_map")):
            raise VerificationError("Unexpected prepackage program-map mutation")
    return result, payloads, manifest, study


def _project_l1(value, radius):
    absolute = np.abs(value)
    if float(np.sum(absolute)) <= radius:
        return value.copy()
    order = np.sort(absolute)[::-1]
    sums = np.cumsum(order)
    active = np.nonzero(order - (sums - radius) / np.arange(1, len(order) + 1) > 0)[0]
    rho = int(active[-1]) + 1
    threshold = (sums[rho - 1] - radius) / rho
    return np.sign(value) * np.maximum(absolute - threshold, 0)


def _project_frobenius(value, radius):
    norm = float(np.linalg.norm(value, "fro"))
    return value.copy() if norm <= radius else value * (radius / norm)


def _adjoin(y):
    return np.einsum("i,ijk->jk", y, A)


def _quartic(value, scale):
    m = value / scale
    m2 = m @ m
    return scale * (3 * np.eye(2) + 8 * m + 6 * m2 - m2 @ m2) / 16


def _profile_order(k, zero):
    prefix = f"k{k:02d}-"
    ids = [] if zero else [prefix + "y-norm", prefix + "y-entry-0", prefix + "y-entry-1"]
    for group in ("s", "x"):
        ids.append(prefix + group + "-norm")
        ids.extend(prefix + f"{group}-entry-{i}-{j}" for i in range(2) for j in range(2))
    return ids


def validate_attempt_ledger(profile_map, programs, construction_map, attempt_map, expected_ids, shots):
    """Join every retained/attempted draw, without turning uncertainty into zero."""
    sampled_ids = list(profile_map)
    construction_ids = list(construction_map)
    attempt_ids = list(attempt_map)
    if sampled_ids != expected_ids[:len(sampled_ids)]:
        raise VerificationError("Sample profile order differs from the valid sequential prefix")
    if (construction_ids != expected_ids[:len(construction_ids)]
            or attempt_ids != expected_ids[:len(attempt_ids)]
            or not set(attempt_map) <= set(construction_map)
            or len(construction_map) > len(profile_map) + 1):
        raise VerificationError("Attempt/construction ledger is not the actual sequential prefix")
    if not set(profile_map) <= set(programs) or not set(programs) <= set(construction_map):
        raise VerificationError("Program/profile/construction closure differs")
    unsampled = set(programs) - set(profile_map)
    next_id = expected_ids[len(sampled_ids)] if len(sampled_ids) < len(expected_ids) else None
    if len(unsampled) > 1 or (unsampled and unsampled != {next_id}):
        raise VerificationError("Unsampled retained program is not the immediate next instrument")
    for identifier, profile in profile_map.items():
        construction = construction_map.get(identifier)
        attempted = attempt_map.get(identifier)
        if construction is None or attempted is None:
            raise VerificationError("Completed profile has no construction/attempt record")
        n = profile["model_samples"]
        operations = programs[identifier]["complete_operations"]
        if (type(construction.get("modeled_trials")) is not int or construction["modeled_trials"] != n
                or construction.get("retained_literal_operations") != operations):
            raise VerificationError("Sampled construction accounting differs")
        if (type(attempted.get("performed_model_samples")) is not int or attempted["performed_model_samples"] != n
                or attempted.get("primitive_operations") != operations):
            raise VerificationError("Sampled attempt accounting differs")
    unknown = []
    for identifier, construction in construction_map.items():
        if identifier in profile_map:
            continue
        n = construction.get("modeled_trials")
        attempted = attempt_map.get(identifier)
        if identifier in programs:
            if attempted is None or construction.get("retained_literal_operations") != programs[identifier]["complete_operations"]:
                raise VerificationError("Unsampled retained construction count/attempt differs")
            if attempted.get("primitive_operations") != programs[identifier]["complete_operations"] or attempted.get("intended_model_samples") != shots:
                raise VerificationError("Unsampled retained attempt count/intention differs")
            if n is None:
                for record in (construction, attempted):
                    bounds = record.get("modeled_trial_bounds")
                    if (type(bounds) is not list or len(bounds) != 2
                            or any(type(v) is not int for v in bounds) or bounds != [0, shots]):
                        raise VerificationError("Unknown draw progress lacks exact retained bounds")
                if "performed_model_samples" not in attempted or attempted["performed_model_samples"] is not None:
                    raise VerificationError("Unknown draw progress has a contradictory attempt checkpoint")
                checkpoint = attempted.get("performed_model_samples_checkpoint", 0)
                _integer(checkpoint, 0, shots, "unknown draw checkpoint")
                unknown.append(identifier)
            elif type(n) is not int or n != 0 or type(attempted.get("performed_model_samples")) is not int or attempted["performed_model_samples"] != 0:
                raise VerificationError("Known pre-draw refusal has contradictory trial accounting")
        else:
            if type(n) is not int or n != 0 or construction.get("retained_literal_operations", 0) != 0:
                raise VerificationError("Nonretained construction claims work or draws without retained evidence")
            if attempted is not None and attempted.get("performed_model_samples", 0) != 0:
                raise VerificationError("Nonretained attempt claims sampling progress")
    return unknown


def _evaluate(x, y, s, target):
    objective = float(-B @ y)
    dual_residual = float(np.linalg.norm(_adjoin(y) + s - C, "fro"))
    px = float(np.min(np.linalg.eigvalsh(x)))
    ps = float(np.min(np.linalg.eigvalsh(s)))
    return {"dual_objective": objective, "dual_objective_excess": objective - 1,
            "dual_residual_frobenius": dual_residual,
            "primal_objective": float(np.sum(C * x)),
            "primal_residual_l2": float(np.linalg.norm(np.einsum("ijk,jk->i", A, x) - B)),
            "minimum_x_eigenvalue": px, "minimum_s_eigenvalue": ps,
            "target_met": bool(objective - 1 <= target and dual_residual <= target and px >= -1e-10 and ps >= -1e-10)}


def _fraction_string(value):
    return str(value.numerator) if value.denominator == 1 else f"{value.numerator}/{value.denominator}"


def rounded_recovery(x, y, s):
    """Exact feasible fixed-SDP postprocessing, retaining the raw mean separately."""
    def rounded(value):
        with localcontext() as context:
            context.prec = 80
            decimal = Decimal.from_float(float(value)).quantize(Decimal("1e-12"), rounding=ROUND_HALF_EVEN)
        return Fraction(decimal), format(decimal, ".12f")
    yq = [rounded(v) for v in y]
    xq = [[rounded(v) for v in row] for row in x]
    sq = [[rounded(v) for v in row] for row in s]
    yr = [v[0] for v in yq]
    z = max(Fraction(-1), min(Fraction(1), (xq[0][1][0] + xq[1][0][0]) / 2))
    xf = [[Fraction(1), z], [z, Fraction(1)]]
    sr = [[Fraction(-1, 4) - yr[0] - Fraction(3, 5) * yr[1], Fraction(1, 4)],
          [Fraction(1, 4), Fraction(-1, 4) - Fraction(4, 5) * yr[1]]]
    def psd(eta):
        d0, d1 = sr[0][0] + eta, sr[1][1] + eta
        return d0 >= 0 and d1 >= 0 and d0 * d1 - sr[0][1] ** 2 >= 0
    upper = max(Fraction(0), abs(sr[0][1]) - min(sr[0][0], sr[1][1]))
    if not psd(upper):
        raise VerificationError("Rational PSD upper endpoint failed")
    if psd(Fraction(0)):
        upper = Fraction(0)
    else:
        lower = Fraction(0)
        for _ in range(40):
            middle = (lower + upper) / 2
            if psd(middle):
                upper = middle
            else:
                lower = middle
    direction = [Fraction(1, 4), Fraction(5, 4)]
    yf = [v - upper * d for v, d in zip(yr, direction)]
    sf = [[sr[i][j] + (upper if i == j else 0) for j in range(2)] for i in range(2)]
    primal = (z - 1) / 2
    dual = yf[0] + Fraction(7, 5) * yf[1]
    gap = primal - dual
    if gap < 0 or not psd(upper) or xf[0][0] * xf[1][1] - z * z < 0:
        raise VerificationError("Exact feasible certificate failed")
    raw = [float(v) for arr in (x, s) for row in arr for v in row] + list(map(float, y))
    rounded_all = [p[0] for matrix in (xq, sq) for row in matrix for p in row] + [p[0] for p in yq]
    errors = [abs(Fraction.from_float(v) - q) for v, q in zip(raw, rounded_all)]
    if max(errors) > Fraction(1, 2 * 10**12):
        raise VerificationError("Twelve-decimal rounding bound failed")
    encode_matrix = lambda matrix: [[_fraction_string(v) for v in row] for row in matrix]
    return {"rounding_decimal_places": 12, "rounding_max_entry_change": float(max(errors)),
            "rounded": {"x": [[v[1] for v in row] for row in xq], "s": [[v[1] for v in row] for row in sq], "y": [v[1] for v in yq]},
            "feasible_primal": encode_matrix(xf), "feasible_dual": list(map(_fraction_string, yf)),
            "feasible_slack": encode_matrix(sf), "identity_shift_eta": _fraction_string(upper),
            "exact_primal_objective": _fraction_string(primal), "exact_conventional_dual_objective": _fraction_string(dual),
            "exact_primal_dual_gap": _fraction_string(gap), "primal_dual_gap": float(gap),
            "exact_feasibility_and_PSD_checked": True, "raw_target_flag_overwritten": False,
            "scope": "Fixed nonorthogonal SDP postprocessing of measured mean; not a quantum update or combinatorial rounding."}


def verify_capture(capture, *, manifest_sha256, archive_sha256, require_full=False, wall_seconds=900.0, progress=None):
    if not 0 < wall_seconds <= 1800:
        raise VerificationError("Verifier wall cap must lie in (0,1800]")
    if platform.python_version() != "3.12.14" or np.__version__ != "2.5.4":
        raise VerificationError("Selected replay requires locked Python3.12.14/NumPy2.5.4")
    started = time.monotonic()
    verifier_path = Path(__file__)
    engine_path = verifier_path.with_name("optimization_qadmm_gate_engine.py")
    source_entry_pins = {p.name: _sha(p.read_bytes()) for p in (verifier_path, engine_path)}
    budget = Budget(started + wall_seconds)
    result, payloads, manifest, _study = load_capture(Path(capture), manifest_sha256, archive_sha256, budget)
    case = result["cases"][0]
    case_id = case.get("id")
    if type(case_id) is not str or re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,95}", case_id) is None:
        raise VerificationError("Selected case has an invalid bounded provenance label")
    if "predeclared_case_index" in result and result["predeclared_case_index"] not in (None, 1):
        raise VerificationError("Unexpected original study case index")
    controller = case.get("controller_result")
    if type(controller) is not dict:
        raise VerificationError("No returned controller to verify; uncaptured progress is unknown")
    cfg = controller["parameters"]
    for key, expected in SELECTED.items():
        value = cfg.get(key)
        if isinstance(expected, bool):
            if type(value) is not bool or value is not expected:
                raise VerificationError("Selected Boolean parameter changed: " + key)
        elif type(expected) is int and key in ("iterations", "shots", "seed", "polynomial_degree"):
            if type(value) is not int or value != expected:
                raise VerificationError("Selected integer parameter changed: " + key)
        elif _real(value, key) != float(expected):
            raise VerificationError("Selected parameter changed: " + key)
    declared_width = _integer(cfg.get("max_simulator_wires"), 1, 12, "declared simulator width")
    declared_instrument_ops = _integer(cfg.get("max_primitive_ops_per_instrument"), 1, MAX_OPERATIONS, "declared per-instrument cap")
    declared_total_ops = _integer(cfg.get("max_materialized_ops"), 1, MAX_TOTAL_OPERATIONS, "declared total cap")
    if case["parameters"] != cfg:
        raise VerificationError("Case/controller parameters differ")
    problem = controller["input"]
    _same(problem["c"], C, "C", 1e-14)
    _same(problem["a"], A, "A", 1e-14)
    _same(problem["b"], B, "b", 1e-14)
    _same(controller["initialization"]["x"], np.eye(2), "X0", 0)
    _same(controller["initialization"]["s"], np.zeros((2, 2)), "S0", 0)
    _same(controller["initialization"]["y"], [0, 0], "y0", 0)
    if controller["prescribed_instrument_union_bound"] != 104:
        raise VerificationError("Confidence union is not full13K")
    if controller.get("classical_spectral_updates_used") is not False or controller.get("termwise_word_substitution") is not False:
        raise VerificationError("Capture selected a different update/readout variant")
    profiles = controller["attempted_profiles"]
    histories = controller["iterations"]
    if type(profiles) is not list or len(profiles) > 104 or type(histories) is not list or len(histories) > 8:
        raise VerificationError("Selected profile/history cap exceeded")
    pmap = case["program_map"]
    if type(pmap) is not dict or len(pmap) > 104 or any(IDENTIFIER.fullmatch(n) is None for n in pmap):
        raise VerificationError("Invalid selected instrument map")
    profile_map = {}
    for row in profiles:
        identifier = row["id"]
        if identifier in profile_map or identifier not in pmap:
            raise VerificationError("Duplicate/missing profile instrument")
        profile_map[identifier] = row
    constructions = controller.get("construction_records", [])
    attempts = controller.get("attempted_instruments", [])
    if (type(constructions) is not list or type(attempts) is not list
            or len(constructions) > 105 or len(attempts) > 105):
        raise VerificationError("Attempt/construction record cap exceeded")
    construction_map = {}
    attempt_map = {}
    for collection, index in ((constructions, construction_map), (attempts, attempt_map)):
        for row in collection:
            identifier = row.get("id")
            if type(identifier) is not str or IDENTIFIER.fullmatch(identifier) is None or identifier in index:
                raise VerificationError("Invalid/duplicate attempt identifier")
            index[identifier] = row
    program_names = {n for n, v in manifest["files"].items() if v["role"] == "program"}
    if set(pmap.values()) != program_names or len(set(pmap.values())) != len(pmap):
        raise VerificationError("Retained program map/member closure mismatch")
    programs, program_reports = {}, {}
    workloads, repeated_depth = Counter(), 0
    rng = np.random.default_rng(cfg["seed"])
    if type(rng.bit_generator).__name__ != "PCG64":
        raise VerificationError("Selected seeded sampler is not PCG64")
    for identifier, name in sorted(pmap.items()):
        budget.check()
        plain = _gunzip(payloads[name], MAX_PROGRAM_JSON)
        budget.expanded_bytes += len(plain)
        compact = _json(plain, budget)
        decoded = decode_program(compact, budget)
        if decoded["qubits"] > declared_width or decoded["complete_operations"] > declared_instrument_ops:
            raise VerificationError("Retained program exceeds its own declared simulation/materialization cap")
        if decoded["name"] != identifier:
            raise VerificationError("Program identifier mismatch")
        programs[identifier] = decoded
    if budget.operations > declared_total_ops:
        raise VerificationError("Retained programs exceed their declared total materialization cap")
    qasm_authenticated_bytes = 0
    for name, entry in manifest["files"].items():
        if entry["role"] == "qasm":
            plain = _gunzip(payloads[name], 16 << 20)
            budget.expanded_bytes += len(plain)
            qasm_authenticated_bytes += len(plain)
    if budget.expanded_bytes > MAX_EXPANDED:
        raise VerificationError("Decoded program/QASM expanded byte cap exceeded")
    expected_ids, numerical_errors, statistical_checks = [], [], []
    x, s = np.eye(2), np.zeros((2, 2))
    inverse_scale = np.linalg.norm(G, "fro") ** 3 / ((3 * math.sqrt(3) / 4) * (G[0, 0] * G[1, 1] - G[0, 1] * G[1, 0]) ** 2)
    pm_radius = math.sqrt(2 * (math.log(208) - math.log(cfg["failure_probability"])) / cfg["shots"])
    p_radius = pm_radius / 2 + cfg["numerical_prefix_premise"]
    completed = []
    def check_instrument(identifier, ideal_p, ideal_mean=None):
        if identifier not in programs:
            return None
        program = programs[identifier]
        state, diagnostics = evolve(program["qubits"], program["operations"], program["global_phase"], deadline=min(budget.deadline, time.monotonic() + 120))
        mask = sum(1 << q for q in program["measured_qubits"])
        indexes = np.arange(len(state), dtype=np.uint64)
        p_replay = float(np.sum(np.abs(state[(indexes & mask) == 0]) ** 2))
        norm_square = float(np.sum(np.abs(state) ** 2))
        if abs(norm_square - 1) > 1e-10:
            raise VerificationError("Independent replay state norm drift exceeds numerical premise")
        clean = construction_map.get(identifier, {}).get("clean_work_qubits", [])
        if (type(clean) is not list or len(clean) > program["qubits"]
                or any(type(q) is not int or not 0 <= q < program["qubits"] for q in clean)
                or len(set(clean)) != len(clean)):
            raise VerificationError("Invalid clean-work map")
        clean_mask = sum(1 << q for q in clean)
        dirty_probability = float(np.sum(np.abs(state[(indexes & clean_mask) != 0]) ** 2)) if clean else 0.0
        if dirty_probability > 1e-10:
            raise VerificationError("Clean-work registers were not uncomputed")
        p_ideal_error = abs(p_replay - ideal_p)
        if p_ideal_error * (2 if ideal_mean is not None else 1) > cfg["numerical_prefix_premise"] + 2e-11:
            raise VerificationError("Literal/analytic Born law differs: " + identifier)
        numerical_errors.append(p_ideal_error)
        report = {k: program[k] for k in ("qubits", "clbits", "complete_operations", "primitive_counts", "dependency_depth", "unsynthesized_rotation_operations", "global_phase_hex")}
        report.update(probability_replay=p_replay, probability_analytic=ideal_p, probability_analytic_error=p_ideal_error,
                      state_norm_square=norm_square, clean_work_qubits=clean,
                      dirty_clean_work_probability=dirty_probability, engine=diagnostics)
        profile = profile_map.get(identifier)
        if profile is None:
            report["sampling_progress"] = "retained_program_without_completed_sample_profile"
            program_reports[identifier] = report
            return None
        _same(profile["raw_probability_zero"], p_replay, "raw Born:" + identifier, 2e-11)
        expected_kind = "norm_herald" if identifier.endswith("-norm") else "signed_entry"
        if profile.get("kind") != expected_kind:
            raise VerificationError("Profile norm/entry kind differs")
        raw = _real(profile["raw_probability_zero"], "raw probability")
        if not -1e-12 <= raw <= 1 + 1e-12:
            raise VerificationError("Invalid captured raw probability")
        retained_p = _real(profile["probability_zero"], "probability")
        if retained_p != max(0.0, min(1.0, raw)):
            raise VerificationError("Captured clipping differs")
        n = _integer(profile["model_samples"], 1, 1 << 24, "model copies")
        if n != cfg["shots"]:
            raise VerificationError("Selected shots changed")
        count = _integer(profile["zero_count"], 0, n, "zero count")
        if int(rng.binomial(n, retained_p)) != count:
            raise VerificationError("Seeded retained-p binomial order/count differs: " + identifier)
        if profile["primitive_counts"] != program["primitive_counts"] or profile["primitive_operations"] != program["complete_operations"]:
            raise VerificationError("Profile primitive counts differ")
        if profile["qubits"] != program["qubits"] or profile["measured_qubits"] != program["measured_qubits"]:
            raise VerificationError("Profile wire/readout differs")
        diag = profile.get("classical_simulator_diagnostics", {})
        if diag:
            if diag.get("applied_operations") != len(program["operations"]) or diag.get("visited_operations") != len(program["operations"]):
                raise VerificationError("Producer CPU interpretation did not apply every retained coherent operation")
            _same(diag["state_norm_square"], norm_square, "state norm checkpoint")
            if diag.get("normalization_or_probability_clipping_performed") is not False:
                raise VerificationError("Producer simulator hid state drift by normalization")
        frequency = count / n
        interval = [max(0.0, frequency - p_radius), min(1.0, frequency + p_radius)]
        _same(profile["zero_frequency_confidence_interval_conditional"], interval, "confidence interval:" + identifier)
        _same(profile["instrument_failure_allocation"], cfg["failure_probability"] / 104, "failure allocation")
        statistical_checks.append(abs(frequency - ideal_p) <= p_radius)
        for gate, quantity in program["primitive_counts"].items():
            workloads[gate] += quantity * n
        nonlocal repeated_depth
        repeated_depth += program["dependency_depth"] * n
        report.update(model_copies=n, zero_count=count, retained_probability=retained_p, frequency=frequency, sampling_progress="completed_profile_replayed")
        program_reports[identifier] = report
        if progress is not None:
            progress.update(verified_instruments=len(program_reports), verified_sampled_profiles=sum("model_copies" in r for r in program_reports.values()))
        return frequency
    def reconstructed_matrix(group, k, signal, scale):
        prefix = f"k{k:02d}-{group}"
        norm_id = prefix + "-norm"
        norm_expected = float(np.sum(signal * signal) / (2 * scale * scale))
        norm_frequency = check_instrument(norm_id, norm_expected)
        if norm_frequency is None:
            return None
        entries = np.empty((2, 2))
        complete = True
        for i in range(2):
            for j in range(2):
                mean = float(signal[i, j] / (scale * math.sqrt(2)))
                frequency = check_instrument(prefix + f"-entry-{i}-{j}", (1 + mean) / 2, mean)
                if frequency is None:
                    complete = False
                else:
                    entries[i, j] = 2 * frequency - 1
        if not complete:
            return None
        raw_matrix = scale * math.sqrt(2) * (entries + entries.T) / 2
        error = 2 * scale * math.sqrt(2) * (pm_radius + cfg["numerical_prefix_premise"])
        padded = raw_matrix + error * np.eye(2)
        clipped = _project_frobenius(padded, cfg["radius_" + group])
        interval = profile_map[norm_id]["zero_frequency_confidence_interval_conditional"]
        record = {"raw_reconstruction": raw_matrix, "preclip_padded": padded,
                  "entry_error_frobenius_bound_conditional": error,
                  "padded_preprojection_error_bound_conditional": error * (1 + math.sqrt(2)),
                  "padding_added": error, "norm_estimate": scale * math.sqrt(2 * norm_frequency),
                  "norm_confidence_interval_conditional": [scale * math.sqrt(2 * p) for p in interval],
                  "norm_herald_frequency": norm_frequency, "scale": scale, "entry_error_scale": scale,
                  "reconstruction_rescale": 1.0 if group == "s" else 1 / cfg["gamma"]}
        return clipped, record
    for k in range(8):
        budget.check()
        u = cfg["gamma"] * (np.einsum("ijk,jk->i", A, x) - B) + np.einsum("ijk,jk->i", A, s - C)
        zero = bool(np.all(u == 0))
        order = _profile_order(k, zero)
        expected_ids.extend(order)
        if not any(identifier in programs for identifier in order):
            break
        if zero:
            yraw = y = np.zeros(2)
            yrecord = {"zero_rhs_exact": True, "raw_reconstruction": [0, 0], "clipping_l1_difference": 0, "model_samples": 0}
        else:
            magnitude = float(np.linalg.norm(u))
            ideal_y = np.linalg.solve(G, -u)
            ynorm = check_instrument(f"k{k:02d}-y-norm", float(np.dot(ideal_y, ideal_y) / (magnitude * inverse_scale) ** 2))
            means = []
            for i in range(2):
                mean = float(ideal_y[i] / (magnitude * inverse_scale))
                frequency = check_instrument(f"k{k:02d}-y-entry-{i}", (1 + mean) / 2, mean)
                means.append(None if frequency is None else 2 * frequency - 1)
            if ynorm is None or any(v is None for v in means):
                break
            yraw = magnitude * inverse_scale * np.array(means)
            y = _project_l1(yraw, cfg["radius_y"])
            interval = profile_map[f"k{k:02d}-y-norm"]["zero_frequency_confidence_interval_conditional"]
            yrecord = {"raw_reconstruction": yraw, "entry_error_l1_bound_conditional": 2 * magnitude * inverse_scale * (pm_radius + cfg["numerical_prefix_premise"]),
                       "norm_estimate": magnitude * inverse_scale * math.sqrt(ynorm),
                       "norm_confidence_interval_conditional": [magnitude * inverse_scale * math.sqrt(p) for p in interval],
                       "norm_herald_frequency": ynorm, "scale": inverse_scale,
                       "clipping_l1_difference": float(np.sum(np.abs(y - yraw)))}
        v = C - _adjoin(yraw) - cfg["gamma"] * x
        alpha = float(np.linalg.norm(C, "fro") + sum(abs(yi) * np.linalg.norm(ai, "fro") for yi, ai in zip(yraw, A)) + cfg["gamma"] * np.linalg.norm(x, "fro"))
        positive = _quartic(v, alpha)
        complementary = (positive - v) / cfg["gamma"]
        beta = alpha * 65 / 64
        sreturn = reconstructed_matrix("s", k, positive, beta)
        xreturn = reconstructed_matrix("x", k, complementary, beta / cfg["gamma"])
        if sreturn is None or xreturn is None:
            break
        xnew, xrecord = xreturn
        snew, srecord = sreturn
        if k < len(histories):
            history = histories[k]
            if history["iteration"] != k + 1:
                raise VerificationError("History iteration numbering differs")
            for field, expected in (("u", u), ("y", y), ("y_preclip", yraw), ("x", xnew), ("s", snew),
                                    ("v_coefficients", [1, -yraw[0], -yraw[1], -cfg["gamma"]]), ("v_scale", alpha)):
                _same(history[field], expected, "history:" + field)
            for group, record in (("y", yrecord), ("s", srecord), ("x", xrecord)):
                for field, expected in record.items():
                    if group == "y" and zero and field == "zero_rhs_exact":
                        if history[group + "_record"].get(field) is not True:
                            raise VerificationError("Zero RHS record differs")
                    else:
                        _same(history[group + "_record"][field], expected, group + ":" + field)
            _same(history["dual_objective"], float(-B @ y), "iterate objective")
            _same(history["dual_residual_frobenius"], np.linalg.norm(_adjoin(y) + snew - C, "fro"), "iterate residual")
            _same(history["clipping_to_v_error_bound"], np.sum(np.abs(y - yraw)), "clipping discrepancy")
            _same(history["tomography_to_v_input_error_bound_conditional"], yrecord.get("entry_error_l1_bound_conditional", 0), "tomography input error")
            if history["quantum_update_profiles"] != len(order) or history["classical_iterate_entries_written"] != 10:
                raise VerificationError("Committed full-entry/profile count differs")
            completed.append({"x": xnew.copy(), "s": snew.copy(), "y": y.copy()})
            x, s = xnew, snew
        else:
            break
    captured_ids = [row["id"] for row in profiles]
    if captured_ids != expected_ids[:len(captured_ids)] or not set(pmap) <= set(expected_ids):
        raise VerificationError("Captured instrument order is not the original valid prefix")
    if set(program_reports) != set(pmap) or len(completed) != len(histories):
        raise VerificationError("Retained program/history was not independently replayed")
    if controller["completed_iterations"] != len(completed):
        raise VerificationError("Completed iteration count differs")
    unknown = validate_attempt_ledger(profile_map, programs, construction_map, attempt_map, expected_ids, cfg["shots"])
    full = len(completed) == 8 and controller.get("stop") is None
    if controller["full_prescribed_controller_completed"] != (len(histories) == 8):
        raise VerificationError("Raw full-controller flag differs from history")
    if not full and type(controller.get("stop")) is not dict:
        raise VerificationError("Partial capture has no retained stop reason")
    if controller["complete_workload_primitive_counts"] != dict(workloads):
        raise VerificationError("N-weighted workload differs")
    trials = sum(r["model_samples"] for r in profiles)
    if controller["modeled_quantum_trials"] != trials or controller["retained_literal_operations"] != budget.operations:
        raise VerificationError("Trial/retained primitive totals differ")
    known_trial_bounds = [trials, trials + len(unknown) * cfg["shots"]]
    if controller["modeled_trial_accounting_complete"] != (not unknown):
        raise VerificationError("Unknown-draw completeness flag differs")
    if controller["modeled_quantum_trial_bounds"] != known_trial_bounds or set(controller["unrecorded_sampling_progress_instruments"]) != set(unknown):
        raise VerificationError("Unknown-draw workload bounds differ")
    if unknown:
        full = False
    upper_workload = Counter(workloads)
    upper_depth = repeated_depth
    for identifier in unknown:
        for gate, quantity in programs[identifier]["primitive_counts"].items():
            upper_workload[gate] += quantity * cfg["shots"]
        upper_depth += programs[identifier]["dependency_depth"] * cfg["shots"]
    evaluation = recovery = None
    if completed:
        means = {name: np.mean([row[name] for row in completed], axis=0) for name in ("x", "s", "y")}
        for name in means:
            _same(controller["averaged_output"][name], means[name], "averaged:" + name)
            _same(controller["last_iterate"][name], completed[-1][name], "last:" + name)
        evaluation = _evaluate(means["x"], means["y"], means["s"], cfg["target_error"])
        _same(controller["averaged_output"]["dual_objective"], evaluation["dual_objective"], "averaged objective")
        _same(controller["averaged_output"]["dual_residual_frobenius"], evaluation["dual_residual_frobenius"], "averaged residual")
        for name in ("dual_objective_excess", "dual_residual_frobenius", "primal_objective", "primal_residual_l2"):
            _same(case["evaluation"][name], evaluation[name], "evaluation:" + name)
        if case["evaluation"]["target_met"] != evaluation["target_met"]:
            raise VerificationError("Raw target criterion differs")
        if case["evaluation"]["full_case_target_met"] != (evaluation["target_met"] and len(histories) == 8):
            raise VerificationError("Raw full target flag differs")
        recovery = rounded_recovery(means["x"], means["y"], means["s"])
    if full and controller["controller_wall_seconds"] >= cfg["max_wall_seconds"]:
        full = False
    source_exit_pins = {p.name: _sha(p.read_bytes()) for p in (verifier_path, engine_path)}
    if source_exit_pins != source_entry_pins:
        raise VerificationError("Verifier/engine source changed during replay")
    usage = resource.getrusage(resource.RUSAGE_SELF)
    report = {"schema": "openquantum.optimization.qadmm-verification.v1",
              "status": "VERIFIED_FULL_CONTROLLER" if full else "VERIFIED_RETAINED_PARTIAL_PREFIX",
              "verification_passed": True, "full_controller_verified": full,
              "require_full_satisfied": bool(full or not require_full), "completed_iterations": len(completed),
              "sampled_profiles_verified": len(profiles), "retained_programs_verified": len(programs),
              "retained_complete_operations": budget.operations, "modeled_quantum_trials": trials,
              "modeled_trial_bounds": known_trial_bounds, "unknown_draw_instruments": unknown,
              "modeled_complete_workload": dict(workloads), "serial_repeated_dependency_depth": repeated_depth,
              "modeled_workload_lower_bound": dict(workloads), "modeled_workload_upper_bound": dict(upper_workload),
              "workload_accounting_complete": not unknown, "serial_repeated_dependency_depth_upper_bound": upper_depth,
              "programs": program_reports, "maximum_raw_probability_analytic_error": max(numerical_errors, default=0),
              "observed_probability_confidence_intervals_all_cover": all(statistical_checks),
              "raw_evaluation": evaluation, "raw_full_case_target_met": case.get("evaluation", {}).get("full_case_target_met", False),
              "recovered_rounded_output": recovery, "stop": controller.get("stop"),
              "manifest_sha256": manifest_sha256, "archive_sha256": archive_sha256,
              "source_sha256": source_entry_pins[verifier_path.name], "source_entry_exit_pins_match": True,
              "source_pins": source_entry_pins, "numpy": np.__version__, "python": platform.python_version(),
              "qasm_authentication": {"decompressed_bytes": qasm_authenticated_bytes, "SHA_and_gzip_budget_checked": True, "semantic_replay": False},
              "wall_seconds": time.monotonic() - started, "self_cpu_seconds": usage.ru_utime + usage.ru_stime,
              "self_peak_rss_bytes": int(usage.ru_maxrss if sys.platform == "darwin" else usage.ru_maxrss * 1024),
              "limits": {"wall_seconds": wall_seconds, "wires": 12, "per_program_operations": MAX_OPERATIONS,
                         "aggregate_operations": MAX_TOTAL_OPERATIONS, "observed_self_RSS_threshold_bytes": MAX_OWN_RSS},
              "evidence_scope": "Independent literal/Born/binomial/controller replay for the fixed condition4 problem; optimization success is separate.",
              "physical_synthesis_formal_or_generic_paper_acceptance": False,
              "resource_exclusions": ["Clifford+T rotation synthesis", "routing/hardware operation durations", "fault-tolerant factories/code", "unobserved allocator peaks", "generic optimal QLS/QSVT/advanced tomography"]}
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture", type=Path, required=True)
    parser.add_argument("--manifest-sha256", required=True)
    parser.add_argument("--archive-sha256", required=True)
    parser.add_argument("--require-full", action="store_true")
    parser.add_argument("--wall-seconds", type=float, default=900)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args(argv)
    if args.report.exists():
        parser.error("A fresh report path is required")
    progress = {}
    try:
        report = verify_capture(args.capture, manifest_sha256=args.manifest_sha256,
                                archive_sha256=args.archive_sha256, require_full=args.require_full,
                                wall_seconds=args.wall_seconds, progress=progress)
        code = 0 if report["require_full_satisfied"] else 2
    except Exception as error:
        report = {"schema": "openquantum.optimization.qadmm-verification.v1", "status": "FAILED",
                  "verification_passed": False, "full_controller_verified": False,
                  "error": type(error).__name__ + ": " + str(error), "verified_progress": progress}
        code = 1
    args.report.parent.mkdir(parents=True, exist_ok=True)
    with args.report.open("x") as handle:
        json.dump(report, handle, indent=2, sort_keys=True, allow_nan=False)
        handle.write("\n")
    print(json.dumps({k: report.get(k) for k in ("status", "full_controller_verified", "completed_iterations", "sampled_profiles_verified", "error")}, sort_keys=True))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
