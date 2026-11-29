# SPDX-License-Identifier: MIT
"""Bounded original inverse GQSP compiler for complex polynomial pairs.

Motlagh--Wiebe's GQSP polynomial-pair characterization supplies the context
(PRX Quantum 5, 020368, DOI10.1103/PRXQuantum.5.020368). This implementation
uses finite coefficient autocorrelations, Fejer--Riesz root factorization,
and backward SU(2) peeling in the existing determinant-one Euler convention.
It is an original floating-point implementation, not their upstream code.

The target-only interface accepts degree<=16 and sum(abs(p_j))<=1/2. Its
strict margin avoids roots on the unit circle; difficult numerical factors
are refused. The pair interface accepts numerically normalized pairs.
Residuals are coefficient-level numerical evidence, not interval arithmetic,
rotation-synthesis certification, or a complete Hamiltonian simulation.
NumPy2.5.4 is BSD-3-Clause; Qiskit2.6.2 is Apache-2.0. This source is MIT.
"""
from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
import cmath
import math
from numbers import Number, Real

import numpy as np

from .gqsp import EulerRotation, polynomial_coefficients, source_operations

MAX_COMPILER_DEGREE = 16
MAX_TARGET_COEFFICIENT_L1 = 0.5
MIN_ROOT_CIRCLE_GAP = 1e-8
MIN_PEEL_PIVOT = 1e-13
DEFAULT_TOLERANCE = 5e-10


@dataclass(frozen=True)
class PhaseSolution:
    """Target, chosen complement, chronological angles and finite diagnostics."""

    target: tuple[complex, ...]
    complement: tuple[complex, ...]
    rotations: tuple[EulerRotation, ...]
    diagnostics: dict

    @property
    def degree(self) -> int:
        return len(self.rotations)-1


def _tolerance(value: float) -> float:
    if isinstance(value, bool) or not isinstance(value, Real):
        raise ValueError("tolerance must be a finite real number")
    value = float(value)
    if not math.isfinite(value) or not 1e-12 <= value <= 1e-6:
        raise ValueError("tolerance must lie in [1e-12,1e-6]")
    return value


def _coefficients(values: Sequence[complex], name: str) -> np.ndarray:
    if isinstance(values, (str, bytes)) or not isinstance(values, (Sequence, np.ndarray)):
        raise ValueError(f"{name} must be an ascending-power coefficient sequence")
    if not 1 <= len(values) <= MAX_COMPILER_DEGREE+1:
        raise ValueError(f"{name} requires 1..{MAX_COMPILER_DEGREE+1} coefficients")
    out = []
    for value in values:
        if isinstance(value, (bool, np.bool_)) or not isinstance(value, Number):
            raise ValueError(f"{name} coefficients must be finite complex numbers")
        value = complex(value)
        if not math.isfinite(value.real) or not math.isfinite(value.imag):
            raise ValueError(f"{name} coefficients must be finite complex numbers")
        out.append(value)
    return np.array(out, dtype=complex)


def _active(coefficients: np.ndarray) -> np.ndarray:
    # Exact zero padding is representational. Its original length is reported.
    last = len(coefficients)-1
    while last and coefficients[last] == 0:
        last -= 1
    return coefficients[:last+1].copy()


def _pad(coefficients: np.ndarray, size: int) -> np.ndarray:
    return np.pad(coefficients, (0, size-len(coefficients)))


def normalization_lags(p: Sequence[complex], q: Sequence[complex]) -> tuple[complex, ...]:
    """Coefficients of |P(e^it)|^2+|Q(e^it)|^2 at nonnegative lags.

    Lag zero must be one; every positive lag must be zero. Unlike a grid
    test this checks every coefficient of the finite Laurent polynomial.
    Values and accumulation are still binary64 numerical calculations.
    """
    p, q = _coefficients(p, "P"), _coefficients(q, "Q")
    size = max(len(p), len(q))
    p, q = _pad(p, size), _pad(q, size)
    return tuple(complex(np.vdot(p[:size-k], p[k:])+np.vdot(q[:size-k], q[k:]))
                 for k in range(size))


def _normalization_defect(p: np.ndarray, q: np.ndarray) -> tuple[float, float]:
    lags = normalization_lags(tuple(p), tuple(q))
    residuals = (abs(lags[0]-1),)+(tuple(abs(v) for v in lags[1:]))
    # Triangle bound for the finite computed Laurent polynomial on |z|=1.
    return max(residuals), residuals[0]+2*math.fsum(residuals[1:])


def complementary_polynomial(p: Sequence[complex], *, tolerance: float = DEFAULT_TOLERANCE
                             ) -> tuple[tuple[complex, ...], dict]:
    """Numerical Fejer--Riesz factor of 1-|P|^2 for the strict target domain.

    The chosen roots are inside the unit circle, keeping the high-degree
    coefficient of the complement large for backward peeling. Its first
    nonzero constant coefficient has positive real phase. Root ambiguity or
    failed coefficient normalization is a refusal, never a clipped factor.
    """
    tolerance = _tolerance(tolerance)
    original = _coefficients(p, "P")
    p = _active(original)
    l1 = math.fsum(abs(v) for v in p)
    if l1 > MAX_TARGET_COEFFICIENT_L1:
        raise ValueError("target coefficient l1 exceeds the strict 1/2 domain")
    degree = len(p)-1
    f = np.array([-np.vdot(p[:len(p)-k], p[k:]) for k in range(len(p))], dtype=complex)
    f[0] += 1
    if abs(f[0].imag) > tolerance or f[0].real <= 0:
        raise ValueError("positive residual normalization was not established")
    lag_degree = degree
    while lag_degree and f[lag_degree] == 0:
        lag_degree -= 1
    root_gap = None
    if lag_degree == 0:
        q = np.array([math.sqrt(f[0].real)], dtype=complex)
    else:
        f = f[:lag_degree+1]
        laurent = np.concatenate((np.conj(f[1:][::-1]), f))
        roots = np.roots(laurent[::-1])
        if len(roots) != 2*lag_degree or not np.all(np.isfinite(roots)):
            raise ValueError("residual root factorization failed")
        radii = np.abs(roots)
        root_gap = float(np.min(np.abs(radii-1)))
        if root_gap < MIN_ROOT_CIRCLE_GAP:
            raise ValueError("residual roots are ambiguous near the unit circle")
        inside = roots[radii < 1]
        if len(inside) != lag_degree:
            raise ValueError("residual does not have the required root split")
        inside = sorted(inside, key=lambda z: (float(z.real), float(z.imag)))
        q = np.poly(inside)[::-1].astype(complex)
        norm2 = float(np.vdot(q, q).real)
        if not math.isfinite(norm2) or norm2 <= 0 or q[0] == 0:
            raise ValueError("residual factor is nonfinite or phase-degenerate")
        q *= math.sqrt(f[0].real/norm2)*cmath.exp(-1j*cmath.phase(q[0]))
    q = _pad(q, degree+1)
    max_lag, defect_sum = _normalization_defect(p, q)
    if defect_sum > tolerance:
        raise ValueError("complementary polynomial failed coefficient normalization")
    return tuple(complex(v) for v in q), {
        "requested_polynomial_degree": len(original)-1,
        "active_polynomial_degree": degree,
        "target_coefficient_l1": l1,
        "residual_laurent_degree": lag_degree,
        "root_count": 2*lag_degree,
        "minimum_root_circle_gap": root_gap,
        "normalization_max_lag_residual": max_lag,
        "normalization_coefficient_defect_sum": defect_sum,
        "strict_target_domain": "sum(abs(p_j))<=1/2",
    }


def _euler_from_column(a: complex, c: complex) -> EulerRotation:
    # E=[[a,-conj(c)],[c,conj(a)]]=RZ(phi)RY(2theta)RZ(lambda).
    theta = math.atan2(abs(c), abs(a))
    phase_a = cmath.phase(a) if a != 0 else 0.0
    phase_c = cmath.phase(c) if c != 0 else 0.0
    return EulerRotation(theta, phase_c-phase_a, -phase_c-phase_a)


def compile_polynomial_pair(p: Sequence[complex], q: Sequence[complex], *,
                            tolerance: float = DEFAULT_TOLERANCE) -> PhaseSolution:
    """Peel a numerically normalized polynomial pair into chronological angles.

    E_d's first column is the normalized highest coefficient vector. E_d^
    dagger removes the constant coefficient of its first component and the
    highest coefficient of its second. Dividing the first by z lowers the
    degree. Every dropped coefficient and the final forward reconstruction
    are checked; no global phase alignment is performed.
    """
    tolerance = _tolerance(tolerance)
    p0, q0 = _coefficients(p, "P"), _coefficients(q, "Q")
    requested_degree = max(len(p0), len(q0))-1
    size = requested_degree+1
    p0, q0 = _pad(p0, size), _pad(q0, size)
    degree = requested_degree
    while degree and p0[degree] == q0[degree] == 0:
        degree -= 1
    p0, q0 = p0[:degree+1], q0[:degree+1]
    max_lag, defect_sum = _normalization_defect(p0, q0)
    if defect_sum > tolerance:
        raise ValueError("polynomial pair failed coefficient normalization")
    p_current, q_current = p0.copy(), q0.copy()
    backwards = []
    dropped = []
    for remaining in range(degree, 0, -1):
        pivot = math.hypot(abs(p_current[-1]), abs(q_current[-1]))
        if not math.isfinite(pivot) or pivot < MIN_PEEL_PIVOT:
            raise ValueError("inverse phase peeling encountered a small leading pivot")
        a, c = p_current[-1]/pivot, q_current[-1]/pivot
        top = np.conj(a)*p_current+np.conj(c)*q_current
        bottom = -c*p_current+a*q_current
        removed = max(abs(top[0]), abs(bottom[-1]))
        dropped.append(float(removed))
        if removed > tolerance:
            raise ValueError("inverse phase peeling failed endpoint cancellation")
        backwards.append(_euler_from_column(complex(a), complex(c)))
        p_current, q_current = top[1:], bottom[:-1]
    final_norm = math.hypot(abs(p_current[0]), abs(q_current[0]))
    if not math.isfinite(final_norm) or abs(final_norm-1) > tolerance:
        raise ValueError("inverse phase peeling failed final normalization")
    first = _euler_from_column(complex(p_current[0]/final_norm), complex(q_current[0]/final_norm))
    rotations = (first,)+tuple(reversed(backwards))
    actual_p, actual_q = polynomial_coefficients(rotations)
    p_error = math.fsum(abs(a-b) for a, b in zip(actual_p, p0))
    q_error = math.fsum(abs(a-b) for a, b in zip(actual_q, q0))
    if max(p_error, q_error) > tolerance:
        raise ValueError("inverse phases failed complex coefficient reconstruction")
    return PhaseSolution(tuple(p0), tuple(q0), rotations, {
        "method": "coefficient-normalized backward SU(2) peeling",
        "requested_pair_degree": requested_degree,
        "compiled_degree": degree,
        "normalization_max_lag_residual": max_lag,
        "normalization_coefficient_defect_sum": defect_sum,
        "largest_removed_coefficient": max(dropped, default=0.0),
        "target_coefficient_l1_error": p_error,
        "complement_coefficient_l1_error": q_error,
        "tolerance": tolerance,
        "global_phase_alignment": False,
        "arithmetic": "complex binary64",
        "rotation_synthesis_performed": False,
        "interval_certificate": False,
    })


def compile_polynomial(p: Sequence[complex], *, tolerance: float = DEFAULT_TOLERANCE
                       ) -> PhaseSolution:
    """Target-only inverse compiler on the declared strict coefficient domain."""
    q, factor_report = complementary_polynomial(p, tolerance=tolerance)
    p_array = _active(_coefficients(p, "P"))
    solution = compile_polynomial_pair(tuple(p_array), q, tolerance=tolerance)
    diagnostics = dict(solution.diagnostics, complementary_factorization=factor_report)
    return PhaseSolution(solution.target, solution.complement, solution.rotations, diagnostics)


MAX_PROJECTED_ATTEMPTS = 10**18


def _projected_ceiling(value: float, name: str) -> int:
    """Refuse a numerical/workload domain outside the bounded accounting API."""
    if not math.isfinite(value) or not 0 < value <= MAX_PROJECTED_ATTEMPTS:
        raise ValueError(f"{name} exceeds the finite projected-workload domain")
    return math.ceil(value)


def _sample_count(error: float, failure: float, prefactor: int = 2) -> int:
    square = error*error
    if not math.isfinite(square) or square <= 0 or not 0 < failure <= .5:
        raise ValueError("sampling budget is outside the supported numerical domain")
    # Separate logs avoid overflowing prefactor/failure at small failure.
    return _projected_ceiling(2*(math.log(prefactor)-math.log(failure))/square, "sample count")


def _attempt_count(accepted: int, success: float, failure: float) -> int:
    if not math.isfinite(success) or success <= 0 or not 0 < failure <= .5:
        raise ValueError("positive finite success/retry bounds are required")
    return max(_projected_ceiling(2*accepted/success, "retry count"),
               _projected_ceiling(-8*math.log(failure)/success, "retry count"))


def complete_source_budget(solution: PhaseSolution, n: int, *, epsilon: float = 0.05,
                           failure_probability: float = 0.05, input_mode: str = "plus_i"
                           ) -> dict:
    """Complete primitive and ideal iid retry budget, with exclusions explicit.

    |P(z)|>=max_j(|pj|-sum_{k!=j}|pk|) gives a conservative success bound only when
    positive. It assumes the ideal polynomial and a unitary supplied signal;
    numerical solver/rounding/synthesis/fault certificates are not supplied.
    The trial includes resets, actual preparation, all access and controls,
    uncomputation in each signal, and all ancilla/data readouts.
    """
    if not isinstance(solution, PhaseSolution):
        raise ValueError("use a compiler PhaseSolution")
    if isinstance(epsilon, bool) or not isinstance(epsilon, Real) or not 0 < epsilon <= 1:
        raise ValueError("epsilon must be finite in (0,1]")
    if isinstance(failure_probability, bool) or not isinstance(failure_probability, Real) or not 0 < failure_probability <= 0.5:
        raise ValueError("failure probability must be finite in (0,1/2]")
    epsilon, failure_probability = float(epsilon), float(failure_probability)
    if not math.isfinite(epsilon) or not math.isfinite(failure_probability):
        raise ValueError("accuracy and failure parameters must be finite")
    degree = solution.degree
    total = source_operations(n, degree, input_mode, measured=True)
    magnitudes = tuple(abs(v) for v in solution.target)
    margin = 2*max(magnitudes)-math.fsum(magnitudes)
    lower = margin*margin if margin > 0 else None
    if lower is not None and (not math.isfinite(lower) or lower <= 0):
        raise ValueError("coefficient success bound underflows the supported numerical domain")
    ideal_samples = _sample_count(epsilon, failure_probability, 4)
    accepts = attempts = None
    if lower is not None:
        accepts = ideal_samples
        attempts = _attempt_count(accepts, lower, failure_probability/2)
    return {
        "data_qubits": n, "total_quantum_wires": n+1, "polynomial_degree": degree,
        "source_instructions_per_trial": total, "signal_calls_per_trial": degree,
        "resets_per_trial": n+1, "readouts_per_trial": n+1,
        "literal_t_and_tdg_per_trial": 7*degree*(n-1),
        "continuous_rotations_per_trial": 4*n*degree+3*(degree+1)+degree,
        "input_mode": input_mode, "epsilon": epsilon, "failure_probability": failure_probability,
        "ideal_coefficient_success_lower_bound": lower,
        "success_bound_formula": "[max_j(|pj|-sum_{k!=j}|pk|)]^2 when positive",
        "accepted_samples_projected": accepts, "complete_attempts_projected": attempts,
        "complete_source_work_projected": attempts*total if attempts is not None else None,
        "sampling_workload_executed": False, "rotation_synthesis_performed": False,
        "physical_resources_computed": False, "hardware_advantage_claimed": False,
        "source_scaling": "d(25n-14)+3(d+1)+preparation+2(n+1)",
        "bound_scope": "ideal polynomial/explicit unitary signal and independent fresh trials; coefficient and gate rounding must be certified separately",
        "max_projected_attempts": MAX_PROJECTED_ATTEMPTS,
        "exclusions": ["certified coefficient/phase rounding", "concrete synthesis of continuous RY/RZ/P", "routing and Clifford scheduling", "factory and physical fault model", "classical compilation/controller latency", "reset/readout time and faults"],
    }


def unconditional_source_budget(solution: PhaseSolution, n: int, *, input_mode: str = "plus_i",
                                source_allowance: float = 0.02,
                                synthesis_bias_allowance: float = 0.005,
                                sampling_allowance: float = 0.025,
                                total_failure_probability: float = 0.05,
                                physical_failure_probability: float = 0.005) -> dict:
    """Fixed bounded-score workload without accepted-shot division or retries.

    Every trial contributes data-Z when ancilla zero, and zero otherwise.
    Its range is [-1,1]. Operator error eta contributes at most2eta mean
    bias, so the synthesis operator allowance is half its bias allocation.
    Source/canonical-angle accuracy and physical assumptions still require
    their own evidence; this function projects no factory or machine result.
    """
    values = (source_allowance, synthesis_bias_allowance, sampling_allowance,
              total_failure_probability, physical_failure_probability)
    if any(isinstance(v, bool) or not isinstance(v, Real) or not math.isfinite(v) or v <= 0 for v in values):
        raise ValueError("score allowances and failure probabilities must be positive finite reals")
    if source_allowance+synthesis_bias_allowance+sampling_allowance > 1:
        raise ValueError("score error budget exceeds one")
    if not physical_failure_probability < total_failure_probability <= 0.5:
        raise ValueError("reserve physical failure below total failure<=1/2")
    sampling_failure = total_failure_probability-physical_failure_probability
    shots = _sample_count(float(sampling_allowance), float(sampling_failure))
    result = complete_source_budget(solution, n, input_mode=input_mode)
    for key in ("ideal_coefficient_success_lower_bound", "accepted_samples_projected", "complete_attempts_projected"):
        result.pop(key)
    result.update({
        "output_mode": "Z(data0) when ancilla=0; zero on every failed ancilla outcome",
        "source_allowance": float(source_allowance),
        "synthesis_bias_allowance": float(synthesis_bias_allowance),
        "synthesis_operator_allowance": float(synthesis_bias_allowance/2),
        "sampling_allowance": float(sampling_allowance),
        "epsilon": float(source_allowance+synthesis_bias_allowance+sampling_allowance),
        "failure_probability": float(total_failure_probability),
        "physical_failure_probability": float(physical_failure_probability),
        "sampling_failure_probability": float(sampling_failure),
        "shots_projected": shots, "complete_source_work_projected": shots*result["source_instructions_per_trial"],
        "classical_readout_bits_projected": shots*(n+1),
        "postselection_retry_discount": False,
    })
    return result


def accepted_output_source_budget(solution: PhaseSolution, n: int, *, input_mode: str = "plus_i",
                                  source_bias_allowance: float = 0.02,
                                  synthesis_bias_allowance: float = 0.005,
                                  sampling_allowance: float = 0.025,
                                  total_failure_probability: float = 0.05,
                                  physical_failure_probability: float = 0.005) -> dict:
    """Normalized accepted-Z contract with explicit coherent amplification.

    If full-unitary error is eta and ideal success>=p_min, accepted states
    have success>=p_min-2eta and Pauli mean error<=4eta/(p_min-2eta).
    The source and synthesis allocations are applied successively, reducing
    the success lower bound before choosing the capped complete-attempt
    budget. Their error premises require independent certificates; fitting
    and this calculation are not such certificates.
    """
    values = (source_bias_allowance, synthesis_bias_allowance, sampling_allowance,
              total_failure_probability, physical_failure_probability)
    if any(isinstance(v, bool) or not isinstance(v, Real) or not math.isfinite(v) or v <= 0 for v in values):
        raise ValueError("accepted-output budgets require positive finite reals")
    if source_bias_allowance+synthesis_bias_allowance+sampling_allowance > 1:
        raise ValueError("accepted-output error budget exceeds one")
    if not physical_failure_probability < total_failure_probability <= 0.5:
        raise ValueError("accepted-output physical failure reserve must lie below total<=1/2")
    result = complete_source_budget(solution, n, input_mode=input_mode)
    ideal_success = result["ideal_coefficient_success_lower_bound"]
    if ideal_success is None:
        raise ValueError("accepted output lacks a positive coefficient-derived success bound")
    eta_source = source_bias_allowance*ideal_success/(4+2*source_bias_allowance)
    source_success = ideal_success-2*eta_source
    eta_synthesis = synthesis_bias_allowance*source_success/(4+2*synthesis_bias_allowance)
    compiled_success = source_success-2*eta_synthesis
    if not 0 < compiled_success <= source_success <= ideal_success:
        raise ValueError("accepted-output success margins are not positive")
    sampling_failure = retry_failure = (total_failure_probability-physical_failure_probability)/2
    accepted = _sample_count(float(sampling_allowance), float(sampling_failure))
    attempts = _attempt_count(accepted, compiled_success, retry_failure)
    result.update({
        "output_mode": "normalized data0-Z on accepted ancilla-zero outputs",
        "source_bias_allowance": float(source_bias_allowance),
        "synthesis_bias_allowance": float(synthesis_bias_allowance),
        "sampling_allowance": float(sampling_allowance),
        "source_unitary_allowance": float(eta_source),
        "synthesis_operator_allowance": float(eta_synthesis),
        "source_success_lower_bound": float(source_success),
        "compiled_success_lower_bound": float(compiled_success),
        "source_conditional_bias_bound": float(4*eta_source/(ideal_success-2*eta_source)),
        "synthesis_conditional_bias_bound": float(4*eta_synthesis/(source_success-2*eta_synthesis)),
        "epsilon": float(source_bias_allowance+synthesis_bias_allowance+sampling_allowance),
        "failure_probability": float(total_failure_probability),
        "physical_failure_probability": float(physical_failure_probability),
        "sampling_failure_probability": float(sampling_failure), "retry_failure_probability": float(retry_failure),
        "accepted_samples_projected": accepted, "complete_attempts_projected": attempts,
        "complete_source_work_projected": attempts*result["source_instructions_per_trial"],
        "classical_readout_bits_projected": attempts*(n+1),
        "conditional_bias_formula": "4eta/(p_min-2eta); requires certified whole-unitary eta and fresh iid trials",
        "rounding_and_source_error_certified": False,
        "postselection_retry_discount": False,
    })
    return result
