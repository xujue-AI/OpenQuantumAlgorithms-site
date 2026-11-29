# SPDX-License-Identifier: MIT
"""Constructed qubitization-QPE trials and folded-energy recovery.

This is prospective source.  No test, circuit or scientific invocation was run
while authoring.  Every controlled power below repeats a fully defined primitive
walk; the source never supplies a dense/powered oracle.  Source construction and
metadata checks do not establish an energy, backend or hardware certificate.
"""
from __future__ import annotations

from copy import deepcopy
from fractions import Fraction
import json
import math
import re
from typing import Callable, Iterator

from . import native


MAX_DATA_QUBITS = 12
MAX_INDEX_QUBITS = 6
MAX_PHASE_BITS = 16
MAX_SOURCE_WIRES = 48
MAX_TRIALS = 4095
MAX_BODY_OPERATIONS = 100_000
MAX_TRIAL_EVENTS = 4096
MAX_EXPANDED_PRIMITIVES = 10**12
MAX_QASM_BYTES = 64 * 1024**2
MAX_FLAT_EVENTS = 200_000
MAX_FRACTION_BITS = 4096
TRIAL_SCHEMA = "private.qubitized_energy.trial_source.v1"
WORKLOAD_SCHEMA = "private.qubitized_energy.workload_source.v1"


class ControllerRefusal(ValueError):
    """The supplied source, record or requested materialization is unsupported."""


def _need(ok: bool, reason: str) -> None:
    if not ok:
        raise ControllerRefusal(reason)


def _integer(value, name: str, low: int, high: int) -> int:
    _need(type(value) is int and low <= value <= high,
          f"{name} must be an integer in [{low},{high}]")
    return value


def _pair(value, name: str, *, positive: bool = False) -> list[int]:
    """Require an exact authoritative rational, never silently cast a float."""
    if type(value) is Fraction:
        numerator, denominator = value.numerator, value.denominator
    else:
        _need(type(value) in (list, tuple) and len(value) == 2,
              name + " must be a numerator/denominator pair")
        numerator, denominator = value
    _need(type(numerator) is int and type(denominator) is int and denominator > 0
          and abs(numerator).bit_length() <= MAX_FRACTION_BITS
          and denominator.bit_length() <= MAX_FRACTION_BITS,
          name + " must be a bounded exact rational pair")
    result = Fraction(numerator, denominator)
    _need(not positive or result > 0, name + " must be positive")
    return [result.numerator, result.denominator]


def _bounded_metadata(value) -> None:
    """Plain metadata only; avoid deepcopy of arbitrary objects or cycles."""
    pending = [(value, 0, False)]
    ancestors = set()
    nodes = 0
    text_bytes = 0
    while pending:
        item, depth, exiting = pending.pop()
        if exiting:
            ancestors.remove(id(item))
            continue
        nodes += 1
        _need(nodes <= 200_000 and depth <= 16, "source metadata size/depth cap")
        if type(item) in (list, dict):
            identifier = id(item)
            _need(identifier not in ancestors, "source metadata cycles unsupported")
            ancestors.add(identifier)
            children = item if type(item) is list else list(item.values())
            if type(item) is dict:
                _need(all(type(key) is str and 0 < len(key) <= 256 for key in item),
                      "bounded metadata keys required")
                text_bytes += sum(len(key.encode()) for key in item)
            _need(len(pending) + len(children) <= 200_000, "source metadata queue cap")
            pending.append((item, depth, True))
            pending.extend((child, depth + 1, False) for child in children)
        elif type(item) is int:
            _need(abs(item).bit_length() <= MAX_FRACTION_BITS, "metadata integer bit cap")
        elif type(item) is float:
            _need(math.isfinite(item), "finite metadata scalar required")
        elif type(item) is str:
            _need(len(item.encode()) <= 1024 * 1024, "metadata text cap")
            text_bytes += len(item.encode())
        else:
            _need(item is None or type(item) is bool, "plain JSON-compatible metadata required")
        _need(text_bytes <= 16 * 1024**2, "aggregate metadata text cap")


def _same_plain_value(actual, expected) -> bool:
    """Canonical metadata needs exact nested types, not numeric aliases.

    Callers bound and validate plain metadata before using this comparator.
    Python equality alone treats False as 0 and 1.0 as 1 inside containers.
    """
    if type(actual) is not type(expected):
        return False
    if type(expected) is dict:
        return set(actual) == set(expected) and all(
            _same_plain_value(actual[key], value) for key, value in expected.items())
    if type(expected) is list:
        return len(actual) == len(expected) and all(
            _same_plain_value(left, right) for left, right in zip(actual, expected))
    return actual == expected


def _zero_global_phase(program: dict) -> None:
    """Unexplained scalar phases are not discarded at a controlled interface."""
    metadata = program.get("metadata", {})
    for container in (program, metadata):
        for key in ("global_phase", "global_phase_hex"):
            if key not in container:
                continue
            value = container[key]
            if type(value) is str:
                try:
                    value = float.fromhex(value)
                except (ValueError, OverflowError) as error:
                    raise ControllerRefusal("malformed global phase") from error
            _need(type(value) in (int, float) and value == 0
                  and (type(value) is int or math.isfinite(value)),
                  "unexplained program global phase is unsupported")
        if "global_phase_fraction" in container:
            _need(_pair(container["global_phase_fraction"], "global phase")[0] == 0,
                  "unexplained program global phase is unsupported")


def _program(program, width: int, name: str) -> dict:
    _need(type(program) is dict and set(program) <=
          {"name", "width", "operations", "metadata", "global_phase", "global_phase_hex", "global_phase_fraction"}
          and {"name", "width", "operations"} <= set(program),
          name + " must be a fully defined primitive program")
    _need(type(program["name"]) is str and 0 < len(program["name"]) <= 128
          and not any(ord(char) < 32 for char in program["name"]),
          "bounded program name required")
    _need(program["width"] == width and type(program["width"]) is int,
          name + " wire layout differs")
    _need(type(program["operations"]) is list and 0 < len(program["operations"]) <= MAX_BODY_OPERATIONS,
          name + " needs a bounded nonempty primitive body")
    metadata = program.get("metadata", {})
    _need(type(metadata) is dict, "plain program metadata required")
    _bounded_metadata(metadata)
    _zero_global_phase(program)
    operations = _native_operations(program["operations"], width)
    result = {"name": program["name"], "width": width,
              "operations": operations, "metadata": deepcopy(metadata)}
    return result


def _native_operations(operations, width: int) -> list[dict]:
    try:
        return native.validate_operations(operations, width=width,
                                          max_operations=MAX_BODY_OPERATIONS)
    except (TypeError, ValueError) as error:
        raise ControllerRefusal("unsupported primitive source: " + str(error)) from error


def _events(events, width: int, body_width: int) -> list[dict]:
    _need(type(events) is list and len(events) <= MAX_TRIAL_EVENTS,
          "bounded plain trial events required")
    result = []
    for event in events:
        _need(type(event) is dict and type(event.get("kind")) is str,
              "plain typed source event required")
        kind = event["kind"]
        if kind == "gate":
            _need(set(event) == {"kind", "primitive"}, "primitive gate event schema differs")
            operations = _native_operations([event["primitive"]], width)
            result.append({"kind": kind, "primitive": operations[0]})
        elif kind == "repeat":
            _need(set(event) == {"kind", "program", "qubits", "repeat"}
                  and event["program"] == "controlled_walk"
                  and type(event["program"]) is str,
                  "fully defined controlled-walk repeat required")
            mapping = event["qubits"]
            _need(type(mapping) is list and len(mapping) == body_width
                  and all(type(wire) is int and 0 <= wire < width for wire in mapping)
                  and len(set(mapping)) == len(mapping),
                  "injective repeat wire map required")
            count = _integer(event["repeat"], "repeat count", 1, 2**MAX_PHASE_BITS)
            result.append({"kind": kind, "program": "controlled_walk",
                           "qubits": list(mapping), "repeat": count})
        elif kind == "reset":
            _need(set(event) == {"kind", "wire"}, "reset event schema differs")
            result.append({"kind": kind,
                           "wire": _integer(event["wire"], "reset wire", 0, width - 1)})
        elif kind == "measure":
            _need(set(event) == {"kind", "wire", "clbit"}, "measure event schema differs")
            result.append({"kind": kind,
                           "wire": _integer(event["wire"], "readout wire", 0, width - 1),
                           "clbit": _integer(event["clbit"], "readout bit", 0, width - 1)})
        else:
            raise ControllerRefusal("unknown source event or opaque oracle")
    return result


def _geometry(access, phase_bits: int, initial_basis: int) -> tuple[int, int, int, int]:
    _need(type(access) is dict, "constructed access bundle required")
    n = _integer(access.get("n_data"), "data width", 1, MAX_DATA_QUBITS)
    m = _integer(access.get("n_index"), "selector width", 0, MAX_INDEX_QUBITS)
    b = _integer(phase_bits, "phase_bits", 1, MAX_PHASE_BITS)
    width = n + m + b
    _need(width <= MAX_SOURCE_WIRES, "complete source width exceeds cap")
    _integer(initial_basis, "initial_basis", 0, 2**n - 1)
    return n, m, b, width


def _protocol_events(n: int, m: int, b: int, initial_basis: int,
                     qft_operations: list[dict]) -> list[dict]:
    width, target_width = n + m + b, n + m
    events = [{"kind": "reset", "wire": wire} for wire in range(width)]
    events += [{"kind": "gate", "primitive": native.primitive("x", [wire])}
               for wire in range(n) if initial_basis & (1 << wire)]
    events += [{"kind": "gate", "primitive": native.primitive("h", [target_width + bit])}
               for bit in range(b)]
    events += [{"kind": "repeat", "program": "controlled_walk",
                "qubits": list(range(target_width)) + [target_width + bit],
                "repeat": 2**bit} for bit in range(b)]
    events += [{"kind": "gate", "primitive": operation}
               for operation in qft_operations]
    events += [{"kind": "measure", "wire": wire, "clbit": wire}
               for wire in range(width)]
    _need(len(events) <= MAX_TRIAL_EVENTS, "complete trial event count exceeds cap")
    return events


def build_trial(access, phase_bits: int = 10, initial_basis: int = 5) -> dict:
    """One complete fresh-basis QPE trial, with no selector postselection.

    The supplied controlled walk has data then selectors then its highest local
    control.  Clock j is mapped to that control and calls the same body 2**j
    times.  Labels/data survive every call and are measured only at the end.
    """
    n, m, b, width = _geometry(access, phase_bits, initial_basis)
    _need(type(access.get("programs")) is dict
          and "controlled_walk" in access["programs"],
          "actual controlled-walk definition required")
    controlled = _program(access["programs"]["controlled_walk"], n + m + 1,
                          "controlled_walk")
    alpha = _pair(access.get("alpha_fraction"), "alpha", positive=True)
    identity = _pair(access.get("identity_fraction"), "identity")
    clock_wires = list(range(n + m, width))
    qft = native.inverse_qft_operations(clock_wires)
    qft = _native_operations(qft, width)
    recipe = native.lowering_recipe("inverse_qft", qubits=clock_wires)
    try:
        native.validate_lowering_recipe(recipe, qft)
    except (TypeError, ValueError) as error:
        raise ControllerRefusal("inverse-QFT recipe/source span differs") from error
    qft_event_start = width + initial_basis.bit_count() + b + b
    qft_program = {"name": "inverse_qft", "width": width, "operations": qft,
                   "metadata": {"little_endian": True, "swaps_included": True,
                                "clock_wires": clock_wires,
                                "trial_event_span": [qft_event_start, qft_event_start + len(qft)],
                                "lowering_spans": [{"span": [0, len(qft)], "role": "inverse_qft",
                                                    "recipe": recipe, "validated_before_return": True}],
                                "validation_scope": "canonical recipe/source consistency; no execution or error certificate",
                                "global_phase": 0, "source_role": "inverse_qft"}}
    events = _protocol_events(n, m, b, initial_basis, qft)
    calls = 2**b - 1
    expanded = calls * len(controlled["operations"]) + sum(event["kind"] != "repeat" for event in events)
    _need(expanded <= MAX_EXPANDED_PRIMITIVES, "complete trial primitive count exceeds cap")
    return {"schema": TRIAL_SCHEMA, "name": "qubitized_energy_trial",
            "n_data": n, "n_index": m, "phase_bits": b, "width": width,
            "classical_bits": width, "trials": 1, "initial_basis": initial_basis,
            "alpha_fraction": alpha, "identity_fraction": identity,
            "definitions": {"controlled_walk": controlled},
            "inverse_qft_program": qft_program, "events": events,
            "metadata": {"n_data": n, "n_index": m, "phase_bits": b, "trials": 1,
                         "clock_wires": list(range(n + m, width)),
                         "phase_word": "sum(2**j * final_clbit[n_data+n_index+j])",
                         "controlled_walk_occurrences": calls,
                         "largest_individual_power": 2**(b - 1),
                         "full_coherent_walk_exposure": calls,
                         "expanded_primitive_operations": expanded,
                         "initial_resets": width, "final_readouts": width,
                         "initial_data_basis": initial_basis,
                         "basis_x_preparation_gates": initial_basis.bit_count(),
                         "selector_reset_or_postselection_between_calls": False,
                         "all_final_data_selector_outcomes_retained": True,
                         "preparation_inverse_charged_inside_walk": True,
                         "source_sharing": "defined primitive body with integer repetitions",
                         "source_constructed_validation_separate": True,
                         "numerical_execution": False, "physical_estimate": None}}


def validate_trial(plan) -> dict:
    """Reject altered protocol ordering, maps, readout, or undefined bodies."""
    _need(type(plan) is dict and plan.get("schema") == TRIAL_SCHEMA,
          "qubitized-energy trial schema required")
    _need(set(plan) == {"schema", "name", "n_data", "n_index", "phase_bits", "width",
                       "classical_bits", "trials", "initial_basis", "alpha_fraction",
                       "identity_fraction", "definitions", "inverse_qft_program", "events", "metadata"},
          "exact trial source inventory required")
    _need(type(plan["name"]) is str and 0 < len(plan["name"]) <= 128
          and not any(ord(char) < 32 for char in plan["name"]),
          "bounded plain trial name required")
    n = _integer(plan.get("n_data"), "data width", 1, MAX_DATA_QUBITS)
    m = _integer(plan.get("n_index"), "selector width", 0, MAX_INDEX_QUBITS)
    b = _integer(plan.get("phase_bits"), "phase_bits", 1, MAX_PHASE_BITS)
    width = n + m + b
    _need(plan.get("width") == width and type(plan.get("width")) is int
          and plan.get("classical_bits") == width and type(plan.get("classical_bits")) is int
          and plan.get("trials") == 1 and type(plan.get("trials")) is int
          and width <= MAX_SOURCE_WIRES, "trial geometry/readout differs")
    initial = _integer(plan.get("initial_basis"), "initial_basis", 0, 2**n - 1)
    _need(type(plan.get("definitions")) is dict
          and set(plan["definitions"]) == {"controlled_walk"},
          "one fully primitive controlled-walk definition required")
    controlled = _program(plan["definitions"]["controlled_walk"], n + m + 1,
                          "controlled_walk")
    alpha = _pair(plan.get("alpha_fraction"), "alpha", positive=True)
    identity = _pair(plan.get("identity_fraction"), "identity")
    qft_program = _program(plan.get("inverse_qft_program"), width, "inverse_qft")
    clock_wires = list(range(n + m, width))
    canonical_qft = native.inverse_qft_operations(clock_wires)
    _need(qft_program["operations"] == canonical_qft,
          "actual inverse-QFT primitive definition differs")
    _need(_same_plain_value(qft_program["metadata"].get("clock_wires"), clock_wires)
          and qft_program["metadata"].get("little_endian") is True
          and qft_program["metadata"].get("swaps_included") is True,
          "mapped inverse-QFT layout/source convention differs")
    recipe = native.lowering_recipe("inverse_qft", qubits=clock_wires)
    spans = qft_program["metadata"].get("lowering_spans")
    _need(type(spans) is list and len(spans) == 1 and type(spans[0]) is dict
          and set(spans[0]) == {"span", "role", "recipe", "validated_before_return"}
          and type(spans[0]["span"]) is list and len(spans[0]["span"]) == 2
          and all(type(position) is int for position in spans[0]["span"])
          and spans[0]["validated_before_return"] is True
          and type(spans[0]["role"]) is str,
          "typed complete inverse-QFT lowering span required")
    _need(_same_plain_value(spans, [{"span": [0, len(canonical_qft)], "role": "inverse_qft",
                                    "recipe": recipe, "validated_before_return": True}]),
          "complete actual inverse-QFT canonical span differs")
    try:
        native.validate_lowering_recipe(spans[0]["recipe"], qft_program["operations"])
    except (TypeError, ValueError) as error:
        raise ControllerRefusal("inverse-QFT recipe/source span differs") from error
    qft_start = width + initial.bit_count() + b + b
    event_span = qft_program["metadata"].get("trial_event_span")
    _need(type(event_span) is list and len(event_span) == 2
          and all(type(position) is int for position in event_span)
          and event_span == [qft_start, qft_start + len(canonical_qft)],
          "inverse-QFT actual trial-event span differs")
    qft_scope = {"validation_scope": "canonical recipe/source consistency; no execution or error certificate",
                 "global_phase": 0, "source_role": "inverse_qft"}
    _need(all(key in qft_program["metadata"]
              and _same_plain_value(qft_program["metadata"][key], value)
              for key, value in qft_scope.items()),
          "inverse-QFT canonical scope metadata differs")
    expected_events = _protocol_events(n, m, b, initial, canonical_qft)
    events = _events(plan.get("events"), width, n + m + 1)
    _need(events == expected_events,
          "complete trial events, ordering or wire maps differ")
    expected_calls = 2**b - 1
    expanded = expected_calls * len(controlled["operations"]) + sum(event["kind"] != "repeat" for event in expected_events)
    _need(expanded <= MAX_EXPANDED_PRIMITIVES, "complete trial primitive count exceeds cap")
    metadata = plan.get("metadata")
    _need(type(metadata) is dict, "plain trial metadata required")
    _bounded_metadata(metadata)
    expected_fields = {"n_data": n, "n_index": m, "phase_bits": b, "trials": 1,
                       "clock_wires": list(range(n + m, width)),
                       "phase_word": "sum(2**j * final_clbit[n_data+n_index+j])",
                       "controlled_walk_occurrences": expected_calls,
                       "largest_individual_power": 2**(b - 1),
                       "full_coherent_walk_exposure": expected_calls,
                       "expanded_primitive_operations": expanded,
                       "initial_resets": width, "final_readouts": width,
                       "initial_data_basis": initial,
                       "basis_x_preparation_gates": initial.bit_count(),
                       "selector_reset_or_postselection_between_calls": False,
                       "all_final_data_selector_outcomes_retained": True,
                       "preparation_inverse_charged_inside_walk": True,
                       "source_sharing": "defined primitive body with integer repetitions",
                       "source_constructed_validation_separate": True,
                       "numerical_execution": False, "physical_estimate": None}
    _need(all(key in metadata and _same_plain_value(metadata[key], value)
              for key, value in expected_fields.items()), "trial accounting/scope metadata differs")
    result = deepcopy(plan)
    result["definitions"] = {"controlled_walk": controlled}
    result["inverse_qft_program"] = qft_program
    result["events"] = events
    result["alpha_fraction"], result["identity_fraction"] = alpha, identity
    return result


def build_workload(access, phase_bits: int = 10, trials: int = 45,
                   initial_basis: int = 5) -> dict:
    """Serial independent complete trials; width is reused after full reset."""
    rounds = _integer(trials, "trials", 1, MAX_TRIALS)
    _need(rounds % 2 == 1, "an energy median requires an odd complete trial count")
    trial = build_trial(access, phase_bits, initial_basis)
    width = trial["width"]
    expanded = rounds * trial["metadata"]["expanded_primitive_operations"]
    _need(expanded <= MAX_EXPANDED_PRIMITIVES, "complete workload primitive count exceeds cap")
    return {"schema": WORKLOAD_SCHEMA, "name": "qubitized_energy_workload",
            "n_data": trial["n_data"], "n_index": trial["n_index"],
            "phase_bits": trial["phase_bits"], "width": width,
            "classical_bits": rounds * width, "trials": rounds,
            "initial_basis": initial_basis, "alpha_fraction": trial["alpha_fraction"],
            "identity_fraction": trial["identity_fraction"], "trial": trial,
            "metadata": {"n_data": trial["n_data"], "n_index": trial["n_index"],
                         "phase_bits": trial["phase_bits"], "trials": rounds,
                         "complete_trial_repetitions": rounds,
                         "controlled_walk_occurrences": rounds * (2**phase_bits - 1),
                         "largest_individual_power": 2**(phase_bits - 1),
                         "full_coherent_walk_exposure_per_trial": 2**phase_bits - 1,
                         "expanded_primitive_operations": expanded,
                         "peak_source_wires": width,
                         "initializations": rounds * width,
                         "basis_state_preparations": rounds,
                         "basis_x_preparation_gates": rounds * initial_basis.bit_count(),
                         "phase_readouts": rounds * phase_bits,
                         "data_selector_readouts": rounds * (trial["n_data"] + trial["n_index"]),
                         "all_wire_readouts": rounds * width,
                         "classical_record_bits": rounds * width,
                         "classical_median_rank_zero_based": rounds // 2,
                         "classical_insertion_sort_comparisons_upper": rounds * (rounds - 1) // 2,
                         "fresh_full_reset_before_each_trial": True,
                         "selector_reset_or_postselection_between_calls": False,
                         "all_source_records_retained": True,
                         "output_is_energy_not_retained_quantum_state": True,
                         "numerical_execution": False, "physical_estimate": None}}


def validate_workload(plan) -> dict:
    _need(type(plan) is dict and plan.get("schema") == WORKLOAD_SCHEMA,
          "qubitized-energy workload schema required")
    _need(set(plan) == {"schema", "name", "n_data", "n_index", "phase_bits", "width",
                       "classical_bits", "trials", "initial_basis", "alpha_fraction",
                       "identity_fraction", "trial", "metadata"},
          "exact workload source inventory required")
    _need(type(plan["name"]) is str and 0 < len(plan["name"]) <= 128
          and not any(ord(char) < 32 for char in plan["name"]),
          "bounded plain workload name required")
    rounds = _integer(plan.get("trials"), "trials", 1, MAX_TRIALS)
    _need(rounds % 2 == 1, "an energy median requires odd complete trials")
    trial = validate_trial(plan.get("trial"))
    for key in ("n_data", "n_index", "phase_bits", "width", "initial_basis"):
        _need(plan.get(key) == trial[key] and type(plan.get(key)) is int,
              "workload/trial geometry differs")
    _need(plan.get("classical_bits") == rounds * trial["width"]
          and type(plan.get("classical_bits")) is int,
          "workload must retain every trial's all-wire readout bits")
    _need(_pair(plan.get("alpha_fraction"), "alpha", positive=True) == trial["alpha_fraction"]
          and _pair(plan.get("identity_fraction"), "identity") == trial["identity_fraction"],
          "workload/trial energy-normalization inputs differ")
    metadata = plan.get("metadata")
    _need(type(metadata) is dict, "plain workload metadata required")
    _bounded_metadata(metadata)
    expanded = rounds * trial["metadata"]["expanded_primitive_operations"]
    _need(expanded <= MAX_EXPANDED_PRIMITIVES, "complete workload primitive count exceeds cap")
    n, m, b, width = trial["n_data"], trial["n_index"], trial["phase_bits"], trial["width"]
    expected = {"n_data": n, "n_index": m, "phase_bits": b, "trials": rounds,
                "complete_trial_repetitions": rounds,
                "controlled_walk_occurrences": rounds * (2**b - 1),
                "largest_individual_power": 2**(b - 1),
                "full_coherent_walk_exposure_per_trial": 2**b - 1,
                "expanded_primitive_operations": expanded, "peak_source_wires": width,
                "initializations": rounds * width, "basis_state_preparations": rounds,
                "basis_x_preparation_gates": rounds * trial["initial_basis"].bit_count(),
                "phase_readouts": rounds * b, "data_selector_readouts": rounds * (n + m),
                "all_wire_readouts": rounds * width, "classical_record_bits": rounds * width,
                "classical_median_rank_zero_based": rounds // 2,
                "classical_insertion_sort_comparisons_upper": rounds * (rounds - 1) // 2,
                "fresh_full_reset_before_each_trial": True,
                "selector_reset_or_postselection_between_calls": False,
                "all_source_records_retained": True,
                "output_is_energy_not_retained_quantum_state": True,
                "numerical_execution": False, "physical_estimate": None}
    _need(all(key in metadata and _same_plain_value(metadata[key], value)
              for key, value in expected.items()), "workload accounting/scope metadata differs")
    result = deepcopy(plan)
    result["trial"] = trial
    result["alpha_fraction"], result["identity_fraction"] = trial["alpha_fraction"], trial["identity_fraction"]
    return result


def iter_workload_events(plan, *, max_events: int = MAX_FLAT_EVENTS) -> Iterator[dict]:
    """Bounded event expansion; walk repeats remain real source-body repeats."""
    checked = validate_workload(plan)
    limit = _integer(max_events, "max_events", 1, MAX_FLAT_EVENTS)
    trial = checked["trial"]
    _need(checked["trials"] * len(trial["events"]) <= limit,
          "flat event materialization exceeds requested source cap")
    for round_index in range(checked["trials"]):
        for event in trial["events"]:
            item = deepcopy(event)
            if item["kind"] == "measure":
                item["clbit"] += round_index * checked["width"]
            yield item


def extract_phase_word(all_wire_word: int, *, n_data: int, n_index: int,
                       phase_bits: int) -> int:
    n = _integer(n_data, "data width", 1, MAX_DATA_QUBITS)
    m = _integer(n_index, "selector width", 0, MAX_INDEX_QUBITS)
    b = _integer(phase_bits, "phase_bits", 1, MAX_PHASE_BITS)
    _integer(all_wire_word, "all-wire word", 0, 2**(n + m + b) - 1)
    return all_wire_word >> (n + m)


def fold_phase_word(word: int, phase_bits: int) -> int:
    b = _integer(phase_bits, "phase_bits", 1, MAX_PHASE_BITS)
    size = 2**b
    y = _integer(word, "phase word", 0, size - 1)
    return min(y, size - y)


def _check_decoded_energy(record, z: int, b: int) -> dict:
    _need(type(record) is dict and record.get("folded_word") == z
          and type(record.get("folded_word")) is int
          and record.get("phase_bits") == b and type(record.get("phase_bits")) is int,
          "decoder result must bind the selected folded word and phase width")
    interval = record.get("energy_interval")
    _need(type(interval) is dict and set(interval) == {"lower", "upper"},
          "authoritative decoder energy interval required")
    lower, upper = _pair(interval["lower"], "energy lower"), _pair(interval["upper"], "energy upper")
    midpoint = _pair(record.get("energy_midpoint"), "energy midpoint")
    rounding = _pair(record.get("rounding_upper"), "decoder rounding")
    lo, hi, mid, rad = Fraction(*lower), Fraction(*upper), Fraction(*midpoint), Fraction(*rounding)
    _need(lo <= mid <= hi and rad >= 0 and max(mid - lo, hi - mid) <= rad,
          "decoder interval/midpoint/rounding bound disagree")
    _bounded_metadata(record)
    result = deepcopy(record)
    result["energy_interval"] = {"lower": lower, "upper": upper}
    result["energy_midpoint"], result["rounding_upper"] = midpoint, rounding
    return result


def recover_records(all_wire_words, plan, alpha_fraction, identity_fraction,
                    decoder: Callable) -> dict:
    """Recover an energy median from every actual all-wire record.

    No reference energy, target sector, success label or selected-ancilla mask
    is an inference input.  The callback encloses c_I+alpha*cos(2*pi*z/M).
    Its rounding radius is not the full algorithm/hardware error interval.
    """
    checked = validate_workload(plan)
    _need(type(all_wire_words) in (list, tuple)
          and len(all_wire_words) == checked["trials"],
          "recovery requires every configured complete trial record")
    _need(callable(decoder), "explicit interval energy decoder required")
    alpha = _pair(alpha_fraction, "alpha", positive=True)
    identity = _pair(identity_fraction, "identity")
    _need(alpha == checked["alpha_fraction"] and identity == checked["identity_fraction"],
          "recovery normalization/identity differ from the constructed source")
    n, m, b, width = checked["n_data"], checked["n_index"], checked["phase_bits"], checked["width"]
    size, data_mask, selector_mask = 2**b, 2**n - 1, 2**m - 1
    records = []
    for index, value in enumerate(all_wire_words):
        whole = _integer(value, "all-wire word", 0, 2**width - 1)
        phase = whole >> (n + m)
        records.append({"record_index": index, "all_wire_word": whole,
                        "data_word": whole & data_mask,
                        "selector_word": (whole >> n) & selector_mask,
                        "phase_word": phase, "folded_word": min(phase, size - phase)})
    # Stable insertion sort on folded integers; equal values keep source order.
    ordered = [(row["folded_word"], row["record_index"]) for row in records]
    comparisons = moves = 0
    for index in range(1, len(ordered)):
        selected = ordered[index]
        position = index
        while position > 0:
            comparisons += 1
            if ordered[position - 1][0] <= selected[0]:
                break
            ordered[position] = ordered[position - 1]
            moves += 1
            position -= 1
        ordered[position] = selected
    rank = len(ordered) // 2
    z, chosen_index = ordered[rank]
    energy = _check_decoded_energy(decoder(z, b, alpha, identity), z, b)
    return {"schema": "private.qubitized_energy.actual_record_recovery.v1",
            "trials": checked["trials"], "phase_bits": b, "source_width": width,
            "alpha_fraction": alpha, "identity_fraction": identity,
            "records": records, "source_record_count": len(records),
            "record_count": len(records),
            "phase_words": [row["phase_word"] for row in records],
            "folded_words": [row["folded_word"] for row in records],
            "sorted_folded_words": [word for word, _ in ordered],
            "sorted_record_indices": [index for _, index in ordered],
            "median_rank_zero_based": rank, "selected_record_index": chosen_index,
            "median_folded_word": z, "energy": energy,
            "decoder_rule": "c_I + alpha*cos(2*pi*min(y,M-y)/M)",
            "energy_reducer": "odd median of decoded energies",
            "phase_reducer": "odd median after circular cosine folding",
            "insertion_sort_comparisons": comparisons, "insertion_sort_moves": moves,
            "insertion_sort_comparisons_upper": checked["trials"] * (checked["trials"] - 1) // 2,
            "phase_bits_retained": checked["trials"] * b,
            "all_wire_record_bits_retained": checked["trials"] * width,
            "discarded_or_postselected_records": 0,
            "nonzero_selector_or_data_outcomes_discarded": False,
            "source_confidence_certificate_supplied_here": False,
            "physical_or_backend_acceptance_supplied_here": False}


def _operation_line(operation: dict, register: str = "q") -> str:
    return native.render_qasm_operations([operation], register=register).strip()


def _walk_gate_definition(trial: dict) -> list[str]:
    body = trial["definitions"]["controlled_walk"]
    parameters = ", ".join("w" + str(index) for index in range(body["width"]))
    rendered = native.render_qasm_operations(body["operations"], register="q")
    def replace(match):
        index = int(match.group(1))
        _need(0 <= index < body["width"], "definition wire outside controlled body")
        return "w" + str(index)
    rendered = re.sub(r"\bq\[(\d+)\]", replace, rendered)
    _need("q[" not in rendered, "unmapped wire in controlled-walk definition")
    return ["gate qe_controlled_walk " + parameters + " {",
            *["  " + line for line in rendered.splitlines()], "}"]


def _event_lines(trial: dict, *, indentation: str = "", trial_index: str | None = None) -> list[str]:
    lines = []
    width = trial["width"]
    repeat_index = 0
    for event in trial["events"]:
        kind = event["kind"]
        if kind == "reset":
            lines.append(indentation + f"reset q[{event['wire']}];")
        elif kind == "gate":
            for line in _operation_line(event["primitive"]).splitlines():
                lines.append(indentation + line)
        elif kind == "repeat":
            wires = ", ".join(f"q[{wire}]" for wire in event["qubits"])
            call = "qe_controlled_walk " + wires + ";"
            if event["repeat"] == 1:
                lines.append(indentation + call)
            else:
                variable = "qe_power_" + str(repeat_index)
                lines += [indentation + f"for int {variable} in [0:{event['repeat'] - 1}] {{",
                          indentation + "  " + call, indentation + "}"]
            repeat_index += 1
        elif kind == "measure":
            classical = str(event["clbit"]) if trial_index is None else f"({trial_index}*{width}+{event['clbit']})"
            lines.append(indentation + f"qe_out[{classical}] = measure q[{event['wire']}];")
        else:
            raise ControllerRefusal("unsupported source event")
    return lines


def _qasm_record(lines: list[str]) -> str:
    source = "\n".join(lines) + "\n"
    _need(len(source.encode()) <= MAX_QASM_BYTES, "macro QASM byte cap exceeded")
    return source


def render_trial_qasm(plan) -> str:
    trial = validate_trial(plan)
    lines = ["OPENQASM 3.0;", 'include "stdgates.inc";',
             "// Constructed source, all walk primitives defined below; no powered oracle.",
             *_walk_gate_definition(trial), f"qubit[{trial['width']}] q;",
             f"bit[{trial['classical_bits']}] qe_out;", *_event_lines(trial)]
    return _qasm_record(lines)


def render_workload_qasm(plan) -> str:
    workload = validate_workload(plan)
    trial = workload["trial"]
    lines = ["OPENQASM 3.0;", 'include "stdgates.inc";',
             "// Every serial trial resets/prepares/measures all wires; every walk occurrence is charged.",
             *_walk_gate_definition(trial), f"qubit[{workload['width']}] q;",
             f"bit[{workload['classical_bits']}] qe_out;",
             f"for int qe_trial in [0:{workload['trials'] - 1}] {{",
             *_event_lines(trial, indentation="  ", trial_index="qe_trial"), "}"]
    return _qasm_record(lines)


def source_json(plan) -> str:
    """Return complete primitive/repetition source, not a numerical result."""
    checked = validate_workload(plan) if type(plan) is dict and plan.get("schema") == WORKLOAD_SCHEMA else validate_trial(plan)
    source = json.dumps(checked, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n"
    _need(len(source.encode()) <= MAX_QASM_BYTES, "source JSON byte cap exceeded")
    return source


def build_qiskit_circuit(plan, *, max_events: int = MAX_FLAT_EVENTS):
    """Materialize only source-body calls and true primitives when explicitly run.

    This function's Qiskit import is deferred until an admitted caller invokes
    it.  The gate object has the complete primitive definition above; it is not
    a matrix gate or a free power.  All powers are repeated append operations.
    Source/numerical/physical verification remains separate.
    """
    workload = validate_workload(plan) if type(plan) is dict and plan.get("schema") == WORKLOAD_SCHEMA else None
    trial = workload["trial"] if workload is not None else validate_trial(plan)
    rounds = workload["trials"] if workload is not None else 1
    limit = _integer(max_events, "max_events", 1, MAX_FLAT_EVENTS)
    calls = rounds * (2**trial["phase_bits"] - 1)
    event_occurrences = rounds * sum(event["kind"] != "repeat" for event in trial["events"]) + calls
    body_operations = len(trial["definitions"]["controlled_walk"]["operations"])
    _need(event_occurrences + body_operations <= limit,
          "circuit definition/call/event materialization exceeds cap")
    from qiskit import QuantumCircuit

    def append_primitive(circuit, operation):
        name, wires = operation["gate"], operation["qubits"]
        if "angle_hex" in operation:
            getattr(circuit, name)(float.fromhex(operation["angle_hex"]), *wires)
        else:
            getattr(circuit, name)(*wires)

    definition = trial["definitions"]["controlled_walk"]
    body = QuantumCircuit(definition["width"], name="qe_controlled_walk")
    for operation in definition["operations"]:
        append_primitive(body, operation)
    walk_gate = body.to_gate(label="Defined controlled qubitization walk")
    classical_bits = rounds * trial["width"]
    circuit = QuantumCircuit(trial["width"], classical_bits, name="Qubitized H2 energy source")
    for round_index in range(rounds):
        for event in trial["events"]:
            if event["kind"] == "gate":
                append_primitive(circuit, event["primitive"])
            elif event["kind"] == "reset":
                circuit.reset(event["wire"])
            elif event["kind"] == "measure":
                circuit.measure(event["wire"], round_index * trial["width"] + event["clbit"])
            else:
                for _ in range(event["repeat"]):
                    # The fully defined, parameter-fixed body is shared; every
                    # source occurrence still contributes its full quantum work.
                    circuit.append(walk_gate, event["qubits"], copy=False)
    circuit.metadata = {"source_schema": WORKLOAD_SCHEMA if workload is not None else TRIAL_SCHEMA,
                        "n_data": trial["n_data"], "n_index": trial["n_index"],
                        "phase_bits": trial["phase_bits"], "trials": rounds,
                        "controlled_walk_occurrences": calls,
                        "opaque_or_dense_power_oracle": False,
                        "all_wires_reset_each_trial": True,
                        "all_wire_outcomes_retained": True,
                        "numeric_backend_or_physical_certificate": False}
    return circuit
