# SPDX-License-Identifier: MIT
"""Explicit nonnegative-window phase estimation and conditional ideal output costs.

The Gray/Walsh loader contains only RY/CX gates. It materializes a full clock
table; its exponential dependence on phase-register width is charged. Supplied
controlled-U calls are repeated literally. No initialization/state-preparation
instruction, dense evolution gate, fast-forwarding promise or efficient MPS
loader is used. Finite reference laws and numerical checks are not formal
certificates for every generator input or physical implementation.
"""
from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
import math
from typing import Iterable

import numpy as np
from qiskit import QuantumCircuit, transpile
from qiskit.quantum_info import Statevector

from .qft_qpe import ROTATION_BASIS, _expanded_count, build_qft, phase_product_example
from .resource_estimation import CircuitResourceBudget, choose_num_ts_per_rotation

WINDOWS = ("uniform", "sine", "kaiser")
MAX_PHASE_BITS = 12
MAX_TARGET_QUBITS = 32
MAX_TOTAL_QUBITS = 64
MAX_SOURCE_OPERATIONS = 200_000
MAX_PRIMITIVE_OPERATIONS = 1_000_000
MAX_SIM_QUBITS = 8
MAX_SIM_OPERATIONS = 20_000
MAX_REPETITIONS = 501


def _integer(name: str, value: int, low: int, high: int) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        raise ValueError(f"{name} must be an integer in [{low}, {high}]")


def _window(name: str, beta: float) -> None:
    if name not in WINDOWS:
        raise ValueError(f"window must be one of {WINDOWS}")
    if isinstance(beta, bool) or not isinstance(beta, (int, float)) or not math.isfinite(beta) or not 0 <= beta <= 4:
        raise ValueError("Kaiser beta must be a finite scalar in [0,4]")


def window_amplitudes(phase_bits: int, window: str = "sine", *, beta: float = 4.0) -> np.ndarray:
    """Normalized real clock amplitudes, ordered by little-endian integer index."""
    _integer("phase_bits", phase_bits, 1, MAX_PHASE_BITS)
    _window(window, beta)
    size = 1 << phase_bits
    if window == "uniform":
        values = np.ones(size, dtype=float)
    elif window == "sine":
        values = np.sin(np.pi * np.arange(size, dtype=float) / size)
    else:
        coordinates = 2 * np.arange(size, dtype=float) / size - 1
        values = np.i0(float(beta) * np.sqrt(np.maximum(0., 1-coordinates**2)))
    norm = math.sqrt(math.fsum(float(value) ** 2 for value in values))
    if not math.isfinite(norm) or norm <= 0 or not np.all(values >= 0):
        raise ValueError("Window coefficients must be finite and nonnegative with positive norm")
    return values / norm


def _gray_walsh_angles(angles: np.ndarray) -> np.ndarray:
    """Fast Walsh transform, then Gray-order the rotations of a multiplexor."""
    values = np.array(angles, dtype=float, copy=True)
    width = 1
    while width < len(values):
        for start in range(0, len(values), 2 * width):
            left = values[start:start + width].copy()
            right = values[start + width:start + 2 * width].copy()
            values[start:start + width] = left + right
            values[start + width:start + 2 * width] = left - right
        width *= 2
    values /= len(values)
    return np.array([values[index ^ (index >> 1)] for index in range(len(values))])


def _append_multiplexed_ry(circuit: QuantumCircuit, target: int, controls: list[int], angles: np.ndarray) -> None:
    transformed = _gray_walsh_angles(angles)
    for index, angle in enumerate(transformed):
        circuit.ry(float(angle), target)
        if controls:
            current = index ^ (index >> 1)
            next_index = (index + 1) % len(transformed)
            following = next_index ^ (next_index >> 1)
            change = current ^ following
            if change == 0 or change & (change - 1):
                raise RuntimeError("The cyclic Gray sequence must change one control bit")
            circuit.cx(controls[change.bit_length() - 1], target)


def build_window_preparation(phase_bits: int, window: str = "sine", *, beta: float = 4.0) -> QuantumCircuit:
    """Construct all amplitude-loading gates; no opaque state-preparation gate.

    Generic sine/Kaiser loaders contain exactly 2^m-1 RY and 2^m-2 CX gates.
    Uniform clocks and beta-zero Kaiser clocks instead use exactly m H gates.
    Table construction costs O(2^m*m) classical work and O(2^m) memory.
    """
    values = window_amplitudes(phase_bits, window, beta=beta)
    circuit = QuantumCircuit(phase_bits, name=f"{window} clock")
    if window == "uniform" or (window == "kaiser" and beta == 0):
        circuit.h(range(phase_bits))
    else:
        masses = np.square(values)
        for target in reversed(range(phase_bits)):
            controls = list(range(target + 1, phase_bits))
            angles = []
            for prefix in range(1 << len(controls)):
                offset = prefix << (target + 1)
                half = 1 << target
                left = math.fsum(float(v) for v in masses[offset:offset + half])
                right = math.fsum(float(v) for v in masses[offset + half:offset + 2 * half])
                angles.append(2 * math.atan2(math.sqrt(right), math.sqrt(left)) if left+right else 0.0)
            _append_multiplexed_ry(circuit, target, controls, np.asarray(angles))
    circuit.metadata = {
        "window": window, "beta": float(beta) if window == "kaiser" else None,
        "phase_bits": phase_bits, "amplitude_table_entries": len(values),
        "window_coordinates": "j/2^m; sine has its exact zero at j=0; Kaiser beta equals paper pi*alpha",
        "preparation_cost_scope": "explicit full-table Gray/Walsh loader, not an efficient window oracle/MPS promise",
        "coefficient_rounding": "binary64; numerical, not interval-certified",
    }
    return circuit


def build_windowed_qpe(phase_bits: int, unitary: QuantumCircuit, preparation: QuantumCircuit,
                       window: str = "sine", *, beta: float = 4.0,
                       measure: bool = False, initialize: bool = False) -> QuantumCircuit:
    """Actual target/clock preparation, literal controlled powers and inverse QFT.

    initialize=True gives the full ideal fresh-trial reset schedule. The separate
    logical-zero-entry body (initialize=False) is available for the static QDK
    adapter, which rejects resets; pricing that body excludes physical encoder/
    reset work and must never be reported as a complete physical instrument.
    """
    _integer("phase_bits", phase_bits, 1, MAX_PHASE_BITS)
    _window(window, beta)
    if not isinstance(measure, bool) or not isinstance(initialize, bool):
        raise ValueError("measure and initialize must be Boolean")
    if not isinstance(unitary, QuantumCircuit) or not isinstance(preparation, QuantumCircuit):
        raise ValueError("Supply explicit QuantumCircuit access and target preparation")
    _integer("target_qubits", unitary.num_qubits, 1, MAX_TARGET_QUBITS)
    if unitary.num_qubits != preparation.num_qubits or phase_bits + unitary.num_qubits > MAX_TOTAL_QUBITS:
        raise ValueError("Target widths must match and the total width must fit the generator")
    access_operations = _expanded_count(unitary)
    preparation_operations = _expanded_count(preparation)
    calls = (1 << phase_bits) - 1
    # Conservative control-expansion admission; exported primitives have a
    # separate post-lowering cap. This does not certify transpiler peak work.
    expanded_proxy = 64 * (access_operations + 1) * calls + 4 * (1 << phase_bits) + phase_bits**2 + preparation_operations
    if expanded_proxy > MAX_PRIMITIVE_OPERATIONS:
        raise ValueError("Controlled-expansion proxy exceeds the primitive generation cap")
    clock = build_window_preparation(phase_bits, window, beta=beta)
    source_upper = len(clock.data) + calls * max(1, access_operations) + preparation_operations + phase_bits**2 + 3 * phase_bits + unitary.num_qubits
    if source_upper > MAX_SOURCE_OPERATIONS:
        raise ValueError("Full window/access source exceeds the source-operation cap")
    width = phase_bits + unitary.num_qubits
    circuit = QuantumCircuit(width, phase_bits if measure else 0, name=f"{window} QPE")
    if initialize:
        circuit.reset(range(width))
    targets = list(range(phase_bits, width))
    circuit.compose(preparation, targets, inplace=True)
    circuit.compose(clock, range(phase_bits), inplace=True)
    controlled = unitary.to_gate(label="U").control(1)
    for bit in range(phase_bits):
        for _ in range(1 << bit):
            circuit.append(controlled, [bit, *targets])
    circuit.compose(build_qft(phase_bits, inverse=True), range(phase_bits), inplace=True)
    if measure:
        circuit.measure(range(phase_bits), range(phase_bits))
    circuit.metadata = {
        **clock.metadata, "target_qubits": unitary.num_qubits,
        "target_preparation_calls": 1, "controlled_base_unitary_calls": calls,
        "maximum_coherent_base_calls": calls,
        "initial_resets": width if initialize else 0,
        "phase_readouts": phase_bits if measure else 0,
        "logical_zero_entry_assumed": not initialize,
        "controlled_expansion_admission_proxy": expanded_proxy,
        "source_operation_admission_upper": source_upper,
    }
    return circuit


def lower_windowed_qpe(circuit: QuantumCircuit) -> QuantumCircuit:
    """Primitive lowering without merging literal repeated access calls."""
    if not isinstance(circuit, QuantumCircuit) or circuit.num_parameters:
        raise ValueError("Supply a bound windowed QPE circuit")
    lowered = transpile(circuit, basis_gates=ROTATION_BASIS, optimization_level=0,
                        seed_transpiler=7, qubits_initially_zero=False)
    if len(lowered.data) > MAX_PRIMITIVE_OPERATIONS:
        raise ValueError("Primitive export exceeds its independent operation cap")
    if any(item.operation.name not in set(ROTATION_BASIS) | {"reset", "measure", "barrier"} for item in lowered.data):
        raise ValueError("Opaque/dynamic operation remains after primitive lowering")
    return lowered


def reference_distribution(phase: float, phase_bits: int, window: str = "sine", *, beta: float = 4.0) -> np.ndarray:
    """Independent finite Fourier sum, not a simulation of the constructor."""
    if isinstance(phase, bool) or not isinstance(phase, (int, float)) or not math.isfinite(phase) or not 0 <= phase < 1:
        raise ValueError("phase must be a finite scalar in [0,1)")
    _integer("reference phase_bits", phase_bits, 1, 8)
    values = window_amplitudes(phase_bits, window, beta=beta)
    size = len(values)
    index = np.arange(size)
    amplitudes = np.exp(2j * np.pi * np.outer(float(phase) - index / size, index)) @ values / math.sqrt(size)
    probabilities = np.square(np.abs(amplitudes))
    if abs(float(probabilities.sum()) - 1) > 2e-11:
        raise RuntimeError("Finite Fourier probability normalization failed")
    return probabilities


def checked_distribution(circuit: QuantumCircuit, phase_bits: int) -> np.ndarray:
    """Bounded ideal statevector check of the actual coherent gate circuit."""
    _integer("phase_bits", phase_bits, 1, MAX_PHASE_BITS)
    if not isinstance(circuit, QuantumCircuit) or circuit.num_clbits or circuit.num_qubits > MAX_SIM_QUBITS:
        raise ValueError("Statevector checking requires an unmeasured circuit of at most eight wires")
    if phase_bits >= circuit.num_qubits or _expanded_count(circuit) > MAX_SIM_OPERATIONS:
        raise ValueError("Phase/operation count exceeds the independent simulation cap")
    return Statevector.from_instruction(circuit).probabilities(qargs=list(range(phase_bits)))


def peak_amplitude_constant(window: str, beta: float = 4.0) -> Fraction:
    """Conservative exact C with N*max(a_k)^2 <= C for the promised ideal clock.

    For even power-of-two N>=4, at least N/2 Kaiser abscissae lie in [-1/2,1/2].
    I0(beta*r)/I0(beta)>=exp(-beta*(1-r)), r>=sqrt(3)/2>6/7, and
    exp(-beta/7)>=1-beta/7. Thus the half-table norm gives C<=2/(1-beta/7)^2.
    """
    _window(window, beta)
    if window == "uniform" or (window == "kaiser" and beta == 0):
        return Fraction(1)
    if window == "sine":
        return Fraction(2)
    lower = 1 - Fraction.from_float(float(beta)) / 7
    return 2 / lower**2


def single_failure_upper(window: str, radius_bins: int, beta: float = 4.0) -> Fraction:
    """Uniform ideal leakage bound outside circular radius b/N, b>=2.

    Discrete summation by parts gives |sum a_k z^k|<=2*a_max/|1-z|.
    sin(pi*d)>=2*d for |d|<=1/2, followed by two shifted-lattice integral
    tails, gives Pr(|phase error|>b/N)<=C/[2(b-1)]. No known phase is used.
    """
    _integer("radius_bins", radius_bins, 2, 1 << MAX_PHASE_BITS)
    return min(Fraction(1), peak_amplitude_constant(window, beta) / (2 * (radius_bins - 1)))


def majority_failure(single_failure: Fraction, repetitions: int) -> Fraction:
    _integer("repetitions", repetitions, 1, MAX_REPETITIONS)
    if repetitions % 2 == 0 or not isinstance(single_failure, Fraction) or not 0 <= single_failure < 1:
        raise ValueError("Use odd trials and an exact per-trial failure in [0,1)")
    return sum((Fraction(math.comb(repetitions, count)) * single_failure**count * (1-single_failure)**(repetitions-count)
                for count in range((repetitions+1)//2, repetitions+1)), Fraction(0))


@dataclass(frozen=True)
class WindowOutputContract:
    phase_bits: int = 6
    target_qubits: int = 1
    window: str = "sine"
    beta: float = 4.0
    radius_bins: int = 16
    window_numeric_tv_allowance: Fraction = Fraction(1, 100_000)
    synthesis_tv_allowance: Fraction = Fraction(9, 100_000)
    statistical_failure_allowance: Fraction = Fraction(49, 30_000)
    physical_failure_allowance: Fraction = Fraction(1, 600)
    total_failure_target: Fraction = Fraction(1, 300)

    def __post_init__(self) -> None:
        _integer("phase_bits", self.phase_bits, 2, MAX_PHASE_BITS)
        _integer("target_qubits", self.target_qubits, 1, MAX_TARGET_QUBITS)
        _integer("radius_bins", self.radius_bins, 2, (1 << self.phase_bits)//2-1)
        _window(self.window, self.beta)
        for name in ("window_numeric_tv_allowance", "synthesis_tv_allowance", "statistical_failure_allowance",
                     "physical_failure_allowance", "total_failure_target"):
            value = getattr(self, name)
            if not isinstance(value, Fraction) or not 0 < value < 1:
                raise ValueError(f"{name} must be an exact positive Fraction below one")
        if self.statistical_failure_allowance + self.physical_failure_allowance > self.total_failure_target:
            raise ValueError("Statistical and physical failure allocations exceed the target")
        if self.per_trial_failure_upper >= Fraction(1, 2):
            raise ValueError("The conservative window bound does not permit majority amplification at this radius")
        self.repetitions

    @property
    def radius(self) -> Fraction:
        return Fraction(self.radius_bins, 1 << self.phase_bits)

    @property
    def per_trial_failure_upper(self) -> Fraction:
        return single_failure_upper(self.window, self.radius_bins, self.beta) + self.window_numeric_tv_allowance + self.synthesis_tv_allowance

    @property
    def repetitions(self) -> int:
        for count in range(1, MAX_REPETITIONS + 1, 2):
            if majority_failure(self.per_trial_failure_upper, count) <= self.statistical_failure_allowance:
                return count
        raise ValueError("Required median repetitions exceed the declared cap")

    def validate_phase_promise(self, phase: float) -> None:
        if isinstance(phase, bool) or not isinstance(phase, (int, float)) or not math.isfinite(phase):
            raise ValueError("Supply a finite phase for the checked example")
        if not float(self.radius) <= phase <= 1-float(self.radius):
            raise ValueError("Scalar median requires the complete good interval away from the phase branch cut")

    @property
    def body_resource_budget(self) -> CircuitResourceBudget:
        return CircuitResourceBudget(float(self.synthesis_tv_allowance), float(self.physical_failure_allowance), self.repetitions)

    def metadata(self) -> dict:
        return {
            "phase_bits": self.phase_bits, "target_qubits": self.target_qubits, "window": self.window,
            "beta": self.beta if self.window == "kaiser" else None, "radius_bins": self.radius_bins,
            "absolute_phase_radius": float(self.radius), "radius_exact": str(self.radius),
            "peak_amplitude_constant_exact": str(peak_amplitude_constant(self.window, self.beta)),
            "ideal_single_failure_upper_exact": str(single_failure_upper(self.window, self.radius_bins, self.beta)),
            "per_trial_failure_upper_exact": str(self.per_trial_failure_upper),
            "window_numeric_tv_allowance": float(self.window_numeric_tv_allowance),
            "synthesis_output_tv_allowance": float(self.synthesis_tv_allowance),
            "statistical_failure_allowance": float(self.statistical_failure_allowance),
            "physical_failure_allowance": float(self.physical_failure_allowance),
            "total_failure_target": float(self.total_failure_target),
            "odd_fresh_trials": self.repetitions,
            "median_failure_upper": float(majority_failure(self.per_trial_failure_upper, self.repetitions)),
            "conditioned_failure_target": "ideal IID scalar median plus declared physical budget; physical reset/encoder errors are not inferred",
            "confidence_assumptions": ["exact promised window and eigenstate", "literal exact controlled access/inverse QFT",
                "total per-trial output-TV realization error no greater than the two declared allowances",
                "independent freshly reset/prepared trials", "phase in [radius,1-radius]", "exact classical scalar median"],
            "actual_synthesis_certificate": False, "hardware_confidence_certified": False,
        }


def median_phase(outputs: Iterable[int], phase_bits: int) -> float:
    """Count-only scalar decoding; the true phase is never supplied."""
    _integer("phase_bits", phase_bits, 1, MAX_PHASE_BITS)
    values = []
    for output in outputs:
        if len(values) == MAX_REPETITIONS:
            raise ValueError("Median input exceeds its bounded repetition domain")
        _integer("phase output", output, 0, (1 << phase_bits)-1)
        values.append(output)
    if not values or len(values) % 2 == 0:
        raise ValueError("Use a nonempty odd set of fresh phase outcomes")
    values.sort()
    return values[len(values)//2] / (1 << phase_bits)


def primitive_ledger(circuit: QuantumCircuit, contract: WindowOutputContract) -> dict:
    """Full ideal trial counts, all repetitions and declared synthesis allocation."""
    if not isinstance(contract, WindowOutputContract):
        raise ValueError("Supply a WindowOutputContract")
    if circuit.num_qubits != contract.phase_bits + contract.target_qubits:
        raise ValueError("Circuit width must match the output contract")
    metadata = circuit.metadata or {}
    if (metadata.get("window") != contract.window
            or metadata.get("phase_bits") != contract.phase_bits
            or metadata.get("target_qubits") != contract.target_qubits
            or (contract.window == "kaiser" and metadata.get("beta") != contract.beta)):
        raise ValueError("Source window parameters must match the output contract")
    lowered = lower_windowed_qpe(circuit)
    counts = {name: int(count) for name, count in lowered.count_ops().items()}
    if counts.get("reset", 0) != lowered.num_qubits or counts.get("measure", 0) != contract.phase_bits:
        raise ValueError("Accounting requires the complete fresh-trial reset/readout schedule")
    rotations = sum(counts.get(name, 0) for name in ("rx", "ry", "rz"))
    repeats = contract.repetitions
    return {
        "contract": contract.metadata(), "logical_quantum_wires": lowered.num_qubits,
        "classical_phase_bits": lowered.num_clbits, "source_access": circuit.metadata,
        "source_gate_counts": {str(name): int(count) for name, count in circuit.count_ops().items()},
        "primitive_gate_counts": counts, "primitive_operations_per_trial": sum(counts.values()),
        "dependency_depth_per_trial": lowered.depth(),
        "all_trials_primitive_operations": repeats * sum(counts.values()),
        "all_trials_source_base_calls": repeats * ((1 << contract.phase_bits)-1),
        "all_trials_target_preparations": repeats,
        "all_trials_resets": repeats * lowered.num_qubits,
        "all_trials_phase_readouts": repeats * contract.phase_bits,
        "serial_dependency_depth_sum": repeats * lowered.depth(),
        "numeric_synthesis_rotation_count_per_trial": rotations,
        "proposed_operator_allowance_per_rotation": float(contract.synthesis_tv_allowance) / max(1, rotations),
        "mean_fit_T_cost_proxy_per_rotation": choose_num_ts_per_rotation(rotations, float(contract.synthesis_tv_allowance)),
        "actual_synthesis_sequences_generated": False,
        "synthesis_semantics": "equal telescoping operator allowance if realized; QDK mean-fit costs do not certify that realization",
        "included": ["literal target/clock preparation", "all repeated controlled base calls", "inverse QFT", "every fresh ideal reset", "all phase readouts", "all planned repetitions"],
        "physical_model_status": "not estimated by logical counts; optional static QDK body projection excludes physical reset/encoder and controller protocols",
        "external_state_loading": "application-dependent preparation must replace the actual supplied pedagogical X circuit",
    }


def build_product_trial(contract: WindowOutputContract, phase: float = .3, *, initialize: bool = True) -> QuantumCircuit:
    contract.validate_phase_promise(phase)
    unitary, preparation = phase_product_example(contract.target_qubits, phase)
    return build_windowed_qpe(contract.phase_bits, unitary, preparation, contract.window,
                              beta=contract.beta, measure=True, initialize=initialize)
