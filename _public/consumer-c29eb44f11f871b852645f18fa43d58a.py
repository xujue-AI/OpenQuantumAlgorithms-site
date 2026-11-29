# SPDX-License-Identifier: MIT
"""Literal known-input Hadamard consumers for structured controlled Dyson.

Descriptor construction is separate from native interpretation, SDK or shot
execution.  This module imports no numerical package or circuit compiler.
Every complete trial retains all workspace outcomes.  Repetition counts are
unsampled conditional proposals, not hardware confidence certificates.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from fractions import Fraction
import re

from . import model, native

MAX_POWER = 2
MAX_CONSUMER_PRIMITIVES = native.MAX_PRIMITIVES
MAX_TRIAL_PRIMITIVES = MAX_CONSUMER_PRIMITIVES + 2 * model.MAX_SOURCE_WIRES
MAX_PROPOSED_TRIALS = 1_000_000_000
KINDS = frozenset({"zero", "plus_i"})
QUADRATURES = frozenset({"real", "imag"})


class ConsumerRefusal(ValueError):
    """A consumer source, input, wire map or conditional contract is invalid."""


def _need(condition, message):
    if not condition:
        raise ConsumerRefusal(message)


def _integer(value, name, low, high):
    _need(type(value) is int and low <= value <= high,
          f"{name} must be a plain integer in [{low},{high}]")
    return value


def _fraction(value, name, *, positive=False):
    if type(value) is int:
        value = Fraction(value)
    _need(type(value) is Fraction and (value > 0 if positive else value >= 0),
          f"{name} must be an exact nonnegative Fraction")
    _need(max(abs(value.numerator).bit_length(), value.denominator.bit_length()) <= 4096,
          f"{name} exact working rational is too large")
    return value


def _pin(value, name, *, optional=False):
    if value is None and optional:
        return None
    _need(type(value) is str and re.fullmatch(r"[0-9a-f]{64}", value) is not None,
          f"{name} must be an exact SHA256")
    return value


def _metadata(program):
    _need(type(program) is native.Program, "canonical literal Program required")
    return program.record()["metadata"]


def known_input_recipe(config, input_kind="zero"):
    """Exact H/S product recipe on low data wires; no initialization here."""
    _need(type(config) is model.Config, "canonical Config required")
    _need(type(input_kind) is str and input_kind in KINDS, "zero or plus_i input required")
    if input_kind == "zero":
        return ()
    return tuple(operation for wire in range(config.n_data)
                 for operation in (native.Gate("h", (wire,)), native.Gate("s", (wire,))))


def _access(config, program):
    _need(type(config) is model.Config, "canonical Config required")
    layout = model.layout(config, controlled=True)
    _need(type(program) is native.Program and program.n_qubits == layout.n_qubits,
          "controlled access allocation differs from the exact Config")
    record = program.record()
    metadata = record["metadata"]
    _need(metadata.get("controlled") is True and metadata.get("control") == layout.control,
          "source must declare its literal external control")
    _need(metadata.get("config") == config.record(), "access exact rational Config differs")
    _need(metadata.get("layout") == layout.record(), "source data/workspace/control layout differs")
    _need(metadata.get("data_preparation") is False and metadata.get("reset") is False
          and metadata.get("readout") is False and metadata.get("postselection") is False,
          "an evolution body must exclude preparation, reset, readout and postselection")
    _need(metadata.get("stage") == "evolution", "a complete evolution body is required")
    _need(program.global_phase.hex() == "0x0.0p+0", "relative phases must be literal gates")
    return layout, record


def build_hadamard_consumer(config, *, input_kind="zero", quadrature="real", power=1,
                            access_program=None):
    """Prepare a known input and coherently read a p-fold return amplitude.

    The supplied access is already externally controlled.  All p copies use
    the same declared workspace and exact native stream, without reset.
    This is a unitary consumer from all-zero input, not a trial instrument.
    """
    _need(type(input_kind) is str and input_kind in KINDS, "zero or plus_i input required")
    _need(type(quadrature) is str and quadrature in QUADRATURES, "real or imag quadrature required")
    power = _integer(power, "power", 1, MAX_POWER)
    if access_program is None:
        from .circuits import build_access
        access_program = build_access(config, controlled=True)
    layout, source_record = _access(config, access_program)
    preparation = known_input_recipe(config, input_kind)
    analysis = ((native.Gate("sdg", (layout.control,)),) if quadrature == "imag" else ())
    analysis += (native.Gate("h", (layout.control,)),)
    expected = power * access_program.primitive_count + len(preparation) + 1 + len(analysis)
    _need(expected <= MAX_CONSUMER_PRIMITIVES, "consumer primitive preflight exceeds its cap")
    access_start = len(preparation) + 1
    operations = (preparation + (native.Gate("h", (layout.control,)),)
                  + access_program.operations * power + analysis)
    _need(len(operations) == expected, "literal consumer count differs from preflight")
    audits = source_record["metadata"].get("rotation_audits", [])
    _need(type(audits) is list, "source rotation audit sequence is malformed")
    shifted = []
    for occurrence in range(power):
        offset = access_start + occurrence * access_program.primitive_count
        for audit in audits:
            _need(type(audit) is dict and type(audit.get("index")) is int
                  and 0 <= audit["index"] < access_program.primitive_count,
                  "source rotation audit index is malformed")
            _need(access_program.operations[audit["index"]].angle is not None,
                  "source angle audit must address an actual angle operation")
            shifted.append({**audit, "index": audit["index"] + offset})
    workspace = tuple(wire for wire in range(layout.n_qubits)
                      if wire not in layout.data and wire != layout.control)
    program = native.Program(f"Hadamard-{quadrature}-{input_kind}-p{power}", layout.n_qubits,
        operations, metadata={
            "consumer_kind": "Hadamard-return-amplitude", "config": config.record(),
            "layout": layout.record(), "control": layout.control, "data": layout.data,
            "workspace": workspace, "input_kind": input_kind, "quadrature": quadrature,
            "power": power, "access_name": access_program.name,
            "access_primitives": access_program.primitive_count,
            "access_record_pin": native.record_pin(source_record),
            "source_access_metadata": source_record["metadata"],
            "preparation_span": (0, len(preparation)), "control_preparation_span": (len(preparation), access_start),
            "access_span": (access_start, access_start + power * access_program.primitive_count),
            "analysis_span": (access_start + power * access_program.primitive_count, len(operations)),
            "rotation_audits": shifted, "controlled": False, "controlled_access": True,
            "input_contract": "all allocated wires initially zero; prescribed data recipe",
            "unknown_supplied_input_reusable_output": False,
            "initialization_in_unitary_program": False, "initialization_charged_in_trial": True,
            "data_preparation": True, "reset": False, "readout": False,
            "postselection": False, "same_workspace_access_copies": True,
            "phase_alignment": False, "access_metadata_is_accuracy_proof": False,
            "source_angle_verified": False, "synthesis_verified": False,
            "physical_accuracy_verified": False, "QPE_implemented": False})
    _consumer(program)
    return program


def _consumer(program):
    metadata = _metadata(program)
    _need(metadata.get("consumer_kind") == "Hadamard-return-amplitude",
          "a canonical Hadamard consumer is required")
    _need(metadata.get("input_kind") in KINDS and metadata.get("quadrature") in QUADRATURES,
          "consumer recipe or analysis differs")
    _integer(metadata.get("power"), "consumer power", 1, MAX_POWER)
    control = _integer(metadata.get("control"), "control", 0, program.n_qubits - 1)
    data, workspace = metadata.get("data"), metadata.get("workspace")
    _need(type(data) is list and type(workspace) is list and data,
          "complete data/workspace roles required")
    roles = data + workspace + [control]
    _need(all(type(wire) is int for wire in roles) and sorted(roles) == list(range(program.n_qubits)),
          "consumer roles must be injective and cover all allocated wires")
    access_count = _integer(metadata.get("access_primitives"), "access primitive count", 0, native.MAX_PRIMITIVES)
    preparation = tuple(operation for wire in data
        for operation in (native.Gate("h", (wire,)), native.Gate("s", (wire,)))) if metadata["input_kind"] == "plus_i" else ()
    start = len(preparation) + 1
    end = start + metadata["power"] * access_count
    analysis = ((native.Gate("sdg", (control,)),) if metadata["quadrature"] == "imag" else ()) + (native.Gate("h", (control,)),)
    _need(len(program.operations) == end + len(analysis)
          and program.operations[:start] == preparation + (native.Gate("h", (control,)),)
          and program.operations[end:] == analysis,
          "known-input/control preparation or quadrature analysis skeleton differs")
    _need(metadata.get("preparation_span") == [0, len(preparation)]
          and metadata.get("control_preparation_span") == [len(preparation), start]
          and metadata.get("access_span") == [start, end]
          and metadata.get("analysis_span") == [end, len(program.operations)],
          "consumer source spans differ from literal chronology")
    first = [op.record() for op in program.operations[start:start + access_count]]
    _need(all([op.record() for op in program.operations[start + occurrence * access_count:
                start + (occurrence + 1) * access_count]] == first
              for occurrence in range(metadata["power"])),
          "power copies must preserve the same literal source including signed angles")
    source_metadata = metadata.get("source_access_metadata")
    _need(type(source_metadata) is dict and source_metadata.get("controlled") is True
          and source_metadata.get("control") == control
          and source_metadata.get("config") == metadata.get("config")
          and source_metadata.get("layout") == metadata.get("layout")
          and source_metadata.get("stage") == "evolution"
          and all(source_metadata.get(key) is False for key in
                  ("data_preparation", "reset", "readout", "postselection")),
          "consumer does not carry its exact controlled source context")
    source_layout = source_metadata.get("layout")
    _need(type(source_layout) is dict and data == source_layout.get("data")
          and control == source_layout.get("control")
          and program.n_qubits == source_layout.get("n_qubits")
          and workspace == [wire for wire in range(program.n_qubits)
                            if wire not in source_layout["data"] and wire != control],
          "known input and all workspace roles must match the authenticated source layout")
    source = native.Program(metadata["access_name"], program.n_qubits,
                            program.operations[start:start + access_count], metadata=source_metadata)
    _need(native.record_pin(source.record()) == metadata.get("access_record_pin"),
          "copied native body does not match its canonical source record pin")
    source_audits = source_metadata.get("rotation_audits", [])
    _need(type(source_audits) is list, "source rotation audit sequence differs")
    expected_audits = []
    for occurrence in range(metadata["power"]):
        offset = start + occurrence * access_count
        for audit in source_audits:
            _need(type(audit) is dict and type(audit.get("index")) is int
                  and 0 <= audit["index"] < access_count
                  and source.operations[audit["index"]].angle is not None,
                  "source rotation audit is not bound to an angle operation")
            expected_audits.append({**audit, "index": audit["index"] + offset})
    _need(native.canonical_json_bytes(metadata.get("rotation_audits"))
          == native.canonical_json_bytes(expected_audits),
          "consumer rotation audits differ from exact source/copy offsets")
    return metadata


@dataclass(frozen=True)
class TrialOp:
    name: str
    wires: tuple[int, ...]
    clbits: tuple[int, ...] = ()
    angle: float | None = None

    def __post_init__(self):
        _need(type(self.name) is str, "plain literal trial name required")
        _need(type(self.wires) is tuple and len(set(self.wires)) == len(self.wires)
              and all(type(wire) is int and 0 <= wire < native.MAX_NATIVE_WIRES for wire in self.wires),
              "trial wire roles must be bounded and injective")
        _need(type(self.clbits) is tuple and all(type(bit) is int and 0 <= bit < native.MAX_NATIVE_WIRES
                                               for bit in self.clbits), "bounded classical operands required")
        if self.name == "reset":
            _need(len(self.wires) == 1 and not self.clbits and self.angle is None, "literal reset differs")
        elif self.name == "measure":
            _need(len(self.wires) == len(self.clbits) == 1 and self.angle is None, "literal readout differs")
        else:
            _need(not self.clbits, "unitary trial operation has classical operands")
            native.Gate(self.name, self.wires, self.angle)

    @property
    def angle_hex(self):
        return None if self.angle is None else self.angle.hex()

    def record(self):
        return {"name": self.name, "wires": list(self.wires), "clbits": list(self.clbits),
                "angle": self.angle, "angle_hex": self.angle_hex}


@dataclass(frozen=True)
class TrialProgram:
    name: str
    n_qubits: int
    n_clbits: int
    operations: tuple[TrialOp, ...]
    consumer_program: native.Program

    def __post_init__(self):
        _need(type(self.name) is str and re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,63}", self.name),
              "bounded ordinary trial name required")
        metadata = _consumer(self.consumer_program)
        _need(type(self.n_qubits) is int and type(self.n_clbits) is int
              and self.n_qubits == self.consumer_program.n_qubits and self.n_clbits == self.n_qubits,
              "complete trial must reset and measure its full consumer allocation")
        _need(type(self.operations) is tuple and len(self.operations) <= MAX_TRIAL_PRIMITIVES
              and all(type(operation) is TrialOp for operation in self.operations),
              "bounded immutable literal trial operations required")
        expected = (tuple(TrialOp("reset", (wire,)) for wire in range(self.n_qubits))
                    + tuple(TrialOp(gate.name, gate.wires, (), gate.angle)
                            for gate in self.consumer_program.operations)
                    + tuple(TrialOp("measure", (wire,), (wire,)) for wire in range(self.n_qubits)))
        _need([op.record() for op in self.operations] == [op.record() for op in expected],
              "trial reset/recipe/access/analysis/readout chronology differs")
        _need(metadata["control"] < self.n_clbits, "control readout bit is absent")

    @property
    def primitive_count(self):
        return len(self.operations)

    @property
    def control_clbit(self):
        return _consumer(self.consumer_program)["control"]

    def record(self):
        metadata = _consumer(self.consumer_program)
        return {"schema": "private.structured_dyson.hadamard_trial.v1", "name": self.name,
            "n_qubits": self.n_qubits, "n_clbits": self.n_clbits,
            "operations": [operation.record() for operation in self.operations],
            "primitive_count": self.primitive_count,
            "gate_counts": dict(sorted(Counter(op.name for op in self.operations).items())),
            "consumer_record_pin": native.record_pin(self.consumer_program.record()),
            "control_clbit": self.control_clbit, "input_kind": metadata["input_kind"],
            "quadrature": metadata["quadrature"], "power": metadata["power"],
            "readout_value": "(-1)**outcome_bits[control_clbit]", "all_workspace_outcomes_retained": True,
            "initialization_count": self.n_qubits, "readout_count": self.n_clbits,
            "trial_wrapper_materialized": False, "trials_executed": 0, "RNG_draws": 0,
            "SDK_or_hardware_shots": 0, "physical_accuracy_verified": False,
            "sampling_confidence_verified": False, "synthesis_verified": False}

    def qasm(self):
        lines = ["OPENQASM 3.0;", 'include "stdgates.inc";',
                 f"qubit[{self.n_qubits}] q;", f"bit[{self.n_clbits}] c;"]
        for op in self.operations:
            if op.name == "measure":
                lines.append(f"c[{op.clbits[0]}] = measure q[{op.wires[0]}];")
            else:
                head = op.name if op.angle is None else f"{op.name}({native.exact_decimal(op.angle)})"
                lines.append(head + " " + ", ".join(f"q[{wire}]" for wire in op.wires) + ";")
        text = "\n".join(lines) + "\n"
        _need(len(text.encode("ascii")) <= native.MAX_QASM_BYTES, "trial QASM byte cap exceeded")
        return text


def build_hadamard_trial(consumer_program):
    _consumer(consumer_program)
    q = consumer_program.n_qubits
    _need(consumer_program.primitive_count + 2 * q <= MAX_TRIAL_PRIMITIVES,
          "complete trial preflight exceeds its independent cap")
    operations = (tuple(TrialOp("reset", (wire,)) for wire in range(q))
                  + tuple(TrialOp(gate.name, gate.wires, (), gate.angle) for gate in consumer_program.operations)
                  + tuple(TrialOp("measure", (wire,), (wire,)) for wire in range(q)))
    return TrialProgram("Trial-" + consumer_program.name, q, q, operations, consumer_program)


def authenticate_trial_exports(trial, record, qasm):
    """Strict canonical source/JSON/exact-dyadic QASM join; no trial execution."""
    _need(type(trial) is TrialProgram and type(record) is dict and type(qasm) is str,
          "bounded canonical trial exports required")
    expected = trial.record()
    _need(set(record) == set(expected) and type(record.get("operations")) is list
          and len(record["operations"]) == trial.primitive_count,
          "trial JSON shape or operation inventory differs")
    _need(qasm.isascii() and len(qasm) <= native.MAX_QASM_BYTES, "bounded ASCII trial QASM required")
    raw = native.canonical_json_bytes(record)
    _need(len(raw) <= native.MAX_QASM_BYTES, "trial JSON byte cap exceeded")
    _need(raw == native.canonical_json_bytes(expected),
          "trial JSON differs from complete canonical source")
    _need(qasm == trial.qasm(), "trial QASM differs from literal native/reset/readout source")
    return {"schema": "private.structured_dyson.hadamard_trial_authentication.v1",
            "verified": True, "record_pin": native.record_pin(record),
            "qasm_bytes": len(qasm.encode("ascii")), "trials_executed": 0,
            "source_generation_is_sampling_certificate": False}


def consumer_error_record(access_error_upper=None, *, power=1, target=Fraction(1, 100),
                          source_bound_sha256=None, exact_idle_proof_sha256=None):
    """Conditional full-isometry accounting; supplied pins are not verified here."""
    power = _integer(power, "power", 1, MAX_POWER)
    target = _fraction(target, "target", positive=True)
    if access_error_upper is not None:
        access_error_upper = _fraction(access_error_upper, "access_error_upper")
        _pin(source_bound_sha256, "bound source pin")
    else:
        _need(source_bound_sha256 is None, "an absent error upper cannot carry a bound pin")
    idle_pin = _pin(exact_idle_proof_sha256, "exact idle phase/inverse proof pin", optional=True)
    whole = None if access_error_upper is None else power * access_error_upper
    rec = lambda value: None if value is None else model.rational_record(value)
    return {"schema": "private.structured_dyson.consumer_error.v1", "power": power,
        "access_error_upper": rec(access_error_upper), "whole_consumer_isometry_upper": rec(whole),
        "generic_fringe_mean_bias_upper": rec(None if whole is None else 2 * whole),
        "generic_control_marginal_TV_upper": rec(whole),
        "exact_idle_stronger_fringe_bias_upper": rec(whole if idle_pin is not None else None),
        "exact_idle_stronger_control_TV_upper": rec(whole / 2 if whole is not None and idle_pin is not None else None),
        "target": rec(target), "conditional_coherent_request_met": whole is not None and whole <= target,
        "source_bound_sha256": source_bound_sha256, "exact_idle_proof_sha256": idle_pin,
        "source_pins_and_premises_verified_here": False,
        "prep_and_analysis_native_semantics": "literal exact H/S/Sdg only; physical faults are separate",
        "same_workspace_full_unitary_hybrid": True, "projected_clean_block_power_used": False,
        "synthesis_allowance": None, "physical_preparation_reset_readout_gate_idle_allowance": None,
        "numerical_backend_error_allowance": None, "physical_accuracy_verified": False,
        "synthesis_verified": False, "sampling_confidence_verified": False, "accuracy_certified": False,
        "required_access_error_includes_ideal_and_actual_source_angle_upper": True,
        "source_policy_allocation_spent_again": False}


def repetition_proposal(eps_stat=Fraction(1, 50), delta_joint=Fraction(1, 100)):
    """Two separately sampled quadratures; integer/rational Hoeffding upper."""
    eps_stat, delta_joint = (_fraction(eps_stat, "eps_stat", positive=True),
                             _fraction(delta_joint, "delta_joint", positive=True))
    _need(eps_stat < 1 and delta_joint < 1, "sampling error/failure must be below one")
    ratio, exponent, threshold = Fraction(4) / delta_joint, 0, Fraction(1)
    while threshold < ratio:
        exponent += 1
        threshold *= 2
        _need(exponent <= 4096, "sampling logarithm bound exceeded")
    requirement = Fraction(25 * exponent, 18) / (eps_stat * eps_stat)
    count = (requirement.numerator + requirement.denominator - 1) // requirement.denominator
    _integer(count, "proposed trials per quadrature", 1, MAX_PROPOSED_TRIALS)
    return {"schema": "private.structured_dyson.two_quadrature_repetition_proposal.v1",
        "eps_stat": model.rational_record(eps_stat), "delta_joint": model.rational_record(delta_joint),
        "quadratures": 2, "ceil_log2_4_over_delta": exponent,
        "log2_upper": {"numerator": 25, "denominator": 36},
        "proposed_trials_per_quadrature": count, "proposed_complete_trials_total": 2 * count,
        "joint_failure_scope": "one fixed input/time/power pair of separately measured real and imag means",
        "sampling_premise": "within each separate quadrature cohort, independent fresh complete +/-1 trials; no simultaneous X/Y readout",
        "cross_quadrature_cohort_independence_required_by_union_bound": False,
        "literal_sampling_law_verified": False, "trials_executed": 0, "RNG_draws": 0,
        "hardware_confidence_verified": False, "QPE_or_energy_inference_implemented": False}


def consumer_resources(consumer_program, trial_program):
    metadata = _consumer(consumer_program)
    _need(type(trial_program) is TrialProgram
          and trial_program.consumer_program.record() == consumer_program.record(), "trial/consumer source differs")
    q, prep = consumer_program.n_qubits, 2 * len(metadata["data"]) if metadata["input_kind"] == "plus_i" else 0
    access = metadata["power"] * metadata["access_primitives"]
    analysis = 2 + (metadata["quadrature"] == "imag")
    _need(access + prep + analysis == consumer_program.primitive_count
          and access + prep + analysis + 2 * q == trial_program.primitive_count,
          "complete source count/accounting join differs")
    counts = dict(sorted(Counter(operation.name for operation in trial_program.operations).items()))
    return {"schema": "private.structured_dyson.hadamard_consumer_resources.v1",
        "allocated_qubits": q, "serial_peak_live_qubits": q, "classical_readout_bits": q,
        "control_clbit": trial_program.control_clbit, "input_kind": metadata["input_kind"],
        "quadrature": metadata["quadrature"], "power": metadata["power"],
        "access_primitives": access, "access_calls": metadata["power"], "data_PREPARE_primitives": prep,
        "control_PREPARE_and_analysis_primitives": analysis, "reset_primitives": q, "readout_primitives": q,
        "consumer_primitives": consumer_program.primitive_count, "trial_primitives": trial_program.primitive_count,
        "gate_counts": counts, "arbitrary_rotation_candidates": sum(counts.get(name, 0) for name in native.ROTATIONS),
        "discrete_T_Tdg_native_count": counts.get("t", 0) + counts.get("tdg", 0),
        "all_access_loading_sorting_uncomputation_OAA_boundaries_included": True,
        "same_workspace_access_copies": True, "reset_between_access_calls": False,
        "serial_primitive_depth_upper": trial_program.primitive_count, "physical_runtime": None,
        "consumer_record_pin": native.record_pin(consumer_program.record()),
        "trial_record_pin": native.record_pin(trial_program.record()),
        "literal_counts_recounted": True, "trial_wrapper_materialized": False,
        "trials_executed": 0, "physical_resources_computed": False,
        "synthesis_T_count": None, "physical_error_allowances": None,
        "controller_and_communication_timing": None, "QPE_implemented": False}


def complete_pair_resources(real_trial, imag_trial, *, eps_stat=Fraction(1, 50),
                            delta_joint=Fraction(1, 100)):
    """Cost two quadrature cohorts; generate no N-fold trial copies or shots."""
    _need(type(real_trial) is TrialProgram and type(imag_trial) is TrialProgram,
          "two complete literal trials required")
    real_meta, imag_meta = _consumer(real_trial.consumer_program), _consumer(imag_trial.consumer_program)
    _need(real_meta["quadrature"] == "real" and imag_meta["quadrature"] == "imag",
          "ordered real/imag trial pair required")
    common = ("config", "layout", "input_kind", "power", "access_record_pin", "access_primitives")
    _need(all(real_meta[key] == imag_meta[key] for key in common), "quadrature pair changes its input/access/task")
    def extracted_stream(trial, metadata):
        start = metadata["access_span"][0]
        return [operation.record() for operation in trial.consumer_program.operations[
            start:start + metadata["access_primitives"]]]
    _need(extracted_stream(real_trial, real_meta) == extracted_stream(imag_trial, imag_meta),
          "real/imag quadratures must use bitwise-identical controlled source bodies")
    proposal = repetition_proposal(eps_stat, delta_joint)
    n = proposal["proposed_trials_per_quadrature"]
    real_cost, imag_cost = (consumer_resources(trial.consumer_program, trial)
                            for trial in (real_trial, imag_trial))
    counts = Counter()
    for cost in (real_cost, imag_cost):
        counts.update({name: n * count for name, count in cost["gate_counts"].items()})
    fixed = eps_stat == Fraction(1, 50) and delta_joint == Fraction(1, 100)
    return {"schema": "private.structured_dyson.complete_quadrature_population_proposal.v1",
        "sampling": proposal, "per_trial_real": real_cost, "per_trial_imag": imag_cost,
        "proposed_complete_trials": 2 * n, "proposed_fresh_all_wire_initializations": 2 * n,
        "proposed_fresh_known_input_preparations": 2 * n,
        "proposed_access_calls": 2 * n * real_meta["power"],
        "proposed_total_primitives": n * (real_trial.primitive_count + imag_trial.primitive_count),
        "proposed_gate_counts": dict(sorted(counts.items())),
        "raw_outcome_storage_bits_if_all_retained": 2 * n * real_trial.n_clbits,
        "serial_peak_live_qubits": real_trial.n_qubits,
        "declared_whole_consumer_isometry_request": model.rational_record(Fraction(1, 100)) if fixed else None,
        "declared_unused_margin": model.rational_record(Fraction(1, 100)) if fixed else None,
        "unused_margin_is_synthesis_or_physical_certificate": False,
        "total_physical_or_energy_error_guarantee": None,
        "N_fold_trial_source_copies_generated": False, "trials_executed": 0,
        "postselection_or_retry_discount": False, "simultaneous_X_Y_readout_claimed": False,
        "additional_input_time_power_rows_share_this_joint_delta": False,
        "controller_averaging_wall_CPU": None, "synthesis_verified": False,
        "physical_resources_computed": False, "physical_accuracy_verified": False}


def qpe_consumer_contract(config, *, phase_bits):
    """Explicit unimplemented QPE consumer boundary; no inverse-QFT source here."""
    _need(type(config) is model.Config, "canonical Config required")
    phase_bits = _integer(phase_bits, "phase_bits", 1, 16)
    calls = (1 << phase_bits) - 1
    return {"schema": "private.structured_dyson.QPE_consumer_contract_proposal.v1",
        "config": config.record(), "phase_bits": phase_bits, "implemented": False,
        "controlled_base_access_calls_per_complete_trial": calls,
        "largest_individual_power_duration": model.rational_record((1 << (phase_bits - 1)) * config.t),
        "complete_unmeasured_coherent_evolution_exposure": model.rational_record(calls * config.t),
        "other_coherent_gate_durations_included_in_that_time": False,
        "access_error_rule": "(2**phase_bits-1)*eps_access for literal base copies on retained workspace",
        "retargeted_time_power_requires_exact_new_source_count_and_bound": True,
        "phase_relation": "phi=(-E*T0/(2*pi)) mod1",
        "inverse_QFT_source_provided": False, "causal_feedback_instrument_provided": False,
        "aliasing_margin": None, "initial_eigenstate_overlap": None,
        "phase_resolution_and_energy_success_verified": False,
        "trials_executed": 0, "sampling_confidence_verified": False,
        "synthesis_verified": False, "physical_accuracy_verified": False}
