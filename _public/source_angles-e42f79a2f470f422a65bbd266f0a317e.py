# SPDX-License-Identifier: MIT
"""Independent emitted-angle bridge for structured midpoint Dyson source.

AUTHORING ONLY until a fresh complete source/runtime binding and independently
reviewed bounded invocation exist.  No source builder or numerical library is
imported.  The old sealed rational interval arithmetic is used byte-for-byte.

Each actual closed Gray-Walsh rotation is authenticated from its native gates,
including emitted half/quarter angles, control chronology and literal inverse
signs.  Its effective inactive angles must be exactly zero.  A loader target
is specified by cos(theta/2)=sqrt(L/(L+R)), sin(theta/2)=sqrt(R/(L+R)); no
unjustified inverse-trigonometric enclosure or policy-allocation substitution
is used.  Rational fast targets use exact angle displacement.

This module bounds full angle-unitary differences.  Fixed discrete H/X/Z/S/T
semantics, canonical predicate/sort wiring, the invariant-clean work proof,
and the exact bound source must be joined separately.  This is not a backend,
arbitrary-angle synthesis, physical-fault or generic Low--Wiebe certificate.
"""
from __future__ import annotations

from collections.abc import Mapping
from fractions import Fraction
from math import factorial, isfinite
import hashlib
import json

from .interval_arithmetic import rational_interval, sin_cos, sqrt_interval

BITS = 256
ARITHMETIC_SOURCE_SHA256 = "ecc933200f80f3083fb1d9aef45ceb54ebf3e6d62ca0ac1623817440ca05f89d"
MAX_DATA = 12
MAX_GRID = 16
MAX_DEGREE = 2
MAX_SEGMENTS = 64
MAX_FACTOR_LABELS = 32
MAX_PROOF_WIRES = 64
MAX_PRIMITIVES = 200_000
MAX_AGGREGATE_PRIMITIVES = 1_000_000
MAX_ROTATION_CONTROLS = 2
MAX_INPUT_BITS = 128
MAX_WORKING_BITS = 2048
SOURCE_BUDGET = Fraction(1, 1000)
PROGRAMS = ("Prepare", "Sort", "Select", "Reflection", "InteractionBlock",
            "LabSegment", "Evolution", "ControlledEvolution")
DISCRETE = frozenset({"h", "x", "z", "s", "sdg", "t", "tdg", "cx"})
ROTATIONS = frozenset({"ry", "rz"})
_MISSING = object()


class SourceAngleRefusal(ValueError):
    """A source descriptor, exact context, Gray stream or proof cap differs."""


def _need(condition, reason):
    if not condition:
        raise SourceAngleRefusal(reason)


def _get(value, key, default=_MISSING):
    result = value.get(key, default) if isinstance(value, Mapping) else getattr(value, key, default)
    if result is _MISSING:
        raise SourceAngleRefusal("missing descriptor field: " + key)
    return result


def _int(value, name, low, high):
    _need(type(value) is int and low <= value <= high, name + " integer admission")
    return value


def _sequence(value, name, maximum):
    _need(type(value) in (list, tuple) and len(value) <= maximum, name + " bounded sequence required")
    return tuple(value)


def _plain(value, depth=0):
    """Unwrap passive native FrozenMapping fields without producer callbacks."""
    _need(depth <= 10, "metadata nesting admission")
    if isinstance(value, Mapping):
        _need(len(value) <= 64 and all(type(key) is str for key in value), "plain metadata keys required")
        return {key: _plain(item, depth + 1) for key, item in value.items()}
    fields = getattr(value, "fields", _MISSING)
    if fields is not _MISSING:
        pairs = _sequence(fields, "frozen metadata fields", 64)
        _need(all(type(pair) in (tuple, list) and len(pair) == 2 and type(pair[0]) is str
                  for pair in pairs), "frozen metadata pair shape")
        _need(len({pair[0] for pair in pairs}) == len(pairs), "duplicate frozen metadata key")
        return {key: _plain(item, depth + 1) for key, item in pairs}
    if type(value) in (tuple, list):
        _need(len(value) <= MAX_PRIMITIVES, "metadata sequence admission")
        return [_plain(item, depth + 1) for item in value]
    _need(type(value) in (str, int, float, bool, Fraction, type(None)), "ordinary metadata scalar required")
    return value


def _metadata(value):
    if isinstance(value, Mapping):
        return _plain(value)
    pairs = _sequence(value, "program metadata pairs", 64)
    _need(all(type(pair) in (tuple, list) and len(pair) == 2 and type(pair[0]) is str
              for pair in pairs), "program metadata pair shape")
    _need(len({pair[0] for pair in pairs}) == len(pairs), "duplicate program metadata field")
    return {key: _plain(item) for key, item in pairs}


def _q(value, name="exact rational", maximum=MAX_WORKING_BITS):
    if type(value) is int:
        _need(abs(value).bit_length() <= maximum, name + " integer bit admission")
        value = Fraction(value)
    elif isinstance(value, Mapping):
        _need(type(value) is dict and set(value) == {"numerator", "denominator"}, name + " rational record fields")
        numerator, denominator = value["numerator"], value["denominator"]
        _need(type(numerator) is int and type(denominator) is int and denominator > 0,
              name + " rational components")
        _need(max(abs(numerator).bit_length(), denominator.bit_length()) <= maximum,
              name + " rational bit admission")
        value = Fraction(numerator, denominator)
        _need((value.numerator, value.denominator) == (numerator, denominator), name + " normalized record required")
    _need(type(value) is Fraction and max(abs(value.numerator).bit_length(),
                                         value.denominator.bit_length()) <= maximum,
          name + " exact Fraction admission")
    return value


def rational_record(value):
    value = _q(value)
    return {"numerator": value.numerator, "denominator": value.denominator}


def _config(value):
    if isinstance(value, Mapping):
        _need(type(value) is dict and set(value) == {"n_data", "segments", "grid", "degree",
                                                   "omega", "g", "edge", "t"},
              "canonical eight-field exact config required")
    result = {key: _int(_get(value, key), key, low, high)
              for key, low, high in (("n_data", 1, MAX_DATA), ("segments", 1, MAX_SEGMENTS),
                                     ("grid", 1, MAX_GRID), ("degree", 0, MAX_DEGREE))}
    _need(not result["grid"] & (result["grid"] - 1), "H-only clock grid must be a power of two")
    for key in ("omega", "g", "edge", "t"):
        result[key] = _q(_get(value, key), key, MAX_INPUT_BITS)
        _need(abs(result[key]) <= 8, key + " input magnitude admission")
    _need(result["t"] >= 0, "negative total time")
    return result


def config_record(config):
    cfg = _config(config)
    return {key: rational_record(value) if type(value) is Fraction else value
            for key, value in cfg.items()}


def derive_exact(config):
    """Independent factor probabilities and wire dimensions, with no words."""
    cfg = _config(config)
    n, K, M = cfg["n_data"], cfg["degree"], cfg["grid"]
    terms = []
    if cfg["g"]:
        terms.extend((cfg["g"], (wire,)) for wire in range(n))
    if cfg["edge"]:
        terms.extend((cfg["edge"], (wire, wire + 1)) for wire in range(n - 1))
    _need(len(terms) <= 23, "residual term-table proof admission")
    tau, h = cfg["t"] / cfg["segments"], cfg["t"] / (cfg["segments"] * M)
    lamb = sum((abs(coefficient) for coefficient, _ in terms), Fraction())
    mu = 2 * abs(cfg["omega"]) * (n * abs(cfg["g"]) + 2 * (n - 1) * abs(cfg["edge"]))
    shortcut = "identity" if not cfg["t"] else (None if terms else ("pure_fast" if cfg["omega"] else "identity"))
    a = lamb * tau
    mass = Fraction(1) if shortcut else sum((a**k / factorial(k) for k in range(K + 1)), Fraction())
    _need(shortcut or 1 <= mass <= 2, "normalization-two positive pad admission")
    if shortcut:
        d = q = ell = logical = trace = helper = 0
        degree_probabilities = term_probabilities = (Fraction(1),)
    else:
        d, q, ell = (K + 2).bit_length(), M.bit_length() - 1, (len(terms) - 1).bit_length()
        logical = d + K * (q + ell)
        trace = K * (K - 1) // 2 if q else 0
        comparator_pool = 2 * q + 2 if trace and q >= 2 else 2
        helper = max(2, logical - 3, d - 1, ell + 1, comparator_pool)
        pad = (2 - mass) / 4
        degree_probabilities = tuple(a**k / (2 * factorial(k)) for k in range(K + 1)) + (pad, pad)
        degree_probabilities += (Fraction(),) * ((1 << d) - len(degree_probabilities))
        term_probabilities = tuple(abs(coefficient) / lamb for coefficient, _ in terms)
        term_probabilities += (Fraction(),) * ((1 << ell) - len(term_probabilities))
    _need(1 << d <= MAX_FACTOR_LABELS and 1 << ell <= MAX_FACTOR_LABELS,
          "factor loader table proof cap")
    _need(logical <= 24 and helper <= 24 and n + logical + trace + helper + 1 <= MAX_PROOF_WIRES,
          "structured proof-layout admission")
    for values in (degree_probabilities, term_probabilities):
        _need(sum(values, Fraction()) == 1 and all(value >= 0 for value in values), "factor normalization mismatch")
        for value in values:
            _q(value, "derived probability")
    return {"config": cfg, "terms": tuple(terms), "lambda": lamb, "mu": mu, "tau": tau, "h": h,
            "a": a, "natural_mass": mass, "shortcut": shortcut, "degree_bits": d,
            "clock_bits": q, "term_bits": ell, "logical_bits": logical, "trace_bits": trace,
            "helper_bits": helper, "degree_probabilities": degree_probabilities,
            "term_probabilities": term_probabilities}


def _layout(info, controlled):
    cfg = info["config"]
    cursor = cfg["n_data"]
    def take(width):
        nonlocal cursor
        result = tuple(range(cursor, cursor + width))
        cursor += width
        return result
    degree = take(info["degree_bits"])
    slots = 0 if info["shortcut"] else cfg["degree"]
    clocks = tuple(take(info["clock_bits"]) for _ in range(slots))
    term_registers = tuple(take(info["term_bits"]) for _ in range(slots))
    selectors = degree + tuple(wire for group in clocks for wire in group) + tuple(
        wire for group in term_registers for wire in group)
    traces, helpers = take(info["trace_bits"]), take(info["helper_bits"])
    control = cursor if controlled else None
    cursor += int(controlled)
    return {"data": tuple(range(cfg["n_data"])), "degree": degree, "clock_registers": clocks,
            "term_registers": term_registers, "logical_selectors": selectors, "trace_wires": traces,
            "helper_wires": helpers, "invariant_work": traces + helpers,
            "control": control, "n_qubits": cursor}


def _wires(value, n, name):
    wires = _sequence(value, name, MAX_PROOF_WIRES)
    _need(all(type(wire) is int and 0 <= wire < n for wire in wires) and len(set(wires)) == len(wires),
          name + " injective wire admission")
    return wires


def _native(operation, n):
    if isinstance(operation, Mapping):
        _need(type(operation) is dict and set(operation) == {"name", "wires", "angle", "angle_hex"},
              "canonical four-field native record required")
    name = _get(operation, "name")
    _need(type(name) is str and name in DISCRETE | ROTATIONS, "unsupported proof-native gate")
    wires = _wires(_get(operation, "wires"), n, "native wires")
    _need(len(wires) == (2 if name == "cx" else 1), "native arity differs")
    angle = _get(operation, "angle")
    if name in ROTATIONS:
        _need(type(angle) is float and isfinite(angle) and abs(angle) <= 128, "finite bounded native Float required")
        hexadecimal = _get(operation, "angle_hex")
        _need(type(hexadecimal) is str and hexadecimal == angle.hex(), "native Float/hex join differs")
        exact = Fraction(*angle.as_integer_ratio())
    else:
        _need(angle is None and _get(operation, "angle_hex") is None, "discrete gate has angle witness")
        hexadecimal, exact = None, None
    return {"name": name, "wires": wires, "angle": exact, "hex": hexadecimal}


def _base(record):
    hexadecimal = record["base_float_hex"]
    _need(type(hexadecimal) is str and len(hexadecimal) <= 128, "bounded base Float hex required")
    try:
        value = float.fromhex(hexadecimal)
    except ValueError as error:
        raise SourceAngleRefusal("malformed base Float hex") from error
    _need(isfinite(value) and abs(value) <= 128 and value.hex() == hexadecimal, "canonical finite base Float hex")
    return value, Fraction(*value.as_integer_ratio())


def _recipe(record, info, target):
    kind = record["kind"]
    cfg = info["config"]
    if kind == "loader":
        family = record["family"]
        if family == "degree":
            _need(record["slot"] is None, "degree loader slot must be null")
            width, probabilities = info["degree_bits"], info["degree_probabilities"]
            register = tuple(range(cfg["n_data"], cfg["n_data"] + width))
        else:
            _need(family == "term", "unsupported factor loader family")
            slot = _int(record["slot"], "term loader slot", 0, cfg["degree"] - 1)
            width, probabilities = info["term_bits"], info["term_probabilities"]
            start = cfg["n_data"] + info["degree_bits"] + cfg["degree"] * info["clock_bits"] + slot * width
            register = tuple(range(start, start + width))
        bit = _int(record["target_bit"], "loader target bit", 0, width - 1)
        prefix = _int(record["prefix"], "loader prefix", 0, (1 << (width - bit - 1)) - 1)
        _need(target == register[bit], "loader target wire/context differs")
        start = prefix << (bit + 1)
        left = sum(probabilities[start:start + (1 << bit)], Fraction())
        right = sum(probabilities[start + (1 << bit):start + (1 << (bit + 1))], Fraction())
        _need(_q(record["left_mass"]) == left and _q(record["right_mass"]) == right,
              "loader masses differ from independently derived factors")
        return {"kind": kind, "left": left, "right": right, "family": family}
    _need(kind == "rational", "unsupported ideal-angle recipe")
    role = record["role"]
    direction = _int(record["direction"], "fast direction", -1, 1)
    _need(direction in (-1, 1), "fast direction must be +/-1")
    _need(target < cfg["n_data"], "fast rotation target is not a data wire")
    if role in ("fast_offset", "fast_bit"):
        _need(info["shortcut"] is None, "shortcut cannot contain clock selection")
        _int(record["slot"], "fast slot", 0, cfg["degree"] - 1)
        if role == "fast_offset":
            _need(record["bit"] is None, "offset clock bit must be null")
            base = cfg["omega"] * info["h"]
        else:
            bit = _int(record["bit"], "fast clock bit", 0, info["clock_bits"] - 1)
            base = 2 * cfg["omega"] * info["h"] * (1 << bit)
    else:
        _need(role in ("lab_boundary", "fast_total") and record["slot"] is None and record["bit"] is None,
              "boundary rational context differs")
        base = 2 * cfg["omega"] * (info["tau"] if role == "lab_boundary" else cfg["t"])
    base *= direction
    _need(_q(record["ideal_base"]) == base, "fast angle differs from exact input/clock context")
    return {"kind": kind, "ideal_base": base, "role": role}


def _audit(record, operation, info):
    _need(type(record) is dict, "plain rotation audit required")
    common = {"index", "kind", "base_float_hex", "scale", "paired_inverse"}
    kind = record.get("kind")
    fields = ({"family", "slot", "target_bit", "prefix", "left_mass", "right_mass"}
              if kind == "loader" else {"role", "slot", "bit", "direction", "ideal_base"})
    _need(set(record) == common | fields, "rotation audit fields differ")
    _need(type(record["paired_inverse"]) is bool, "literal inverse audit flag required")
    scale = _q(record["scale"])
    denominator = scale.denominator
    _need(abs(scale.numerator) == 1 and denominator <= 1 << MAX_ROTATION_CONTROLS
          and not denominator & (denominator - 1), "exact signed dyadic Gray scale required")
    value, base = _base(record)
    _need(operation["angle"] == base * scale, "actual half/quarter emission differs from exact base scale")
    if not base:
        negative = record["base_float_hex"].startswith("-") != (scale < 0)
        _need(operation["hex"] == ("-" if negative else "") + "0x0.0p+0", "signed-zero emission differs")
    _need(operation["name"] == ("ry" if kind == "loader" else "rz"), "rotation axis/recipe mismatch")
    desired = _recipe(record, info, operation["wires"][0])
    return {"record": record, "base": base, "depth": denominator.bit_length() - 1,
            "inverse": record["paired_inverse"], "desired": desired}


def _group(checked, start_index, ops, controlled, layout):
    first = checked[start_index]
    depth, inverse = first["depth"], first["inverse"]
    size = 1 << depth
    _need(start_index + size <= len(checked), "incomplete Gray rotation audit group")
    group = checked[start_index:start_index + size]
    common = {key: value for key, value in first["record"].items() if key not in ("index", "scale")}
    _need(all({key: value for key, value in item["record"].items() if key not in ("index", "scale")} == common
              for item in group), "Gray macro audit contexts differ")
    first_rotation = first["record"]["index"]
    start = first_rotation - int(inverse and depth > 0)
    length = 1 if not depth else 2 * size
    _need(start >= 0 and start + length <= len(ops), "Gray macro span admission")
    expected_indices = tuple(start + (1 if inverse and depth else 0) + (2 * j if depth else 0)
                             for j in range(size))
    _need(tuple(item["record"]["index"] for item in group) == expected_indices,
          "actual rotation indices do not form a complete Gray macro")
    gray = tuple(j ^ (j >> 1) for j in range(size))
    targets = {ops[item["record"]["index"]]["wires"][0] for item in group}
    _need(len(targets) == 1, "Gray target changes within macro")
    target = next(iter(targets))
    axis = ops[first_rotation]["name"]
    controls = [None] * depth
    block = ops[start:start + length]
    for j, item in enumerate(group):
        old = size - 1 - j if inverse else j
        sign = (-1 if gray[old].bit_count() & 1 else 1) * (-1 if inverse else 1)
        _need(_q(item["record"]["scale"]) == Fraction(sign, size), "Gray coefficient sign/order differs")
        if depth:
            position = 2 * j if inverse else 2 * j + 1
            gate = block[position]
            _need(gate["name"] == "cx" and gate["wires"][1] == target, "Gray CX target/chronology differs")
            changed = gray[old] ^ gray[(old + 1) % size]
            bit = changed.bit_length() - 1
            if controls[bit] is None:
                controls[bit] = gate["wires"][0]
            _need(controls[bit] == gate["wires"][0], "Gray control map changes within macro")
    _need(all(wire is not None for wire in controls) and len(set(controls)) == depth
          and target not in controls, "Gray controls must be complete and disjoint")
    _need(all(gate["name"] in (axis, "cx") for gate in block), "unexpected gate inside Gray macro")
    if controlled and first["desired"]["kind"] == "rational":
        _need(layout["control"] in controls, "outer control is absent from final fast rotation")
    effective = []
    for branch in range(size):
        parity, angle = 0, Fraction()
        for gate in block:
            if gate["name"] == "cx":
                parity ^= branch >> controls.index(gate["wires"][0]) & 1
            else:
                angle += (-1 if parity else 1) * gate["angle"]
        _need(parity == 0, "Gray control cycle is not closed")
        effective.append(angle)
    active = (-1 if inverse else 1) * first["base"]
    _need(effective[-1] == active and all(value == 0 for value in effective[:-1]),
          "Gray active angle or exact inactive cancellation differs")
    desired = first["desired"]
    if desired["kind"] == "rational":
        ideal = (-1 if inverse else 1) * desired["ideal_base"]
        error = min(Fraction(2), abs(active - ideal) / 2)
    else:
        left, right = desired["left"], desired["right"]
        total = left + right
        ideal_c = sqrt_interval(left / total if total else Fraction(1), BITS)
        ideal_s = sqrt_interval(right / total if total else Fraction(), BITS)
        if inverse:
            ideal_s = -ideal_s
        actual_s, actual_c = sin_cos(active / 2, BITS)
        dc, ds = actual_c - ideal_c, actual_s - ideal_s
        error = min(Fraction(2), sqrt_interval(dc.abs_upper()**2 + ds.abs_upper()**2, BITS).upper)
    return {"start": start, "stop": start + length, "kind": desired["kind"],
            "controls": tuple(controls), "target": target, "inverse": inverse,
            "active_angle": active, "error": error, "inactive_identity_exact": True}, size


def certify_program(program, config=None):
    """Authenticate emitted angle macros and bound their full-unitary errors.

    This routine is a future scientific/exact-arithmetic entry and requires its
    own fresh bounded admission.  A successful report still needs canonical
    source, fixed-gate semantics, invariant-work and input-polynomial joins.
    """
    name = _get(program, "name")
    _need(type(name) is str and 1 <= len(name) <= 64, "bounded literal program name required")
    metadata = _metadata(_get(program, "metadata"))
    actual_config = _get(metadata, "config")
    info = derive_exact(actual_config if config is None else config)
    _need(config_record(actual_config) == config_record(info["config"]), "program/external exact config differs")
    controlled = _get(metadata, "controlled")
    _need(type(controlled) is bool, "literal controlled mode required")
    layout = _layout(info, controlled)
    n = _int(_get(program, "n_qubits"), "allocated proof wires", 1, MAX_PROOF_WIRES)
    _need(n == layout["n_qubits"], "program allocation differs from independent layout")
    stored_layout = _get(metadata, "layout")
    _need(type(stored_layout) is dict, "plain program layout record required")
    for key, value in layout.items():
        expected = [list(group) for group in value] if key in ("clock_registers", "term_registers") else (
            list(value) if type(value) is tuple else value)
        _need(stored_layout.get(key) == expected, "layout role differs: " + key)
    phase = _get(program, "global_phase")
    _need(type(phase) is float and phase.hex() == "0x0.0p+0"
          and _get(program, "global_phase_hex") == phase.hex(), "literal positive-zero global phase required")
    raw_ops = _sequence(_get(program, "operations"), "native operations", MAX_PRIMITIVES)
    ops = tuple(_native(operation, n) for operation in raw_ops)
    records = _sequence(_get(metadata, "rotation_audits"), "rotation audit records", MAX_PRIMITIVES)
    _need(all(type(record) is dict for record in records), "plain rotation audit records required")
    indices = tuple(_int(record.get("index"), "rotation index", 0, len(ops) - 1) for record in records)
    actual_indices = tuple(index for index, operation in enumerate(ops) if operation["name"] in ROTATIONS)
    _need(indices == actual_indices, "every native angle must have exactly one ordered audit")
    checked = tuple(_audit(record, ops[record["index"]], info) for record in records)
    proofs, cursor, last_stop = [], 0, 0
    while cursor < len(checked):
        proof, used = _group(checked, cursor, ops, controlled, layout)
        _need(proof["start"] >= last_stop, "overlapping angle macro spans")
        proofs.append(proof)
        last_stop, cursor = proof["stop"], cursor + used
    whole = min(Fraction(2), sum((proof["error"] for proof in proofs), Fraction()))
    encoded = [{**proof, "controls": list(proof["controls"]),
                "active_angle": rational_record(proof["active_angle"]),
                "error": rational_record(proof["error"])} for proof in proofs]
    digest_raw = json.dumps(encoded, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    return {"schema": "private.structured_dyson.source_angle_program.v1", "name": name,
            "config": config_record(info["config"]), "controlled": controlled, "n_qubits": n,
            "native_primitives": len(ops), "audited_native_rotations": len(indices),
            "audited_rotation_macros": len(proofs), "operator_error_upper": whole,
            "operator_error_upper_record": rational_record(whole), "angle_macros_verified": True,
            "inactive_rotation_identity_exact": all(proof["inactive_identity_exact"] for proof in proofs),
            "angle_proof_sha256": hashlib.sha256(digest_raw).hexdigest(), "angle_proof_records": encoded,
            "arithmetic_bits": BITS, "arithmetic_source_sha256": ARITHMETIC_SOURCE_SHA256,
            "source_budget": rational_record(SOURCE_BUDGET), "source_budget_met": whole <= SOURCE_BUDGET,
            "caller_source_binding_required": True, "canonical_native_stream_join_required": True,
            "fixed_discrete_semantics_assumed_exact": True, "work_zero_invariant_verified_here": False,
            "invariant_work_zero_required": True, "arbitrary_dirty_helper_reflection_theorem_claimed": False,
            "backend_error_verified": False, "synthesis_verified": False, "physical_accuracy_verified": False,
            "execution_authorized_by_report": False}


def certify_access(programs, config=None):
    """Join the canonical named streams, counting every actual occurrence."""
    _need(isinstance(programs, Mapping) and set(programs) == set(PROGRAMS), "canonical eight-program inventory required")
    total = sum(len(_sequence(_get(programs[name], "operations"), "program operations", MAX_PRIMITIVES))
                for name in PROGRAMS)
    _need(total <= MAX_AGGREGATE_PRIMITIVES, "prospective angle-proof aggregate cap exceeded")
    proofs = {name: certify_program(programs[name], config) for name in PROGRAMS}
    _need(all(proofs[name]["name"] == name and proofs[name]["controlled"] is (name == "ControlledEvolution")
              for name in PROGRAMS), "canonical program names or controlled modes differ")
    expected = proofs["Evolution"]["config"]
    _need(all(proof["config"] == expected for proof in proofs.values()), "program exact configs differ")
    standalone, controlled = proofs["Evolution"], proofs["ControlledEvolution"]
    _need(not standalone["controlled"] and controlled["controlled"], "standalone/control modes differ")
    upper = max(standalone["operator_error_upper"], controlled["operator_error_upper"])
    return {"schema": "private.structured_dyson.source_angle_access.v1", "config": expected,
            "source_whole_upper": upper, "source_whole_upper_record": rational_record(upper),
            "source_budget": rational_record(SOURCE_BUDGET), "source_budget_met": upper <= SOURCE_BUDGET,
            "programs": proofs, "standalone": standalone, "controlled": controlled,
            "angle_macros_verified": True, "all_actual_occurrences_counted": True,
            "aggregate_native_primitives": total, "prospective_proof_cap": MAX_AGGREGATE_PRIMITIVES,
            "canonical_native_stream_join_required": True, "caller_source_binding_required": True,
            "same_workspace_invariant_verified_here": False, "same_workspace_invariant_join_required": True,
            "backend_error_verified": False, "synthesis_verified": False, "physical_accuracy_verified": False,
            "execution_authorized_by_report": False}
