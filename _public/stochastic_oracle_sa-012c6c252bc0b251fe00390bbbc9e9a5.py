# SPDX-License-Identifier: MIT
"""Capped scalar Sidford--Zhang estimator in a finite-grid QSVRG-LMC pilot.

The published Algorithms 1 and 3 are executed literally, except that a
bounded-support scalar QPE/median primitive replaces the generic multivariate
mean primitive.  Finite phase, decoding, geometric level and operation caps
are explicit.  Aborts have no exact-gradient or exact-tail replacement.
High-precision QPE uses an ideal clean-subspace simulator of the constructed
arithmetic source.  It does not execute an expanded billion-gate statevector,
perform native rotation synthesis, or certify a physical sampling guarantee.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from fractions import Fraction
from functools import lru_cache
import math
import time
from typing import Callable

import numpy as np
from qiskit import QuantumCircuit

from .stochastic_oracle_arithmetic import (
    GradientOracleSpec, append_gradient_oracle, decode_signed, encode_fixed,
    gradient_oracle, replay_boolean,
)


class AdmissionError(ValueError):
    """A finite declared cap prevented an operation before allocation."""


def _integer(v, name, low, high):
    if type(v) is not int or not low <= v <= high:
        raise ValueError(f"{name} must be an integer in [{low}, {high}]")
    return v


def _real(v, name, low, high):
    if isinstance(v, (bool, np.bool_)) or not isinstance(v, (int, float, Fraction)):
        raise ValueError(f"{name} must be an ordinary finite real")
    try:
        result = float(v)
    except (OverflowError, ValueError) as error:
        raise ValueError(f"{name} is not a bounded real") from error
    if not math.isfinite(result) or not low <= result <= high:
        raise ValueError(f"{name} must lie in [{low}, {high}]")
    return result


@dataclass(frozen=True)
class EstimatorSpec:
    batch_factor: int = 1
    post_bits: int = 7
    max_level: int = 2
    max_phase_bits: int = 14
    max_median_repetitions: int = 1001
    max_oracle_calls: int = 100_000_000

    def __post_init__(self):
        _integer(self.batch_factor, "batch_factor", 1, 32)
        _integer(self.post_bits, "post_bits", 1, 10)
        _integer(self.max_level, "max_level", 1, 12)
        _integer(self.max_phase_bits, "max_phase_bits", 1, 14)
        _integer(self.max_median_repetitions, "max_median_repetitions", 1, 1001)
        _integer(self.max_oracle_calls, "max_oracle_calls", 1, 100_000_000)

    @property
    def quantization_size(self):
        return 1 << self.post_bits


@dataclass(frozen=True)
class MeanPlan:
    phase_bits: int
    repetitions: int
    target_error: float
    delta_failure: float
    decoding_error_bound: float
    phase_error_bound: float
    oracle_calls: int


def mean_plan(delta: float, standard_deviation: float, spec: EstimatorSpec) -> MeanPlan:
    """Allocate a scalar QME call at error s/4 and failure (s/(4L))**6.

    Each QPE run has amplitude error at most pi/M+pi**2/M**2 with
    probability at least 8/pi**2 (Brassard et al., Theorem 12).  Rounding
    amplitude to k/K adds at most 2|Delta|/K to the scalar output.  An odd
    median uses Hoeffding's bound to reach the requested failure allowance.
    """
    if type(spec) is not EstimatorSpec:
        raise ValueError("A validated EstimatorSpec is required")
    d = abs(_real(delta, "delta", -1000, 1000))
    if not d:
        raise ValueError("A nonzero control-variate difference is required")
    s = _real(standard_deviation, "standard_deviation", 1e-15, 3 * d)
    e, decoding = s / 4, 2 * d / spec.quantization_size
    if e <= decoding:
        raise AdmissionError("decoding_precision_cap")
    epsilon = (e - decoding) / (4 * d)
    width = 1
    while math.pi / (1 << width) + math.pi**2 / (1 << (2 * width)) > epsilon:
        width += 1
        if width > spec.max_phase_bits:
            raise AdmissionError("phase_precision_cap")
    probability_failure = (s / (12 * d)) ** 6
    margin = 8 / math.pi**2 - 0.5
    repetitions = max(1, math.ceil(math.log(1 / probability_failure) / (2 * margin**2)))
    if repetitions % 2 == 0:
        repetitions += 1
    if repetitions > spec.max_median_repetitions:
        raise AdmissionError("median_repetition_cap")
    calls = repetitions * (4 + 8 * ((1 << width) - 1))
    return MeanPlan(width, repetitions, e, probability_failure, decoding,
                    4 * d * (math.pi / (1 << width) + math.pi**2 / (1 << (2 * width))), calls)


@dataclass
class WorkLedger:
    oracle_calls: int = 0
    full_gradient_evaluations: int = 0
    qpe_repetitions: int = 0
    grover_iterates: int = 0
    qpe_clock_measurements: int = 0
    classical_oracle_samples: int = 0
    gaussian_draws: int = 0
    quantized_updates: int = 0
    reset_qubits: int = 0
    qpe_invocations: int = 0
    maximum_live_qubits: int = 0
    gradient_readout_bits: int = 0
    seed_readout_bits: int = 0
    classical_input_x_gates: int = 0
    classical_index_x_gates: int = 0
    classical_index_h_gates: int = 0
    records: list[dict] = field(default_factory=list)

    def reserve(self, calls: int, spec: EstimatorSpec):
        self.check_reservation(calls, spec)
        self.oracle_calls += calls

    def check_reservation(self, calls: int, spec: EstimatorSpec):
        if self.oracle_calls + calls > spec.max_oracle_calls:
            raise AdmissionError("oracle_operation_cap")


@lru_cache(maxsize=256)
def _gradient_program(spec: GradientOracleSpec):
    try:
        return gradient_oracle(spec)
    except ValueError as error:
        if "cap" in str(error).lower():
            raise AdmissionError("arithmetic_source_cap") from error
        raise


def measured_component(x: float, seed: int, arithmetic: GradientOracleSpec) -> Fraction:
    """Basis replay of the actual additive arithmetic gate program."""
    _integer(seed, "seed", 0, 1)
    code = encode_fixed(x, arithmetic)
    word = code | (seed << arithmetic.x_bits)
    result = replay_boolean(_gradient_program(arithmetic), word)
    units = decode_signed(result >> (arithmetic.x_bits + 1), arithmetic.value_bits)
    return Fraction(units, arithmetic.unit)


@lru_cache(maxsize=256)
def _difference_program(x_code: int, reference_code: int, arithmetic: GradientOracleSpec):
    qc = QuantumCircuit(arithmetic.num_qubits)
    xs = list(range(arithmetic.x_bits))
    ys = list(range(arithmetic.x_bits + 1, arithmetic.num_qubits))
    append_gradient_oracle(qc, xs, arithmetic.x_bits, ys, arithmetic)
    mask = x_code ^ reference_code
    for bit in xs:
        if mask & (1 << bit):
            qc.x(bit)
    append_gradient_oracle(qc, xs, arithmetic.x_bits, ys, arithmetic, inverse=True)
    return qc


def measured_control_variate(x, reference, reference_gradient, rng, arithmetic, estimator, work):
    """Fresh uniform coherent-seed measurement with two actual gradient calls.

    The ideal CPU sampling of H|0> chooses the seed; exact Boolean replay
    computes the measured signed difference using that SAME seed at x and r.
    """
    x_code, r_code = encode_fixed(x, arithmetic), encode_fixed(reference, arithmetic)
    work.check_reservation(2, estimator)
    try:
        circuit = _difference_program(x_code, r_code, arithmetic)
    except ValueError as error:
        if "cap" in str(error).lower():
            raise AdmissionError("arithmetic_source_cap") from error
        raise
    work.reserve(2, estimator)
    seed = int(rng.integers(0, 2))
    result = replay_boolean(circuit, x_code | (seed << arithmetic.x_bits))
    units = decode_signed(result >> (arithmetic.x_bits + 1), arithmetic.value_bits)
    value = float(reference_gradient + Fraction(units, arithmetic.unit))
    work.classical_oracle_samples += 1
    work.reset_qubits += arithmetic.num_qubits
    work.maximum_live_qubits = max(work.maximum_live_qubits, arithmetic.num_qubits)
    work.gradient_readout_bits += arithmetic.value_bits
    work.seed_readout_bits += 1
    work.classical_input_x_gates += x_code.bit_count() + (x_code ^ r_code).bit_count()
    work.classical_index_h_gates += 1
    work.records.append({"kind": "classical_component_sample", "seed": seed,
                         "x_code": x_code, "reference_code": r_code, "difference_units": units,
                         "value": value, "gradient_calls": 2})
    return value


@lru_cache(maxsize=1024)
def phase_probabilities(x_code, reference_code, arithmetic, phase_bits):
    """Circuit-derived ideal clean-subspace QPE law, with an FFT clock.

    The sampler module verifies the lift of this logical subspace into the
    actual reversible arithmetic circuit.  Its matrix is simulator data,
    never a circuit gate or an input-value lookup oracle.
    """
    from .stochastic_oracle_sampler import SamplerSpec, clean_subspace, grover
    width = _integer(phase_bits, "phase_bits", 1, 14)
    try:
        source = SamplerSpec(x_code=x_code, reference_code=reference_code, arithmetic=arithmetic)
        # QPE's clock needs the actual controlled template, whose qualified
        # lowering cost is slightly larger than the uncontrolled simulator Q.
        grover(source, controlled=True)
        lifted = clean_subspace(source)
    except ValueError as error:
        if "cap" in str(error).lower():
            raise AdmissionError("sampler_source_cap") from error
        raise
    preparation, grover = lifted["preparation"], lifted["grover"]
    size = 1 << width
    state = preparation[:, 0].copy()
    joint = np.empty((size, 8), dtype=complex)
    for m in range(size):
        joint[m] = state / math.sqrt(size)
        state = grover @ state
    final = np.fft.fft(joint, axis=0) / math.sqrt(size)
    weights = np.sum(abs(final)**2, axis=1).real
    residual = abs(float(weights.sum()) - 1)
    if residual > 1e-9 or np.any(weights < 0):
        raise ValueError("Clean-subspace probability normalization failed")
    weights /= weights.sum()
    weights.setflags(write=False)
    return weights


def quantum_mean(x, reference, reference_gradient, s, rng, arithmetic, estimator, work):
    delta = x - reference
    plan = mean_plan(delta, s, estimator)
    work.check_reservation(plan.oracle_calls, estimator)
    xc, rc = encode_fixed(x, arithmetic), encode_fixed(reference, arithmetic)
    law = phase_probabilities(xc, rc, arithmetic, plan.phase_bits)
    work.reserve(plan.oracle_calls, estimator)
    ys = rng.choice(len(law), size=plan.repetitions, p=law)
    folded = np.minimum(ys, len(law) - ys)
    keys = np.floor(estimator.quantization_size * np.sin(np.pi * folded / len(law))**2 + 0.5).astype(int)
    key = int(np.partition(keys, plan.repetitions // 2)[plan.repetitions // 2])
    value = float(reference_gradient + delta * (4 * key / estimator.quantization_size - 1))
    work.qpe_invocations += 1
    work.qpe_repetitions += plan.repetitions
    work.grover_iterates += plan.repetitions * (len(law) - 1)
    work.qpe_clock_measurements += plan.repetitions * plan.phase_bits
    live = arithmetic.num_qubits + 3 + plan.phase_bits
    work.maximum_live_qubits = max(work.maximum_live_qubits, live)
    work.reset_qubits += plan.repetitions * live
    work.records.append({"kind": "quantum_mean", "x_code": xc, "reference_code": rc,
                         "plan": asdict(plan), "phase_outcomes": ys.tolist(), "median_key": key,
                         "value": value, "simulation": "constructed_clean_subspace_fft"})
    return value


def qme_plus_decision(candidate: float, second: float, s: float, variance_bound: float,
                      fresh_sample: Callable[[], float]):
    """Published Algorithm 3 threshold, including its fresh-sample fallback."""
    x1 = _real(candidate, "candidate", -1e6, 1e6)
    x2 = _real(second, "second sample", -1e6, 1e6)
    lvar = _real(variance_bound, "variance bound", 1e-15, 1e6)
    sd = _real(s, "standard deviation", 1e-15, lvar)
    threshold = sd / 4 + 16 * lvar**3 / sd**2
    if abs(x1 - x2) <= threshold:
        return x1, {"accepted": True, "threshold": threshold, "second_sample": x2}
    third = _real(fresh_sample(), "fresh third sample", -1e6, 1e6)
    return third, {"accepted": False, "threshold": threshold, "second_sample": x2,
                   "third_sample": third}


def quantum_mean_plus(x, reference, reference_gradient, s, rng, arithmetic, estimator, work):
    first = quantum_mean(x, reference, reference_gradient, s, rng, arithmetic, estimator, work)
    def sample():
        return measured_control_variate(x, reference, reference_gradient, rng, arithmetic, estimator, work)
    second = sample()
    value, decision = qme_plus_decision(first, second, s, 3 * abs(x - reference), sample)
    work.records.append({"kind": "qme_plus", "candidate": first, "s": s, **decision, "value": value})
    return value


def variance_reduced_gradient(x, reference, reference_gradient, rng, arithmetic, estimator, work):
    """Actual published geometric combination; tails and precision abort."""
    delta = x - reference
    if delta == 0:
        work.records.append({"kind": "degenerate_control_variate", "value": float(reference_gradient)})
        return float(reference_gradient)
    sigma = 3 * abs(delta) / estimator.batch_factor
    mu0 = quantum_mean_plus(x, reference, reference_gradient, sigma / 10,
                            rng, arithmetic, estimator, work)
    level = int(rng.geometric(0.5))
    work.records.append({"kind": "geometric_level", "level": level,
                         "tail_probability": 2.0**(-estimator.max_level), "mu0_already_paid": True})
    if level > estimator.max_level:
        raise AdmissionError("geometric_level_cap")
    muj = quantum_mean_plus(x, reference, reference_gradient, 2**(-3 * level / 4) * sigma / 10,
                           rng, arithmetic, estimator, work)
    mujm1 = quantum_mean_plus(x, reference, reference_gradient, 2**(-3 * (level - 1) / 4) * sigma / 10,
                             rng, arithmetic, estimator, work)
    value = mu0 + 2**level * (muj - mujm1)
    work.records.append({"kind": "multilevel_result", "level": level, "mu0": mu0,
                         "muj": muj, "mujm1": mujm1, "value": value,
                         "uncapped_unbiasedness_claim": False})
    return value


@dataclass(frozen=True)
class ControllerSpec:
    steps: int = 4
    epoch: int = 2
    eta: float = 0.125
    initial_x: float = 0.0

    def __post_init__(self):
        _integer(self.steps, "steps", 1, 64)
        _integer(self.epoch, "epoch", 1, 64)
        _real(self.eta, "eta", 1e-9, 0.5)
        _real(self.initial_x, "initial_x", -1000, 1000)


def run_chain(seed: int, controller=ControllerSpec(), arithmetic=GradientOracleSpec(), estimator=EstimatorSpec()):
    """Whole capped Algorithm 2 chain, with literal initial AND k=0 refresh."""
    _integer(seed, "seed", 0, 2**63 - 1)
    if type(controller) is not ControllerSpec or type(arithmetic) is not GradientOracleSpec or type(estimator) is not EstimatorSpec:
        raise ValueError("Validated controller, arithmetic and estimator specifications required")
    encode_fixed(controller.initial_x, arithmetic)
    rng, work = np.random.default_rng(seed), WorkLedger()
    x = float(controller.initial_x)
    reference = x
    trace, status, reason = [], "completed", None
    started, cpu_started = time.perf_counter(), time.process_time()
    def full_gradient(point):
        work.check_reservation(2, estimator)
        _gradient_program(arithmetic)
        work.reserve(2, estimator)
        parts = [measured_component(point, i, arithmetic) for i in range(2)]
        work.full_gradient_evaluations += 1
        work.reset_qubits += 2 * arithmetic.num_qubits
        work.maximum_live_qubits = max(work.maximum_live_qubits, arithmetic.num_qubits)
        work.gradient_readout_bits += 2 * arithmetic.value_bits
        work.classical_input_x_gates += 2 * encode_fixed(point, arithmetic).bit_count()
        work.classical_index_x_gates += 1
        result = sum(parts, Fraction(0)) / 2
        work.records.append({"kind": "full_gradient", "x": point, "components": [str(v) for v in parts],
                             "value": float(result), "gradient_calls": 2})
        return result
    try:
        reference_gradient = full_gradient(reference)
        for k in range(controller.steps):
            refreshed = k % controller.epoch == 0
            if refreshed:
                reference, reference_gradient = x, full_gradient(x)
                gradient = float(reference_gradient)
            else:
                gradient = variance_reduced_gradient(x, reference, reference_gradient, rng, arithmetic, estimator, work)
            normal = float(rng.normal())
            work.gaussian_draws += 1
            raw = x - controller.eta * gradient + math.sqrt(2 * controller.eta) * normal
            integer = math.floor(raw * arithmetic.unit + 0.5)
            lower, upper = -(1 << (arithmetic.x_bits - 1)), (1 << (arithmetic.x_bits - 1)) - 1
            row = {"k": k, "x": x, "reference": reference, "reference_gradient": float(reference_gradient),
                   "refresh": refreshed, "gradient": gradient, "normal": normal, "raw_next": raw,
                   "rounded_units": integer}
            if not lower <= integer <= upper:
                trace.append({**row, "outcome": "domain_exit"})
                status, reason = "aborted", "domain_exit"
                break
            x = integer / arithmetic.unit
            work.quantized_updates += 1
            trace.append({**row, "outcome": "updated", "next_x": x})
    except AdmissionError as error:
        status, reason = "aborted", str(error)
        trace.append({"k": len(trace), "x": x, "reference": reference, "outcome": reason})
    return {"schema": "openquantum.capped_stochastic_chain.v1", "seed": seed,
            "controller": asdict(controller), "arithmetic": asdict(arithmetic), "estimator": asdict(estimator),
            "status": status, "abort_reason": reason, "final_x": x if status == "completed" else None,
            "trace": trace, "work": asdict(work), "cpu_seconds": time.process_time() - cpu_started,
            "wall_seconds": time.perf_counter() - started,
            "analytic_continuous_target": {"mean": 0.5, "variance": 0.5},
            "uncapped_unbiasedness_or_continuous_mixing_claim": False}
