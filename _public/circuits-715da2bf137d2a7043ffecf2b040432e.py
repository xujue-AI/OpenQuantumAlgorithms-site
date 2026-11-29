# SPDX-License-Identifier: MIT
"""Literal factor-register midpoint Dyson source.

This source is an unexecuted authoring artifact until a complete current
source/runtime binding and an independently reviewed bounded invocation exist.
It constructs no word table, calls no circuit optimizer or simulator, and
contains no supplied-data preparation, reset, readout or postselection.

Degree, clock and term registers are the logical selectors.  Comparator trace
and predicate/AND helpers form an invariant-clean work block for the intended
access: every PREPARE, SELECT and reflection restores that block to zero.
The reflection is on logical selectors only.  Its full dirty-helper completion
is the literal native AND circuit, not I-2 times the full clean embedding.
The OAA theorem therefore applies on the invariant work-zero subspace.

An outer controller is retained explicitly on final data and phase gates.
Internal predicate computation never folds that controller into a helper.
Consequently F^-1 D_c F is identity for c=0 even on dirty helper inputs.
Actual inverse streams, including source Float signs, are used throughout.
"""
from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
import hashlib
import json
import math

from . import model, native


MAX_PROGRAM_PRIMITIVES = 200_000
PROGRAM_NAMES = ("Prepare", "Sort", "Select", "Reflection", "InteractionBlock",
                 "LabSegment", "Evolution", "ControlledEvolution")


class CircuitRefusal(ValueError):
    """A source shape, native count, wire map or audit contract is unsupported."""


def _need(predicate, message):
    if not predicate:
        raise CircuitRefusal(message)


def _rational(value):
    _need(type(value) is Fraction, "intended rotation inputs must remain exact")
    return {"numerator": value.numerator, "denominator": value.denominator}


def _float_angle(value):
    _need(type(value) is Fraction, "source angle must derive from an exact rational")
    angle = float(value)
    _need(math.isfinite(angle), "finite binary64 angle required")
    return angle


@dataclass(frozen=True)
class _Fragment:
    operations: tuple[native.Gate, ...] = ()
    rotation_audits: tuple[dict, ...] = ()


def _fragment(operations=(), audits=()):
    operations, audits = tuple(operations), tuple(audits)
    _need(len(operations) <= MAX_PROGRAM_PRIMITIVES, "literal fragment source cap exceeded")
    return _Fragment(operations, audits)


def _concat(*fragments):
    _need(all(type(fragment) is _Fragment for fragment in fragments), "literal fragments required")
    count = sum(len(fragment.operations) for fragment in fragments)
    _need(count <= MAX_PROGRAM_PRIMITIVES, "composed native program source cap exceeded")
    operations, audits, offset = [], [], 0
    for fragment in fragments:
        operations.extend(fragment.operations)
        audits.extend({**record, "index": record["index"] + offset}
                      for record in fragment.rotation_audits)
        offset += len(fragment.operations)
    return _fragment(operations, audits)


def _inverse(fragment):
    _need(type(fragment) is _Fragment, "literal fragment required")
    count = len(fragment.operations)
    audits = []
    for record in reversed(fragment.rotation_audits):
        scale = record["scale"]
        audits.append({**record, "index": count - 1 - record["index"],
                       "scale": {"numerator": -scale["numerator"],
                                 "denominator": scale["denominator"]},
                       "paired_inverse": not record.get("paired_inverse", False)})
    return _fragment(native.inverse_ops(fragment.operations), audits)


def _repeat(fragment, repetitions):
    _need(type(repetitions) is int and 1 <= repetitions <= model.MAX_SEGMENTS,
          "bounded repetition count required")
    _need(len(fragment.operations) * repetitions <= MAX_PROGRAM_PRIMITIVES,
          "repeated access exceeds its native cap")
    return _concat(*(fragment for _ in range(repetitions)))


def _plain_gate(name, wires):
    return _fragment((native.Gate(name, tuple(wires)),))


def _scratch(layout, excluded=()):
    forbidden = set(excluded)
    return tuple(wire for wire in layout.helpers if wire not in forbidden)


def _mask(layout, register, value, target, extra_controls=()):
    controls = tuple(register) + tuple(extra_controls)
    scratch = _scratch(layout, controls + (target,))
    return _fragment(native.mask_flag(tuple(register), value, target,
                                      scratch=scratch, extra_controls=tuple(extra_controls)))


def _active(config, layout, slot, *, comparison=False):
    """XOR physical-degree membership into the reusable active flag.

    Padding and spare degree codes are excluded explicitly.  The trace/helper
    predicate completion on dirty inputs is still the exact literal circuit.
    """
    threshold = slot + (2 if comparison else 1)
    fragments = [_mask(layout, layout.degree, degree, layout.helpers[0])
                 for degree in range(threshold, config.degree + 1)]
    return _concat(*fragments)


def _controlled_rotation(axis, controls, target, angle, recipe):
    """Emit an ancilla-free closed Gray-Walsh rotation and its exact recipes."""
    controls = tuple(controls)
    _need(axis in ("ry", "rz"), "audited rotation axis required")
    _need(type(angle) is float and math.isfinite(angle), "finite source Float required")
    emit = native.controlled_ry if axis == "ry" else native.controlled_rz
    operations = emit(controls, target, angle)
    audits, ordinal = [], 0
    for index, operation in enumerate(operations):
        if operation.name == axis:
            gray = ordinal ^ (ordinal >> 1)
            sign = -1 if gray.bit_count() & 1 else 1
            audits.append({**recipe, "index": index, "base_float_hex": angle.hex(),
                           "scale": {"numerator": sign, "denominator": 1 << len(controls)},
                           "paired_inverse": False})
            ordinal += 1
        else:
            _need(operation.angle is None, "unexpected unaudited native angle")
    _need(ordinal == 1 << len(controls), "closed Gray-Walsh angle inventory differs")
    return _fragment(operations, audits)


def _loader(config, layout, register, probabilities, *, family, slot):
    """Full high-to-low binary RY tree, charged over the small factor table.

    Each prefix is computed into a clean work flag, followed by an actual
    controlled RY and the literal predicate inverse.  A zero-mass subtree
    receives angle zero as its declared full-unitary completion.  This builds
    the factor register, not a first-column initializer or an enumerated word
    loader.  It never prepares a supplied data input.
    """
    register, probabilities = tuple(register), tuple(probabilities)
    width = len(register)
    _need(len(probabilities) <= 1 << width, "factor probabilities exceed register capacity")
    _need(all(type(value) is Fraction and value >= 0 for value in probabilities),
          "nonnegative exact factor probabilities required")
    _need(sum(probabilities, Fraction()) == 1, "factor probabilities must normalize exactly")
    values = probabilities + (Fraction(),) * ((1 << width) - len(probabilities))
    if not width:
        _need(values == (Fraction(1),), "empty factor register must select its sole label")
        return _fragment()
    pieces = []
    for bit in range(width - 1, -1, -1):
        high = register[bit + 1:]
        for prefix in range(1 << len(high)):
            left = sum((value for label, value in enumerate(values)
                        if label >> (bit + 1) == prefix and not (label >> bit & 1)), Fraction())
            right = sum((value for label, value in enumerate(values)
                         if label >> (bit + 1) == prefix and (label >> bit & 1)), Fraction())
            theta = 0.0 if not left and not right else 2.0 * math.atan2(
                math.sqrt(float(right)), math.sqrt(float(left)))
            _need(math.isfinite(theta), "finite loader source angle required")
            recipe = {"kind": "loader", "family": family, "slot": slot,
                      "target_bit": bit, "prefix": prefix,
                      "left_mass": _rational(left), "right_mass": _rational(right)}
            if high:
                flag = layout.helpers[1]
                predicate = _mask(layout, high, prefix, flag)
                rotation = _controlled_rotation("ry", (flag,), register[bit], theta, recipe)
                pieces.extend((predicate, rotation, _inverse(predicate)))
            else:
                pieces.append(_controlled_rotation("ry", (), register[bit], theta, recipe))
    return _concat(*pieces)


def _prepare(config, layout):
    if model.shortcut(config):
        return _fragment()
    pieces = [_loader(config, layout, layout.degree, model.degree_probabilities(config),
                      family="degree", slot=None)]
    # Every clock and every term slot is loaded even when the degree is zero,
    # below K, or a padding branch.  Inactive factors have total probability 1.
    for clock in layout.clocks:
        pieces.extend(_plain_gate("h", (wire,)) for wire in clock)
    probabilities = model.term_probabilities(config)
    for slot, register in enumerate(layout.term_registers):
        pieces.append(_loader(config, layout, register, probabilities, family="term", slot=slot))
    return _concat(*pieces)


def _sort(config, layout):
    if model.shortcut(config):
        return _fragment()
    schedule = model.comparator_schedule(config)
    _need(len(schedule) == len(layout.traces), "clock-sort trace inventory differs")
    pieces = []
    for (left, right), trace in zip(schedule, layout.traces, strict=True):
        _need(right == left + 1, "stable adjacent comparator required")
        enable = _active(config, layout, left, comparison=True)
        comparator = _fragment(native.compare_swap(
            layout.clocks[left], layout.clocks[right],
            layout.term_registers[left], layout.term_registers[right],
            layout.helpers[0], trace, layout.helpers[1:]))
        pieces.extend((enable, comparator, _inverse(enable)))
    return _concat(*pieces)


def _phase(flag, quarter, control):
    quarter %= 4
    if not quarter:
        return _fragment()
    if control is None:
        return _plain_gate({1: "s", 2: "z", 3: "sdg"}[quarter], (flag,))
    emit = {1: native.cs, 2: native.cz, 3: native.csdg}[quarter]
    return _fragment(emit(control, flag))


def _data_x(flag, target, control):
    return (_plain_gate("cx", (flag, target)) if control is None
            else _fragment(native.ccx(control, flag, target)))


def _fast(config, layout, slot, control):
    """Literal fast conjugation at a binary midpoint; no clock-value table."""
    active, flag = layout.helpers[:2]
    controls = (active,) if control is None else (control, active)
    pieces = []
    offset = config.omega * config.h
    for data in layout.data:
        recipe = {"kind": "rational", "role": "fast_offset", "slot": slot,
                  "bit": None, "direction": 1, "ideal_base": _rational(offset)}
        pieces.append(_controlled_rotation("rz", controls, data, _float_angle(offset), recipe))
    for bit, clock_wire in enumerate(layout.clocks[slot]):
        predicate = _fragment(native.ccx(active, clock_wire, flag))
        final_controls = (flag,) if control is None else (control, flag)
        base = 2 * config.omega * config.h * (1 << bit)
        pieces.append(predicate)
        for data in layout.data:
            recipe = {"kind": "rational", "role": "fast_bit", "slot": slot,
                      "bit": bit, "direction": 1, "ideal_base": _rational(base)}
            pieces.append(_controlled_rotation("rz", final_controls, data,
                                               _float_angle(base), recipe))
        pieces.append(_inverse(predicate))
    return _concat(*pieces)


def _selected_terms(config, layout, slot, control):
    active, flag = layout.helpers[:2]
    pieces = []
    for label, term in enumerate(model.terms(config)):
        predicate = _mask(layout, layout.term_registers[slot], label, flag,
                          extra_controls=(active,))
        pieces.append(predicate)
        pieces.extend(_data_x(flag, data, control) for data in term.wires)
        if term.coefficient < 0:
            pieces.append(_phase(flag, 2, control))
        pieces.append(_inverse(predicate))
    return _concat(*pieces)


def _select(config, layout, controlled):
    if model.shortcut(config):
        return _fragment()
    control = layout.control if controlled else None
    sorting = _sort(config, layout)
    pieces = [sorting]
    for slot in range(config.degree):
        active = _active(config, layout, slot)
        fast = _fast(config, layout, slot, control)
        pieces.extend((active, fast, _selected_terms(config, layout, slot, control),
                       _inverse(fast), _phase(layout.helpers[0], 3, control), _inverse(active)))
    # Physical degree-zero, the positive pad and spare degree codes are idle.
    # The negative pad is a literal matched-label phase and not a global scalar.
    negative_pad = config.degree + 2
    predicate = _mask(layout, layout.degree, negative_pad, layout.helpers[1])
    pieces.extend((predicate, _phase(layout.helpers[1], 2, control), _inverse(predicate),
                   _inverse(sorting)))
    return _concat(*pieces)


def _reflection(config, layout):
    if model.shortcut(config):
        return _fragment()
    selectors = tuple(layout.selectors)
    _need(selectors, "nonshortcut reflection requires logical selectors")
    masks = _concat(*(_plain_gate("x", (wire,)) for wire in selectors))
    phase = _fragment(native.mcz(selectors[:-1], selectors[-1], scratch=layout.helpers))
    return _concat(masks, phase, _inverse(masks))


def _boundary(config, layout, controlled):
    if model.shortcut(config) == "identity":
        return _fragment()
    controls = (layout.control,) if controlled else ()
    base = 2 * config.omega * config.tau
    recipe = {"kind": "rational", "role": "lab_boundary", "slot": None,
              "bit": None, "direction": 1, "ideal_base": _rational(base)}
    return _concat(*(_controlled_rotation("rz", controls, data, _float_angle(base), recipe)
                     for data in layout.data))


def _block(config, layout, controlled):
    prepare = _prepare(config, layout)
    return _concat(prepare, _select(config, layout, controlled), _inverse(prepare))


def _segment(config, layout, controlled):
    shortcut = model.shortcut(config)
    if shortcut:
        return _boundary(config, layout, controlled)
    block = _block(config, layout, controlled)
    reflection = _reflection(config, layout)
    sign = (_plain_gate("z", (layout.control,)) if controlled else
            _concat(_plain_gate("x", (layout.data[0],)), _plain_gate("z", (layout.data[0],)),
                    _plain_gate("x", (layout.data[0],)), _plain_gate("z", (layout.data[0],))))
    # Chronological W, R, W^-1, literal R^-1, W, selected minus, A boundary.
    return _concat(block, reflection, _inverse(block), _inverse(reflection), block,
                   sign, _boundary(config, layout, controlled))


def _program(name, config, layout, fragment, controlled=False, *, stage):
    record = model.config_record(config)
    metadata = {"config": record,
                "config_record": json.dumps(record, sort_keys=True, separators=(",", ":")),
                "layout": layout.record(), "controlled": controlled,
                "control": layout.control if controlled else None, "stage": stage,
                "shortcut": model.shortcut(config),
                "rotation_audits": fragment.rotation_audits,
                "logical_selector_reflection": not model.shortcut(config) and stage in
                    ("reflection", "lab_segment", "evolution"),
                "method_reflection_scope": "logical selectors on invariant work-zero subspace",
                "invariant_work_zero_required": True,
                "helpers_clean_after_program": True,
                "trace_clean_after_program": stage != "clock_sort" or not layout.traces,
                "helpers_and_trace_clean_after_each_component": stage != "clock_sort" or not layout.traces,
                "outer_control_explicit_on_final_operations": controlled,
                "sort_of_physical_active_prefix": stage in
                    ("clock_sort", "select", "block_encoding", "lab_segment", "evolution"),
                "spare_degree_completion": "identity",
                "spare_term_completion": "identity Pauli with per-active-slot -i phase",
                "word_table_enumerated": False,
                "same_workspace_segments": True,
                "data_preparation": False, "reset": False, "readout": False,
                "postselection": False, "compiler_called": False,
                "source_angle_verified": False, "synthesis_verified": False,
                "physical_accuracy_verified": False,
                "general_low_space_theorem_reproduced": False}
    return native.Program(name, layout.n_qubits, fragment.operations, metadata=metadata)


def segment_program(config, controlled=False):
    _need(type(controlled) is bool, "controlled flag must be Boolean")
    layout = model.layout(config, controlled=controlled)
    return _program("ControlledLabSegment" if controlled else "LabSegment", config, layout,
                    _segment(config, layout, controlled), controlled, stage="lab_segment")


def build_access(config, controlled=False):
    _need(type(controlled) is bool, "controlled flag must be Boolean")
    layout = model.layout(config, controlled=controlled)
    segment = _segment(config, layout, controlled)
    return _program("ControlledEvolution" if controlled else "Evolution", config, layout,
                    _repeat(segment, config.segments), controlled, stage="evolution")


def source_programs(config):
    """Construct the bounded named streams; this call does no SDK execution."""
    layout = model.layout(config, controlled=False)
    fragments = {"Prepare": (_prepare(config, layout), "prepare"),
                 "Sort": (_sort(config, layout), "clock_sort"),
                 "Select": (_select(config, layout, False), "select"),
                 "Reflection": (_reflection(config, layout), "reflection"),
                 "InteractionBlock": (_block(config, layout, False), "block_encoding"),
                 "LabSegment": (_segment(config, layout, False), "lab_segment")}
    programs = {name: _program(name, config, layout, fragment, False, stage=stage)
                for name, (fragment, stage) in fragments.items()}
    programs["Evolution"] = build_access(config, controlled=False)
    programs["ControlledEvolution"] = build_access(config, controlled=True)
    _need(tuple(programs) == PROGRAM_NAMES, "canonical source program inventory differs")
    return programs


def build_program(config, name):
    _need(type(name) is str, "literal source program name required")
    if name == "ControlledEvolution":
        return build_access(config, controlled=True)
    if name == "ControlledLabSegment":
        return segment_program(config, controlled=True)
    if name == "ControlledSelect":
        layout = model.layout(config, controlled=True)
        return _program(name, config, layout, _select(config, layout, True), True, stage="select")
    if name == "ControlledInteractionBlock":
        layout = model.layout(config, controlled=True)
        return _program(name, config, layout, _block(config, layout, True), True, stage="block_encoding")
    _need(name in PROGRAM_NAMES, "unsupported literal source program name")
    return source_programs(config)[name]


def inverse_program(program, name=None):
    _need(type(program) is native.Program, "literal native Program required")
    record = program.record()["metadata"]
    fragment = _fragment(program.operations, tuple(record.get("rotation_audits", ())))
    inverse = _inverse(fragment)
    metadata = {**record, "inverse_of": program.name, "rotation_audits": inverse.rotation_audits}
    return native.Program(program.name + "_inverse" if name is None else name,
                          program.n_qubits, inverse.operations, metadata=metadata)


def program_record(program):
    _need(type(program) is native.Program, "literal native Program required")
    return program.record()


def program_bytes(program):
    return (json.dumps(program_record(program), sort_keys=True, separators=(",", ":"),
                       allow_nan=False) + "\n").encode()


def program_pin(program):
    raw = program_bytes(program)
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def preflight(config, controlled=False):
    """Per-access source construction/count admission, separate from simulation.

    This intentionally recounts the emitted source.  It makes no global test
    construction, primitive synthesis, reference-numerics or physical claim.
    A producer must reserve its complete named profiles separately.
    """
    program = build_access(config, controlled=controlled)
    return {"schema": "private.structured_dyson.access_preflight.v1",
            "config": model.config_record(config), "controlled": controlled,
            "n_qubits": program.n_qubits, "native_primitives": len(program.operations),
            "per_access_primitive_cap": MAX_PROGRAM_PRIMITIVES,
            "actual_source_descriptors_constructed": True,
            "word_table_enumerated": False, "SDK_materialization_performed": False,
            "numerical_execution_performed": False,
            "aggregate_profile_reservation_required": True,
            "source_angle_certificate_required": True,
            "synthesis_verified": False, "physical_accuracy_verified": False}
