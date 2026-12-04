# SPDX-License-Identifier: MIT
"""Original bounded Lin--Tong spectral-CDF circuits and clarified inference.

The unsquared Chebyshev/Fourier construction follows the inspected published
PRX Quantum 3,010318 and arXiv2102.11340v2. Real batch comparisons, the affine
filter adjustment and the full-tree confidence allocation are explicit local
clarifications. Numerical/IID premises are not proved by float tolerances.
No hardware, native synthesis, QDK query or formal proof is executed here.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, fields
from fractions import Fraction
import hashlib
import importlib.metadata
import json
import math
import sys

import numpy as np
from qiskit.quantum_info import DensityMatrix, Operator, Statevector
from scipy.linalg import expm

from . import qcels
from .phase_safe_qasm import dumps_phase_safe

ACCESS_SHA256 = "5f0adf67108d667653a6c246bad3fa8b699e884c487b9e510d7d923c3ae96845"
PHASE_SHA256 = "2c82a55b1053bfac9ca89c03724b3a1f9cebe04d4d540e6c6d8d0e72fb37343a"
PROFILES = ("original_batch_majority", "full_tree_conditional")
PI_LOWER, PI_UPPER = Fraction(3), Fraction(22, 7)


def fraction(value):
    if isinstance(value, bool):
        raise ValueError("Boolean is not a numerical input")
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError("Nonfinite numerical input")
        return Fraction.from_float(value)
    return Fraction(value)


def bounded_int(value, low, high, label):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f"{label} must be an integer in its bounded domain")
    return value


def rational_record(value):
    """Canonical hex avoids Python's global large-decimal-string limit."""
    value = fraction(value)
    try:
        preview = float(value)
    except OverflowError:
        preview = None
    if preview is not None and not math.isfinite(preview):
        preview = None
    return {"numerator_hex": hex(value.numerator),
            "denominator_hex": hex(value.denominator),
            "numerator_bits": abs(value.numerator).bit_length(),
            "denominator_bits": value.denominator.bit_length(), "float": preview}


def rational_from_record(record, max_bits=32768):
    if not isinstance(record, dict):
        raise ValueError("Rational record must be an object")
    values = []
    for key in ("numerator_hex", "denominator_hex"):
        text = record.get(key)
        if not isinstance(text, str) or len(text) > (max_bits + 3)//4 + 4:
            raise ValueError("Bounded hexadecimal rational required")
        try:
            value = int(text, 16)
        except ValueError as error:
            raise ValueError("Invalid hexadecimal rational") from error
        if hex(value) != text or abs(value).bit_length() > max_bits:
            raise ValueError("Noncanonical or oversized hexadecimal rational")
        values.append(value)
    if values[1] <= 0 or math.gcd(*values) != 1:
        raise ValueError("Reduced positive-denominator rational required")
    return Fraction(*values)


class CDFRefusal(ValueError):
    def __init__(self, status, details=None):
        self.status = status
        self.details = dict(details or {})
        super().__init__(status)

    def record(self):
        return {"status": self.status, "details": self.details,
                "returned_energy": False, "spent_work_preserved": True}


@dataclass(frozen=True)
class CDFCaps:
    degree: int = 256
    integer_bits: int = 32768
    live_integer_bits: int = 16777216
    laurent_updates: int = 200000
    arithmetic_actions: int = 1000000
    bit_work: int = 17592186044416
    pi_bits: int = 128
    pi_terms: int = 256
    mass_bits: int = 8192
    cell_bits: int = 128
    batch_samples: int = 65536
    batches: int = 257
    total_pairs: int = 2097152
    search_steps: int = 12
    query_terms: int = 16777216
    dense_data: int = 4
    dense_classes: int = 1024
    evaluation_chunk: int = 4096
    trial_primitives: int = 20000
    schedule_primitives: int = 200000

    def __post_init__(self):
        for field in fields(self):
            bounded_int(getattr(self, field.name), 1, field.default, field.name)


DEFAULT_CAPS = CDFCaps()


def _input_fraction(value, label):
    result = fraction(value)
    if max(abs(result.numerator).bit_length(), result.denominator.bit_length()) > 64:
        raise ValueError(f"{label} exceeds the64-bit input rational guard")
    return result


@dataclass(frozen=True)
class CDFModel:
    n_data: int = 1
    z: float = 1.0
    x: float = .25
    bias: float = .125
    energy_center: float = 0.0

    def __post_init__(self):
        bounded_int(self.n_data, 1, 32, "n_data")
        for name in ("z", "x", "bias", "energy_center"):
            value = _input_fraction(getattr(self, name), name)
            converted = float(value)
            if not math.isfinite(converted):
                raise ValueError("Finite model coefficient required")
            object.__setattr__(self, name, converted)
        if abs(self.bias) > 16 or abs(self.energy_center) > 16:
            raise ValueError("Bounded bias/center reference-resolution domain is |value|<=16")
        self.access_model()

    def access_model(self):
        return qcels.OnsiteHamiltonian(self.n_data, self.z, self.x,
                                      self.bias-self.energy_center)

    @property
    def coefficient_bound(self):
        return (abs(fraction(self.bias)-fraction(self.energy_center))
                + self.n_data*(abs(fraction(self.z))+abs(fraction(self.x))))

    @property
    def tau(self):
        return 1/(2*self.coefficient_bound)

    def ground_overlap_lower(self):
        return self.access_model().ground_overlap_lower()

    def record(self):
        requested_bias = fraction(self.bias)-fraction(self.energy_center)
        applied_bias = fraction(self.access_model().bias)
        return {"n_data": self.n_data, "z": self.z, "x": self.x, "bias": self.bias,
                "energy_center": self.energy_center, "family": "bias I+sum(z Zi+x Xi)",
                "preparation": "literal X on every data wire",
                "coefficient_bound": rational_record(self.coefficient_bound),
                "tau_requested": rational_record(self.tau),
                "requested_centered_bias": rational_record(requested_bias),
                "applied_centered_bias": rational_record(applied_bias),
                "centered_bias_conversion_error": rational_record(abs(requested_bias-applied_bias)),
                "model_input_convention": "actual binary float coefficients after bounded input conversion",
                "bias_and_center_absolute_cap": 16,
                "structural_ground_overlap_lower": rational_record(self.ground_overlap_lower()),
                "classically_easy_family": True, "fast_forwardable_family": True,
                "general_interacting_access_implemented": False}


@dataclass(frozen=True)
class CDFConfig:
    delta: Fraction = Fraction(1, 8)
    eta: Fraction = Fraction(1, 2)
    epsilon_A: Fraction | None = None
    profile: str = "original_batch_majority"
    batch_samples: int = 128
    batches: int = 9
    failure_target: Fraction = Fraction(1, 10)

    def __post_init__(self):
        for name in ("delta", "eta", "failure_target"):
            object.__setattr__(self, name, _input_fraction(getattr(self, name), name))
        if not 0 < self.delta <= Fraction(1, 2) or not 0 < self.eta < 1:
            raise ValueError("Require0<delta<=1/2 and0<eta<1")
        if not 0 < self.failure_target < 1 or self.profile not in PROFILES:
            raise ValueError("Unsupported profile or failure target")
        epsilon = self.eta/32 if self.epsilon_A is None else _input_fraction(self.epsilon_A, "epsilon_A")
        if not 0 < epsilon <= self.eta/32:
            raise ValueError("Raw filter allowance must reserve numerical headroom")
        object.__setattr__(self, "epsilon_A", epsilon)
        bounded_int(self.batch_samples, 1, DEFAULT_CAPS.batch_samples, "batch_samples")
        bounded_int(self.batches, 1, DEFAULT_CAPS.batches, "batches")

    def record(self):
        return {"delta": rational_record(self.delta), "eta": rational_record(self.eta),
                "epsilon_A": rational_record(self.epsilon_A), "profile": self.profile,
                "empirical_requested_batch_samples": self.batch_samples,
                "empirical_requested_batches": self.batches,
                "failure_target": rational_record(self.failure_target),
                "source_adaptive_theorem_transferred": False}


class _Arithmetic:
    """Observed API actions plus a conservative operand-bit-work proxy."""
    def __init__(self, caps):
        self.caps = caps
        self.actions = self.updates = self.proxy = self.maximum_bits = self.live_bits = 0
        self.rational_actions = 0
        self.prior_stages = {}

    def record(self):
        return {"arithmetic_actions": self.actions, "laurent_updates": self.updates,
                "rational_actions": self.rational_actions,
                "operand_bit_work_proxy": self.proxy, "maximum_operand_bits": self.maximum_bits,
                "maximum_live_integer_bits": self.live_bits,
                "prior_stages": dict(self.prior_stages),
                "proxy_is_hardware_time": False}

    def charge(self, bits, proxy=0):
        if bits > self.caps.integer_bits or self.actions+1 > self.caps.arithmetic_actions or self.proxy+proxy > self.caps.bit_work:
            raise CDFRefusal("arithmetic_budget_refused", self.record())
        self.actions += 1; self.proxy += proxy; self.maximum_bits = max(self.maximum_bits, bits)

    def mul(self, a, b):
        aa, bb = abs(a).bit_length(), abs(b).bit_length()
        self.charge(aa+bb, aa*bb)
        return a*b

    def add(self, a, b):
        size = max(abs(a).bit_length(), abs(b).bit_length())+1
        self.charge(size, size)
        return a+b

    def rational(self, a, b, operation):
        bits_a = max(abs(a.numerator).bit_length(), a.denominator.bit_length())
        bits_b = max(abs(b.numerator).bit_length(), b.denominator.bit_length())
        predicted = bits_a+bits_b+1
        self.charge(predicted, 8*(bits_a+bits_b+1)**2)
        self.rational_actions += 1
        value = a+b if operation == "add" else a*b if operation == "mul" else a/b
        if max(abs(value.numerator).bit_length(), value.denominator.bit_length()) > self.caps.integer_bits:
            raise CDFRefusal("rational_budget_refused", self.record())
        return value

    def observe_live(self, *arrays):
        current = sum(abs(x).bit_length() for array in arrays for x in array)
        if current > self.caps.live_integer_bits:
            raise CDFRefusal("live_integer_budget_refused", self.record())
        self.live_bits = max(self.live_bits, current)


def _laurent_rows(a, degree, caps, budget):
    a = fraction(a); bounded_int(degree, 1, caps.degree, "degree")
    if not 0 < a <= Fraction(1, 36):
        raise ValueError("Rational narrowed-kernel parameter outside supported domain")
    A, B = a.numerator, a.denominator; h = 2*B
    h2 = budget.mul(h, h); side = 2*(A+B); central = 4*A
    previous, current, power = [1], [A+B, 2*A, A+B], h
    budget.observe_live(previous, current, [power])
    yield {"degree": 1, "a": a, "h": h, "power_h": power,
           "scaled_coefficients": tuple(current), "arithmetic": budget.record()}
    for k in range(1, degree):
        following = []
        def get(row, radius, j):
            return row[j+radius] if -radius <= j <= radius else 0
        for j in range(-k-1, k+2):
            if budget.updates+1 > caps.laurent_updates:
                raise CDFRefusal("laurent_update_budget_refused", budget.record())
            value = budget.add(budget.mul(central, get(current, k, j)),
                               budget.mul(side, budget.add(get(current, k, j-1), get(current, k, j+1))))
            value = budget.add(value, -budget.mul(h2, get(previous, k-1, j)))
            budget.updates += 1; following.append(value)
        power = budget.mul(power, h)
        budget.observe_live(previous, current, following, [power])
        previous, current = current, following
        yield {"degree": k+1, "a": a, "h": h, "power_h": power,
               "scaled_coefficients": tuple(current), "arithmetic": budget.record()}


def laurent_polynomial(a, degree, *, caps=DEFAULT_CAPS):
    """Return exact scaled coefficients of the UNSQUARED Chebyshev kernel."""
    last = None
    for last in _laurent_rows(a, degree, caps, _Arithmetic(caps)):
        pass
    return last


@dataclass(frozen=True)
class CDFKernel:
    degree: int
    delta: Fraction
    epsilon_A: Fraction
    a: Fraction
    h: int
    power_h: int
    scaled_coefficients: tuple
    arithmetic: dict
    caps: CDFCaps = DEFAULT_CAPS

    def __post_init__(self):
        self.validate()
        checked = laurent_polynomial(self.a, self.degree, caps=self.caps)
        if checked["scaled_coefficients"] != self.scaled_coefficients:
            raise ValueError("Array is not the declared unsquared Chebyshev polynomial")
        prior = dict(self.arithmetic); validation = checked["arithmetic"]
        combined = dict(prior)
        for key, cap in (("arithmetic_actions", self.caps.arithmetic_actions),
                         ("laurent_updates", self.caps.laurent_updates),
                         ("operand_bit_work_proxy", self.caps.bit_work)):
            value = prior.get(key, 0)+validation[key]
            if value > cap:
                raise CDFRefusal("kernel_validation_budget_refused", {"construction": prior, "validation": validation})
            combined[key] = value
        combined["construction_arithmetic"] = prior; combined["validation_arithmetic"] = validation
        combined["polynomial_reconstruction_checked"] = True
        object.__setattr__(self, "arithmetic", combined)

    @property
    def p0(self):
        return self.scaled_coefficients[self.degree]

    @property
    def q0(self):
        return Fraction(self.p0, self.power_h)

    def coefficient(self, j):
        bounded_int(j, -self.degree, self.degree, "mode")
        return Fraction(self.scaled_coefficients[j+self.degree], self.power_h)

    def validate(self):
        bounded_int(self.degree, 1, DEFAULT_CAPS.degree, "kernel degree")
        if (not 0 < self.delta <= Fraction(1,2) or not 0 < self.epsilon_A < 1
                or type(self.h) is not int or self.h <= 0 or self.h.bit_length() > 256
                or type(self.power_h) is not int or self.power_h <= 0
                or self.power_h.bit_length() > DEFAULT_CAPS.integer_bits
                or any(type(x) is not int or abs(x).bit_length() > DEFAULT_CAPS.integer_bits for x in self.scaled_coefficients)
                or len(self.scaled_coefficients) != 2*self.degree+1
                or self.scaled_coefficients != tuple(reversed(self.scaled_coefficients))
                or self.a != (self.delta/3)**2 or self.h != 2*self.a.denominator
                or self.power_h != self.h**self.degree or self.p0 <= 0
                or self.epsilon_A*self.p0 < 2*self.power_h):
            raise ValueError("Invalid finite kernel normalization/structure")

    def record(self):
        self.validate()
        return {"schema": "openquantum.spectral_cdf.kernel.v1", "degree": self.degree,
                "delta": rational_record(self.delta), "epsilon_A": rational_record(self.epsilon_A),
                "a": rational_record(self.a), "search_blur": rational_record(2*self.delta/3),
                "actual_transition": "2atan(delta/3), no wider than search blur",
                "h_hex": hex(self.h), "power_h_hex": hex(self.power_h),
                "scaled_coefficients_hex": [hex(x) for x in self.scaled_coefficients],
                "q0": rational_record(self.q0), "N": "2*pi*q0",
                "normalization_integer_inequality_checked": True,
                "unsquared": True, "pointwise_clipped": False, "arithmetic": dict(self.arithmetic),
                "formal_or_uniform_numeric_proof": False}


def choose_filter_degree(config, *, degree=None, caps=DEFAULT_CAPS):
    """Bounded degree search; costs include all attempted polynomials."""
    if not isinstance(config, CDFConfig):
        raise ValueError("CDFConfig required")
    a = (config.delta/3)**2; budget = _Arithmetic(caps)
    last_degree = degree if degree is not None else caps.degree
    bounded_int(last_degree, 1, caps.degree, "requested degree")
    for poly in _laurent_rows(a, last_degree, caps, budget):
        d = poly["degree"]
        p0 = poly["scaled_coefficients"][d]
        left = budget.mul(config.epsilon_A.numerator, p0)
        right = budget.mul(2*config.epsilon_A.denominator, poly["power_h"])
        if (degree is None or d == degree) and p0 > 0 and left >= right:
            ledger = budget.record()
            kernel = CDFKernel(d, config.delta, config.epsilon_A, a, poly["h"], poly["power_h"],
                               poly["scaled_coefficients"], ledger, caps)
            kernel.validate(); return kernel
    raise CDFRefusal("normalization_not_sufficient", dict(budget.record(), last_degree=last_degree))


def pi_enclosure(bits=64, *, caps=DEFAULT_CAPS):
    bounded_int(bits, 1, caps.pi_bits, "pi bits")
    budget = _Arithmetic(caps)
    def atan_interval(inverse, terms):
        total = Fraction(0)
        for k in range(terms):
            term = Fraction((-1)**k, (2*k+1)*inverse**(2*k+1))
            total = budget.rational(total, term, "add")
        remainder = Fraction((-1)**terms, (2*terms+1)*inverse**(2*terms+1))
        other = budget.rational(total, remainder, "add")
        return min(total, other), max(total, other)
    # Each attempt is charged; doubling terms keeps this bounded.
    terms = 1
    while terms <= caps.pi_terms:
        al, au = atan_interval(5, terms); bl, bu = atan_interval(239, terms)
        lo = budget.rational(16*al, -4*bu, "add")
        hi = budget.rational(16*au, -4*bl, "add")
        if hi-lo <= Fraction(1, 1 << bits) and PI_LOWER < lo < hi < PI_UPPER:
            return {"lower": lo, "upper": hi, "midpoint": (lo+hi)/2, "bits": bits,
                    "series_terms_each": terms, "identity": "16atan(1/5)-4atan(1/239)",
                    "alternating_remainders_used": True, "arithmetic": budget.record()}
        terms *= 2
    raise CDFRefusal("pi_enclosure_budget_refused", budget.record())


@dataclass(frozen=True)
class CDFCoefficients:
    kernel: CDFKernel
    c0: Fraction
    r: tuple
    pi_lower: Fraction
    pi_upper: Fraction
    pi_hat: Fraction
    norm: Fraction
    coefficient_bias_bound: Fraction
    masses: tuple
    total_mass: int
    cdf_ends: tuple
    arithmetic: dict
    pi_bits: int = 64
    caps: CDFCaps = DEFAULT_CAPS

    def __post_init__(self):
        self.kernel.validate()
        if not isinstance(self.caps,CDFCaps) or self.kernel.degree > self.caps.degree:
            raise CDFRefusal("kernel_degree_budget_refused")
        D = 1+3*self.kernel.epsilon_A/2
        expected_r = tuple((j, Fraction(self.kernel.scaled_coefficients[j+self.kernel.degree], self.kernel.p0*j)/D)
                           for j in range(-self.kernel.degree, self.kernel.degree+1)
                           if j and j % 2 and self.kernel.scaled_coefficients[j+self.kernel.degree])
        if self.r != expected_r or self.c0 != (1+self.kernel.epsilon_A)/(2+3*self.kernel.epsilon_A):
            raise ValueError("Main coefficient convention mismatch")
        if not PI_LOWER < self.pi_lower <= self.pi_hat <= self.pi_upper < PI_UPPER:
            raise ValueError("Invalid declared pi realization")
        check = pi_enclosure(self.pi_bits, caps=self.caps)
        if (self.pi_lower, self.pi_upper, self.pi_hat) != (check["lower"], check["upper"], check["midpoint"]):
            raise ValueError("Pi enclosure differs from declared exact Machin certificate")
        S = sum(abs(v) for j, v in self.r if j > 0)
        if self.coefficient_bias_bound != 2*S*(self.pi_upper-self.pi_lower)/self.pi_lower**2:
            raise ValueError("Coefficient discrepancy bound mismatch")
        if self.coefficient_bias_bound > self.kernel.epsilon_A/2:
            raise ValueError("Coefficient discrepancy exceeds allocated headroom")
        magnitudes = dict([(0, self.c0)]+[(j, abs(v)/self.pi_hat) for j, v in self.r])
        if self.norm != sum(magnitudes.values()) or self.norm <= 0:
            raise ValueError("Actual represented norm mismatch")
        if (tuple(j for j, _ in self.masses) != tuple(sorted(magnitudes))
                or any(type(w) is not int or w <= 0 for _, w in self.masses)
                or self.total_mass != sum(w for _, w in self.masses)
                or self.total_mass.bit_length() > self.caps.mass_bits
                or any(Fraction(w, self.total_mass) != magnitudes[j]/self.norm for j, w in self.masses)):
            raise ValueError("Importance masses differ from actual represented coefficients")
        cumulative = []; value = 0
        for _, w in self.masses:
            value += w; cumulative.append(value)
        if tuple(cumulative) != self.cdf_ends:
            raise ValueError("Exact cumulative mass table mismatch")
        prior = dict(self.arithmetic); validation = check["arithmetic"]
        combined = dict(prior)
        for key, cap in (("arithmetic_actions", self.caps.arithmetic_actions),
                         ("operand_bit_work_proxy", self.caps.bit_work)):
            value = prior.get(key, 0)+validation[key]
            if value > cap:
                raise CDFRefusal("coefficient_validation_budget_refused", {"construction": prior, "validation": validation})
            combined[key] = value
        combined["pi_validation_arithmetic"] = validation
        object.__setattr__(self, "arithmetic", combined)

    @property
    def modes(self):
        return tuple(j for j, mass in self.masses)

    def signed_r(self, j):
        return dict(self.r).get(j, Fraction(0))

    def complex_coefficients(self):
        return {j: complex(float(self.c0), 0) if j == 0 else complex(0, -float(self.signed_r(j)/self.pi_hat))
                for j in self.modes}

    def record(self):
        return {"schema": "openquantum.spectral_cdf.coefficients.v1",
                "kernel": self.kernel.record(), "c0": rational_record(self.c0),
                "odd_r": {str(j): rational_record(v) for j, v in self.r},
                "nonzero_even_coefficients": "exactly zero", "main_convention": "sum(c_j*exp(i*j*x))",
                "raw_c0": "1/2", "affine_D": rational_record(1+3*self.kernel.epsilon_A/2),
                "pi_lower": rational_record(self.pi_lower), "pi_upper": rational_record(self.pi_upper),
                "pi_hat": rational_record(self.pi_hat), "norm": rational_record(self.norm),
                "pi_enclosure_bits": self.pi_bits,
                "coefficient_l1_bias_bound": rational_record(self.coefficient_bias_bound),
                "masses": [{"mode": j, "mass_hex": hex(w)} for j, w in self.masses],
                "total_mass_hex": hex(self.total_mass), "literal_irrational_source_sampler": False,
                "cdf_ends_hex": [hex(x) for x in self.cdf_ends],
                "sampler_uses_actual_represented_coefficient_norm": True,
                "arithmetic": dict(self.arithmetic), "formal_numeric_premises_proved": False}


def represent_coefficients(kernel, *, pi_bits=64, caps=DEFAULT_CAPS):
    kernel.validate()
    if kernel.degree > caps.degree:
        raise CDFRefusal("kernel_degree_budget_refused", {"required_degree": kernel.degree, "degree_cap": caps.degree})
    enclosure = pi_enclosure(pi_bits, caps=caps); budget = _Arithmetic(caps)
    previous = enclosure["arithmetic"]
    budget.actions = previous["arithmetic_actions"]; budget.proxy = previous["operand_bit_work_proxy"]
    budget.rational_actions = previous["rational_actions"]; budget.maximum_bits = previous["maximum_operand_bits"]
    budget.prior_stages = {"pi_enclosure": previous}
    epsilon = kernel.epsilon_A
    D = budget.rational(Fraction(1), budget.rational(epsilon, Fraction(3,2), "mul"), "add")
    c0 = budget.rational(budget.rational(Fraction(1), epsilon, "add"),
                         budget.rational(Fraction(2), budget.rational(epsilon, Fraction(3), "mul"), "add"), "div")
    r = []
    for j in range(-kernel.degree, kernel.degree+1):
        if j and j % 2:
            denominator = budget.mul(kernel.p0, j)
            value = budget.rational(Fraction(kernel.scaled_coefficients[j+kernel.degree], denominator), D, "div")
            if value:
                r.append((j, value))
    magnitudes = [(0, c0)] + [(j, budget.rational(abs(v), enclosure["midpoint"], "div")) for j, v in r]
    magnitudes.sort(); norm = Fraction(0)
    for _, value in magnitudes:
        norm = budget.rational(norm, value, "add")
    S = Fraction(0)
    for j, v in r:
        if j > 0:
            S = budget.rational(S, abs(v), "add")
    width = budget.rational(enclosure["upper"], -enclosure["lower"], "add")
    numerator = budget.rational(budget.rational(Fraction(2), S, "mul"), width, "mul")
    bias = budget.rational(numerator, budget.rational(enclosure["lower"], enclosure["lower"], "mul"), "div")
    if bias > kernel.epsilon_A/2:
        raise CDFRefusal("coefficient_bias_budget_refused", {"bias": rational_record(bias), "spent_arithmetic": budget.record()})
    common = 1
    for _, value in magnitudes:
        divisor = math.gcd(common, value.denominator)
        budget.charge(common.bit_length()+value.denominator.bit_length(),
                      common.bit_length()*value.denominator.bit_length())
        common = (common//divisor)*value.denominator
        if common.bit_length() > caps.mass_bits:
            raise CDFRefusal("sampler_mass_budget_refused", budget.record())
    masses = [(j, budget.mul(value.numerator, common//value.denominator)) for j, value in magnitudes]
    divisor = 0
    for _, value in masses:
        divisor = math.gcd(divisor, value)
    masses = tuple((j, value//divisor) for j, value in masses); total = sum(value for _, value in masses)
    if total.bit_length() > caps.mass_bits or any(w <= 0 for _, w in masses):
        raise CDFRefusal("sampler_mass_budget_refused", budget.record())
    budget.observe_live([common, total], [w for _, w in masses])
    if sum(Fraction(w, total) for _, w in masses) != 1:
        raise ArithmeticError("Mass normalization failed")
    cumulative = []; running = 0
    for _, w in masses:
        running += w; cumulative.append(running)
    return CDFCoefficients(kernel, c0, tuple(r), enclosure["lower"], enclosure["upper"],
                           enclosure["midpoint"], norm, bias, masses, total, tuple(cumulative), budget.record(), pi_bits, caps)


def _coefficient_caps(coefficients, caps):
    if not isinstance(coefficients, CDFCoefficients) or not isinstance(caps, CDFCaps):
        raise ValueError("Represented coefficients and bounded caps required")
    if coefficients.kernel.degree > caps.degree:
        raise CDFRefusal("kernel_degree_budget_refused", {"required_degree": coefficients.kernel.degree, "degree_cap": caps.degree})
    if coefficients.total_mass.bit_length() > caps.mass_bits:
        raise CDFRefusal("sampler_mass_budget_refused", {"required_bits": coefficients.total_mass.bit_length(), "cap": caps.mass_bits})
    if coefficients.pi_bits > caps.pi_bits:
        raise CDFRefusal("pi_enclosure_budget_refused", {"required_bits": coefficients.pi_bits, "cap": caps.pi_bits})
    integers = [coefficients.kernel.h, coefficients.kernel.power_h, coefficients.total_mass]
    integers.extend(coefficients.kernel.scaled_coefficients); integers.extend(coefficients.cdf_ends)
    rationals = [coefficients.c0,coefficients.norm,coefficients.pi_lower,coefficients.pi_upper,
                 coefficients.pi_hat,coefficients.coefficient_bias_bound]+[r for _,r in coefficients.r]
    maximum = max([abs(x).bit_length() for x in integers]+
                  [max(abs(x.numerator).bit_length(),x.denominator.bit_length()) for x in rationals])
    if maximum > caps.integer_bits:
        raise CDFRefusal("coefficient_integer_budget_refused", {"required_bits": maximum, "cap": caps.integer_bits})


def dyadic_mode_sample(coefficients, bit_source, *, max_bits=128):
    """One uniform prefix; ambiguous cells abort without a conditioned redraw."""
    bounded_int(max_bits, 1, DEFAULT_CAPS.cell_bits, "cell bits")
    masses = coefficients.masses; total = coefficients.total_mass
    if type(total) is not int or total <= 0:
        raise ValueError("Exact positive integer total mass required")
    if isinstance(coefficients, CDFCoefficients):
        cumulative = coefficients.cdf_ends
    else:
        # Component-only fixtures may supply a synthetic exact categorical law.
        if total <= 0 or any(type(w) is not int or w <= 0 for _, w in masses) or sum(w for _, w in masses) != total:
            raise ValueError("Invalid exact coefficient mass table")
        running = 0; values = []
        for _, w in masses:
            running += w; values.append(running)
        cumulative = tuple(values)
    prefix = 0; used = 0; comparisons = 0
    while used < max_bits:
        block = min(64, max_bits-used); value = bit_source(block)
        if type(value) is not int or not 0 <= value < 1 << block:
            raise ValueError("Bit source returned an invalid bounded uniform word")
        prefix = (prefix << block) | value; used += block; denominator = 1 << used
        left, right = prefix*total, (prefix+1)*total
        lo, hi = 0, len(cumulative)
        while lo < hi:
            middle = (lo+hi)//2; comparisons += 1
            if left < cumulative[middle]*denominator:
                hi = middle
            else:
                lo = middle+1
        comparisons += 1
        if lo < len(masses) and right <= cumulative[lo]*denominator:
            return {"status": "sampled", "mode": masses[lo][0], "used_bits": used,
                    "prefix_hex": hex(prefix), "redraws": 0, "comparison_count": comparisons,
                    "abort_upper_ideal_uniform": rational_record(Fraction(len(masses)-1, 1 << max_bits))}
    return {"status": "sampler_inconclusive", "mode": None, "used_bits": used,
            "prefix_hex": hex(prefix), "redraws": 0,
            "comparison_count": comparisons,
            "abort_upper_ideal_uniform": rational_record(Fraction(len(masses)-1, 1 << max_bits))}


def _ceil(value):
    value = fraction(value)
    return -(-value.numerator//value.denominator)


def _ceil_log2(value):
    value = fraction(value)
    if value <= 0:
        raise ValueError("Positive logarithm argument required")
    result = max(0, value.numerator.bit_length()-value.denominator.bit_length())
    while (1 << result)*value.denominator < value.numerator:
        result += 1
    return result


def search_depth_bound(delta, *, caps=DEFAULT_CAPS):
    delta = fraction(delta)
    if not 0 < delta <= Fraction(1,2):
        raise ValueError("Phase tolerance outside supported range")
    result = _ceil_log2(PI_UPPER/delta-2)
    if result > caps.search_steps:
        raise CDFRefusal("search_depth_budget_refused", {"required_steps": result})
    return result


def _required_batches(coefficients, config, steps, caps=DEFAULT_CAPS):
    budget = _Arithmetic(caps)
    if config.profile == "original_batch_majority":
        return config.batch_samples, config.batches, budget.record()
    norm2 = budget.rational(coefficients.norm,coefficients.norm,"mul")
    eta2 = budget.rational(config.eta,config.eta,"mul")
    required = budget.rational(Fraction(512),budget.rational(norm2,eta2,"div"),"mul")
    Ns = _ceil(required)
    k = _ceil_log2(Fraction((1 << steps)-1)/(15*config.failure_target/16))
    return Ns, 8*k+1, budget.record()


def plan_workload(model, coefficients, config, *, caps=DEFAULT_CAPS):
    """Plan actual coefficient-based counts; conditional premises stay pending."""
    if not isinstance(model, CDFModel) or not isinstance(coefficients, CDFCoefficients) or not isinstance(config, CDFConfig):
        raise ValueError("CDF model, represented coefficients and config required")
    _coefficient_caps(coefficients, caps)
    if coefficients.kernel.delta != config.delta or coefficients.kernel.epsilon_A != config.epsilon_A:
        raise ValueError("Filter and search parameters differ")
    if config.eta > model.ground_overlap_lower():
        raise CDFRefusal("ground_overlap_promise_refused", {"lower": rational_record(model.ground_overlap_lower())})
    if coefficients.kernel.degree*model.tau > 4096:
        raise CDFRefusal("evolution_time_budget_refused")
    steps = search_depth_bound(config.delta, caps=caps); Q = (1 << steps)-1
    Ns, Nb, planning_arithmetic = _required_batches(coefficients, config, steps, caps)
    if config.profile == "original_batch_majority":
        allocation = None
    else:
        # e<=eta/8 is an explicitly UNPROVED numeric/signal/IID premise.
        k = _ceil_log2(Fraction(Q)/(15*config.failure_target/16))
        allocation = {"uniform_tree_size": Q, "k": k,
            "statistical_failure_allowance": rational_record(15*config.failure_target/16),
            "sampler_abort_allowance": rational_record(config.failure_target/16),
            "margin": rational_record(config.eta/8),
            "total_nonstatistical_allowance": rational_record(config.eta/8),
            "raw_filter_error_upper": rational_record(2*config.epsilon_A),
            "coefficient_bias_upper": rational_record(coefficients.coefficient_bias_bound),
            "signal_allowance": rational_record(config.eta/64),
            "evaluation_allowance": rational_record(config.eta/64),
            "reserved_numerical_allowance": rational_record(config.eta/64),
            "source_adaptive_theorem_transferred": False,
            "uniform_numeric_and_iid_premises_proved": False,
            "guaranteed_return_or_hardware_confidence": False}
    M = Ns*Nb; terms = steps*M
    requirements = {"batch_samples": Ns, "batches": Nb, "data_pairs": M,
                    "search_steps_bound": steps, "query_sample_terms_bound": terms,
                    "planning_arithmetic": planning_arithmetic}
    if Ns > caps.batch_samples or Nb > caps.batches or M > caps.total_pairs or terms > caps.query_terms:
        raise CDFRefusal("complete_workload_budget_refused", requirements)
    source_upper = 2*len(coefficients.modes)*(9*model.n_data+8)
    if source_upper > caps.schedule_primitives:
        raise CDFRefusal("source_class_budget_refused", dict(requirements, conservative_source_class_primitives=source_upper))
    # Two at-most128-bit prefix stages, logarithmic exact integer comparisons.
    comparisons_upper = 2*(_ceil_log2(len(coefficients.modes))+2)
    sampler_proxy = M*comparisons_upper*coefficients.total_mass.bit_length()*caps.cell_bits
    if sampler_proxy > caps.bit_work:
        raise CDFRefusal("sampler_bit_work_budget_refused", dict(requirements, bit_work_proxy=sampler_proxy))
    abort_upper = Fraction(M*(len(coefficients.modes)-1), 1 << caps.cell_bits)
    if config.profile == "full_tree_conditional" and abort_upper > config.failure_target/16:
        raise CDFRefusal("sampler_abort_allocation_refused", dict(requirements, abort_upper=rational_record(abort_upper)))
    return {"schema": "openquantum.spectral_cdf.plan.v1", "status": "admitted_bounded_plan",
            "profile": config.profile, **requirements, "source_modes": list(coefficients.modes),
            "conservative_source_class_primitives": source_upper,
            "sampler_bit_work_proxy_upper": sampler_proxy,
            "sampler_abort_upper_ideal_uniform": rational_record(abort_upper),
            "sampler_cell_bits": caps.cell_bits, "confidence_allocation": allocation,
            "source_theorem_transferred": False, "hardware_confidence_claimed": False,
            "uniform_numeric_premises_formally_proved": False,
            "physical_estimation_executed": False, "counts_reduced_to_fit_caps": False}


@dataclass(frozen=True)
class AffinePiPoint:
    pi_coefficient: Fraction
    delta_coefficient: Fraction

    def __post_init__(self):
        object.__setattr__(self, "pi_coefficient", fraction(self.pi_coefficient))
        object.__setattr__(self, "delta_coefficient", fraction(self.delta_coefficient))
        for value in (self.pi_coefficient, self.delta_coefficient):
            if max(abs(value.numerator).bit_length(), value.denominator.bit_length()) > 256:
                raise ValueError("Affine query coefficient exceeds its bounded domain")

    def midpoint(self, other):
        return AffinePiPoint((self.pi_coefficient+other.pi_coefficient)/2,
                             (self.delta_coefficient+other.delta_coefficient)/2)

    def shifted(self, delta_multiple):
        return AffinePiPoint(self.pi_coefficient, self.delta_coefficient+fraction(delta_multiple))

    def enclosure(self, delta, lower=PI_LOWER, upper=PI_UPPER):
        first = self.pi_coefficient*lower+self.delta_coefficient*delta
        second = self.pi_coefficient*upper+self.delta_coefficient*delta
        return min(first, second), max(first, second)

    def numeric(self, delta):
        return float(self.pi_coefficient)*math.pi+float(self.delta_coefficient*delta)

    def record(self, delta):
        return {"pi_coefficient": rational_record(self.pi_coefficient),
                "delta_coefficient": rational_record(self.delta_coefficient),
                "numeric_preview": self.numeric(delta)}


def _dataset_values(dataset, *, complete=True, caps=DEFAULT_CAPS):
    if not isinstance(dataset, dict) or dataset.get("status") not in ("complete", "sampler_inconclusive", "incomplete_data"):
        raise ValueError("Explicit bounded dataset status required")
    modes, X, Y = dataset.get("modes"), dataset.get("X"), dataset.get("Y")
    if any(not isinstance(values, (list, tuple)) for values in (modes, X, Y)) or not len(modes) == len(X) == len(Y):
        raise ValueError("Complete per-pair signed columns required")
    if len(modes) > caps.total_pairs:
        raise CDFRefusal("dataset_size_budget_refused")
    for j, x, y in zip(modes, X, Y):
        bounded_int(j, -caps.degree, caps.degree, "signed mode")
        if type(x) is not int or x not in (-1,1) or type(y) is not int or y not in (-1,1):
            raise ValueError("Two fresh signed quadrature outcomes required, including mode zero")
    if complete and (dataset["status"] != "complete" or dataset.get("partial_trials")):
        raise CDFRefusal("incomplete_dataset", {"completed_pairs": len(modes)})
    return modes, X, Y


def evaluate_real_batches(coefficients, dataset, query, *, caps=DEFAULT_CAPS):
    _coefficient_caps(coefficients, caps)
    modes, X, Y = _dataset_values(dataset, caps=caps)
    Ns = bounded_int(dataset.get("batch_samples"), 1, caps.batch_samples, "batch samples")
    Nb = bounded_int(dataset.get("batches"), 1, caps.batches, "batches")
    if len(modes) != Ns*Nb:
        raise CDFRefusal("incomplete_batch_partition", {"pairs": len(modes), "required": Ns*Nb})
    support = set(coefficients.modes)
    if any(j not in support for j in modes):
        raise CDFRefusal("dataset_mode_support_mismatch", {"pairs_received": len(modes), "numerical_sample_terms_spent": 0})
    x = float(query)
    if not math.isfinite(x) or abs(x) > 2:
        raise ValueError("Finite central query required")
    signs = {j: 1 if r > 0 else -1 for j, r in coefficients.r}
    norm = float(coefficients.norm); means = []
    for batch in range(Nb):
        sums = []
        for start in range(batch*Ns, (batch+1)*Ns, caps.evaluation_chunk):
            end = min((batch+1)*Ns, start+caps.evaluation_chunk); values = []
            for j, xx, yy in zip(modes[start:end], X[start:end], Y[start:end]):
                if j == 0:
                    value = norm*xx
                elif j in signs:
                    phase = j*x
                    value = norm*signs[j]*(yy*math.cos(phase)+xx*math.sin(phase))
                else:
                    raise ValueError("Dataset mode is outside the actual coefficient support")
                if not math.isfinite(value):
                    raise CDFRefusal("nonfinite_real_estimate", {"batch": batch})
                values.append(value)
            sums.append(math.fsum(values))
        means.append(math.fsum(sums)/Ns)
    return {"real_batch_means": means, "sample_terms": len(modes),
            "phasor_sine_evaluations": sum(j != 0 for j in modes),
            "phasor_cosine_evaluations": sum(j != 0 for j in modes),
            "modulus_used": False, "estimates_clipped": False,
            "maximum_chunk_samples": min(Ns, caps.evaluation_chunk),
            "uniform_evaluation_error_proved": False}


def majority_decision(real_batch_means, eta):
    if not isinstance(real_batch_means, (list, tuple)) or not real_batch_means:
        raise ValueError("Nonempty real batch means required")
    eta = fraction(eta)
    if not 0 < eta < 1:
        raise ValueError("Overlap threshold outside domain")
    values = []
    for value in real_batch_means:
        if isinstance(value, (complex, bool)) or not math.isfinite(float(value)):
            raise ValueError("Ordered batch comparisons require finite real values")
        values.append(fraction(value))
    threshold = 3*eta/4; votes = [value > threshold for value in values]
    count = sum(votes); result = 0 if 2*count > len(votes) else 1
    return {"decision": result, "high_votes": count, "batches": len(votes),
            "strict_high_votes": votes, "threshold": rational_record(threshold),
            "majority_tie_to_one": True}


def invert_blurred_cdf(coefficients, dataset, config, *, caps=DEFAULT_CAPS):
    """No eigenvalue/weight reference enters this real batch decoder."""
    _dataset_values(dataset, caps=caps)
    _coefficient_caps(coefficients, caps)
    support = set(coefficients.modes)
    if any(j not in support for j in dataset["modes"]):
        raise CDFRefusal("dataset_mode_support_mismatch", {"pairs_received": len(dataset["modes"]), "queries_executed": 0})
    if coefficients.kernel.delta != config.delta or coefficients.kernel.epsilon_A != config.epsilon_A:
        raise ValueError("Decoder filter/search mismatch")
    steps = search_depth_bound(config.delta, caps=caps)
    Ns, Nb, partition_arithmetic = _required_batches(coefficients, config, steps, caps)
    if (dataset.get("profile") != config.profile or dataset.get("batch_samples") != Ns
            or dataset.get("batches") != Nb):
        raise CDFRefusal("prescribed_batch_partition_mismatch", {"required_batch_samples": Ns, "required_batches": Nb})
    if len(dataset["modes"])*steps > caps.query_terms:
        raise CDFRefusal("query_work_budget_refused")
    lower, upper = AffinePiPoint(Fraction(-1,3),0), AffinePiPoint(Fraction(1,3),0)
    transcript = []; spent = 0
    for step in range(steps+1):
        width = AffinePiPoint(upper.pi_coefficient-lower.pi_coefficient,
                              upper.delta_coefficient-lower.delta_coefficient)
        lo, hi = width.enclosure(config.delta)
        if lo <= 2*config.delta < hi:
            lo, hi = width.enclosure(config.delta, coefficients.pi_lower, coefficients.pi_upper)
        if hi <= 2*config.delta:
            result = lower.midpoint(upper)
            return {"status": "empirical_result" if config.profile == "original_batch_majority" else "conditional_premises_pending",
                    "phase_answer": result.record(config.delta),
                    "final_lower": lower.record(config.delta), "final_upper": upper.record(config.delta),
                    "final_width_enclosure": [rational_record(lo), rational_record(hi)],
                    "queries": transcript, "evaluated_sample_terms": spent,
                    "required_partition_arithmetic": partition_arithmetic,
                    "source_adaptive_theorem_transferred": False,
                    "hardware_or_formal_confidence": False, "guaranteed_return_certificate": False}
        if lo <= 2*config.delta or step == steps:
            return {"status": "numerical_stop_inconclusive", "queries": transcript,
                    "evaluated_sample_terms": spent, "returned_energy": False}
        query = lower.midpoint(upper); before = [lower.record(config.delta), upper.record(config.delta)]
        try:
            report = evaluate_real_batches(coefficients, dataset, query.numeric(config.delta), caps=caps)
            decision = majority_decision(report["real_batch_means"], config.eta)
        except (ValueError, CDFRefusal, ArithmeticError, KeyError, TypeError) as error:
            return {"status": "numerical_evaluation_inconclusive", "queries": transcript,
                    "evaluated_sample_terms": spent, "returned_energy": False, "error": str(error)}
        spent += report.get("sample_terms", len(dataset["modes"]))
        if spent > caps.query_terms:
            return {"status": "query_work_budget_refused", "queries": transcript,
                    "evaluated_sample_terms": spent, "returned_energy": False}
        if decision["decision"] == 0:
            upper = query.shifted(Fraction(2,3))
        else:
            lower = query.shifted(Fraction(-2,3))
        transcript.append({"step": step, "query": query.record(config.delta), "before": before,
            "after": [lower.record(config.delta), upper.record(config.delta)],
            "batch_estimates": report, "vote": decision})
    raise ArithmeticError("Unreachable bounded stop")


def literal_trial_record(circuit):
    return {"qubits": circuit.num_qubits, "clbits": circuit.num_clbits,
            "global_phase": float(circuit.global_phase),
            "operations": [{"name": item.operation.name,
                "qubits": [circuit.find_bit(bit).index for bit in item.qubits],
                "clbits": [circuit.find_bit(bit).index for bit in item.clbits],
                "parameters": [float(p) for p in item.operation.params]} for item in circuit.data]}


def build_trial(model, J, quadrature, *, caps=DEFAULT_CAPS):
    bounded_int(J, -caps.degree, caps.degree, "signed mode")
    if quadrature not in ("X", "Y") or not isinstance(model, CDFModel):
        raise ValueError("Actual model and X/Y readout required")
    requested = J*model.tau
    if abs(requested) > 4096 or abs(float(requested)) > 4096:
        raise CDFRefusal("evolution_time_budget_refused")
    return qcels.trial_from_prefix(qcels.prepared_prefix(model.access_model(), float(requested)),
                                    quadrature, initialize=True)


def materialize_trial_classes(model, coefficients, *, caps=DEFAULT_CAPS, capture=None):
    _coefficient_caps(coefficients, caps)
    modes = coefficients.modes
    if 2*len(modes)*(9*model.n_data+8) > caps.schedule_primitives:
        raise CDFRefusal("source_class_budget_refused")
    output = []; total = 0
    for j in modes:
        requested = j*model.tau; applied = float(requested)
        requested_scalar = -(fraction(model.bias)-fraction(model.energy_center))*requested
        scalar_float = -model.access_model().bias*applied
        for quadrature in ("X", "Y"):
            lowered = qcels.lower_trial(build_trial(model, j, quadrature, caps=caps))
            total += len(lowered.data)
            if len(lowered.data) > caps.trial_primitives or total > caps.schedule_primitives:
                raise CDFRefusal("materialized_source_budget_refused", {"source_primitives_spent": total})
            literal = literal_trial_record(lowered)
            text = dumps_phase_safe(lowered, max_qubits=33, max_operations=caps.trial_primitives)
            counts = dict(Counter(item.operation.name for item in lowered.data))
            if counts.get("reset") != model.n_data+1 or counts.get("measure") != 1:
                raise ArithmeticError("Fresh complete trial reset/readout mismatch")
            row = {"mode": j, "quadrature": quadrature,
                "requested_time": rational_record(requested), "applied_time": applied,
                "applied_time_hex": applied.hex(), "time_conversion_error": rational_record(abs(fraction(applied)-requested)),
                "requested_scalar_phase": rational_record(requested_scalar),
                "applied_scalar_phase_hex": scalar_float.hex(),
                "scalar_phase_conversion_error": rational_record(abs(fraction(scalar_float)-requested_scalar)),
                "qubits": lowered.num_qubits, "primitive_counts": counts,
                "primitive_operations": len(lowered.data), "dependency_depth": lowered.depth(),
                "preparations": 1, "resets": model.n_data+1, "flag_readouts": 1,
                "qasm_sha256": hashlib.sha256(text.encode()).hexdigest(),
                "literal_sha256": hashlib.sha256(json.dumps(literal,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()}
            output.append(row)
            if capture is not None:
                try:
                    capture(j, quadrature, text, literal)
                except Exception as error:
                    raise CDFRefusal("source_capture_failed", {"source_programs_spent": len(output),
                        "source_primitives_spent": total, "last_mode": j, "last_quadrature": quadrature,
                        "cause_type": type(error).__name__}) from error
    return {"schema": "openquantum.spectral_cdf.source_classes.v1", "classes": output,
            "materialized_source_primitives": total, "source_programs": len(output),
            "filter_degree": coefficients.kernel.degree,
            "maximum_active_mode": max(abs(j) for j in modes),
            "requested_design_cutoff": rational_record(coefficients.kernel.degree*model.tau),
            "source_class_materialization_only": True, "additional_dataset_trials": 0,
            "native_synthesis_calls": 0, "native_qdk_queries": 0, "physical_estimation_executed": False}


def validate_trial(model, J, *, caps=DEFAULT_CAPS):
    if model.n_data > caps.dense_data:
        raise CDFRefusal("dense_simulation_width_refused")
    bounded_int(J, -caps.degree, caps.degree, "signed mode")
    requested = J*model.tau
    report = qcels.validate_trial(model.access_model(), float(requested), dirty_reset=True)
    report["mode"] = J; report["requested_time"] = rational_record(requested)
    report["applied_time_hex"] = float(requested).hex()
    report["source_uniform_numeric_error_certified"] = False
    return report


def independent_spectral_reference(model):
    omega = math.hypot(model.z, model.x); g = .5*(1+model.z/omega)
    energies = [model.bias+(2*k-model.n_data)*omega for k in range(model.n_data+1)]
    weights = [math.comb(model.n_data,k)*g**(model.n_data-k)*(1-g)**k for k in range(model.n_data+1)]
    return {"energies": energies, "weights": weights,
            "ground_energy": energies[0], "ground_weight": weights[0],
            "binomial_degeneracies_grouped": True, "decoder_input": False}


def independent_cdf(model, energy):
    reference = independent_spectral_reference(model)
    return math.fsum(p for e,p in zip(reference["energies"], reference["weights"]) if e <= energy)


def independent_correlation(model, time):
    omega = math.hypot(model.z, model.x)
    return np.exp(-1j*(model.bias-model.energy_center)*time)*(math.cos(omega*time)+1j*model.z/omega*math.sin(omega*time))**model.n_data


def validate_ideal_classes(model, coefficients, *, caps=DEFAULT_CAPS):
    _coefficient_caps(coefficients, caps)
    if model.n_data > caps.dense_data:
        raise CDFRefusal("dense_simulation_width_refused")
    if 2*len(coefficients.modes) > caps.dense_classes:
        raise CDFRefusal("dense_class_budget_refused")
    probabilities = {}; reports = []
    for j in coefficients.modes:
        report = validate_trial(model, j, caps=caps)
        errors = [report["controlled_full_operator_error"], report["correlation_error"]]
        for quadrature, row in report["quadratures"].items():
            errors.extend([row["probability_error"], row["lowered_density_error"], row["lowered_full_operator_error"]])
            probabilities[(j, quadrature)] = row["probability_zero"]
        if any(not math.isfinite(v) or v > 1e-10 for v in errors):
            raise CDFRefusal("small_circuit_reference_check_failed", {"mode": j, "errors": errors,
                "matrix_reference_calls_spent": len(reports)+1, "fresh_reset_channel_checks_spent": 2*(len(reports)+1)})
        reports.append(report)
    return {"probabilities": probabilities, "checks": reports,
            "matrix_reference_calls": len(reports), "fresh_reset_channel_checks": 2*len(reports),
            "validation_lowering_calls": 2*len(reports),
            "finite_tested_tolerance": 1e-10, "uniform_numeric_error_proved": False,
            "quantum_hardware_trials": 0, "additional_dataset_trials": 0}


def draw_cached_ideal_law_dataset(coefficients, plan, probability_table, *, seed=17, caps=DEFAULT_CAPS):
    _coefficient_caps(coefficients, caps)
    bounded_int(seed, 0, (1 << 63)-1, "seed")
    if not isinstance(plan, dict) or plan.get("status") != "admitted_bounded_plan":
        raise ValueError("An admitted bounded plan is required")
    Ns = bounded_int(plan["batch_samples"], 1, caps.batch_samples, "batch samples")
    Nb = bounded_int(plan["batches"], 1, caps.batches, "batches")
    M = Ns*Nb
    if M != plan["data_pairs"] or M > caps.total_pairs:
        raise CDFRefusal("dataset_size_budget_refused")
    if plan["source_modes"] != list(coefficients.modes) or plan["profile"] not in PROFILES:
        raise ValueError("Plan/coefficient support mismatch")
    actual_abort = Fraction(M*(len(coefficients.modes)-1), 1 << caps.cell_bits)
    actual_proxy = M*2*(_ceil_log2(len(coefficients.modes))+2)*coefficients.total_mass.bit_length()*caps.cell_bits
    if (plan.get("sampler_cell_bits") != caps.cell_bits
            or rational_from_record(plan["sampler_abort_upper_ideal_uniform"]) != actual_abort
            or plan.get("sampler_bit_work_proxy_upper") != actual_proxy):
        raise CDFRefusal("sampler_execution_contract_mismatch", {"actual_cell_bits": caps.cell_bits,
            "actual_abort_upper": rational_record(actual_abort), "actual_bit_work_proxy": actual_proxy})
    if actual_proxy > caps.bit_work:
        raise CDFRefusal("sampler_bit_work_budget_refused", {"actual_bit_work_proxy": actual_proxy})
    for j in coefficients.modes:
        for q in ("X", "Y"):
            value = probability_table.get((j,q))
            if isinstance(value, bool) or value is None or not math.isfinite(float(value)) or not 0 <= value <= 1:
                raise ValueError("Complete bounded ideal-law probability table required")
    sequences = np.random.SeedSequence(seed).spawn(3)
    mode_rng, x_rng, y_rng = [np.random.default_rng(s) for s in sequences]
    def bits(count):
        return int(mode_rng.bit_generator.random_raw()) >> (64-count)
    dataset = {"status": "complete", "profile": plan["profile"], "batch_samples": Ns, "batches": Nb,
        "requested_pairs": M, "modes": [], "X": [], "Y": [], "draws": [], "partial_trials": [],
        "seed": seed, "rng": "NumPy PCG64,three SeedSequence-spawned streams",
        "finite_rng_iid_formally_certified": False,
        "sampler": "actual rational represented-coefficient norm,one dyadic prefix without redraw",
        "outcomes": "classical seeded draws from provided checked ideal circuit laws",
        "hardware_execution": False, "sampler_bit_count": 0, "sampler_comparisons": 0,
        "sampler_redraws": 0, "abort": None}
    for index in range(M):
        sample = dyadic_mode_sample(coefficients, bits, max_bits=caps.cell_bits)
        dataset["sampler_bit_count"] += sample["used_bits"]
        dataset["sampler_comparisons"] += sample["comparison_count"]
        draw = {"pair_index": index, "used_bits": sample["used_bits"],
                "prefix_hex": sample["prefix_hex"], "comparison_count": sample["comparison_count"]}
        dataset["draws"].append(draw)
        if sample["status"] != "sampled":
            draw["status"] = "sampler_inconclusive"
            dataset["status"] = "sampler_inconclusive"; dataset["abort"] = draw
            break
        j = sample["mode"]; ux, uy = float(x_rng.random()), float(y_rng.random())
        xx = 1 if ux < probability_table[(j,"X")] else -1
        yy = 1 if uy < probability_table[(j,"Y")] else -1
        draw.update(X_uniform_hex=ux.hex(), Y_uniform_hex=uy.hex())
        dataset["modes"].append(j); dataset["X"].append(xx); dataset["Y"].append(yy)
    dataset["completed_pairs"] = len(dataset["modes"])
    dataset["zero_mode_pairs"] = sum(j == 0 for j in dataset["modes"])
    dataset["sampler_abort_upper_ideal_uniform"] = plan["sampler_abort_upper_ideal_uniform"]
    dataset["completion_conditioned_law_claimed_iid"] = False
    return dataset


def count_complete_schedule(model, dataset, source_classes, *, caps=DEFAULT_CAPS):
    modes, _, _ = _dataset_values(dataset, complete=False, caps=caps)
    records = source_classes.get("classes") if isinstance(source_classes, dict) else None
    if not isinstance(records, list) or any(not isinstance(r,dict) or type(r.get("primitive_operations")) is not int for r in records):
        raise ValueError("Actual materialized source classes required")
    degree = bounded_int(source_classes.get("filter_degree"), 1, caps.degree, "source filter degree")
    if (source_classes.get("source_programs") != len(records)
            or source_classes.get("materialized_source_primitives") != sum(r.get("primitive_operations",0) for r in records)
            or rational_from_record(source_classes["requested_design_cutoff"]) != degree*model.tau):
        raise ValueError("Materialized class inventory/cutoff metadata differs")
    lookup = {}
    for row in records:
        j = bounded_int(row.get("mode"), -caps.degree, caps.degree, "source mode")
        q = row.get("quadrature"); key = (j,q)
        if q not in ("X", "Y") or key in lookup:
            raise ValueError("Distinct actual X/Y source classes required")
        counts = row.get("primitive_counts")
        if (not isinstance(counts, dict) or any(type(v) is not int or v < 0 for v in counts.values())
                or type(row.get("primitive_operations")) is not int
                or sum(counts.values()) != row["primitive_operations"]
                or type(row.get("dependency_depth")) is not int or not 1 <= row["dependency_depth"] <= row["primitive_operations"]
                or type(row.get("preparations")) is not int or row.get("preparations") != 1
                or type(row.get("resets")) is not int or row.get("resets") != model.n_data+1
                or type(row.get("flag_readouts")) is not int or row.get("flag_readouts") != 1
                or type(row.get("qubits")) is not int or row.get("qubits") != model.n_data+1
                or counts.get("reset") != model.n_data+1 or counts.get("measure") != 1):
            raise ValueError("Literal source resource fields disagree")
        requested = rational_from_record(row["requested_time"])
        applied = float.fromhex(row["applied_time_hex"])
        scalar_requested = -(fraction(model.bias)-fraction(model.energy_center))*requested
        scalar_applied = -model.access_model().bias*applied
        if (abs(j) > degree or (j != 0 and j % 2 == 0) or requested != j*model.tau
                or applied != float(requested) or row["applied_time"] != applied
                or rational_from_record(row["time_conversion_error"]) != abs(fraction(applied)-requested)
                or rational_from_record(row["requested_scalar_phase"]) != scalar_requested
                or row["applied_scalar_phase_hex"] != scalar_applied.hex()
                or rational_from_record(row["scalar_phase_conversion_error"]) != abs(fraction(scalar_applied)-scalar_requested)):
            raise ValueError("Source time is not actual signed integer access")
        lookup[key] = row
    multiplicities = Counter((j,q) for j in modes for q in ("X", "Y"))
    partial = dataset.get("partial_trials", [])
    if not isinstance(partial, list) or len(partial) > 1 or (partial and dataset["status"] == "complete"):
        raise ValueError("At most one explicit final incomplete trial is allowed")
    Ns, Nb = dataset.get("batch_samples"), dataset.get("batches")
    inference_eligible = (dataset["status"] == "complete" and type(Ns) is int and type(Nb) is int
                          and 1 <= Ns <= caps.batch_samples and 1 <= Nb <= caps.batches
                          and len(modes) == Ns*Nb and not partial)
    for item in partial:
        j = bounded_int(item.get("mode"), -caps.degree, caps.degree, "partial mode")
        q = item.get("quadrature")
        if (q not in ("X", "Y") or type(item.get("pair_index")) is not int
                or item.get("pair_index") != len(modes) or type(item.get("outcome")) is not int
                or item.get("outcome") not in (-1,1)):
            raise ValueError("Explicit incomplete trial identity/outcome required")
        multiplicities[(j,q)] += 1
    counts = Counter(); gates = depth = shots = 0
    exact_requested = exact_applied = Fraction(0); longest_requested = longest_applied = Fraction(0)
    max_scalar_error = Fraction(0); used = []
    for key, multiplicity in sorted(multiplicities.items()):
        if key not in lookup:
            raise ValueError("Missing source for a completed fresh trial")
        row = lookup[key]
        for name, value in row["primitive_counts"].items():
            counts[name] += multiplicity*value
        gates += multiplicity*row["primitive_operations"]; depth += multiplicity*row["dependency_depth"]
        shots += multiplicity
        requested = abs(rational_from_record(row["requested_time"]))
        applied = abs(fraction(float.fromhex(row["applied_time_hex"])))
        exact_requested += multiplicity*requested; exact_applied += multiplicity*applied
        longest_requested = max(longest_requested, requested); longest_applied = max(longest_applied, applied)
        max_scalar_error = max(max_scalar_error, rational_from_record(row["scalar_phase_conversion_error"]))
        used.append({"mode": key[0], "quadrature": key[1], "multiplicity": multiplicity,
                     "qasm_sha256": row["qasm_sha256"], "primitive_operations_per_trial": row["primitive_operations"]})
    return {"schema": "openquantum.spectral_cdf.resources.v1", "completed_pairs": len(modes),
        "dataset_status": dataset["status"], "inference_eligible": inference_eligible,
        "incomplete_final_trials": len(partial), "counted_fresh_trial_occurrences": shots,
        "complete_preparations": shots, "initial_wire_resets": shots*(model.n_data+1),
        "flag_readouts": shots, "zero_mode_pairs": sum(j == 0 for j in modes),
        "zero_mode_quantum_trials": 2*sum(j == 0 for j in modes)+sum(x["mode"] == 0 for x in partial),
        "logical_qubits": model.n_data+1 if shots else 0, "provisioned_trial_width": model.n_data+1,
        "primitive_counts_all_occurrences": dict(counts), "primitive_operations_all_occurrences": gates,
        "serial_dependency_depth_sum": depth, "source_space_times_serial_depth_proxy": (model.n_data+1)*depth,
        "requested_evolution_magnitude": rational_record(exact_requested),
        "applied_evolution_magnitude": rational_record(exact_applied),
        "requested_maximum_time": rational_record(longest_requested),
        "applied_maximum_time": rational_record(longest_applied),
        "requested_design_cutoff": source_classes["requested_design_cutoff"],
        "maximum_scalar_phase_conversion_error": rational_record(max_scalar_error),
        "source_multiplicities": used, "materialized_class_programs": len(records),
        "materialized_class_primitives": source_classes.get("materialized_source_primitives"),
        "class_cache_discounts_quantum_work": False,
        "full_repeated_schedule_materialized": False,
        "consumed_prefix_within_materialization_cap": gates <= caps.schedule_primitives,
        "full_repeated_schedule_within_materialization_cap": inference_eligible and gates <= caps.schedule_primitives,
        "full_repeated_qasm_emitted": False, "hardware_execution": False,
        "continuous_rotation_basis_only": True, "arbitrary_rotation_synthesis_executed": False,
        "physical_estimation_executed": False, "native_synthesis_calls": 0, "native_qdk_queries": 0,
        "physical_exclusions": ["rotation synthesis","encoding/reset/readout faults and latency",
            "protected classical sampler/controller/filter","factories,routing,idle exposure"]}


def coefficients_cutoff(source_classes, model):
    return max((abs(row["mode"])*model.tau for row in source_classes["classes"]), default=Fraction(0))


def runtime_record():
    if tuple(sys.version_info[:3]) != (3,12,14):
        raise ValueError("Use locked Python3.12.14")
    expected = {"qiskit":"2.6.2", "numpy":"2.5.4", "scipy":"1.18.1"}
    versions = {name: importlib.metadata.version(name) for name in expected}
    if versions != expected:
        raise ValueError("Locked scientific package versions differ")
    from pathlib import Path
    access_hash = hashlib.sha256(Path(qcels.__file__).read_bytes()).hexdigest()
    phase_hash = hashlib.sha256(Path(sys.modules[dumps_phase_safe.__module__].__file__).read_bytes()).hexdigest()
    if (access_hash, phase_hash) != (ACCESS_SHA256, PHASE_SHA256):
        raise ValueError("Frozen access/export source changed")
    return {"python_patch": "3.12.14", "versions": versions, "access_sha256": access_hash,
            "phase_sha256": phase_hash, "whole_environment_attested": False}


def _simulate_cdf(model=None, config=None, *, seed=17, caps=DEFAULT_CAPS, capture=None, spent):
    """Bounded classical ideal-law experiment, never a hardware certificate."""
    bounded_int(seed,0,(1 << 63)-1,"seed")
    if not isinstance(caps,CDFCaps) or (capture is not None and not callable(capture)):
        raise ValueError("Bounded caps and callable source capture required")
    model = CDFModel() if model is None else model; config = CDFConfig() if config is None else config
    if not isinstance(model, CDFModel) or not isinstance(config, CDFConfig):
        raise ValueError("CDFModel and CDFConfig required")
    if model.n_data > caps.dense_data:
        raise CDFRefusal("dense_simulation_width_refused")
    runtime = runtime_record()
    kernel = choose_filter_degree(config, caps=caps); spent["kernel_arithmetic"] = dict(kernel.arithmetic)
    coefficients = represent_coefficients(kernel, caps=caps); spent["coefficient_arithmetic"] = dict(coefficients.arithmetic)
    plan = plan_workload(model, coefficients, config, caps=caps)
    spent["planning_arithmetic"] = dict(plan["planning_arithmetic"])
    if 2*len(coefficients.modes) > caps.dense_classes:
        raise CDFRefusal("dense_class_budget_refused", {"required_classes": 2*len(coefficients.modes),
            "dense_class_cap": caps.dense_classes, "source_programs_spent": 0, "data_trials_spent": 0})
    sources = materialize_trial_classes(model, coefficients, caps=caps, capture=capture)
    spent["source_programs"] = sources["source_programs"]
    spent["source_primitives"] = sources["materialized_source_primitives"]
    checked = validate_ideal_classes(model, coefficients, caps=caps)
    spent["matrix_reference_calls"] = checked["matrix_reference_calls"]
    dataset = draw_cached_ideal_law_dataset(coefficients, plan, checked["probabilities"], seed=seed, caps=caps)
    spent["completed_pairs"] = dataset["completed_pairs"]
    spent["sampler_bits"] = dataset["sampler_bit_count"]
    resources = count_complete_schedule(model, dataset, sources, caps=caps)
    if dataset["status"] == "complete":
        recovery = invert_blurred_cdf(coefficients, dataset, config, caps=caps)
    else:
        recovery = {"status": "incomplete_dataset", "returned_energy": False, "queries": []}
    reference = independent_spectral_reference(model)
    result = {"schema": "openquantum.spectral_cdf.result.v1", "status": recovery["status"],
        "model": model.record(), "configuration": config.record(), "runtime": runtime,
        "kernel": kernel.record(), "coefficients": coefficients.record(), "plan": plan,
        "source_classes": sources, "dataset": dataset, "recovery": recovery, "resources": resources,
        "verification": {k:v for k,v in checked.items() if k != "probabilities"},
        "independent_reference": reference, "reference_used_by_decoder": False,
        "source_theorem_transferred": False, "uniform_numeric_premises_proved": False,
        "hardware_confidence_claimed": False, "formalization_reproduced": False,
        "physical_estimation_executed": False, "native_synthesis_calls": 0, "native_qdk_queries": 0}
    if "phase_answer" in recovery:
        point = recovery["phase_answer"]
        alpha = rational_from_record(point["pi_coefficient"]); beta = rational_from_record(point["delta_coefficient"])
        symbolic = AffinePiPoint(alpha, beta)
        lo, hi = symbolic.enclosure(config.delta, coefficients.pi_lower, coefficients.pi_upper)
        lo = fraction(model.energy_center)+lo/model.tau; hi = fraction(model.energy_center)+hi/model.tau
        answer = model.energy_center+symbolic.numeric(config.delta)/float(model.tau)
        result["energy_answer"] = {"numeric": answer, "exact_point_enclosure": [rational_record(lo), rational_record(hi)],
            "numeric_preview_error_upper": rational_record(max(abs(fraction(answer)-lo),abs(fraction(answer)-hi))),
            "algorithmic_requested_radius": rational_record(config.delta/model.tau),
            "ground_reference_error": abs(answer-reference["ground_energy"]),
            "blurred_reference_conditions": {"upper_cdf": independent_cdf(model,answer+float(config.delta/model.tau)),
                                            "lower_cdf": independent_cdf(model,answer-float(config.delta/model.tau))},
            "empirical_reference_comparison_after_decoding": True,
            "finite_localization_or_hardware_certificate": False}
    return result


def simulate_cdf(model=None, config=None, *, seed=17, caps=DEFAULT_CAPS, capture=None):
    """Preserve every completed pipeline stage in any bounded late refusal."""
    spent = {}
    try:
        return _simulate_cdf(model, config, seed=seed, caps=caps, capture=capture, spent=spent)
    except CDFRefusal as error:
        raise CDFRefusal(error.status, dict(error.details, pipeline_spent=spent)) from error
