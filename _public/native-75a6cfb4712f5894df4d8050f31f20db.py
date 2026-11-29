# SPDX-License-Identifier: MIT
"""Literal native primitives for structured repeated-time Dyson access.

This module authors descriptors only.  It imports no scientific package,
materializes no SDK gate, and provides no execution or synthesis certificate.
The intended gate semantics include exact abstract H/X/Z/S/T and their inverses.
T is a discrete eighth-root-of-unity gate, not a Float approximation to pi/4.
Physical realization, backend numerical error and arbitrary-angle synthesis are
separate, unproved obligations.

The phase-correct 7-T, 6-CX, 2-H Toffoli recipe is the standard decomposition
shown in the primary Qiskit CCX source, ``standard_gates/x.py``.  This is an
original implementation of that mathematical recipe; it copies no diagram or
upstream source body.  The caller must pin the actual package/source provenance
along with this file before executing a bounded check.

Multi-control AND ladders and comparisons have their intended classical action
when the declared helper pool starts clean.  They have a complete unitary
extension on dirty helpers, not a claim of the same predicate on dirty helpers.
Literal inverse streams are always available.  A controlled SELECT must keep
the outer control explicitly on its final data/phase operation; folding it into
a possibly dirty helper and then applying an unconditional gate is invalid.
The Gray-Walsh controlled rotations below use no helper and retain every control.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from decimal import Decimal
from fractions import Fraction
import hashlib
import json
import math
import re


MAX_PRIMITIVES = 200_000
MAX_NATIVE_WIRES = 128
MAX_X_CONTROLS = 64
MAX_ROTATION_CONTROLS = 8
MAX_CLOCK_BITS = 16
MAX_QASM_BYTES = 32 * 1024 * 1024
MAX_ANGLE_LITERAL_BYTES = 1100
NATIVE = frozenset({"h", "x", "z", "s", "sdg", "t", "tdg", "cx", "ry", "rz", "p"})
ROTATIONS = frozenset({"ry", "rz", "p"})


class NativeRefusal(ValueError):
    """A descriptor, mapping, clean-helper contract or source cap is invalid."""


def _need(predicate, message):
    if not predicate:
        raise NativeRefusal(message)


def _wire(value):
    _need(type(value) is int and 0 <= value < MAX_NATIVE_WIRES, "bounded plain wire integer required")
    return value


def _wires(values):
    _need(type(values) in (tuple, list), "wire sequence required")
    _need(len(values) <= MAX_NATIVE_WIRES, "wire sequence exceeds native allocation cap")
    result = tuple(_wire(value) for value in values)
    _need(len(set(result)) == len(result), "wire roles must be injective")
    return result


def _disjoint(*groups):
    flat = tuple(wire for group in groups for wire in group)
    _need(len(set(flat)) == len(flat), "controls, targets and helper roles must be disjoint")


def _pool(values, required, excluded):
    pool = _wires(values)
    _need(len(pool) >= required, "insufficient declared clean helper pool")
    _disjoint(pool, tuple(excluded))
    return pool[:required]


def _plain(value):
    if type(value) is Fraction:
        return {"numerator": value.numerator, "denominator": value.denominator}
    if isinstance(value, dict):
        return {str(key): _plain(item) for key, item in value.items()}
    if isinstance(value, (tuple, list)):
        return [_plain(item) for item in value]
    return value


def _metadata(value):
    if isinstance(value, dict):
        _need(all(type(key) is str for key in value), "metadata keys must be strings")
        return tuple(sorted((key, _freeze(item)) for key, item in value.items()))
    _need(type(value) in (tuple, list), "metadata field pairs required")
    pairs = tuple(value)
    _need(all(type(pair) in (tuple, list) and len(pair) == 2 and type(pair[0]) is str for pair in pairs),
          "metadata field pairs must have string keys")
    _need(len({pair[0] for pair in pairs}) == len(pairs), "metadata keys must be unique")
    return tuple(sorted((pair[0], _freeze(pair[1])) for pair in pairs))


@dataclass(frozen=True)
class FrozenMapping:
    fields: tuple[tuple[str, object], ...]

    def __post_init__(self):
        object.__setattr__(self, "fields", _metadata(self.fields))


def _freeze(value):
    if isinstance(value, FrozenMapping):
        return value
    if isinstance(value, dict):
        return FrozenMapping(_metadata(value))
    if isinstance(value, (tuple, list)):
        return tuple(_freeze(item) for item in value)
    _need(type(value) in (str, int, float, bool, Fraction, type(None)), "metadata must be immutable ordinary data")
    if type(value) is float:
        _need(math.isfinite(value), "finite metadata Float required")
    return value


def _thaw(value):
    if isinstance(value, FrozenMapping):
        return {key: _thaw(item) for key, item in value.fields}
    if type(value) is tuple:
        return [_thaw(item) for item in value]
    return _plain(value)


@dataclass(frozen=True)
class Gate:
    name: str
    wires: tuple[int, ...]
    angle: float | None = None

    def __post_init__(self):
        _need(type(self.name) is str and self.name in NATIVE, "literal native name required")
        wires = _wires(self.wires)
        _need(len(wires) == (2 if self.name == "cx" else 1), "literal native arity differs")
        object.__setattr__(self, "wires", wires)
        if self.name in ROTATIONS:
            _need(type(self.angle) is float and math.isfinite(self.angle), "finite exact binary64 parameter required")
        else:
            _need(self.angle is None, "discrete native gate must have no angle")

    @property
    def angle_hex(self):
        return None if self.angle is None else self.angle.hex()

    def record(self):
        return {"name": self.name, "wires": list(self.wires), "angle": self.angle,
                "angle_hex": self.angle_hex}


Op = Gate


def _ops(values):
    if type(values) in (tuple, list):
        _need(len(values) <= MAX_PRIMITIVES, "native primitive source cap exceeded")
    operations = []
    for operation in values:
        _need(len(operations) < MAX_PRIMITIVES, "native primitive source cap exceeded")
        _need(type(operation) is Gate, "literal Gate descriptors required")
        operations.append(operation)
    return tuple(operations)


@dataclass(frozen=True)
class Program:
    name: str
    n_qubits: int
    operations: tuple[Gate, ...]
    global_phase: float = 0.0
    metadata: tuple[tuple[str, object], ...] = ()

    def __post_init__(self):
        _need(type(self.name) is str and re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,63}", self.name),
              "bounded ordinary program name required")
        _need(type(self.n_qubits) is int and 1 <= self.n_qubits <= MAX_NATIVE_WIRES,
              "bounded allocated native wire count required")
        operations = _ops(self.operations)
        _need(all(max(operation.wires) < self.n_qubits for operation in operations),
              "native operation leaves declared allocation")
        _need(type(self.global_phase) is float and self.global_phase.hex() == "0x0.0p+0",
              "positive-zero program global phase required; emit relative phases as gates")
        object.__setattr__(self, "operations", operations)
        object.__setattr__(self, "metadata", _metadata(self.metadata))

    @property
    def primitive_count(self):
        return len(self.operations)

    @property
    def global_phase_hex(self):
        return self.global_phase.hex()

    @property
    def metadata_record(self):
        return {key: _thaw(value) for key, value in self.metadata}

    def record(self):
        return {"schema": "private.structured_dyson.native_program.v1", "name": self.name,
                "n_qubits": self.n_qubits, "global_phase": self.global_phase,
                "global_phase_hex": self.global_phase_hex,
                "operations": [operation.record() for operation in self.operations],
                "primitive_count": self.primitive_count, "gate_counts": gate_counts(self.operations),
                "metadata": self.metadata_record,
                "native_materialization_performed": False, "angle_bridge_verified": False,
                "synthesis_verified": False, "physical_accuracy_verified": False}

    def qasm(self):
        return program_qasm(self)


def gate_counts(operations):
    return dict(sorted(Counter(operation.name for operation in _ops(operations)).items()))


def inverse_ops(operations):
    """Return the literal inverse stream, including actual signed angles."""
    inverse = {"s": "sdg", "sdg": "s", "t": "tdg", "tdg": "t"}
    return _ops(Gate(inverse.get(operation.name, operation.name), operation.wires,
                     None if operation.angle is None else -operation.angle)
                for operation in reversed(_ops(operations)))


def inverse_program(program, name=None):
    _need(type(program) is Program, "Program required")
    return Program(program.name + "_inverse" if name is None else name, program.n_qubits,
                   inverse_ops(program.operations), metadata={"inverse_of": program.name})


def ccx(a, b, target):
    """Phase-correct exact abstract Toffoli: 7 T/Tdg, 6 CX and 2 H."""
    a, b, target = _wire(a), _wire(b), _wire(target)
    _disjoint((a,), (b,), (target,))
    return _ops((Gate("h", (target,)), Gate("cx", (b, target)), Gate("tdg", (target,)),
                 Gate("cx", (a, target)), Gate("t", (target,)), Gate("cx", (b, target)),
                 Gate("tdg", (target,)), Gate("cx", (a, target)), Gate("t", (b,)),
                 Gate("t", (target,)), Gate("h", (target,)), Gate("cx", (a, b)),
                 Gate("t", (a,)), Gate("tdg", (b,)), Gate("cx", (a, b))))


def mcx(controls, target, scratch=()):
    """X under all positive controls, using a declared clean AND ladder.

    The first c-2 helpers must start zero for the intended c-control action.
    Compute/uncompute uses exact CCX streams and never resets a helper.
    Do not use this dirty-helper extension to hide a required outer control.
    """
    controls, target = _wires(controls), _wire(target)
    _need(len(controls) <= MAX_X_CONTROLS, "multi-X control cap exceeded")
    _disjoint(controls, (target,))
    if not controls:
        return (Gate("x", (target,)),)
    if len(controls) == 1:
        return (Gate("cx", (controls[0], target)),)
    if len(controls) == 2:
        return ccx(controls[0], controls[1], target)
    helpers = _pool(scratch, len(controls) - 2, controls + (target,))
    compute = list(ccx(controls[0], controls[1], helpers[0]))
    for index in range(1, len(helpers)):
        compute.extend(ccx(helpers[index - 1], controls[index + 1], helpers[index]))
    return _ops(tuple(compute) + ccx(helpers[-1], controls[-1], target) + inverse_ops(compute))


def cz(control, target):
    control, target = _wire(control), _wire(target)
    _disjoint((control,), (target,))
    return (Gate("h", (target,)), Gate("cx", (control, target)), Gate("h", (target,)))


def mcz(controls, target, scratch=()):
    """Z under all positive controls; c-2 clean helpers for c>=3."""
    controls, target = _wires(controls), _wire(target)
    _disjoint(controls, (target,))
    if not controls:
        return (Gate("z", (target,)),)
    return _ops((Gate("h", (target,)),) + mcx(controls, target, scratch) + (Gate("h", (target,)),))


def cs(control, target):
    """Exact abstract controlled S, including its control scalar phase."""
    control, target = _wire(control), _wire(target)
    _disjoint((control,), (target,))
    return (Gate("t", (control,)), Gate("t", (target,)), Gate("cx", (control, target)),
            Gate("tdg", (target,)), Gate("cx", (control, target)))


def csdg(control, target):
    return inverse_ops(cs(control, target))


def _controlled_rotation(axis, controls, target, angle):
    controls, target = _wires(controls), _wire(target)
    _need(len(controls) <= MAX_ROTATION_CONTROLS, "Gray-Walsh rotation control cap exceeded")
    _disjoint(controls, (target,))
    _need(axis in ("ry", "rz") and type(angle) is float and math.isfinite(angle),
          "finite literal RY/RZ parameter required")
    if not controls:
        return (Gate(axis, (target,), angle),)
    count = 1 << len(controls)
    base = angle / count
    _need(angle == 0.0 or base != 0.0, "controlled-rotation dyadic scaling underflow refused")
    numerator, denominator = angle.as_integer_ratio()
    scaled_numerator, scaled_denominator = base.as_integer_ratio()
    _need(scaled_numerator * count * denominator == numerator * scaled_denominator,
          "controlled-rotation parameter scaling must be exact dyadic arithmetic")
    operations = []
    for index in range(count):
        gray = index ^ (index >> 1)
        next_index = (index + 1) % count
        next_gray = next_index ^ (next_index >> 1)
        parameter = -base if gray.bit_count() & 1 else base
        operations.append(Gate(axis, (target,), parameter))
        change = gray ^ next_gray
        _need(change > 0 and change & (change - 1) == 0, "closed Gray chronology must flip one control")
        operations.append(Gate("cx", (controls[change.bit_length() - 1], target)))
    return _ops(operations)


def controlled_ry(controls, target, angle, scratch=()):
    """Ancilla-free all-ones controlled RY; compatibility scratch is unused."""
    return _controlled_rotation("ry", controls, target, angle)


def controlled_rz(controls, target, angle, scratch=()):
    """Ancilla-free all-ones controlled RZ; compatibility scratch is unused."""
    return _controlled_rotation("rz", controls, target, angle)


controlled_ry_walsh = controlled_ry
controlled_rz_walsh = controlled_rz


def mask_flag(register, value, target, scratch=(), extra_controls=()):
    """XOR an exact register equality predicate into target, with clean scratch."""
    register, extra_controls, target = _wires(register), _wires(extra_controls), _wire(target)
    _need(type(value) is int and 0 <= value < (1 << len(register)), "bounded exact equality value required")
    _disjoint(register, extra_controls, (target,))
    masks = tuple(Gate("x", (wire,)) for bit, wire in enumerate(register) if not ((value >> bit) & 1))
    return _ops(masks + mcx(register + extra_controls, target, scratch) + inverse_ops(masks))


equality_xor = mask_flag


def unsigned_gt_xor(left, right, flag, comparison_scratch=(), mcx_scratch=()):
    """XOR ``unsigned(left)>unsigned(right)`` into flag; little-endian inputs.

    For q=0 the predicate is false.  q=1 uses no helper.  For q>=2 the first
    q comparison helpers store bit equalities and the next q-1 store higher-bit
    equality prefixes; one separate MCX helper suffices.  All helpers start
    clean and return clean.  Flag may be an arbitrary input bit.  This is a
    phase-correct reversible predicate, not a measurement or classical oracle.
    """
    left, right, flag = _wires(left), _wires(right), _wire(flag)
    _need(len(left) == len(right) and len(left) <= MAX_CLOCK_BITS, "matched bounded clocks required")
    _disjoint(left, right, (flag,))
    width = len(left)
    if width == 0:
        return ()
    if width == 1:
        masks = (Gate("x", (right[0],)),)
        return masks + ccx(left[0], right[0], flag) + inverse_ops(masks)
    helpers = _pool(comparison_scratch, 2 * width - 1, left + right + (flag,))
    extra = _pool(mcx_scratch, 1, left + right + (flag,) + helpers)
    equal, prefix = helpers[:width], helpers[width:]
    equality = []
    for bit in range(width):
        equality.extend((Gate("x", (equal[bit],)), Gate("cx", (left[bit], equal[bit])),
                         Gate("cx", (right[bit], equal[bit]))))
    prefixes = [Gate("cx", (equal[-1], prefix[-1]))]
    for bit in range(width - 3, -1, -1):
        prefixes.extend(ccx(prefix[bit + 1], equal[bit + 1], prefix[bit]))
    comparison = []
    for bit in range(width - 1, -1, -1):
        controls = (left[bit], right[bit]) + (() if bit == width - 1 else (prefix[bit],))
        mask = (Gate("x", (right[bit],)),)
        comparison.extend(mask + mcx(controls, flag, extra) + inverse_ops(mask))
    return _ops(tuple(equality) + tuple(prefixes) + tuple(comparison)
                + inverse_ops(prefixes) + inverse_ops(equality))


def controlled_swap(control, left, right):
    """Literal Fredkin from two CX and a phase-correct exact CCX."""
    control, left, right = _wire(control), _wire(left), _wire(right)
    _disjoint((control,), (left,), (right,))
    return _ops((Gate("cx", (left, right)),) + ccx(control, right, left) + (Gate("cx", (left, right)),))


def compare_swap(leftclock, rightclock, leftterm, rightterm, activeflag, trace, helperpool):
    """Stable adjacent compare/swap, recording its branch for literal reversal.

    Only strictly greater clocks swap, so equal-time token order is preserved.
    The attached term buses move with their clocks.  With q=1, helperpool[0]
    alone is the clean comparison flag.  For q>=2 the pool needs 2q+1 wires:
    comparison flag, q equalities, q-1 prefixes and one MCX scratch.  This pool
    excludes activeflag and the persistent trace bit.  The active flag, when
    present, is a positive control; its degree-prefix predicate is prepared by
    the caller without the outer control.  Comparison helpers return clean
    before swaps.  Trace remains and is erased by the literal inverse sort.
    """
    leftclock, rightclock = _wires(leftclock), _wires(rightclock)
    leftterm, rightterm, trace = _wires(leftterm), _wires(rightterm), _wire(trace)
    _need(len(leftclock) == len(rightclock) and len(leftterm) == len(rightterm), "matched token buses required")
    active = () if activeflag is None else (_wire(activeflag),)
    _disjoint(leftclock, rightclock, leftterm, rightterm, active, (trace,))
    width = len(leftclock)
    _need(width <= MAX_CLOCK_BITS, "clock comparison width cap exceeded")
    if width == 0:
        return ()
    required = 1 if width == 1 else 2 * width + 1
    pool = _pool(helperpool, required, leftclock + rightclock + leftterm + rightterm + active + (trace,))
    comparison_flag = pool[0]
    comparator_helpers = () if width == 1 else pool[1:2 * width]
    extra = () if width == 1 else pool[2 * width:2 * width + 1]
    compute = unsigned_gt_xor(leftclock, rightclock, comparison_flag, comparator_helpers, extra)
    trace_update = mcx(active + (comparison_flag,), trace, extra)
    swaps = []
    for left, right in zip(leftclock + leftterm, rightclock + rightterm):
        swaps.extend(controlled_swap(trace, left, right))
    return _ops(compute + trace_update + inverse_ops(compute) + tuple(swaps))


def exact_decimal(angle):
    _need(type(angle) is float and math.isfinite(angle), "finite binary64 QASM angle required")
    text = format(Decimal.from_float(angle), "f")
    if "." not in text:
        text += ".0"  # Keep a real token and preserve the sign of binary64 zero.
    _need(len(text.encode("ascii")) <= MAX_ANGLE_LITERAL_BYTES, "exact dyadic decimal literal cap exceeded")
    return text


def program_qasm(program):
    _need(type(program) is Program, "Program required")
    lines = ["OPENQASM 3.0;", 'include "stdgates.inc";', f"qubit[{program.n_qubits}] q;"]
    for operation in program.operations:
        wires = ", ".join(f"q[{wire}]" for wire in operation.wires)
        head = operation.name if operation.angle is None else f"{operation.name}({exact_decimal(operation.angle)})"
        lines.append(f"{head} {wires};")
    text = "\n".join(lines) + "\n"
    _need(len(text.encode("ascii")) <= MAX_QASM_BYTES, "native QASM file cap exceeded")
    return text


def canonical_json_bytes(record):
    return (json.dumps(_plain(record), sort_keys=True, indent=2, allow_nan=False) + "\n").encode("utf-8")


def record_pin(record):
    raw = canonical_json_bytes(record)
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}
