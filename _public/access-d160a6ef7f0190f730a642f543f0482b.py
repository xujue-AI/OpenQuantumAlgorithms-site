# SPDX-License-Identifier: MIT
"""Constructed Pauli PREPARE/SELECT walks and phase-sensitive controlled walks.

This source is prospective until a fresh source/runtime-bound execution occurs.
The reused vendor constructs the actual logical binary-tree PREPARE and supplies
a newly computed interval weight certificate.  Signed SELECT and both logical
zero-label reflectors are constructed here from emitted native primitives.

The nominal exact signed SELECT is an involution.  Fractional-pi native phase
expansions have stored binary64 angles, so their actual realization is a
separate source-error contract; a small numerical residual is not an exact
Hermitian or physical certificate.  Every literal inverse retains its actual
angle targets.  Data/labels are the target throughout repeated walk calls.

Original MIT implementation.  Reused local vendor lcu.py/qsp_certificate.py are
byte-bound separately; their implementation cites Low--Chuang qubitization and
Gilyen et al. QSVT.  Qiskit 2.6.2 is Apache-2.0.  No dense/eigenvector/power gate
or arbitrary-Hamiltonian optimality claim is introduced by this constructor.
"""
from __future__ import annotations

from fractions import Fraction
import hashlib
import json
import math
from numbers import Real

from . import native
from .vendor import lcu as vendor_lcu
from .vendor import qsp_certificate as vendor_certificate


MAX_DATA_QUBITS = 12
MAX_NONZERO_TERMS = 64
MAX_SOURCE_WIRES = 48
MAX_BODY_PRIMITIVES = 100_000
MAX_LOGICAL_PREPARE_INSTRUCTIONS = 1024


class AccessRefusal(ValueError):
    """The explicit Pauli input or emitted access exceeds its source contract."""


def _need(condition, reason):
    if not condition:
        raise AccessRefusal(reason)


def _fraction_record(value):
    value = Fraction(value)
    return [value.numerator, value.denominator]


def _operations_sha256(operations):
    raw = (json.dumps(operations, sort_keys=True, separators=(",", ":"),
                      allow_nan=False) + "\n").encode()
    return hashlib.sha256(raw).hexdigest()


def _coefficient(value):
    _need(not isinstance(value, bool) and isinstance(value, Real),
          "Pauli coefficients must be real binary64-compatible values")
    try:
        number = float(value)
    except (ValueError, TypeError, OverflowError) as error:
        raise AccessRefusal("Pauli coefficient cannot be represented as finite binary64") from error
    _need(math.isfinite(number), "Pauli coefficient must be finite")
    # An exact integer/Fraction must not silently become a different input.
    if isinstance(value, (int, Fraction)):
        _need(Fraction.from_float(number) == Fraction(value),
              "exact coefficient is not exactly represented by the supplied binary64 input")
    return number


def _terms(full_terms):
    _need(isinstance(full_terms, (list, tuple)) and 1 <= len(full_terms) <= MAX_NONZERO_TERMS,
          "supply one to sixty-four explicit Pauli terms")
    values = []
    width, seen = None, set()
    for item in full_terms:
        if isinstance(item, dict):
            _need(set(item) <= {"coefficient_hex", "coefficient_fraction", "label"}
                  and {"coefficient_hex", "label"} <= set(item),
                  "coefficient records must bind a hexadecimal value and Pauli label")
            _need(isinstance(item["coefficient_hex"], str) and len(item["coefficient_hex"]) <= 80,
                  "bounded hexadecimal coefficient required")
            try:
                coefficient = _coefficient(float.fromhex(item["coefficient_hex"]))
            except (ValueError, TypeError, OverflowError) as error:
                raise AccessRefusal("invalid hexadecimal coefficient") from error
            if "coefficient_fraction" in item:
                pair = item["coefficient_fraction"]
                _need(isinstance(pair, (list, tuple)) and len(pair) == 2
                      and all(type(value) is int and value.bit_length() <= 2048 for value in pair)
                      and pair[1] > 0,
                      "canonical coefficient fraction required")
                _need(Fraction(*pair) == Fraction.from_float(coefficient),
                      "coefficient fraction differs from hexadecimal input")
            label = item["label"]
        else:
            _need(isinstance(item, (list, tuple)) and len(item) == 2,
                  "each Pauli term is a coefficient/label pair")
            coefficient, label = _coefficient(item[0]), item[1]
        _need(isinstance(label, str) and label and not set(label) - set("IXYZ"),
              "Pauli labels must be nonempty IXYZ strings")
        width = len(label) if width is None else width
        _need(len(label) == width and width <= MAX_DATA_QUBITS,
              "Pauli labels must share a width of at most twelve data qubits")
        _need(coefficient != 0 and abs(coefficient) <= 1e4 and label not in seen,
              "nonzero bounded coefficients and unique Pauli labels required")
        seen.add(label)
        values.append((coefficient, label))
    _need(values, "at least one nonzero Pauli term required")
    identity = sum((Fraction.from_float(c) for c, label in values
                    if label == "I" * width), Fraction())
    residual = tuple((c, label) for c, label in values if label != "I" * width)
    _need(residual, "scalar-only Hamiltonians need no qubitization access and are outside this constructor")
    alpha = sum((abs(Fraction.from_float(c)) for c, _ in residual), Fraction())
    try:
        alpha_float = float(alpha)
    except OverflowError as error:
        raise AccessRefusal("residual normalization exceeds the binary64 loader domain") from error
    _need(alpha > 0 and math.isfinite(alpha_float) and alpha_float > 0,
          "finite positive residual normalization required")
    return tuple(values), residual, width, identity, alpha


def _term_records(terms):
    return [{"coefficient_hex": coefficient.hex(),
             "coefficient_fraction": _fraction_record(Fraction.from_float(coefficient)),
             "label": label} for coefficient, label in terms]


def _extend(operations, addition):
    _need(isinstance(addition, list) and len(operations) + len(addition) <= MAX_BODY_PRIMITIVES,
          "emitted body exceeds one hundred thousand primitives")
    operations.extend(addition)


_NAMED_GATES = frozenset({"h", "x", "z", "s", "sdg", "t", "tdg", "cx"})


def _named_recipe(operations, inverse=False):
    _need(type(inverse) is bool, "named recipe inverse flag must be Boolean")
    _need(isinstance(operations, list) and len(operations) <= MAX_BODY_PRIMITIVES,
          "bounded literal named source required")
    _need(all(isinstance(row, dict) and row.get("gate") in _NAMED_GATES
              and set(row) == {"gate", "qubits"}
              for row in operations), "named recipe contains a rotation or unsupported fields")
    canonical = [native.primitive(row["gate"], row["qubits"]) for row in operations]
    _need(canonical == operations, "named source differs from canonical primitives")
    return {"schema": "private.qubitized_energy.named_lowering_recipe.v1",
            "kind": "named_primitives", "inverse": inverse, "operations": canonical,
            "primitive_count": len(canonical), "primitive_sha256": _operations_sha256(canonical),
            "discarded_global_phase": False, "source_or_execution_certificate_issued": False}


def _validate_recipe(recipe, operations):
    _need(isinstance(recipe, dict), "literal lowering recipe required")
    if recipe.get("schema") == "private.qubitized_energy.named_lowering_recipe.v1":
        expected = _named_recipe(recipe.get("operations", []), inverse=recipe.get("inverse"))
        _need(recipe == expected and operations == expected["operations"],
              "named lowering source span differs")
        return native.validate_operations(operations)
    return native.validate_lowering_recipe(recipe, operations)


def _inverse_recipe(recipe):
    if recipe["schema"] == "private.qubitized_energy.named_lowering_recipe.v1":
        return _named_recipe(native.inverse_operations(recipe["operations"]),
                             inverse=not recipe["inverse"])
    arguments = dict(recipe["arguments"])
    if recipe["kind"] == "controlled_ry":
        arguments["angle"] = float.fromhex(arguments.pop("angle_hex"))
    return native.lowering_recipe(recipe["kind"], inverse=not recipe["inverse"], **arguments)


def _append_span(operations, spans, body, recipe, role):
    _validate_recipe(recipe, body)
    start = len(operations)
    _extend(operations, body)
    if body:
        spans.append({"span": [start, len(operations)], "role": role, "recipe": recipe,
                      "validated_before_return": True})


def _emit_named(operations, spans, body, role):
    if body:
        _append_span(operations, spans, body, _named_recipe(body), role)


def _emit_native(operations, spans, kind, role, **arguments):
    makers = {"controlled_x": native.controlled_x, "controlled_y": native.controlled_y,
              "controlled_z": native.controlled_z, "controlled_ry": native.controlled_ry,
              "pattern_phase": native.pattern_phase}
    _need(kind in makers, "unsupported access lowering kind")
    body = makers[kind](**arguments)
    recipe = native.lowering_recipe(kind, **arguments)
    _append_span(operations, spans, body, recipe, role)


def validate_program_lowering(program):
    """Authenticate complete canonical source spans; not a scientific certificate.

    This generic reader also accepts controller inverse-QFT programs carrying
    the same lowering_spans metadata.  It regenerates only bounded native
    recipes, never an access, eigensolve, quantum state or complete trial.
    """
    _need(isinstance(program, dict) and {"name", "width", "operations", "metadata"} <= set(program),
          "plain source program required for lowering validation")
    _need(set(program) <= {"name", "width", "operations", "metadata", "global_phase"}
          and program.get("global_phase", 0) == 0
          and isinstance(program["name"], str) and 0 < len(program["name"]) <= 128,
          "unexpected source effects or unexplained scalar phase")
    _need(type(program["width"]) is int and 1 <= program["width"] <= MAX_SOURCE_WIRES,
          "bounded positive program width required")
    metadata = program["metadata"]
    _need(isinstance(metadata, dict) and metadata.get("global_phase", 0) == 0,
          "source program must have no unexplained global scalar")
    body = native.validate_operations(program["operations"], width=program["width"],
                                      max_operations=MAX_BODY_PRIMITIVES)
    count, counts, digest = len(body), native.operation_counts(body), _operations_sha256(body)
    for key, actual in (("operation_count", count), ("operation_counts", counts),
                        ("operations_sha256", digest)):
        _need(key not in metadata or metadata[key] == actual, "source operation metadata differs")
    spans = metadata.get("lowering_spans")
    _need(isinstance(spans, list) and len(spans) <= MAX_BODY_PRIMITIVES,
          "complete bounded lowering spans required")
    cursor = 0
    for row in spans:
        _need(isinstance(row, dict) and {"span", "role", "recipe"} <= set(row),
              "source lowering span required")
        pair = row["span"]
        _need(isinstance(pair, list) and len(pair) == 2 and all(type(x) is int for x in pair)
              and pair[0] == cursor and cursor < pair[1] <= count,
              "source lowering spans must exactly partition the stream")
        _need(isinstance(row["role"], str) and 0 < len(row["role"]) <= 512,
              "literal bounded source role required")
        _validate_recipe(row["recipe"], body[pair[0]:pair[1]])
        cursor = pair[1]
    _need(cursor == count, "source lowering span coverage differs")
    return {"canonical_lowering_alignment_verified": True, "span_count": len(spans),
            "operation_count": count, "operations_sha256": digest,
            "scope": "canonical source bytes/roles only; no numerical, oracle, backend or physical certificate",
            "scientific_or_physical_acceptance_issued": False}


def _logical_prepare_records(preparation):
    """Capture the actual canonical loader; no opaque preparation is accepted."""
    from qiskit.circuit import ControlledGate
    from qiskit.circuit.library import XGate, RYGate, CRYGate

    _need(preparation.num_clbits == 0 and preparation.num_parameters == 0,
          "PREPARE must be coherent and fully bound")
    _need(float(preparation.global_phase) == 0
          and len(preparation.data) <= MAX_LOGICAL_PREPARE_INSTRUCTIONS,
          "canonical zero-global-phase bounded PREPARE required")
    records = []
    for instruction in preparation.data:
        operation = instruction.operation
        qubits = [preparation.find_bit(q).index for q in instruction.qubits]
        if operation.base_class is XGate:
            _need(len(qubits) == 1 and not operation.params, "canonical X loader operation required")
            records.append({"gate": "x", "qubits": qubits,
                            "canonical_gate_type": "XGate"})
            continue
        base = getattr(operation, "base_gate", operation)
        controls = int(getattr(operation, "num_ctrl_qubits", 0))
        _need(base.base_class is RYGate and len(base.params) == 1
              and len(qubits) == controls + 1,
              "only canonical RY and controlled-RY loader operations are supported")
        _need((controls == 0 and operation.base_class is RYGate)
              or (controls > 0 and operation.base_class in (CRYGate, ControlledGate)),
              "noncanonical controlled-RY loader type")
        angle = float(base.params[0])
        state = int(getattr(operation, "ctrl_state", 0)) if controls else 0
        _need(math.isfinite(angle) and abs(angle) <= 4 and 0 <= state < 2**controls,
              "bounded canonical loader angle/control state required")
        if controls:
            expected = RYGate(angle).control(controls, ctrl_state=state, annotated=False)
            _need(vendor_certificate._same_definition_exact(operation.definition, expected.definition),
                  "loader controlled-RY definition differs from canonical source")
        records.append({"gate": "ry", "qubits": qubits,
                        "controls": qubits[:-1], "target": qubits[-1],
                        "control_state": state, "angle_hex": angle.hex(),
                        "angle_fraction": _fraction_record(Fraction.from_float(angle)),
                        "canonical_gate_type": "RYGate" if controls == 0 else "controlled_RYGate",
                        "source_operation_name": operation.name})
    return records


def _prepare_operations(records, n_data):
    operations, witnesses, spans = [], [], []
    for position, record in enumerate(records):
        start = len(operations)
        if record["gate"] == "x":
            _emit_named(operations, spans,
                        [native.primitive("x", [n_data + record["qubits"][0]])],
                        "logical_prepare_" + str(position) + "_x")
        else:
            _emit_native(operations, spans, "controlled_ry",
                         "logical_prepare_" + str(position) + "_ry",
                         controls=[n_data + q for q in record["controls"]],
                         target=n_data + record["target"],
                         angle=float.fromhex(record["angle_hex"]),
                         control_state=record["control_state"])
        lowered = operations[start:]
        witnesses.append({"logical_position": position, "logical_record": record,
                          "start": start, "stop": len(operations),
                          "operations_sha256": _operations_sha256(lowered),
                          "lowering_recipe": spans[-1]["recipe"],
                          "recipe": "native controlled-RY with exact dyadic target, or named X"})
    return operations, witnesses, spans


def _scalar_minus_identity(n_data):
    _need(n_data > 0, "a real data wire is needed for the explicit scalar phase")
    # Chronological Z X Z X is -I and has no unexplained global-phase record.
    return [native.primitive(gate, [0]) for gate in ("z", "x", "z", "x")]


def _signed_select(residual, n_data, n_index, control=None):
    labels = list(range(n_data, n_data + n_index))
    controls = labels if control is None else labels + [control]
    operations, spans = [], []
    for label_index, (coefficient, pauli) in enumerate(residual):
        zeros = [wire for bit, wire in enumerate(labels) if not label_index & (1 << bit)]
        _emit_named(operations, spans, [native.primitive("x", [wire]) for wire in zeros],
                    "term_" + str(label_index) + "_mask")
        if coefficient < 0:
            if n_index == 0:
                negative = (_scalar_minus_identity(n_data) if control is None
                            else [native.primitive("z", [control])])
                _emit_named(operations, spans, negative, "term_" + str(label_index) + "_negative_scalar")
            else:
                phase_qubits = labels if control is None else [control] + labels
                _emit_native(operations, spans, "pattern_phase",
                             "term_" + str(label_index) + "_negative_phase",
                             qubits=phase_qubits, control_state=(1 << len(phase_qubits)) - 1,
                             pi_fraction=(1, 1))
        for target, letter in enumerate(reversed(pauli)):
            if letter == "I":
                continue
            _emit_native(operations, spans, "controlled_" + letter.lower(),
                         "term_" + str(label_index) + "_pauli_" + str(target) + "_" + letter,
                         controls=controls, target=target)
        _emit_named(operations, spans, [native.primitive("x", [wire]) for wire in reversed(zeros)],
                    "term_" + str(label_index) + "_unmask")
    return operations, spans


def _reflector(n_data, n_index, control=None):
    labels = list(range(n_data, n_data + n_index))
    if not labels:
        # Pi0 is the entire target space.  Both nominal reflectors are identity.
        return [], []
    operations, spans = [], []
    if control is None:
        _emit_named(operations, spans, _scalar_minus_identity(n_data), "reflector_scalar_minus_identity")
        _emit_native(operations, spans, "pattern_phase", "reflector_zero_labels_phase",
                     qubits=labels, control_state=0, pi_fraction=(1, 1))
    else:
        # -I in the active branch is Z(control); labels=0 receives the second -1.
        _emit_named(operations, spans, [native.primitive("z", [control])], "reflector_controlled_scalar")
        _emit_native(operations, spans, "pattern_phase", "reflector_c1_zero_labels_phase",
                     qubits=[control] + labels, control_state=1, pi_fraction=(1, 1))
    return operations, spans


def _component(role, operations, start, source_program=None):
    counts = native.operation_counts(operations)
    result = {"role": role, "name": role, "start": start, "stop": start + len(operations),
              "operation_count": len(operations),
              "operation_counts": counts, "counts": counts,
              "operations_sha256": _operations_sha256(operations)}
    if source_program is not None:
        result["source_program"] = source_program
    else:
        result["inline_source_component"] = True
    return result


def _compose_components(components):
    operations, records, spans = [], [], []
    for role, body, source_program, source_spans in components:
        offset = len(operations)
        records.append(_component(role, body, len(operations), source_program))
        _extend(operations, body)
        for row in source_spans:
            spans.append({**row, "span": [offset + row["span"][0], offset + row["span"][1]],
                          "role": role + ":" + row["role"]})
    return operations, records, spans


def _program(name, width, operations, *, lowering_spans, **metadata):
    _need(type(width) is int and 1 <= width <= MAX_SOURCE_WIRES,
          "bounded positive source program width required")
    body = native.validate_operations(operations, width=width,
                                      max_operations=MAX_BODY_PRIMITIVES)
    program = {"name": name, "width": width, "operations": body,
               "metadata": {"schema": "private.qubitized_energy.access_program.v1",
                            "global_phase": 0, "operation_count": len(body),
                            "operation_counts": native.operation_counts(body),
                            "operations_sha256": _operations_sha256(body),
                            "lowering_spans": lowering_spans,
                            "rotation_synthesis_performed": False,
                            "fresh_numerical_acceptance": False, **metadata}}
    validation = validate_program_lowering(program)
    program["metadata"]["canonical_lowering_alignment_verified"] = True
    program["metadata"]["lowering_validation"] = validation
    return program


def _literal_inverse(program):
    body = native.inverse_operations(program["operations"])
    spans = []
    length = len(body)
    for row in reversed(program["metadata"]["lowering_spans"]):
        start, stop = row["span"]
        spans.append({"span": [length - stop, length - start],
                      "role": "inverse:" + row["role"],
                      "recipe": _inverse_recipe(row["recipe"]),
                      "validated_before_return": True})
    layout = {key: value for key, value in program["metadata"].items()
              if key in {"n_data", "n_index", "data_wires", "label_wires", "control_wire",
                         "labels_retained_between_walk_calls", "label_reset_or_postselection",
                         "actual_fractional_pi_realization_certificate"}}
    inverse = _program(program["name"] + "_inverse", program["width"], body,
                       lowering_spans=spans,
                       **layout,
                       literal_inverse_of=program["name"],
                       literal_inverse_source_sha256=program["metadata"]["operations_sha256"],
                       inverse_is_regenerated_loader=False)
    if "components" in program["metadata"]:
        components, cursor = [], 0
        for row in reversed(program["metadata"]["components"]):
            original = program["operations"][row["start"]:row["stop"]]
            piece = native.inverse_operations(original)
            source = row.get("source_program")
            source = (source.removesuffix("_inverse") if source and source.endswith("_inverse")
                      else source + "_inverse" if source else None)
            components.append(_component("inverse_" + row["role"], piece, cursor, source))
            cursor += len(piece)
        _need(cursor == len(body), "literal inverse component partition differs")
        inverse["metadata"]["components"] = components
    return inverse


def build_access(full_terms, precision=80):
    """Build new concrete source access, without eigenvalue/eigenvector gates.

    Coefficients are exact supplied binary64 values.  Identity is split into
    an exact classical Fraction and never becomes a hidden evolution oracle.
    Labels remain part of the coherent target; the returned source contains no
    label reset or postselection.  Weight certification applies to the actual
    captured logical loader, not its later native realization.
    """
    _need(type(precision) is int and 40 <= precision <= 160,
          "vendor weight precision must be an integer in [40,160]")
    terms, residual, n_data, identity, alpha = _terms(full_terms)
    n_index = (len(residual) - 1).bit_length()
    width, control = n_data + n_index, n_data + n_index
    _need(width + 1 <= MAX_SOURCE_WIRES, "controlled source width exceeds its cap")
    loading = vendor_lcu.build_pauli_lcu(residual)
    _need(loading.n_system == n_data and loading.n_index == n_index,
          "vendor loader layout differs from explicit Pauli input")
    logical_prepare = _logical_prepare_records(loading.prepare)
    loading_certificate = vendor_certificate.certify_prepared_pauli_weights(
        residual, loading.prepare, precision=precision)
    _need(loading_certificate.get("certified") is True
          and loading_certificate["normalization_exact_numerator"] == str(alpha.numerator)
          and loading_certificate["normalization_exact_denominator"] == str(alpha.denominator)
          and loading_certificate["label_qubits"] == n_index
          and loading_certificate["term_count"] == len(residual),
          "fresh loader certificate does not bind this residual input")
    prepare, prepare_witnesses, prepare_spans = _prepare_operations(logical_prepare, n_data)
    unprepare = native.inverse_operations(prepare)
    unprepare_spans = [{"span": [len(prepare) - row["span"][1], len(prepare) - row["span"][0]],
                        "role": "inverse:" + row["role"],
                        "recipe": _inverse_recipe(row["recipe"]),
                        "validated_before_return": True} for row in reversed(prepare_spans)]
    select, select_spans = _signed_select(residual, n_data, n_index)
    controlled_select, controlled_select_spans = _signed_select(residual, n_data, n_index, control)
    reflector, reflector_spans = _reflector(n_data, n_index)
    controlled_reflector, controlled_reflector_spans = _reflector(n_data, n_index, control)
    block, block_components, block_spans = _compose_components([
        ("prepare", prepare, "prepare", prepare_spans), ("select", select, "select", select_spans),
        ("unprepare", unprepare, "prepare_inverse", unprepare_spans)])
    walk, walk_components, walk_spans = _compose_components([
        ("prepare", prepare, "prepare", prepare_spans), ("select", select, "select", select_spans),
        ("unprepare", unprepare, "prepare_inverse", unprepare_spans),
        ("reflector", reflector, "reflector", reflector_spans)])
    controlled_walk, controlled_components, controlled_spans = _compose_components([
        ("prepare", prepare, "prepare", prepare_spans),
        ("controlled_select", controlled_select, None, controlled_select_spans),
        ("unprepare", unprepare, "prepare_inverse", unprepare_spans),
        ("controlled_reflector", controlled_reflector, None, controlled_reflector_spans)])
    scope = {"n_data": n_data, "n_index": n_index,
             "data_wires": list(range(n_data)),
             "label_wires": list(range(n_data, width)),
             "labels_retained_between_walk_calls": True,
             "label_reset_or_postselection": False,
             "actual_fractional_pi_realization_certificate": False}
    programs = {
        "prepare": _program("prepare", width, prepare, lowering_spans=prepare_spans, **scope,
                            acts_only_on_label_wires=True,
                            logical_prepare_records_sha256=_operations_sha256(logical_prepare),
                            logical_lowering_witnesses=prepare_witnesses),
        "select": _program("select", width, select, lowering_spans=select_spans, **scope,
                           nominal_semantics="exact indexed signed Pauli; identity on unused labels",
                           nominal_hermitian_involution=True,
                           actual_hermitian_involution_certified=False),
        "block": _program("block", width, block, lowering_spans=block_spans, **scope, components=block_components,
                          nominal_semantics="P^-1 SELECT P",
                          nominal_hermitian_involution=True,
                          actual_hermitian_involution_certified=False),
        "reflector": _program("reflector", width, reflector, lowering_spans=reflector_spans, **scope,
                              nominal_semantics="2 Pi_zero_labels - I",
                              explicit_scalar_minus_identity=bool(n_index)),
        "walk": _program("walk", width, walk, lowering_spans=walk_spans, **scope, components=walk_components,
                         nominal_semantics="(2 Pi_zero_labels-I) P^-1 SELECT P",
                         nominal_spectral_map="paired +/- acos(residual_energy/alpha)",
                         actual_spectral_map_certified=False),
        "controlled_walk": _program("controlled_walk", width + 1, controlled_walk,
                                    lowering_spans=controlled_spans,
                                    **scope, control_wire=control,
                                    components=controlled_components,
                                    nominal_semantics="control0 I; control1 nominal walk",
                                    unconditional_prepare_unprepare=True,
                                    external_control_on_final_select_actions=True,
                                    conditional_global_minus=("Z(control) in R_c" if n_index
                                                              else "none; R_c is identity when no labels exist"),
                                    nominal_control_zero_identity=True,
                                    actual_control_zero_identity_certified=False),
    }
    for name in tuple(programs):
        programs[name + "_inverse"] = _literal_inverse(programs[name])
    component_bodies = {"prepare": prepare, "unprepare": unprepare, "select": select,
                        "controlled_select": controlled_select, "reflector": reflector,
                        "controlled_reflector": controlled_reflector, "block": block,
                        "walk": walk, "controlled_walk": controlled_walk}
    component_counts = {name: {"operation_count": len(body),
                               "operation_counts": native.operation_counts(body),
                               "operations_sha256": _operations_sha256(body)}
                        for name, body in component_bodies.items()}
    return {"schema": "private.qubitized_energy.constructed_access.v1",
            "n_data": n_data, "n_index": n_index,
            "alpha_fraction": _fraction_record(alpha),
            "identity_fraction": _fraction_record(identity),
            "full_terms": _term_records(terms), "residual_terms": _term_records(residual),
            "programs": programs, "logical_prepare_records": logical_prepare,
            "logical_prepare_records_sha256": _operations_sha256(logical_prepare),
            "loading_certificate": loading_certificate,
            "component_counts": component_counts,
            "source_lowering_witnesses": {
                "prepare_records": prepare_witnesses,
                "nominal_signed_select": "real signed Pauli branches; unused labels identity",
                "nominal_reflector": ("explicit -I and zero-label minus phase" if n_index
                                      else "identity; Pi_zero_labels is the entire target space"),
                "nominal_controlled_reflector": ("Z(control) and c1/zero-label minus phase" if n_index
                                                 else "identity; no controlled reflector phase is emitted"),
                "nominal_and_emitted_fractional_pi_scopes_separate": True,
                "literal_inverse_targets_retained": True},
            "input_semantics": "exact real supplied binary64 coefficients; no eigensolve or SCF in construction",
            "largest_body_primitives": max(len(program["operations"]) for program in programs.values()),
            "all_exported_primitive_occurrences": sum(len(program["operations"]) for program in programs.values()),
            "source_limits": {"data_qubits": MAX_DATA_QUBITS, "nonzero_terms": MAX_NONZERO_TERMS,
                              "wires": MAX_SOURCE_WIRES, "largest_body_primitives": MAX_BODY_PRIMITIVES},
            "labels_retained_between_calls": True, "postselection": False,
            "canonical_lowering_alignment_verified": True,
            "canonical_lowering_alignment_scope": "fresh canonical source/role consistency; not a numerical or physical certificate",
            "source_realization_error_certificate": False,
            "new_numerical_or_hardware_acceptance": False,
            "old_execution_acceptance_transferred": False}
