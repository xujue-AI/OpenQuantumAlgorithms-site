"""Original bounded Regev sampling and exact-rational lattice recovery.

The sampler implements the multidimensional Gaussian/modular-function/QFT
construction, with explicit gates.  Its arithmetic reuses our original
ripple multipliers and is intentionally *not* the paper's faster product-tree
implementation.  Exact LLL and the published Gram--Schmidt prefix rule replace
neither the number-theoretic conjecture nor the noisy-sample theorem premises.
"""
from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
import math
from typing import Any

import numpy as np
from qiskit import QuantumCircuit
from qiskit.circuit.library import (
    CCXGate, CXGate, HGate, PhaseGate, CPhaseGate, RYGate, RZGate,
    SGate, SdgGate, TGate, TdgGate, SwapGate, UGate, XGate, ZGate,
)
from qiskit.quantum_info import Statevector

from .shor import qft_gate
from .shor_ripple import controlled_multiplier_gate_ripple

MAX_SOURCE_QUBITS = 64
MAX_SOURCE_PRIMITIVES = 250_000
MAX_LOWERED_OPERATIONS = 1_000_000
MAX_SPARSE_STATES = 8192
MAX_GATE_STATE_WORK = 20_000_000
MAX_REFERENCE_POINTS = 4096
MAX_QISKIT_QUBITS = 16
MAX_QISKIT_WORK = 1 << 28
MAX_LATTICE_DIMENSION = 20
MAX_LLL_ITERATIONS = 20_000
MAX_INTEGER_BITS = 256
MAX_LLL_ARITHMETIC_WORK = 2_000_000
MAX_RATIONAL_BITS = 8192


def _integer(name: str, value: int, low: int, high: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        raise ValueError(f"{name} must be an integer in [{low},{high}]")
    return value


def _positive_fraction(name: str, value: Fraction | int | float) -> Fraction:
    if isinstance(value, bool):
        raise ValueError(f"{name} must be a positive finite rational")
    try:
        result = value if isinstance(value, Fraction) else Fraction(str(value))
    except (ValueError, TypeError, OverflowError) as error:
        raise ValueError(f"{name} must be a positive finite rational") from error
    if result <= 0 or max(result.numerator.bit_length(), result.denominator.bit_length()) > 32:
        raise ValueError(f"{name} exceeds its rational-domain bound")
    return result


def _prime(value: int) -> bool:
    return value >= 2 and all(value % p for p in range(2, math.isqrt(value) + 1))


@dataclass(frozen=True)
class RegevConfig:
    modulus: int = 35
    prime_roots: tuple[int, ...] = (2, 3)
    coordinate_bits: int = 3
    gaussian_radius: Fraction = Fraction(5, 2)
    short_vector_bound: Fraction = Fraction(2)

    def __post_init__(self) -> None:
        _integer("modulus", self.modulus, 3, 4095)
        _integer("coordinate_bits", self.coordinate_bits, 1, 8)
        if not isinstance(self.prime_roots, tuple) or not 1 <= len(self.prime_roots) <= 6:
            raise ValueError("One to six declared prime roots are required")
        for b in self.prime_roots:
            _integer("prime root", b, 2, 4095)
            if not _prime(b):
                raise ValueError("The declared raw roots must be primes")
        if len(set(self.prime_roots)) != len(self.prime_roots):
            raise ValueError("Prime roots must be distinct")
        radius = _positive_fraction("Gaussian radius", self.gaussian_radius)
        bound = _positive_fraction("short-vector bound", self.short_vector_bound)
        object.__setattr__(self, "gaussian_radius", radius)
        object.__setattr__(self, "short_vector_bound", bound)
        d, D = len(self.prime_roots), 1 << self.coordinate_bits
        # Squared comparisons avoid rounding the strict truncation premises.
        if radius * radius <= 2 * d:
            raise ValueError("Regev sampling requires R > sqrt(2d)")
        if not 4 * d * radius * radius <= D * D < 16 * d * radius * radius:
            raise ValueError("D must satisfy 2*sqrt(d)*R <= D < 4*sqrt(d)*R")
        width = d * self.coordinate_bits + 3 * self.integer_bits + 4
        if width > MAX_SOURCE_QUBITS:
            raise ValueError("Declared source width exceeds the materialization bound")

    @property
    def dimension(self) -> int:
        return len(self.prime_roots)

    @property
    def grid(self) -> int:
        return 1 << self.coordinate_bits

    @property
    def integer_bits(self) -> int:
        return (self.modulus - 1).bit_length()

    @property
    def sample_count(self) -> int:
        return self.dimension + 4

    @property
    def delta_squared(self) -> Fraction:
        return Fraction(self.dimension, 2) / self.gaussian_radius**2

    @property
    def reduced_bases(self) -> tuple[int, ...]:
        return tuple(b * b % self.modulus for b in self.prime_roots)


def preliminary_factors(config: RegevConfig) -> dict[str, Any]:
    """Even/perfect-power and small-prime gcd screens before quantum work."""
    N=config.modulus
    if N%2==0:
        return {"factor":2,"cofactor":N//2,"gcd_checks":[],
                "preprocessing":"even input","quantum_samples_used":0}
    power_checks=0
    for exponent in range(2,N.bit_length()+1):
        low,high=2,1<<((N.bit_length()+exponent-1)//exponent)
        while low<=high:
            mid=(low+high)//2;value=mid**exponent
            power_checks+=1
            if value==N:
                return {"factor":mid,"cofactor":N//mid,"gcd_checks":[],
                        "perfect_power_base":mid,"perfect_power_exponent":exponent,
                        "preprocessing":"perfect power","perfect_power_checks":power_checks,
                        "quantum_samples_used":0}
            if value<N:low=mid+1
            else:high=mid-1
    checks = []
    for b in config.prime_roots:
        g = math.gcd(b, config.modulus)
        checks.append({"prime": b, "gcd": g})
        if 1 < g < config.modulus:
            return {"factor": g, "cofactor": config.modulus // g,
                    "gcd_checks": checks, "quantum_samples_used": 0}
        if g != 1:
            raise ValueError("A declared prime equals the modulus")
    return {"factor": None, "cofactor": None, "gcd_checks": checks,
            "perfect_power_checks":power_checks}


def gaussian_amplitudes(bits: int, radius: Fraction | float) -> np.ndarray:
    _integer("coordinate bits", bits, 1, 8)
    R = float(_positive_fraction("Gaussian radius", radius))
    D = 1 << bits
    z = np.arange(D, dtype=float) - D / 2
    amplitude = np.exp(-math.pi * z * z / (R * R))
    amplitude /= np.linalg.norm(amplitude)
    return amplitude


def _prepare_gaussian(circuit: QuantumCircuit, wires: list[int], radius: Fraction) -> None:
    """Explicit prefix-controlled RY tree; no Initialize or dense unitary."""
    amplitudes = gaussian_amplitudes(len(wires), radius)
    probabilities = amplitudes * amplitudes
    D = len(amplitudes)
    for level in range(len(wires)):
        target = wires[len(wires) - level - 1]
        controls = list(reversed(wires[len(wires) - level:]))
        block = D >> level
        for prefix in range(1 << level):
            start = prefix * block
            left = float(probabilities[start:start + block // 2].sum())
            right = float(probabilities[start + block // 2:start + block].sum())
            angle = 2 * math.atan2(math.sqrt(right), math.sqrt(left))
            opened = [wire for k, wire in enumerate(controls)
                      if not (prefix >> (level - k - 1)) & 1]
            for wire in opened:
                circuit.x(wire)
            if controls:
                circuit.mcry(angle, controls, target, None, mode="noancilla")
            else:
                circuit.ry(angle, target)
            for wire in reversed(opened):
                circuit.x(wire)


def build_gaussian_register(bits: int, radius: Fraction | float) -> QuantumCircuit:
    _integer("coordinate bits", bits, 1, 8)
    circuit = QuantumCircuit(bits, name="GaussianRYtree")
    _prepare_gaussian(circuit, list(range(bits)), _positive_fraction("Gaussian radius", radius))
    return circuit


def build_quantum_sample(config: RegevConfig = RegevConfig(), *, measured: bool = False,
                         reset: bool = False) -> QuantumCircuit:
    if preliminary_factors(config)["factor"] is not None:
        raise ValueError("A classical gcd already supplied a factor; no quantum source is needed")
    n, bits, d = config.integer_bits, config.coordinate_bits, config.dimension
    phase_count = d * bits
    width = phase_count + 3 * n + 4
    circuit = QuantumCircuit(width, width if measured else 0, name=f"RegevN{config.modulus}")
    if reset:
        circuit.reset(range(width))
    target = list(range(phase_count, phase_count + n))
    work = list(range(phase_count + n, width))
    circuit.x(target[0])
    for coordinate in range(d):
        wires = list(range(coordinate * bits, (coordinate + 1) * bits))
        _prepare_gaussian(circuit, wires, config.gaussian_radius)
    for coordinate, a in enumerate(config.reduced_bases):
        for bit in range(bits):
            multiplier = pow(a, 1 << bit, config.modulus)
            if multiplier != 1:
                control = coordinate * bits + bit
                gate = controlled_multiplier_gate_ripple(config.modulus, multiplier)
                circuit.append(gate, [control, *target, *work])
    # The positive Fourier sign matches Regev v3.  Either sign generates dual
    # samples, but the sign is never discarded as an arbitrary phase fit.
    for coordinate in range(d):
        wires = list(range(coordinate * bits, (coordinate + 1) * bits))
        circuit.append(qft_gate(bits), wires)
    if measured:
        circuit.measure(range(width), range(width))
    return circuit


_GATE_CLASSES = {"x": XGate, "h": HGate, "z": ZGate, "s": SGate,
                 "sdg": SdgGate, "t": TGate, "tdg": TdgGate, "p": PhaseGate,
                 "cp": CPhaseGate, "ry": RYGate, "rz": RZGate,
                 "cx": CXGate, "ccx": CCXGate, "swap": SwapGate}


def primitive_source(circuit: QuantumCircuit) -> list[tuple[str, tuple[int, ...], tuple[float, ...]]]:
    if circuit.num_qubits > MAX_SOURCE_QUBITS or circuit.num_parameters:
        raise ValueError("Source width/parameter bound exceeded")
    output: list[tuple[str, tuple[int, ...], tuple[float, ...]]] = []

    def visit(current: QuantumCircuit, mapping: tuple[int, ...], depth: int) -> None:
        if depth > 24:
            raise ValueError("Source decomposition depth exceeded")
        phase = float(current.global_phase)
        if not math.isfinite(phase):
            raise ValueError("Nonfinite source phase")
        if phase:
            output.append(("gphase", (), (phase,)))
        for item in current.data:
            name = item.operation.name
            wires = tuple(mapping[current.find_bit(q).index] for q in item.qubits)
            if name in _GATE_CLASSES and item.operation.base_class is _GATE_CLASSES[name]:
                params = tuple(float(x) for x in item.operation.params)
                if any(not math.isfinite(x) for x in params):
                    raise ValueError("Nonfinite source angle")
                output.append((name, wires, params))
            elif name == "u" and item.operation.base_class is UGate:
                theta, phi, lam = (float(x) for x in item.operation.params)
                if any(not math.isfinite(x) for x in (theta, phi, lam)):
                    raise ValueError("Nonfinite U Euler angles")
                # U(theta,phi,lambda)=P(phi) RY(theta) P(lambda), exactly:
                # chronological lambda, theta, phi, with no fitted phase.
                for gate_name, angle in (("p", lam), ("ry", theta), ("p", phi)):
                    if angle:
                        output.append((gate_name, wires, (angle,)))
            elif name == "reset":
                output.append((name, wires, ()))
            elif name == "measure":
                if len(item.clbits) != 1 or current.find_bit(item.clbits[0]).index != wires[0]:
                    raise ValueError("Only the explicit same-index terminal readout map is supported")
                output.append((name, wires, ()))
            elif item.operation.definition is not None:
                visit(item.operation.definition, wires, depth + 1)
            else:
                raise ValueError(f"Unsupported opaque source operation {name}")
            if len(output) > MAX_SOURCE_PRIMITIVES:
                raise ValueError("Primitive materialization bound exceeded")

    visit(circuit, tuple(range(circuit.num_qubits)), 0)
    return output


def primitive_circuit(circuit: QuantumCircuit) -> QuantumCircuit:
    """Flatten the actual source without yet replacing fixed CCX/SWAP/CP."""
    output=QuantumCircuit(circuit.num_qubits,circuit.num_clbits,name="RegevPrimitiveSource")
    for name,wires,params in primitive_source(circuit):
        if name=="gphase":output.global_phase+=params[0]
        elif name=="measure":output.measure(wires[0],wires[0])
        elif name=="reset":output.reset(wires[0])
        else:getattr(output,name)(*params,*wires)
    return output


def lower_fixed_clifford_t(circuit: QuantumCircuit) -> QuantumCircuit:
    """Literal exact CCX/SWAP/CP lowering, retaining arbitrary P/RY/RZ.

    This supplies the fixed 7-T Toffoli decomposition.  It does not pretend
    that arbitrary rotations have also been synthesized to Clifford+T.
    """
    output = QuantumCircuit(circuit.num_qubits, circuit.num_clbits, name="RegevCliffordRotations")
    for name, wires, params in primitive_source(circuit):
        if name == "gphase":
            output.global_phase += params[0]
        elif name == "ccx":
            a, b, q = wires
            output.h(q); output.cx(b,q); output.tdg(q); output.cx(a,q)
            output.t(q); output.cx(b,q); output.tdg(q); output.cx(a,q)
            output.t(b); output.t(q); output.h(q); output.cx(a,b)
            output.t(a); output.tdg(b); output.cx(a,b)
        elif name == "swap":
            a,b=wires
            output.cx(a,b); output.cx(b,a); output.cx(a,b)
        elif name == "cp":
            control,target=wires
            angle=params[0]
            output.p(angle/2,control); output.cx(control,target)
            output.p(-angle/2,target); output.cx(control,target)
            output.p(angle/2,target)
        elif name == "measure":
            output.measure(wires[0],wires[0])
        elif name == "reset":
            output.reset(wires[0])
        else:
            getattr(output,name)(*params,*wires)
        if len(output.data)>MAX_LOWERED_OPERATIONS:
            raise ValueError("Clifford/rotation lowering exceeds its operation bound")
    return output


def _sparse_simulate(circuit: QuantumCircuit) -> tuple[dict[int, complex], dict[str, int]]:
    operations = primitive_source(circuit)
    state: dict[int, complex] = {0: 1 + 0j}
    work, peak = 0, 1
    readout_started = False
    for name, wires, params in operations:
        work += len(state)
        if work > MAX_GATE_STATE_WORK:
            raise ValueError("Sparse gate-state work bound exceeded")
        if name == "measure":
            readout_started = True
            continue
        if readout_started:
            raise ValueError("Only terminal measurements are admitted by this simulator")
        if name == "reset":
            if any((key >> wires[0]) & 1 for key in state):
                raise ValueError("Sparse pure simulation admits resets only on definite-zero wires")
            continue
        update: dict[int, complex] = {}
        if name in {"x", "cx", "ccx", "swap"}:
            for value, amplitude in state.items():
                if name == "swap":
                    a, b = wires
                    destination = value ^ ((1 << a) | (1 << b)) if ((value >> a) ^ (value >> b)) & 1 else value
                else:
                    destination = value ^ (1 << wires[-1]) if all((value >> q) & 1 for q in wires[:-1]) else value
                update[destination] = update.get(destination, 0j) + amplitude
        elif name in {"h", "ry"}:
            mask = 1 << wires[0]
            c, s = ((1 / math.sqrt(2), 1 / math.sqrt(2)) if name == "h"
                    else (math.cos(params[0] / 2), math.sin(params[0] / 2)))
            for value, amplitude in state.items():
                zero = value & ~mask
                if name == "h":
                    a, b = (c, -s) if value & mask else (c, s)
                else:
                    a, b = (-s, c) if value & mask else (c, s)
                update[zero] = update.get(zero, 0j) + a * amplitude
                update[zero | mask] = update.get(zero | mask, 0j) + b * amplitude
        else:
            angle = params[0] if name in {"p", "cp", "gphase", "rz"} else {
                "z": math.pi, "s": math.pi / 2, "sdg": -math.pi / 2,
                "t": math.pi / 4, "tdg": -math.pi / 4,
            }[name]
            for value, amplitude in state.items():
                if name == "rz":
                    phase = angle / 2 if (value >> wires[0]) & 1 else -angle / 2
                else:
                    phase = angle if all((value >> q) & 1 for q in wires) else 0
                update[value] = amplitude * complex(math.cos(phase), math.sin(phase))
        state = {key: value for key, value in update.items() if value != 0}
        peak = max(peak, len(state))
        if len(state) > MAX_SPARSE_STATES:
            raise ValueError("Sparse amplitude-count bound exceeded")
    return state, {"source_primitives": len(operations), "peak_nonzero_amplitudes": peak,
                   "gate_state_applications": work}


def independent_fiber_distribution(config: RegevConfig) -> np.ndarray:
    D, d = config.grid, config.dimension
    size = D**d
    if size > MAX_REFERENCE_POINTS:
        raise ValueError("Independent finite-fiber reference is bounded separately")
    # Construct reference weights independently of the preparation helper.
    # A loader bug must not silently alter both sides of this comparison.
    radius=float(config.gaussian_radius)
    weights=[math.exp(-math.pi*(x-D/2)**2/(radius*radius)) for x in range(D)]
    normalization=math.sqrt(math.fsum(x*x for x in weights))
    amplitude=[x/normalization for x in weights]
    fibers: dict[int, np.ndarray] = {}
    for encoded in range(size):
        coordinates = tuple((encoded // D**j) % D for j in range(d))
        image, weight = 1, 1.0
        for x, a in zip(coordinates, config.reduced_bases):
            image = image * pow(a, x, config.modulus) % config.modulus
            weight *= amplitude[x]
        fibers.setdefault(image, np.zeros((D,) * d, dtype=complex))[coordinates] = weight
    probability = np.zeros((D,) * d, dtype=float)
    for values in fibers.values():
        transformed = np.fft.ifftn(values) * math.sqrt(size)
        probability += np.abs(transformed)**2
    # Index convention is y0 + D*y1 + ...; NumPy's first axis is coordinate0.
    return probability.reshape(-1, order="F")


def check_quantum_sample(config: RegevConfig = RegevConfig(), *, qiskit_crosscheck: bool = False) -> dict[str, Any]:
    trial = build_quantum_sample(config, measured=True, reset=True)
    amplitudes, counters = _sparse_simulate(trial)
    D, d, n = config.grid, config.dimension, config.integer_bits
    size, phase_bits = D**d, d * config.coordinate_bits
    actual = np.zeros(size)
    clean, total = 0.0, 0.0
    for key, value in amplitudes.items():
        p = abs(value)**2
        actual[key & (size - 1)] += p
        total += p
        if key >> (phase_bits + n) == 0:
            clean += p
    reference = independent_fiber_distribution(config)
    residual = float(np.max(np.abs(actual - reference)))
    if residual > 2e-10 or abs(total - 1) > 2e-10 or abs(clean - 1) > 2e-10:
        raise AssertionError("Actual source disagrees with independent fibers or leaves dirty workspace")
    qiskit_error = None
    if qiskit_crosscheck:
        body = build_quantum_sample(config)
        operations = primitive_source(body)
        if body.num_qubits > MAX_QISKIT_QUBITS or len(operations) * (1 << body.num_qubits) > MAX_QISKIT_WORK:
            raise ValueError("Qiskit crosscheck exceeds its independent dense-work bound")
        qstate = Statevector.from_instruction(body)
        expected_dense = np.zeros(1 << body.num_qubits, dtype=complex)
        for key, amplitude_value in amplitudes.items():
            expected_dense[key] = amplitude_value
        qiskit_error = float(np.max(np.abs(qstate.data - expected_dense)))
        if qiskit_error > 2e-10:
            raise AssertionError("Sparse primitive phases disagree with Qiskit")
    return {"probabilities": actual.tolist(), "reference_probabilities": reference.tolist(),
            "max_probability_error": residual, "workspace_zero_probability": clean,
            "total_probability": total, "qiskit_amplitude_error": qiskit_error,
            "quantum_wires": trial.num_qubits, "readouts_per_sample": trial.num_clbits,
            "counters": counters, "sample_encoding": "y0 + D*y1 + ...",
            "scope": "fixed ideal gate/instrument law; no hardware or full theorem claim"}


def _dot(a: list[Fraction], b: list[Fraction]) -> Fraction:
    return sum((x * y for x, y in zip(a, b)), Fraction(0))


def exact_gram_schmidt(rows: list[list[int]], *, _budget: list[int] | None = None) -> tuple[list[list[Fraction]], list[Fraction], list[list[Fraction]]]:
    if not rows or len(rows) > MAX_LATTICE_DIMENSION or any(len(row) != len(rows) for row in rows):
        raise ValueError("A bounded square row basis is required")
    if any(isinstance(x, bool) or not isinstance(x, int) or abs(x).bit_length() > MAX_INTEGER_BITS for row in rows for x in row):
        raise ValueError("Gram--Schmidt integer bit/type bound exceeded")
    if _budget is not None:
        _budget[0] += 2 * len(rows)**3
        if _budget[0] > MAX_LLL_ARITHMETIC_WORK:
            raise ValueError("LLL exact-arithmetic work bound exceeded")
    orthogonal: list[list[Fraction]] = []
    norms: list[Fraction] = []
    mu = [[Fraction(0) for _ in rows] for _ in rows]
    for i, row in enumerate(rows):
        vector = [Fraction(x) for x in row]
        original = vector[:]
        for j in range(i):
            mu[i][j] = _dot(original, orthogonal[j]) / norms[j]
            vector = [x - mu[i][j] * y for x, y in zip(vector, orthogonal[j])]
            if any(max(x.numerator.bit_length(), x.denominator.bit_length()) > MAX_RATIONAL_BITS for x in [mu[i][j], *vector]):
                raise ValueError("Gram--Schmidt rational bit bound exceeded")
        norm = _dot(vector, vector)
        if max(norm.numerator.bit_length(), norm.denominator.bit_length()) > MAX_RATIONAL_BITS:
            raise ValueError("Gram--Schmidt norm bit bound exceeded")
        if norm == 0:
            raise ValueError("Lattice basis is singular")
        orthogonal.append(vector)
        norms.append(norm)
    return orthogonal, norms, mu


def _nearest_fraction(x: Fraction) -> int:
    return (2 * x.numerator + x.denominator) // (2 * x.denominator)


def exact_lll(rows: list[list[int]]) -> tuple[list[list[int]], dict[str, int]]:
    """Genuine delta=3/4 LLL; no relation or factor enumeration."""
    basis = [row[:] for row in rows]
    if any(isinstance(x, bool) or not isinstance(x, int) or abs(x).bit_length() > MAX_INTEGER_BITS for row in basis for x in row):
        raise ValueError("Lattice integer bit/type bound exceeded")
    budget = [0]
    exact_gram_schmidt(basis, _budget=budget)
    k, iterations, reductions, swaps = 1, 0, 0, 0
    while k < len(basis):
        iterations += 1
        if iterations > MAX_LLL_ITERATIONS:
            raise ValueError("LLL iteration bound exceeded")
        _, norms, mu = exact_gram_schmidt(basis, _budget=budget)
        for j in reversed(range(k)):
            q = _nearest_fraction(mu[k][j])
            if q:
                basis[k] = [x - q * y for x, y in zip(basis[k], basis[j])]
                reductions += 1
                if any(abs(x).bit_length() > MAX_INTEGER_BITS for x in basis[k]):
                    raise ValueError("LLL intermediate integer bit bound exceeded")
                _, norms, mu = exact_gram_schmidt(basis, _budget=budget)
        if norms[k] >= (Fraction(3, 4) - mu[k][k - 1]**2) * norms[k - 1]:
            k += 1
        else:
            basis[k], basis[k - 1] = basis[k - 1], basis[k]
            swaps += 1
            k = max(1, k - 1)
    return basis, {"iterations": iterations, "size_reductions": reductions, "swaps": swaps,
                   "dimension": len(rows), "delta_numerator": 3, "delta_denominator": 4,
                   "gram_schmidt_work_units": budget[0]}


def recover_factor(config: RegevConfig, samples: list[tuple[int, ...]]) -> dict[str, Any]:
    prelim = preliminary_factors(config)
    if prelim["factor"] is not None:
        return {**prelim, "lattice_run": False, "attempts": []}
    if not isinstance(samples,list) or len(samples) != config.sample_count:
        raise ValueError("Regev recovery requires exactly d+4 fresh samples per batch")
    D, d, m = config.grid, config.dimension, len(samples)
    for sample in samples:
        if not isinstance(sample, tuple) or len(sample) != d:
            raise ValueError("Sample dimension mismatch")
        for y in sample:
            _integer("Fourier sample coordinate", y, 0, D - 1)
    s, t = config.gaussian_radius.numerator, config.gaussian_radius.denominator
    scale = t * D
    rows = [[scale * int(i == j) for i in range(d)] + [s * samples[k][j] for k in range(m)] for j in range(d)]
    rows += [[0] * d + [s * D * int(i == j) for i in range(m)] for j in range(m)]
    reduced, counters = exact_lll(rows)
    _, norms, _ = exact_gram_schmidt(reduced)
    lifted_squared = config.short_vector_bound**2 * (1 + m * config.gaussian_radius**2 * config.delta_squared)
    threshold_squared = scale * scale * (1 << (d + m)) * lifted_squared
    prefix_length = next((i for i, norm in enumerate(norms) if norm >= threshold_squared), len(rows))
    attempts = []
    result: dict[str, Any] = {"factor": None, "cofactor": None}
    for row in reduced[:prefix_length]:
        integral = all(x % scale == 0 for x in row[:d])
        u = tuple(x // scale for x in row[:d]) if integral else ()
        relation, root = 1, 1
        if integral:
            for a, b, exponent in zip(config.reduced_bases, config.prime_roots, u):
                relation = relation * pow(a, exponent, config.modulus) % config.modulus
                root = root * pow(b, exponent, config.modulus) % config.modulus
        useful = integral and any(u) and relation == 1 and root not in {1, config.modulus - 1}
        factor = math.gcd(root - 1, config.modulus) if useful else 1
        record = {"projected_integral": integral, "relation_vector": list(u),
                  "modular_relation": relation if integral else None,
                  "square_root": root if integral else None, "useful": useful,
                  "gcd_minus": factor}
        attempts.append(record)
        if 1 < factor < config.modulus and result["factor"] is None:
            if root * root % config.modulus != 1 or config.modulus % factor:
                raise AssertionError("Invalid factoring certificate")
            result = {"factor": factor, "cofactor": config.modulus // factor,
                      "certificate": record}
    # General Lemma4.4 criterion uses our actual rational S=R, not the
    # S=1/delta specialization (those coincide only for d=2).  Taking the
    # positive squared inequality to power m removes the algebraic root;
    # this is an exact conservative comparison using det(L)<=N.
    criterion_lhs_squared = (d + m) * (1 << (d + m)) * lifted_squared
    minimum_scale_squared = min(config.gaussian_radius**2, 1/config.delta_squared)
    ratio = 36 * criterion_lhs_squared / minimum_scale_squared
    criterion_power = ratio**m * (4 * config.modulus)**2
    return {**result, "lattice_run": True, "samples": [list(x) for x in samples],
            "lll": counters, "prefix_length": prefix_length,
            "prefix_threshold_squared": [threshold_squared.numerator, threshold_squared.denominator],
            "gram_schmidt_norms_squared": [[x.numerator, x.denominator] for x in norms],
            "attempts": attempts, "paper_recovery_regime_admitted": criterion_power < 1,
            "paper_criterion_lhs_squared": [criterion_lhs_squared.numerator, criterion_lhs_squared.denominator],
            "paper_criterion_min_scale_squared": [minimum_scale_squared.numerator, minimum_scale_squared.denominator],
            "number_theoretic_short_vector_promise_proved": False,
            "scope": "exact LLL/prefix/modular certificate; small finite sampling is separate"}


def run_factoring(config: RegevConfig = RegevConfig(), *, seed: int = 7,
                  max_batches: int = 8) -> dict[str, Any]:
    _integer("seed", seed, 0, (1 << 32) - 1)
    _integer("batch limit", max_batches, 1, 64)
    prelim = preliminary_factors(config)
    if prelim["factor"] is not None:
        return {**prelim, "batches": [], "seed": seed, "quantum_samples_used": 0}
    checked = check_quantum_sample(config)
    probabilities = np.asarray(checked["probabilities"], dtype=float)
    if probabilities.shape != (config.grid**config.dimension,) or abs(probabilities.sum() - 1) > 2e-10:
        raise ValueError("A complete checked fixed-model law is required")
    generator = np.random.default_rng(seed)
    batches = []
    factor = cofactor = None
    for _ in range(max_batches):
        samples = []
        for y in generator.choice(len(probabilities), size=config.sample_count, p=probabilities):
            samples.append(tuple((int(y) // config.grid**j) % config.grid for j in range(config.dimension)))
        recovery = recover_factor(config, samples)
        batches.append(recovery)
        if recovery["factor"] is not None:
            factor, cofactor = recovery["factor"], recovery["cofactor"]
            break
    return {"factor": factor, "cofactor": cofactor, "seed": seed,
            "classical_preprocessing":prelim,
            "batches": batches, "quantum_samples_used": len(batches) * config.sample_count,
            "all_samples_from": "actual checked full ideal primitive law",
            "hardware_shots_sampled": False, "paper_recovery_regime_admitted": batches[-1]["paper_recovery_regime_admitted"],
            "failure_is_retained": factor is None}


def resource_ledger(config: RegevConfig, *, max_batches: int = 8,
                    synthesis_total_allowance: float = 0.005,
                    physical_total_failure_budget: float = 0.005) -> dict[str, Any]:
    _integer("batch limit", max_batches, 1, 64)
    for x in (synthesis_total_allowance, physical_total_failure_budget):
        if not math.isfinite(x) or not 0 < x < 1:
            raise ValueError("Error/failure budgets must be finite and positive")
    trial = build_quantum_sample(config, measured=True, reset=True)
    source = primitive_source(trial)
    counts: dict[str, int] = {}
    for name, _, _ in source:
        counts[name] = counts.get(name, 0) + 1
    samples = max_batches * config.sample_count
    rotations = sum(counts.get(name, 0) for name in ("ry", "rz", "p", "cp"))
    lowered=lower_fixed_clifford_t(trial)
    lowered_counts={str(name):int(value) for name,value in lowered.count_ops().items()}
    return {"quantum_wires": trial.num_qubits, "classical_readout_bits": trial.num_clbits,
            "classical_preprocessing_record":preliminary_factors(config),
            "source_operations": len(source), "source_counts": counts,
            "full_trial_resets": counts.get("reset", 0), "full_trial_readouts": counts.get("measure", 0),
            "gaussian_tree_ry_nodes_before_lowering": config.dimension * (config.grid - 1),
            "raw_squared_prime_bit_lengths": [(b*b).bit_length() for b in config.prime_roots],
            "controlled_multiplier_calls": sum(pow(a, 1 << j, config.modulus) != 1 for a in config.reduced_bases for j in range(config.coordinate_bits)),
            "fixed_clifford_rotation_operations":len(lowered.data),
            "fixed_clifford_rotation_depth":lowered.depth(),
            "fixed_clifford_rotation_counts":lowered_counts,
            "fixed_t_count_per_sample":lowered_counts.get("t",0)+lowered_counts.get("tdg",0),
            "provisioned_batches": max_batches, "provisioned_quantum_samples": samples,
            "provisioned_source_operations": samples * len(source),
            "provisioned_arbitrary_rotations": samples * rotations,
            "synthesis_total_allowance": synthesis_total_allowance,
            "per_rotation_synthesis_allowance": synthesis_total_allowance / max(1, samples * rotations),
            "physical_total_failure_budget": physical_total_failure_budget,
            "per_sample_physical_failure_budget": physical_total_failure_budget / samples,
            "clifford_t_sequences_generated": False, "physical_estimate_available": False,
            "scaling": {"parameters": "n integer bits, d coordinates, ell grid bits, R Gaussian radius, m=d+4, batchesB",
                        "quantum_width": "d*ell + 3*n + 4",
                        "gaussian_loading": "O(d*2^ell*ell^2) explicit controlled-rotation work, O(2^ell) classical memory",
                        "modular_oracle": "d*ell standard controlled multiplications; O(d*ell*n^2) source ripple operations up to implementation-dependent constants",
                        "fourier": "O(d*ell^2) gates",
                        "total_quantum_work": "B*(d+4) times the complete measured sample circuit",
                        "classical_constants": "d gcd screens and d*ell pow calls; straightforward repeated calls cost O(d*ell^2*M(n)) modular bit work",
                        "classical_lattice": "LLL on d+m dimensions with bounded exact-rational arithmetic; measured counters per batch",
                        "published_faster_arithmetic_reproduced": False},
            "included": ["explicit Gaussian loading", "classical small-prime gcd/power constants", "modular compute-swap-uncompute", "positive QFT", "all workspace reset and terminal readout", "all provisioned failed batches", "actual LLL and modular/gcd certificate"],
            "excluded": ["Clifford+T synthesis execution/certificate", "surface-code factories/routing/controller/readout timing and physical fault model", "offline compiler wall time from quantum runtime"],
            "bounds": {"source_qubits": MAX_SOURCE_QUBITS, "primitive_operations": MAX_SOURCE_PRIMITIVES,
                       "sparse_states": MAX_SPARSE_STATES, "gate_state_applications": MAX_GATE_STATE_WORK,
                       "reference_grid_points": MAX_REFERENCE_POINTS,
                       "lowered_operations":MAX_LOWERED_OPERATIONS,
                       "lll_arithmetic_work_units":MAX_LLL_ARITHMETIC_WORK,
                       "lll_rational_bits":MAX_RATIONAL_BITS},
            "no_end_to_end_advantage_claim": True}
