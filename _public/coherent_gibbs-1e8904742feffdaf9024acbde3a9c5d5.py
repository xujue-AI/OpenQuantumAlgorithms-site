# SPDX-License-Identifier: MIT
"""Explicit coherent Gibbs preparation for an independent-projector family.

Two different constructions are retained: exact-grid QPE/Boltzmann rejection
from Poulin--Wocjan, and normalized Gaussian Fourier LCU of the projector
square-root Hamiltonian from Chowdhury--Somma. Neither inserts a dense gate.
The tractable model has known commuting eigenvectors and admits classical
sampling; these bounded circuits make no general-H or advantage claim.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
import math
from numbers import Real

import numpy as np
from qiskit import QuantumCircuit, transpile
from qiskit.quantum_info import Statevector, partial_trace
from scipy.linalg import expm

PRIMITIVES = ("h", "x", "z", "s", "sdg", "t", "tdg", "rx", "ry", "rz", "cx")
MAX_SYSTEMS = 4
MAX_WIRES = 18
MAX_SIMULATION_WIRES = 14
MAX_PRIMITIVES = 250_000


def _integer(value, name, low, high):
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        raise ValueError(f"{name} must be an integer in [{low}, {high}]")
    return value


def _real(value, name, low, high):
    if isinstance(value, bool) or not isinstance(value, Real) or not math.isfinite(value) or not low <= value <= high:
        raise ValueError(f"{name} must be finite and in [{low}, {high}]")
    return float(value)


@dataclass(frozen=True)
class CoherentGibbsSpec:
    ticks: tuple[int, ...] = (1, 2)
    energy_bits: int = 2
    beta: float = 4.0
    method: str = "qpe"
    mesh_bits: int = 3
    mesh_spacing: float = 0.8
    amplification_rounds: int = 0

    def __post_init__(self):
        _integer(self.energy_bits, "energy_bits", 1, 6)
        if not isinstance(self.ticks, tuple) or not 1 <= len(self.ticks) <= MAX_SYSTEMS:
            raise ValueError("ticks must be a tuple of 1 to 4 positive integers")
        for tick in self.ticks:
            _integer(tick, "tick", 1, 63)
        if sum(self.ticks) >= 2**self.energy_bits:
            raise ValueError("energy grid must be strictly below one: phase wrap is forbidden")
        _real(self.beta, "beta", 0, 64)
        if self.method not in {"qpe", "gaussian_lcu"}:
            raise ValueError("method must be qpe or gaussian_lcu")
        _integer(self.mesh_bits, "mesh_bits", 2, 5)
        _real(self.mesh_spacing, "mesh_spacing", 0.25, 2)
        _integer(self.amplification_rounds, "amplification_rounds", 0, 3)
        if self.wires > MAX_WIRES:
            raise ValueError("source generation exceeds 18 quantum wires")
        if self.amplification_rounds and self.wires > 12:
            raise ValueError("explicit known-input reflections are capped at 12 wires")
        if self.method == "gaussian_lcu" and min(filter_values(self)) <= 0:
            raise ValueError("finite Gaussian filter has nonpositive excited amplitude")

    @property
    def n(self):
        return len(self.ticks)

    @property
    def gaps(self):
        return tuple(t / 2**self.energy_bits for t in self.ticks)

    @property
    def auxiliary_count(self):
        return self.energy_bits + 1 if self.method == "qpe" else self.n * (self.mesh_bits + 1)

    @property
    def wires(self):
        return 2*self.n + self.auxiliary_count


def gaussian_mesh(spec):
    """Raw Eq.38-type quadrature, with a symmetric odd mesh and zero padding."""
    size = 2**spec.mesh_bits
    radius = size//2 - 1
    nodes = tuple(j*spec.mesh_spacing for j in range(-radius, radius+1)) + (0.0,)
    weights = tuple(spec.mesh_spacing*math.exp(-y*y/2)/math.sqrt(2*math.pi) for y in nodes[:-1]) + (0.0,)
    mass = math.fsum(weights)
    return nodes, weights, mass


def filter_values(spec):
    if spec.method == "qpe":
        return tuple(math.exp(-spec.beta*g/2) for g in spec.gaps)
    nodes, weights, mass = gaussian_mesh(spec)
    return tuple(math.fsum(w*math.cos(math.sqrt(spec.beta*g)*y) for y, w in zip(nodes, weights, strict=True))/mass
                 for g in spec.gaps)


def success_probability(spec):
    p = math.prod((1+f*f)/2 for f in filter_values(spec))
    if spec.amplification_rounds:
        p = math.sin((2*spec.amplification_rounds+1)*math.asin(math.sqrt(p)))**2
    return p


def _masked_rotation(circuit, angle, controls, target, label, axis):
    if angle == 0:
        return
    zeros = [q for j, q in enumerate(controls) if not (label >> j) & 1]
    for q in zeros:
        circuit.x(q)
    if not controls:
        getattr(circuit, f"r{axis}")(angle, target)
    elif len(controls) == 1:
        getattr(circuit, f"cr{axis}")(angle, controls[0], target)
    else:
        getattr(circuit, f"mcr{axis}")(angle, controls, target)
    for q in reversed(zeros):
        circuit.x(q)


def _positive_prepare(weights):
    size = len(weights)
    if size == 0 or size & (size-1) or any(w < 0 or not math.isfinite(w) for w in weights):
        raise ValueError("positive loading requires finite nonnegative power-of-two weights")
    bits = size.bit_length()-1
    circuit = QuantumCircuit(bits, name="Gaussian_PREPARE")
    for depth in range(bits):
        target = bits-depth-1
        width = 2**target
        controls = list(range(bits-1, target, -1))
        for prefix in range(2**depth):
            start = prefix*2*width
            left = math.fsum(weights[start:start+width])
            right = math.fsum(weights[start+width:start+2*width])
            if left+right == 0:
                continue
            angle = 2*math.atan2(math.sqrt(right), math.sqrt(left))
            mask = sum(((prefix >> (depth-j-1)) & 1) << j for j in range(depth))
            _masked_rotation(circuit, angle, controls, target, mask, "y")
    return circuit


def _qft(bits):
    circuit = QuantumCircuit(bits, name="QFT")
    for j in reversed(range(bits)):
        circuit.h(j)
        for k in reversed(range(j)):
            circuit.cp(math.pi/2**(j-k), j, k)
    for j in range(bits//2):
        circuit.swap(j, bits-j-1)
    return circuit


def phase_estimation(spec):
    """Actual U=e^(2pi i H) powers; exact-grid energies eliminate QPE error."""
    circuit = QuantumCircuit(spec.n+spec.energy_bits, name="Exact_grid_QPE")
    clocks = list(range(spec.n, spec.n+spec.energy_bits))
    for q in clocks:
        circuit.h(q)
    for k, q in enumerate(clocks):
        for j, gap in enumerate(spec.gaps):
            circuit.cp(2*math.pi*gap*2**k, q, j)
    circuit.compose(_qft(spec.energy_bits).inverse(), clocks, inplace=True)
    return circuit


def build_filter(spec):
    """Coherent Bell input plus actual marked or Fourier-LCU preparation A."""
    circuit = QuantumCircuit(spec.wires, name=f"coherent_Gibbs_{spec.method}")
    for q in range(spec.n):
        circuit.h(q)
        circuit.cx(q, spec.n+q)
    start = 2*spec.n
    if spec.method == "qpe":
        clocks = list(range(start, start+spec.energy_bits))
        flag = start+spec.energy_bits
        qpe = phase_estimation(spec)
        circuit.compose(qpe, list(range(spec.n))+clocks, inplace=True)
        for label in range(2**spec.energy_bits):
            angle = 2*math.acos(math.exp(-spec.beta*label/(2*2**spec.energy_bits)))
            _masked_rotation(circuit, angle, clocks, flag, label, "y")
        circuit.compose(qpe.inverse(), list(range(spec.n))+clocks, inplace=True)
    else:
        nodes, weights, _ = gaussian_mesh(spec)
        prepare = _positive_prepare(weights)
        for j, gap in enumerate(spec.gaps):
            clocks = list(range(start+j*(spec.mesh_bits+1), start+j*(spec.mesh_bits+1)+spec.mesh_bits))
            square_root_aux = clocks[-1]+1
            circuit.compose(prepare, clocks, inplace=True)
            for label, (node, weight) in enumerate(zip(nodes, weights, strict=True)):
                if weight == 0:
                    continue
                # Htilde=sqrt(gap)*Pi_j X_aux, hence exp(-i sqrt(beta) y Htilde).
                controls = clocks+[j]
                mask = label | (1 << spec.mesh_bits)
                _masked_rotation(circuit, 2*math.sqrt(spec.beta*gap)*node,
                                 controls, square_root_aux, mask, "x")
            circuit.compose(prepare.inverse(), clocks, inplace=True)
    return circuit


def _reflect_zero(circuit, wires):
    wires = list(wires)
    for q in wires:
        circuit.x(q)
    if len(wires) == 1:
        circuit.z(wires[0])
    else:
        circuit.h(wires[-1])
        circuit.mcx(wires[:-1], wires[-1])
        circuit.h(wires[-1])
    for q in reversed(wires):
        circuit.x(q)


def build_coherent(spec):
    circuit = QuantumCircuit(spec.wires, name="Known_input_Gibbs_AA")
    base = build_filter(spec)
    circuit.compose(base, inplace=True)
    for _ in range(spec.amplification_rounds):
        _reflect_zero(circuit, range(2*spec.n, spec.wires))
        circuit.compose(base.inverse(), inplace=True)
        _reflect_zero(circuit, range(spec.wires))
        circuit.compose(base, inplace=True)
        circuit.global_phase += math.pi
    return circuit


def build_trial(spec):
    """Every outcome pays one complete reset/preparation/herald/readout attempt."""
    circuit = QuantumCircuit(spec.wires, spec.auxiliary_count+spec.n, name="Complete_Gibbs_trial")
    for q in range(spec.wires):
        circuit.reset(q)
    circuit.compose(build_coherent(spec), inplace=True)
    for bit, q in enumerate(range(2*spec.n, spec.wires)):
        circuit.measure(q, bit)
    for q in range(spec.n, 2*spec.n):
        circuit.reset(q)
    for q in range(spec.n):
        circuit.measure(q, spec.auxiliary_count+q)
    return circuit


def lower(circuit):
    if circuit.num_qubits > MAX_WIRES or len(circuit.data) > 20_000:
        raise ValueError("source materialization guard exceeded")
    result = transpile(circuit, basis_gates=list(PRIMITIVES), optimization_level=0, seed_transpiler=20261118)
    if len(result.data) > MAX_PRIMITIVES or set(result.count_ops())-set(PRIMITIVES)-{"reset", "measure", "barrier"}:
        raise ValueError("primitive materialization guard exceeded or an opaque gate remains")
    return result


def _energies(spec):
    # Independent classical enumeration, never used to construct a quantum gate.
    return np.array([sum(gap*((x >> j) & 1) for j, gap in enumerate(spec.gaps))
                     for x in range(2**spec.n)])


def reference_gibbs(spec):
    if spec.n > 2:
        raise ValueError("independent dense Gibbs reference is capped at two systems")
    matrix = expm(-spec.beta*np.diag(_energies(spec)))
    return matrix/np.trace(matrix)


def finite_filter_probabilities(spec):
    factors = filter_values(spec)
    weights = np.array([math.prod(factors[j]**2 if (x >> j) & 1 else 1.0 for j in range(spec.n))
                        for x in range(2**spec.n)])
    return weights/weights.sum()


def validate(spec):
    """Bounded actual circuit versus finite construction and independent Gibbs."""
    if spec.n > 2 or spec.wires > MAX_SIMULATION_WIRES:
        raise ValueError("statevector checks require <=2 systems and <=14 total wires")
    circuit = build_coherent(spec)
    primitive = lower(circuit)
    source = Statevector.from_instruction(circuit).data
    compiled = Statevector.from_instruction(primitive).data
    entry_error = float(np.max(np.abs(source-compiled)))
    selected = compiled[:2**(2*spec.n)]
    p = float(np.vdot(selected, selected).real)
    expected_p = success_probability(spec)
    if p <= 1e-14:
        raise ValueError("amplified success is too small for normalized validation")
    accepted = Statevector(selected/math.sqrt(p))
    reduced = partial_trace(accepted, list(range(spec.n, 2*spec.n))).data
    finite_reference = np.diag(finite_filter_probabilities(spec))
    target = reference_gibbs(spec)
    finite_error = float(np.max(np.abs(reduced-finite_reference)))
    target_trace_norm = float(np.linalg.svd(reduced-target, compute_uv=False).sum())
    if max(entry_error, finite_error, abs(p-expected_p)) > 1e-9:
        raise AssertionError("bounded circuit/finite-reference consistency failed")
    actual_z = [float(sum((1-2*((x >> j) & 1))*reduced[x, x].real for x in range(2**spec.n))) for j in range(spec.n)]
    target_z = [float(sum((1-2*((x >> j) & 1))*target[x, x].real for x in range(2**spec.n))) for j in range(spec.n)]
    nodes, weights, mass = gaussian_mesh(spec) if spec.method == "gaussian_lcu" else ((), (), None)
    return {
        "status": "observed_bounded_coherent_Gibbs_components",
        "system_qubits": spec.n, "total_qubits": spec.wires,
        "source_primitive_complex_entry_error": entry_error,
        "finite_filter_density_entry_error": finite_error,
        "actual_success": p, "analytic_finite_success": expected_p,
        "actual_z": actual_z, "gibbs_z": target_z,
        "gibbs_target_unhalved_trace_norm": target_trace_norm,
        "raw_reduced_real": reduced.real.tolist(), "raw_reduced_imag": reduced.imag.tolist(),
        "reference_gibbs_real": target.real.tolist(),
        "raw_quadrature_mass": mass, "quadrature_nodes": list(nodes),
        "raw_quadrature_weights": list(weights), "excited_filter_amplitudes": list(filter_values(spec)),
        "full_statevector_evolved": True, "shots_drawn": 0,
        "certified_synthesis": False, "physical_resources_estimated": False,
        "general_H_Gibbs_claim": False, "formal_proof_reproduced": False,
    }


def observable_workload(spec, error=0.05, sampling_failure=0.01, retry_failure=0.01):
    """Conditional ideal-Born workload for all computational-basis Z means."""
    error = _real(error, "error", 1e-6, 1)
    sampling_failure = _real(sampling_failure, "sampling_failure", 1e-12, 0.49)
    retry_failure = _real(retry_failure, "retry_failure", 1e-12, 0.49)
    factors = filter_values(spec)
    actual_z = [(1-f*f)/(1+f*f) for f in factors]
    target_z = [math.tanh(spec.beta*gap/2) for gap in spec.gaps]
    bias = max(abs(a-b) for a, b in zip(actual_z, target_z, strict=True))
    allowance = error-bias
    if allowance <= 0:
        raise ValueError("finite-filter numerical target bias exhausts the mean-error allowance")
    shots = math.ceil(2*math.log(2*spec.n/sampling_failure)/allowance**2)
    p = success_probability(spec)
    if p <= 0:
        raise ValueError("success is zero")
    retries = 1 if p == 1 else math.ceil(math.log(retry_failure/shots)/math.log1p(-p))
    if shots*retries > 10**9:
        raise ValueError("projected complete attempts exceed 1e9")
    trial = lower(build_trial(spec))
    return {
        "status": "evaluated_conditional_ideal_Born_workload_not_executed",
        "observable": "all n Z means, measured together; simultaneous union-bound confidence",
        "mean_error_target": error, "finite_filter_numerical_bias": bias,
        "sampling_allowance": allowance, "sampling_failure": sampling_failure,
        "retry_exhaustion_failure": retry_failure, "accepted_samples": shots,
        "attempts_per_accepted_slot_cap": retries, "maximum_complete_attempts": shots*retries,
        "ideal_success_per_attempt": p, "primitive_counts_per_attempt": dict(trial.count_ops()),
        "complete_primitives_per_attempt": len(trial.data),
        "maximum_complete_primitive_instances": len(trial.data)*shots*retries,
        "initialization_and_reference_discard_resets_per_attempt": spec.wires+spec.n,
        "all_herald_and_system_readouts_per_attempt": spec.auxiliary_count+spec.n,
        "full_filter_or_inverse_bodies_per_attempt": 2*spec.amplification_rounds+1,
        "classical_selection": "accept only every auxiliary bit zero; rerun known zero input after failure; exhausted slot fails",
        "shots_drawn": 0,
        "excluded": ["coherent floating/angle construction certificate", "actual Clifford+T synthesis and its error", "physical faults, reset/readout error", "routing, idle/controller/factory costs", "classical loading/compilation/selection wall time"],
        "hardware_confidence_claim": False,
    }
