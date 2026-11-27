# SPDX-License-Identifier: MIT
"""Bounded known-input fixed-point amplification of actual thermal LCU access.

The input-success promise and filter-bias bound are exact rational statements
about the intended Taylor/LCU model. Binary64 coefficient/angle realization,
Clifford+T synthesis and physical faults are separate contracts. No dense
matrix constructs a quantum gate, and no exact success is used to tune phases.
"""
from __future__ import annotations

from fractions import Fraction
from itertools import islice
import math
from numbers import Real
from typing import Sequence

import numpy as np
from qiskit import QuantumCircuit, transpile
from qiskit.circuit import Barrier, Measure, Reset
from qiskit.circuit.library import (
    HGate, XGate, YGate, ZGate, SGate, SdgGate, TGate, TdgGate, RXGate,
    RYGate, RZGate, PhaseGate, CXGate, CYGate, CZGate, CPhaseGate, CRXGate,
    CRYGate, CRZGate, CCXGate, MCXGate, MCPhaseGate, SwapGate, UGate,
    U1Gate, U2Gate, U3Gate,
)
from qiskit.quantum_info import Statevector, partial_trace

from openquantum.fixed_point_amplification import (
    build_fixed_point_amplification, fixed_point_schedule, lower_fixed_point,
)
from .thermal_filter import DEFAULT_TERMS, build_thermal_filter

MAX_SYSTEM_QUBITS = 4
MAX_SOURCE_QUBITS = 12
MAX_SIM_SYSTEM_QUBITS = 2
MAX_SIM_QUBITS = 10
MAX_PRIMITIVE_OPERATIONS = 50_000
MAX_DEGREE = 8
MAX_RETRY_CAP = 20
MAX_PROJECTED_ATTEMPTS = 10**12
MAX_POSTPROCESS_ATTEMPTS = 100_000
PRIMITIVE_BASIS = ("h", "x", "z", "s", "sdg", "t", "tdg", "rx", "ry", "rz", "cx")
_ATOMIC = (HGate, XGate, YGate, ZGate, SGate, SdgGate, TGate, TdgGate,
           RXGate, RYGate, RZGate, PhaseGate, CXGate, CYGate, CZGate,
           CPhaseGate, CRXGate, CRYGate, CRZGate, CCXGate, MCXGate,
           MCPhaseGate, SwapGate, UGate, U1Gate, U2Gate, U3Gate, Barrier, Measure, Reset)


def _fraction(value: Real, name: str, *, positive: bool = False) -> Fraction:
    if isinstance(value, bool) or not isinstance(value, Real):
        raise ValueError(f"{name} must be a finite real number")
    if not math.isfinite(float(value)) or (positive and value <= 0):
        raise ValueError(f"{name} must be finite" + (" and positive" if positive else ""))
    # One binary64 parameter defines both intended oracle/schedule and bounds.
    # This avoids retrying with a rational delta below the rounded gate delta.
    return Fraction.from_float(float(value))


def _bounded_items(values, name: str, limit: int = 32):
    try:
        result = tuple(islice(iter(values), limit + 1))
    except TypeError as error:
        raise ValueError(f"{name} must be an iterable of explicit finite terms") from error
    if not 1 <= len(result) <= limit:
        raise ValueError(f"{name} must contain one to {limit} explicit terms")
    return result


def _model(terms, beta, degree):
    beta_q = _fraction(beta, "beta")
    if beta_q < 0:
        raise ValueError("beta must be nonnegative")
    if isinstance(degree, bool) or not isinstance(degree, int) or not 0 <= degree <= MAX_DEGREE:
        raise ValueError(f"degree must be an integer from 0 to {MAX_DEGREE}")
    terms = _bounded_items(terms, "Hamiltonian")
    width = None
    exact = []
    for coefficient, label in terms:
        coefficient_q = _fraction(coefficient, "Pauli coefficient")
        if not isinstance(label, str) or not label or set(label) - set("IXYZ"):
            raise ValueError("Pauli labels use only I/X/Y/Z")
        width = len(label) if width is None else width
        if len(label) != width or width > MAX_SYSTEM_QUBITS:
            raise ValueError("Pauli widths must agree and be at most four")
        exact.append((coefficient_q, label))
    return tuple(exact), beta_q, degree, width


def _ratio(q: Fraction) -> dict:
    return {"numerator": str(q.numerator), "denominator": str(q.denominator)}


def _downward_float(q: Fraction) -> float:
    result = float(q)
    if Fraction.from_float(result) > q:
        result = math.nextafter(result, 0.0)
    if result <= 0:
        raise ValueError("analytic promise underflows the supported schedule domain")
    return result


def thermal_success_contract(terms=DEFAULT_TERMS, beta: float = 1.25,
                             degree: int = 6) -> dict:
    """Exact intended-model promise from ||H||<=h and a rational Taylor bound.

    q=sum_{k=0}^K b^k/k!, b=beta*h/2. For q<2, sigma_min(T)>=2-q
    and s<=q, hence ideal Bell/LCU p>=(2-q)^2/q^2. The tail bound and
    an odd alternating exponential partial bound the Gibbs observable bias.
    These are not certificates for emitted floating coefficients or angles.
    """
    exact, beta_q, degree, width = _model(terms, beta, degree)
    h = sum((abs(c) for c, _ in exact), Fraction(0))
    b = beta_q * h / 2
    q = sum((b**k / math.factorial(k) for k in range(degree + 1)), Fraction(0))
    m = 2 - q
    if m <= 0:
        raise ValueError("Taylor triangle bound is nonpositive; reduce beta/norm or use another validated promise")
    lower = (m / q)**2
    if b >= degree + 2:
        raise ValueError("Taylor remainder geometric bound is outside its domain")
    tail = b**(degree + 1) / math.factorial(degree + 1) / (1 - b / (degree + 2))
    # On b<1, every odd alternating partial is a lower bound for exp(-b).
    if b >= 1:
        raise ValueError("the bounded rational exponential argument requires beta*h/2<1")
    exp_lower = sum(((-b)**k / math.factorial(k) for k in range(20)), Fraction(0))
    if exp_lower <= 0:
        raise ValueError("exponential lower bound is nonpositive")
    return {
        "system_qubits": width, "beta": float(beta_q), "degree": degree,
        "Hamiltonian_terms": [(float(c), p) for c, p in exact],
        "h_upper_exact": _ratio(h), "b_exact": _ratio(b),
        "polynomial_norm_upper_exact": _ratio(q), "polynomial_min_singular_lower_exact": _ratio(m),
        "ideal_success_lower_exact": _ratio(lower),
        "schedule_success_lower_bound": _downward_float(lower),
        "filter_tail_upper_exact": _ratio(tail), "exponential_min_singular_lower_exact": _ratio(exp_lower),
        "ideal_unit_Pauli_filter_bias_upper_exact": _ratio(min(Fraction(2), 4 * tail / exp_lower)),
        "promise_scope": "exact intended rational Taylor coefficients and ideal LCU coefficient loading",
        "input_numeric_semantics": "external real values are canonicalized to binary64; bounds use their exact rational values",
        "emitted_float_success_certified": False, "synthesis_certified": False,
        "physical_success_certified": False,
    }


def build_thermal_fixed_point(terms=DEFAULT_TERMS, beta: float = 1.25,
                              degree: int = 6, failure_amplitude: float = .1,
                              *, max_length: int = 63) -> QuantumCircuit:
    """Actual Bell+PREPARE/SELECT circuit, full inverse and projector phases."""
    contract = thermal_success_contract(terms, beta, degree)
    preparation = build_thermal_filter(contract["Hamiltonian_terms"], beta, degree)
    if preparation.num_qubits > MAX_SOURCE_QUBITS:
        raise ValueError("fixed-point preparation exceeds the source width cap")
    n, m = preparation.metadata["n_system"], preparation.metadata["n_index"]
    # Expand the actual access before the shared fixed-point validator. Some
    # higher-control RY definitions use Qiskit's U gate internally; explicit
    # exact-angle lowering removes that implementation detail, not the access.
    preparation = lower_thermal_fixed_point(preparation)
    labels = tuple(range(2 * n, preparation.num_qubits))
    if labels:
        core = build_fixed_point_amplification(
            preparation, labels, 0, contract["schedule_success_lower_bound"],
            failure_amplitude, max_length=max_length,
        )
    else:
        # Every state is successful when coefficient aggregation needs no label.
        schedule = fixed_point_schedule(1.0, failure_amplitude, max_length=max_length)
        core = preparation.copy()
        core.metadata = {**schedule.as_metadata(), "good_qubits": [], "good_state": 0,
                         "preparation_calls": 1, "inverse_preparation_calls": 0,
                         "good_projector_phases": 0, "initial_zero_projector_phases": 0}
    core.name = "thermal fixed-point preparation"
    core.metadata = {
        **core.metadata, "thermal_success_contract": contract, "n_system": n,
        "n_reference": n, "n_index": m, "beta": float(beta), "degree": degree,
        "Hamiltonian_terms": contract["Hamiltonian_terms"],
        "accepted_output": "same Taylor thermal purification direction as the actual unamplified preparation",
        "input_reflection": "all system, reference and label wires at zero",
        "coefficient_preprocessing": "bounded potentially exponential Pauli aggregation",
        "preparation_representation": "actual Bell/PREPARE/SELECT/inverse expanded to the primitive rotation/Clifford basis",
        "rotations_synthesized": False,
    }
    return core


def build_thermal_fixed_point_trial(terms=DEFAULT_TERMS, beta: float = 1.25,
                                   degree: int = 6, failure_amplitude: float = .1,
                                   measurement: str = "Z", *, max_length: int = 63) -> QuantumCircuit:
    """Every branch: full reset, amplification, herald, reference reset, readout."""
    core = build_thermal_fixed_point(terms, beta, degree, failure_amplitude, max_length=max_length)
    n, m = core.metadata["n_system"], core.metadata["n_index"]
    if not isinstance(measurement, str):
        raise ValueError("measurement must be a Pauli label or X/Y/Z")
    axes = measurement * n if len(measurement) == 1 else measurement
    if len(axes) != n or set(axes) - set("IXYZ"):
        raise ValueError("measurement label must match the system width")
    trial = QuantumCircuit(core.num_qubits, m + n, name=f"thermal fixed-point {axes} trial")
    trial.reset(range(core.num_qubits))
    trial.compose(core, inplace=True)
    if m:
        trial.measure(range(2 * n, core.num_qubits), range(m))
    trial.reset(range(n, 2 * n))
    for wire, axis in enumerate(reversed(axes)):
        if axis == "Y":
            trial.sdg(wire)
        if axis in "XY":
            trial.h(wire)
    trial.measure(range(n), range(m, m + n))
    trial.metadata = {**core.metadata, "measurement_label": axes,
                      "initial_resets": core.num_qubits, "reference_resets": n,
                      "label_measurements": m, "system_measurements": n,
                      "schedule": "all branches run completely; discard failed zero-label heralds afterward",
                      "reference_discard": "unconditioned reset, without measurement selection"}
    return trial


def lower_thermal_fixed_point(circuit: QuantumCircuit) -> QuantumCircuit:
    """Bounded primitive lowering with resets/readout retained; no synthesis."""
    if not isinstance(circuit, QuantumCircuit) or len(circuit.data) > MAX_PRIMITIVE_OPERATIONS:
        raise ValueError("invalid or oversized source circuit")
    if circuit.num_qubits > MAX_SOURCE_QUBITS:
        raise ValueError("source width exceeds its bound")
    count, proxy, active = 0, 0, set()
    def inspect(body, depth=0):
        nonlocal count, proxy
        if depth > 64 or id(body) in active:
            raise ValueError("recursive or too-deep source definitions")
        if body.num_parameters or not math.isfinite(float(body.global_phase)):
            raise ValueError("source phases/parameters must be finite and bound")
        active.add(id(body))
        for item in body.data:
            count += 1
            if count > MAX_PRIMITIVE_OPERATIONS:
                raise ValueError("recursive source operation count exceeds its cap")
            operation = item.operation
            if operation.name in {"unitary", "initialize", "if_else", "while_loop", "for_loop", "switch_case", "store"}:
                raise ValueError("dense loading and dynamic control are not supported")
            if getattr(operation, "condition", None) is not None or getattr(operation, "blocks", None):
                raise ValueError("source cannot hide classically conditioned operations")
            if any(not math.isfinite(float(p)) for p in operation.params):
                raise ValueError("source angles must be finite")
            proxy += 2**(operation.num_qubits + 3) if isinstance(operation, (MCXGate, MCPhaseGate)) else 1
            if proxy > 200_000:
                raise ValueError("source multi-control expansion exceeds its preflight cap")
            if not isinstance(operation, _ATOMIC):
                if operation.definition is None:
                    raise ValueError(f"opaque source operation: {operation.name}")
                inspect(operation.definition, depth + 1)
        active.remove(id(body))
    inspect(circuit)
    compiled = transpile(circuit, basis_gates=list(PRIMITIVE_BASIS), optimization_level=0,
                         seed_transpiler=7, qubits_initially_zero=False)
    if len(compiled.data) > MAX_PRIMITIVE_OPERATIONS:
        raise ValueError("primitive materialization exceeds its cap")
    if set(compiled.count_ops()) - set(PRIMITIVE_BASIS) - {"reset", "measure", "barrier"}:
        raise ValueError("opaque operation survived lowering")
    return compiled


def _measurement_axes(n_system: int, n_index: int, measurement: str) -> str:
    if (isinstance(n_system, bool) or not isinstance(n_system, int) or not 1 <= n_system <= MAX_SYSTEM_QUBITS or
        isinstance(n_index, bool) or not isinstance(n_index, int) or not 0 <= n_index <= 8):
        raise ValueError("invalid thermal register widths")
    if not isinstance(measurement, str):
        raise ValueError("measurement must be a string")
    axes = measurement * n_system if len(measurement) == 1 else measurement
    if len(axes) != n_system or set(axes) - set("IXYZ"):
        raise ValueError("measurement label does not match system width")
    return axes


def decode_thermal_trial(memory: str, n_system: int, n_index: int,
                         measurement: str) -> int | None:
    """Decode one Qiskit classical word; None is a failed complete attempt.

    Classical labels occupy the low m bits and system bits the next n bits.
    The returned +/-1 is the product for non-I Pauli support; X/Y bases were
    changed by actual gates before readout. A rejected word is never a value.
    """
    axes = _measurement_axes(n_system, n_index, measurement)
    if not isinstance(memory, str):
        raise ValueError("memory must be a string")
    if len(memory) > 2*(n_system + n_index) + 8:
        raise ValueError("memory exceeds the bounded classical-word length")
    word = memory.replace(" ", "")
    if len(word) != n_system + n_index or set(word) - set("01"):
        raise ValueError("memory must contain exactly the recorded classical bits")
    bits = word[::-1]
    if "1" in bits[:n_index]:
        return None
    parity = sum(int(bits[n_index + q]) for q, axis in enumerate(reversed(axes)) if axis != "I")
    return -1 if parity % 2 else 1


def postprocess_thermal_trials(memories, *, n_system: int, n_index: int,
                              measurement: str, accepted_samples: int,
                              max_attempts_per_sample: int) -> dict:
    """Bounded stopped-at-cap processing of recorded complete trial words.

    This does not submit a quantum job. Short input or R failures returns an
    explicit failure with no mean; successful slots consume fresh trial words.
    """
    if (isinstance(accepted_samples, bool) or not isinstance(accepted_samples, int) or accepted_samples <= 0 or
        isinstance(max_attempts_per_sample, bool) or not isinstance(max_attempts_per_sample, int) or
        not 1 <= max_attempts_per_sample <= MAX_RETRY_CAP or
        accepted_samples * max_attempts_per_sample > MAX_POSTPROCESS_ATTEMPTS):
        raise ValueError("recorded-word sample/retry workload exceeds its bounded domain")
    _measurement_axes(n_system, n_index, measurement)
    iterator = iter(memories)
    values, used = [], 0
    for _ in range(accepted_samples):
        found = False
        for _ in range(max_attempts_per_sample):
            try:
                word = next(iterator)
            except StopIteration:
                return {"status": "incomplete_records", "mean": None,
                        "accepted_samples": len(values), "recorded_complete_attempts": used}
            used += 1
            value = decode_thermal_trial(word, n_system, n_index, measurement)
            if value is not None:
                values.append(value)
                found = True
                break
        if not found:
            return {"status": "herald_cap_exhausted", "mean": None,
                    "accepted_samples": len(values), "recorded_complete_attempts": used}
    mean = Fraction(sum(values), accepted_samples)
    return {"status": "accepted_mean", "mean": float(mean), "mean_exact": _ratio(mean),
            "accepted_samples": len(values), "recorded_complete_attempts": used,
            "quantum_job_submitted": False}


def _unratio(value: dict) -> Fraction:
    return Fraction(int(value["numerator"]), int(value["denominator"]))


def observable_workload(terms=DEFAULT_TERMS, beta: float = 1.25, degree: int = 6,
                        failure_amplitude: float = .1, *, observable_terms=None,
                        absolute_error_target: float = .05, synthesis_bias_allowance: float = .01,
                        sampling_error_allowance: float = .03, sampling_failure: float = .004,
                        retry_failure: float = .001) -> dict:
    """Exact-rational conservative Hoeffding/retry accounting, no shot execution.

    k is the smallest integer with 2^k>=2G/delta_s. Since ln(2)<1,
    N=ceil(2k/epsilon_mean²) safely bounds all G independent mean errors.
    R is checked by exact N G delta^(2R)<=delta_h, not a rounded log.
    Synthesis/physical correctness is NOT established by this ideal workload.
    """
    contract = thermal_success_contract(terms, beta, degree)
    model, _, _, n = _model(contract["Hamiltonian_terms"], contract["beta"], degree)
    selected = _bounded_items(observable_terms, "observable") if observable_terms is not None else tuple((float(c), p) for c, p in model)
    groups = {}
    constant = Fraction(0)
    for coefficient, label in selected:
        c = _fraction(coefficient, "observable coefficient")
        if not isinstance(label, str) or len(label) != n or set(label) - set("IXYZ"):
            raise ValueError("observable Pauli label has wrong width or characters")
        if set(label) == {"I"}:
            constant += c
        else:
            groups[label] = groups.get(label, Fraction(0)) + c
    groups = {p: c for p, c in groups.items() if c}
    if not groups:
        raise ValueError("observable needs at least one nonconstant Pauli term")
    target = _fraction(absolute_error_target, "absolute_error_target", positive=True)
    synthesis = _fraction(synthesis_bias_allowance, "synthesis_bias_allowance")
    sampling = _fraction(sampling_error_allowance, "sampling_error_allowance", positive=True)
    ds = _fraction(sampling_failure, "sampling_failure", positive=True)
    dh = _fraction(retry_failure, "retry_failure", positive=True)
    delta = _fraction(failure_amplitude, "failure_amplitude", positive=True)
    if synthesis < 0 or not 0 < ds < 1 or not 0 < dh < 1 or not 0 < delta < 1 or ds + dh >= 1:
        raise ValueError("invalid bias or failure allocation")
    weight = sum((abs(c) for c in groups.values()), Fraction(0))
    bias = weight * _unratio(contract["ideal_unit_Pauli_filter_bias_upper_exact"])
    if bias + synthesis + sampling > target:
        raise ValueError("filter/synthesis/sampling allocations exceed the observable target")
    mean_error = sampling / weight
    g = len(groups)
    k = 0
    while Fraction(2**k) < 2 * g / ds:
        k += 1
        if k > 64:
            raise ValueError("sampling failure is below the bounded accounting domain")
    value = 2 * k / mean_error**2
    samples = -(-value.numerator // value.denominator)
    retry = 1
    while samples * g * delta**(2 * retry) > dh:
        retry += 1
        if retry > MAX_RETRY_CAP:
            raise ValueError("ideal retry cap exceeds its materialization/accounting contract")
    attempts = samples * g * retry
    if attempts > MAX_PROJECTED_ATTEMPTS:
        raise ValueError("projected complete attempts exceed the accounting cap")
    preparation = build_thermal_filter(contract["Hamiltonian_terms"], beta, degree)
    schedule = fixed_point_schedule(
        contract["schedule_success_lower_bound"] if preparation.metadata["n_index"] else 1.0,
        float(delta), max_length=63,
    )
    return {
        "observable_terms": [(float(c), p) for p, c in groups.items()], "constant_offset": float(constant),
        "Pauli_mean_groups": g, "accepted_samples_per_group": samples,
        "max_complete_attempts_per_accepted_sample": retry, "max_complete_attempts": attempts,
        "mean_sampling_error_allowance": float(mean_error), "sampling_error_allowance": float(sampling),
        "ideal_filter_bias_upper_exact": _ratio(bias), "reserved_synthesis_bias": float(synthesis),
        "absolute_error_target": float(target), "ideal_group_sampling_failure_upper_exact": _ratio(Fraction(2 * g, 2**k)),
        "ideal_capped_herald_failure_upper_exact": _ratio(samples * g * delta**(2 * retry)),
        "ideal_total_sampling_retry_failure_upper_exact": _ratio(Fraction(2 * g, 2**k) + samples * g * delta**(2 * retry)),
        "fixed_point_schedule": schedule.as_metadata(), "literal_shots_drawn": 0,
        "status": "evaluated_exact_intended_model_workload_unexecuted_population",
        "synthesis_bias_assumption_verified": False, "physical_faults_costed": False,
        "whole_hardware_confidence_certified": False,
        "exclusions": ["actual Clifford+T synthesis", "physical reset/readout/controller/idle faults and timing",
                       "routing and factories", "classical coefficient loading and sample averaging latency"],
    }


def numerical_check(terms=DEFAULT_TERMS, beta: float = 1.25, degree: int = 6,
                    failure_amplitude: float = .1) -> dict:
    """Tiny independent dense-Taylor/Gibbs and two-dimensional phase recurrence."""
    exact, beta_q, _, n = _model(terms, beta, degree)
    beta = float(beta_q)
    terms = tuple((float(c), p) for c, p in exact)
    core = build_thermal_fixed_point(terms, beta, degree, failure_amplitude)
    if n > MAX_SIM_SYSTEM_QUBITS or core.num_qubits > MAX_SIM_QUBITS:
        raise ValueError("numerical checking is restricted to n<=2 and ten total wires")
    preparation = build_thermal_filter(terms, beta, degree)
    d = 2**n
    matrices = {"I": np.eye(2), "X": np.array([[0, 1], [1, 0]]),
                "Y": np.array([[0, -1j], [1j, 0]]), "Z": np.diag([1, -1])}
    h = np.zeros((d, d), complex)
    for coefficient, label in exact:
        p = np.array([[1]], complex)
        for axis in label:
            p = np.kron(p, matrices[axis])
        h += float(coefficient) * p
    polynomial = np.eye(d, dtype=complex)
    term = polynomial.copy()
    for k in range(1, degree + 1):
        term = (-beta / (2 * k)) * h @ term
        polynomial += term
    direction = polynomial.reshape(-1, order="F").copy()
    direction /= np.linalg.norm(direction)
    unamplified = Statevector.from_instruction(preparation).data
    initial_branch = unamplified[:d*d]
    p0 = float(np.vdot(initial_branch, initial_branch).real)
    state = Statevector.from_instruction(core).data
    branch = state[:d*d]
    p1 = float(np.vdot(branch, branch).real)
    if p1 <= 1e-14:
        raise ArithmeticError("fixed-point branch vanished")
    purified = branch / math.sqrt(p1)
    reduced = partial_trace(Statevector(purified), range(n, 2*n)).data
    baseline = polynomial @ polynomial.conj().T
    baseline /= np.trace(baseline)
    eigenvalues, eigenvectors = np.linalg.eigh(h)
    weights = np.exp(-beta * eigenvalues)
    gibbs = (eigenvectors * (weights / weights.sum())) @ eigenvectors.conj().T
    # Independent 2x2 recurrence. It tests actual phase directions/raw branch.
    vector = np.array([math.sqrt(p0), math.sqrt(max(0., 1-p0))], complex)
    initial = vector.copy()
    for alpha, phase in zip(core.metadata["alpha_phases_radians"], core.metadata["beta_phases_radians"], strict=True):
        vector = -(np.eye(2) + (np.exp(-1j*alpha)-1) * np.outer(initial, initial.conj())) @ np.diag([np.exp(1j*phase), 1]) @ vector
    initial_direction = initial_branch / math.sqrt(p0)
    raw_error = float(np.max(np.abs(branch - vector[0] * initial_direction)))
    rho_error = float(np.max(np.abs(reduced - baseline)))
    p_error = abs(p1 - abs(vector[0])**2)
    overlap_error = abs(1 - abs(np.vdot(direction, purified))**2)
    gibbs_distance = float(np.linalg.norm(reduced - gibbs, ord="nuc") / 2)
    baseline_distance = float(np.linalg.norm(baseline - gibbs, ord="nuc") / 2)
    if max(raw_error, rho_error, p_error, overlap_error) > 2e-10:
        raise ArithmeticError("actual amplification differs from independent finite reference")
    return {"n_system": n, "total_qubits": core.num_qubits, "beta": beta, "degree": degree,
            "failure_amplitude": failure_amplitude, "source_success": p0, "amplified_success": p1,
            "independent_recurrence_success": float(abs(vector[0])**2),
            "raw_branch_max_abs_error": raw_error, "success_abs_error": p_error,
            "conditional_direction_overlap_error": overlap_error,
            "reduced_polynomial_state_max_abs_error": rho_error,
            "amplified_Gibbs_trace_distance": gibbs_distance,
            "unamplified_Gibbs_trace_distance": baseline_distance,
            "Gibbs_bias_change_abs": abs(gibbs_distance - baseline_distance),
            "numerical_guard": 2e-10, "reference": "independent matrix Taylor/eigh and 2x2 source-projector phase recurrence",
            "circuit_used_dense_gate": False, "floating_realization_certified": False,
            "literal_shots_drawn": 0, "hardware_execution": False}
