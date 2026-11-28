# SPDX-License-Identifier: MIT
"""Pauli-projector square-root access for a general-H Gaussian Gibbs filter.

Every projector/star term is an actual basis/parity and two-level rotation
circuit. Gaussian time is loaded through binary clock-controlled rotations.
Uniform quadrature/PF/normalization bounds concern ideal exact access; source
arithmetic, synthesis and physical faults remain separately unverified.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from numbers import Real
import random

import numpy as np
from qiskit import QuantumCircuit, transpile
from qiskit.quantum_info import Statevector, partial_trace
from scipy.linalg import expm

if __package__:
    from .coherent_gibbs import PRIMITIVES, _positive_prepare, _reflect_zero
else:
    from coherent_gibbs import PRIMITIVES, _positive_prepare, _reflect_zero

MAX_PRIMITIVES = 500_000


def _finite_real(value):
    if isinstance(value, bool) or not isinstance(value, Real):
        return False
    try:
        return math.isfinite(float(value))
    except (OverflowError, ValueError):
        return False


@dataclass(frozen=True)
class GeneralGibbsSpec:
    terms: tuple[tuple[float, str], ...] = ((0.6, "Z"), (0.4, "X"))
    beta: float = 0.5
    preparation_bias: float = 0.02

    def __post_init__(self):
        if not isinstance(self.terms, tuple) or not 1 <= len(self.terms) <= 8:
            raise ValueError("need 1 to 8 explicit Pauli terms")
        width = None
        for coefficient, label in self.terms:
            if not _finite_real(coefficient):
                raise ValueError("coefficients must be finite real numbers")
            if not isinstance(label, str) or not 1 <= len(label) <= 4 or set(label)-set("IXYZ"):
                raise ValueError("Pauli labels require 1 to 4 q0-first I/X/Y/Z characters")
            if width is None:
                width = len(label)
            if len(label) != width:
                raise ValueError("Pauli labels have unequal widths")
        for value, low, high, name in ((self.beta, 0, 4, "beta"), (self.preparation_bias, .005, .1, "preparation_bias")):
            if not _finite_real(value) or not low <= value <= high:
                raise ValueError(f"{name} is outside [{low}, {high}]")
        if not math.isfinite(self.a) or self.a > 8 or 2*self.a*self.beta > 6:
            raise ValueError("coefficient norm or scaled beta exceeds the materialization domain")

    @property
    def n(self):
        return len(self.terms[0][1])

    @property
    def active(self):
        return tuple((float(c), p) for c, p in self.terms if c != 0)

    @property
    def a(self):
        try:
            return math.fsum(abs(c) for c, _ in self.terms)
        except OverflowError:
            return float("inf")


def plan(spec):
    if spec.a == 0:
        return {"uniform_zero_H": True, "selector_bits": 0, "clock_bits": 0,
                "steps": 0, "radius": 0, "spacing": 0, "nodes": (), "weights": (),
                "gamma_mass": 1.0, "beta_prime": 0.0, "filter_error_bound": 0.0,
                "prepared_trace_norm_bound": 0.0, "success_floor": 1.0,
                "base_amplitude_floor": 1.0, "random_amplification_choices": 1}
    beta_prime = 2*spec.a*spec.beta
    amplitude = math.exp(-beta_prime/2)
    delta_target = spec.preparation_bias*amplitude/(4+spec.preparation_bias)
    q_budget = delta_target/(4+delta_target)
    separation = math.sqrt(2*math.log(8/q_budget))
    spacing = 2*math.pi/(math.sqrt(beta_prime)+separation)
    tail_radius = math.sqrt(2*math.log(4/q_budget))
    radius = math.ceil(tail_radius/spacing)
    clock_bits = (2*radius).bit_length()
    if clock_bits > 6:
        raise ValueError("Gaussian label exceeds six bits")
    nodes = tuple(j*spacing for j in range(-radius, radius+1))
    weights = tuple(spacing*math.exp(-y*y/2)/math.sqrt(2*math.pi) for y in nodes)
    mass = math.fsum(weights)
    d = 2*math.pi/spacing-math.sqrt(beta_prime)
    alias = 2*math.exp(-d*d/2)/(-math.expm1(-3*d*d/2))
    tail = math.erfc(radius*spacing/math.sqrt(2))
    epsilon = alias+tail
    if d <= 0 or epsilon >= 1:
        raise ValueError("Gaussian alias/tail domain invalid")
    quadrature = 2*epsilon/(1-epsilon)
    moment = math.fsum(w*abs(y)**3 for w, y in zip(weights, nodes, strict=True))/mass
    s = math.fsum(math.sqrt(abs(c)/spec.a) for c, _ in spec.active)
    pf_constant = 0.0 if len(spec.active) <= 1 else (s**3+1)/6
    pf_numerator = pf_constant*beta_prime**1.5*moment
    remaining = delta_target-quadrature
    if remaining <= 0:
        raise ValueError("quadrature exhausted filter allowance")
    steps = max(1, math.ceil(math.sqrt(pf_numerator/remaining)))
    if steps > 128:
        raise ValueError("requested ideal bias requires more than 128 Strang segments")
    pf = pf_numerator/steps**2
    delta = quadrature+pf
    if delta >= amplitude:
        raise ValueError("filter error exceeds initial amplitude floor")
    selector_bits = len(spec.active).bit_length()
    wires = 2*spec.n+selector_bits+clock_bits
    preflight = steps*(2*len(spec.active)-1)*(clock_bits+1)*2**(selector_bits+1)*8
    if wires > 18 or preflight > MAX_PRIMITIVES:
        raise ValueError("bounded source width/work preflight exceeded")
    return {"uniform_zero_H": False, "selector_bits": selector_bits,
            "clock_bits": clock_bits, "steps": steps, "radius": radius,
            "spacing": spacing, "nodes": nodes, "weights": weights,
            "gamma_mass": mass, "beta_prime": beta_prime,
            "alias_bound": alias, "tail_bound": tail,
            "normalized_quadrature_bound": quadrature,
            "normalized_absolute_y_cubed_moment": moment,
            "strang_constant": pf_constant, "product_formula_bound": pf,
            "filter_error_bound": delta, "base_amplitude_floor": amplitude,
            "prepared_trace_norm_bound": 4*delta/(amplitude-delta),
            "success_floor": (amplitude-delta)**2,
            "random_amplification_choices": math.ceil(1/(amplitude-delta)),
            "source_work_preflight": preflight}


def _star_rotation(circuit, spec, term_index, selector, angle, clock=None):
    """exp(-i angle/2 * Pi_j * (|j+1><0|+h.c.)), exact sparse access."""
    coefficient, label = spec.active[term_index]
    if set(label) == {"I"} and coefficient < 0:
        return
    support = [q for q, pauli in enumerate(label) if pauli != "I"]
    for q in support:
        if label[q] == "Y":
            circuit.sdg(q)
        if label[q] in "XY":
            circuit.h(q)
    pivot = support[-1] if support else None
    if pivot is not None:
        for q in support[:-1]:
            circuit.cx(q, pivot)
    leaf = term_index+1
    bit = (leaf & -leaf).bit_length()-1
    target = selector[bit]
    other_ones = [q for k, q in enumerate(selector) if k != bit and (leaf >> k) & 1]
    for q in other_ones:
        circuit.cx(target, q)
    zeros = [q for q in selector if q != target]
    if pivot is not None and coefficient > 0:
        zeros.append(pivot)
    for q in zeros:
        circuit.x(q)
    controls = [q for q in selector if q != target] + ([pivot] if pivot is not None else [])
    if clock is not None:
        controls.append(clock)
    if angle != 0:
        if not controls:
            circuit.rx(angle, target)
        elif len(controls) == 1:
            circuit.crx(angle, controls[0], target)
        else:
            circuit.mcrx(angle, controls, target)
    for q in reversed(zeros):
        circuit.x(q)
    for q in reversed(other_ones):
        circuit.cx(target, q)
    if pivot is not None:
        for q in reversed(support[:-1]):
            circuit.cx(q, pivot)
    for q in reversed(support):
        if label[q] in "XY":
            circuit.h(q)
        if label[q] == "Y":
            circuit.s(q)


def fixed_time_star(spec, term_index, tau):
    if not _finite_real(tau) or abs(tau) > 32:
        raise ValueError("fixed-time checks require finite |tau|<=32")
    if isinstance(term_index, bool) or not isinstance(term_index, int) or not 0 <= term_index < len(spec.active):
        raise ValueError("star term index is outside the active inventory")
    p = plan(spec)
    circuit = QuantumCircuit(spec.n+p["selector_bits"])
    _star_rotation(circuit, spec, term_index, list(range(spec.n, circuit.num_qubits)),
                   2*tau*math.sqrt(abs(spec.active[term_index][0])/spec.a))
    return circuit


def fixed_time_pf(spec, tau):
    """A fixed signed-time oracle for independent full small operator checks."""
    if not _finite_real(tau) or abs(tau) > 32:
        raise ValueError("fixed-time checks require finite |tau|<=32")
    p = plan(spec)
    circuit = QuantumCircuit(spec.n+p["selector_bits"])
    if p["uniform_zero_H"]:
        return circuit
    selector = list(range(spec.n, circuit.num_qubits))
    order = [(j, .5) for j in range(len(spec.active)-1)] + [(len(spec.active)-1, 1.0)] + [(j, .5) for j in reversed(range(len(spec.active)-1))]
    step = QuantumCircuit(circuit.num_qubits)
    for j, fraction in order:
        _star_rotation(step, spec, j, selector, 2*tau*fraction*math.sqrt(abs(spec.active[j][0])/spec.a)/p["steps"])
    for _ in range(p["steps"]):
        circuit.compose(step, inplace=True)
    return circuit


def build_filter(spec):
    p = plan(spec)
    width = 2*spec.n+p["selector_bits"]+p["clock_bits"]
    circuit = QuantumCircuit(width, name="General_Pauli_Gaussian_Gibbs")
    for q in range(spec.n):
        circuit.h(q)
        circuit.cx(q, spec.n+q)
    if p["uniform_zero_H"]:
        return circuit
    selector = list(range(2*spec.n, 2*spec.n+p["selector_bits"]))
    clocks = list(range(selector[-1]+1, width))
    weights = p["weights"]+(0.0,)*(2**p["clock_bits"]-len(p["weights"]))
    prepare = _positive_prepare(weights)
    circuit.compose(prepare, clocks, inplace=True)
    order = [(j, .5) for j in range(len(spec.active)-1)] + [(len(spec.active)-1, 1.0)] + [(j, .5) for j in reversed(range(len(spec.active)-1))]
    step = QuantumCircuit(width, name="Clock_controlled_Strang_step")
    for j, fraction in order:
        scale = 2*math.sqrt(abs(spec.active[j][0])/spec.a)*math.sqrt(p["beta_prime"])*p["spacing"]*fraction/p["steps"]
        _star_rotation(step, spec, j, selector, -p["radius"]*scale)
        for bit, clock in enumerate(clocks):
            _star_rotation(step, spec, j, selector, 2**bit*scale, clock)
    for _ in range(p["steps"]):
        circuit.compose(step, inplace=True)
    circuit.compose(prepare.inverse(), clocks, inplace=True)
    return circuit


def build_coherent(spec, rounds=0):
    p = plan(spec)
    if isinstance(rounds, bool) or not isinstance(rounds, int) or rounds < 0 or rounds > 3:
        raise ValueError("amplification rounds are bounded to 0..3")
    base = build_filter(spec)
    if rounds and base.num_qubits > 12:
        raise ValueError("amplified reflections are capped at 12 wires")
    if p["uniform_zero_H"] and rounds:
        raise ValueError("zero-H uniform preparation needs no amplification")
    circuit = QuantumCircuit(base.num_qubits)
    circuit.compose(base, inplace=True)
    for _ in range(rounds):
        _reflect_zero(circuit, range(2*spec.n, circuit.num_qubits))
        circuit.compose(base.inverse(), inplace=True)
        _reflect_zero(circuit, range(circuit.num_qubits))
        circuit.compose(base, inplace=True)
        circuit.global_phase += math.pi
    return circuit


def build_trial(spec, rounds=0):
    body = build_coherent(spec, rounds)
    auxiliary = body.num_qubits-2*spec.n
    circuit = QuantumCircuit(body.num_qubits, auxiliary+spec.n)
    for q in range(body.num_qubits):
        circuit.reset(q)
    circuit.compose(body, inplace=True)
    for bit, q in enumerate(range(2*spec.n, body.num_qubits)):
        circuit.measure(q, bit)
    for q in range(spec.n, 2*spec.n):
        circuit.reset(q)
    for q in range(spec.n):
        circuit.measure(q, auxiliary+q)
    return circuit


def lower(circuit):
    if circuit.num_qubits > 18 or len(circuit.data) > MAX_PRIMITIVES:
        raise ValueError("source guard exceeded")
    primitive = transpile(circuit, basis_gates=list(PRIMITIVES), optimization_level=0, seed_transpiler=20261118)
    if len(primitive.data) > MAX_PRIMITIVES or set(primitive.count_ops())-set(PRIMITIVES)-{"reset", "measure", "barrier"}:
        raise ValueError("primitive guard exceeded or opaque operation remains")
    return primitive


def reference_matrices(spec):
    if spec.n > 2:
        raise ValueError("dense independent references are capped at two systems")
    matrices = {"I": np.eye(2), "X": np.array([[0, 1], [1, 0]]),
                "Y": np.array([[0, -1j], [1j, 0]]), "Z": np.diag([1, -1])}
    d = 2**spec.n
    def pauli(label):
        out = np.array([[1]], dtype=complex)
        for character in reversed(label):
            out = np.kron(out, matrices[character])
        return out
    h = sum((c*pauli(label) for c, label in spec.terms), np.zeros((d, d), dtype=complex))
    p = plan(spec)
    if p["uniform_zero_H"]:
        return h, np.zeros((d, d)), (), np.eye(d), np.eye(d)/d
    selector_dimension = 2**p["selector_bits"]
    terms = []
    for j, (coefficient, label) in enumerate(spec.active):
        projector = (np.eye(d)+(1 if coefficient > 0 else -1)*pauli(label))/2
        star = np.zeros((selector_dimension, selector_dimension))
        star[0, j+1] = star[j+1, 0] = 1
        terms.append(math.sqrt(abs(coefficient)/spec.a)*np.kron(star, projector))
    dilation = sum(terms, np.zeros_like(terms[0]))
    target = expm(-spec.beta*(h+spec.a*np.eye(d))/2)
    gibbs = expm(-spec.beta*h)
    gibbs /= np.trace(gibbs)
    return h, dilation, tuple(terms), target, gibbs


def validate(spec, rounds=0):
    p = plan(spec)
    source = build_coherent(spec, rounds)
    if spec.n > 2 or source.num_qubits > 13:
        raise ValueError("simulation requires <=2 systems and <=13 total wires")
    primitive = lower(source)
    actual = Statevector.from_instruction(primitive).data
    d = 2**spec.n
    selected = actual[:d*d]
    success = float(np.vdot(selected, selected).real)
    if success <= 1e-14:
        raise ValueError("amplified success is too small for normalization")
    density = partial_trace(Statevector(selected/math.sqrt(success)), list(range(spec.n, 2*spec.n))).data
    h, dilation, h_terms, target, gibbs = reference_matrices(spec)
    if p["uniform_zero_H"]:
        finite = np.eye(d)
        exact_gaussian = finite
    else:
        finite = np.zeros((d, d), dtype=complex)
        exact_gaussian = np.zeros((d, d), dtype=complex)
        order = [(j, .5) for j in range(len(h_terms)-1)] + [(len(h_terms)-1, 1.0)] + [(j, .5) for j in reversed(range(len(h_terms)-1))]
        for weight, y in zip(p["weights"], p["nodes"], strict=True):
            tau = math.sqrt(p["beta_prime"])*y
            step = np.eye(dilation.shape[0], dtype=complex)
            for j, fraction in order:
                step = expm(-1j*tau*fraction*h_terms[j]/p["steps"]) @ step
            unitary = np.linalg.matrix_power(step, p["steps"])
            finite += weight/p["gamma_mass"]*unitary[:d, :d]
            exact_gaussian += weight/p["gamma_mass"]*expm(-1j*tau*dilation)[:d, :d]
    expected_selected = finite.reshape(-1, order="F")/math.sqrt(d)
    base_p = float(np.vdot(expected_selected, expected_selected).real)
    if rounds:
        if spec.beta == 0 or np.linalg.norm(dilation) == 0:
            expected_selected *= (-1)**rounds
        else:
            expected_selected *= math.sin((2*rounds+1)*math.asin(math.sqrt(base_p)))/math.sqrt(base_p)
    entry_error = float(np.max(np.abs(selected-expected_selected)))
    gibbs_error = float(np.linalg.svd(density-gibbs, compute_uv=False).sum())
    observed_filter_error = float(np.linalg.norm(finite-target, 2))
    if entry_error > 1e-9 or observed_filter_error > p["filter_error_bound"]+1e-10 or gibbs_error > p["prepared_trace_norm_bound"]+1e-9:
        raise AssertionError("actual/independent filter or ideal bound check failed")
    return {"status": "observed_bounded_general_Pauli_Gaussian_components", "parameters": {"terms_q0_first": spec.terms, "beta": spec.beta},
            "total_wires": source.num_qubits, "amplification_rounds": rounds,
            "actual_success": success, "finite_reference_base_success": base_p,
            "selected_complex_entry_error": entry_error,
            "observed_filter_operator_error": observed_filter_error,
            "exact_gaussian_operator_error": float(np.linalg.norm(exact_gaussian-target, 2)),
            "observed_product_formula_operator_error": float(np.linalg.norm(finite-exact_gaussian, 2)),
            "observed_Gibbs_unhalved_trace_norm": gibbs_error,
            "ideal_filter_error_bound": p["filter_error_bound"],
            "ideal_prepared_trace_norm_bound": p["prepared_trace_norm_bound"],
            "raw_density_real": density.real.tolist(), "raw_density_imag": density.imag.tolist(),
            "reference_Gibbs_real": gibbs.real.tolist(), "reference_Gibbs_imag": gibbs.imag.tolist(),
            "floating_source_bridge_certified": False, "synthesis_certified": False,
            "physical_resources_computed": False, "shots_drawn": 0}


def observable_workload(spec, sampling_error=.03, sampling_failure=.01, retry_failure=.01, randomized_amplification=False):
    p = plan(spec)
    if not isinstance(randomized_amplification, bool):
        raise ValueError("randomized_amplification must be Boolean")
    if not all(_finite_real(x) for x in (sampling_error, sampling_failure, retry_failure)) or not 1e-6 <= sampling_error <= 1 or not 1e-12 <= sampling_failure <= .49 or not 1e-12 <= retry_failure <= .49:
        raise ValueError("invalid observable budget")
    choices = p["random_amplification_choices"] if randomized_amplification else 1
    if choices > 4:
        raise ValueError("randomized amplification requires more than four bounded choices")
    maximum_rounds = choices-1
    floor = 1/8 if randomized_amplification and choices > 1 else p["success_floor"]
    samples = math.ceil(2*math.log(2*spec.n/sampling_failure)/sampling_error**2)
    cap = 1 if floor == 1 else math.ceil(math.log(retry_failure/samples)/math.log1p(-floor))
    if samples*cap > 10**9:
        raise ValueError("projected complete attempts exceed 1e9")
    trial = lower(build_trial(spec, maximum_rounds))
    return {"status": "conditional_ideal_Born_full_attempt_projection_not_executed",
            "all_Z_means_measured_together": True, "accepted_samples": samples,
            "preparation_bias_bound": p["prepared_trace_norm_bound"], "sampling_error": sampling_error,
            "sampling_failure": sampling_failure, "retry_failure": retry_failure,
            "success_floor": floor, "complete_attempts_per_slot_cap": cap,
            "maximum_complete_attempts": samples*cap,
            "maximum_primitives_per_attempt": len(trial.data),
            "maximum_primitive_instances": len(trial.data)*samples*cap,
            "primitive_counts_at_maximum_round": dict(trial.count_ops()),
            "classical_choice": "half probability r=0; half uniform r in [0,K)" if randomized_amplification else "unamplified",
            "amplification_choices": choices, "maximum_amplification_rounds": maximum_rounds,
            "known_input_full_restart": True, "shots_drawn": 0,
            "conditional_exact_access_and_reflections": True,
            "excluded": ["source coefficient/angle/loading rounding certificate", "actual synthesis and accumulated coherent error", "physical/reset/readout faults", "routing/idle/controller/factory timing and faults", "classical preprocessing and selection wall time"],
            "hardware_confidence_claim": False}


def amplification_round_schedule(spec, seed=20261118, attempts=16):
    """Bounded software-choice audit, not an executed quantum trial population."""
    if isinstance(seed, bool) or not isinstance(seed, int) or not 0 <= seed < 2**64:
        raise ValueError("seed must be a bounded unsigned integer")
    if isinstance(attempts, bool) or not isinstance(attempts, int) or not 1 <= attempts <= 256:
        raise ValueError("choice audit is capped at 256 attempts")
    choices = plan(spec)["random_amplification_choices"]
    if choices > 4:
        raise ValueError("amplification choice domain exceeds four")
    rng = random.Random(seed)
    schedule, uniform_calls = [], 0
    for _ in range(attempts):
        coin = rng.randrange(2)
        if coin:
            schedule.append(rng.randrange(choices))
            uniform_calls += 1
        else:
            schedule.append(0)
    return {"rounds": schedule, "seed": seed, "coin_calls": attempts,
            "uniform_round_calls": uniform_calls, "choices": choices,
            "quantum_attempts_executed": 0, "physical_randomness_verified": False}
