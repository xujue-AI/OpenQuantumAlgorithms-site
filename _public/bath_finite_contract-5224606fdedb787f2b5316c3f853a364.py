"""Exact tuned full-XX collisions with a finite-bit thermal input law.

This is a new constant-pulse specialization, not the historical Gaussian bath.
The compiler emits only explicit Clifford gates.  Exact rational Taylor bounds
enclose the classical Boltzmann probability; numerical SDK checks are separate.
Generators support independent spins, not interacting-chain thermalization.
"""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
import math
import random
from itertools import islice
from typing import Iterable

from qiskit import QuantumCircuit

MAX_SYSTEMS = 64
MAX_BITS = 64
MAX_TERMS = 96
MAX_INSTRUCTIONS = 4096
MAX_REFERENCE_SYSTEMS = 3


def _integer(name: str, value: int, lower: int, upper: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or not lower <= value <= upper:
        raise ValueError(f"{name} must be an integer in [{lower},{upper}]")
    return value


def _fraction(value: Fraction | str | int) -> Fraction:
    if isinstance(value, bool) or isinstance(value, float):
        raise ValueError("Use an exact integer, Fraction or decimal string")
    result = Fraction(value)
    if abs(result.numerator).bit_length() > 64 or result.denominator.bit_length() > 64:
        raise ValueError("Exact input representation exceeds its 64-bit cap")
    return result


def exp_interval(x: Fraction | str | int, terms: int = 64) -> tuple[Fraction, Fraction]:
    """Enclose exp(x), x in [0,8], by positive Taylor terms and a geometric tail.

    The next term is t_(N+1); every later term ratio is at most x/(N+2).
    Consequently sum_(k>N) t_k <= t_(N+1)/(1-x/(N+2)).
    All arithmetic here is exact rational arithmetic, not decimal rounding.
    """
    x = _fraction(x)
    terms = _integer("terms", terms, 16, MAX_TERMS)
    if not 0 <= x <= 8:
        raise ValueError("The exp interval domain is [0,8]")
    term = Fraction(1)
    partial = term
    for k in range(1, terms + 1):
        term *= x / k
        partial += term
    next_term = term * x / (terms + 1)
    ratio = x / (terms + 2)
    return partial, partial + next_term / (1 - ratio)


@dataclass(frozen=True)
class BathLaw:
    beta: Fraction
    bits: int
    threshold: int
    probability_lower: Fraction
    probability_upper: Fraction
    ground: bool = False

    def __post_init__(self) -> None:
        if not isinstance(self.beta, Fraction) or not 0 <= self.beta <= 8:
            raise ValueError("BathLaw requires an exact beta in [0,8]")
        _integer("bits", self.bits, 1, MAX_BITS)
        _integer("threshold", self.threshold, 0, 1 << self.bits)
        if not isinstance(self.ground, bool):
            raise ValueError("ground must be boolean")
        lo, hi = self.probability_lower, self.probability_upper
        if not isinstance(lo, Fraction) or not isinstance(hi, Fraction) or not 0 <= lo <= hi <= 1:
            raise ValueError("Exact ordered probability endpoints are required")
        if self.ground:
            if self.threshold != 0 or lo != 0 or hi != 0:
                raise ValueError("Ground law must be exactly zero")
        else:
            e_lo, e_hi = exp_interval(self.beta)
            if lo > 1 / (1 + e_hi) or hi < 1 / (1 + e_lo):
                raise ValueError("Probability endpoints do not enclose the thermal law")

    @property
    def probability(self) -> Fraction:
        return Fraction(self.threshold, 1 << self.bits)

    @property
    def z_bias_upper(self) -> Fraction:
        q = self.probability
        return 2 * max(abs(q - self.probability_lower), abs(q - self.probability_upper))


def bath_law(beta: Fraction | str | int = "1", bits: int = 20, *, ground: bool = False) -> BathLaw:
    beta = _fraction(beta)
    bits = _integer("bits", bits, 1, MAX_BITS)
    if not 0 <= beta <= 8:
        raise ValueError("beta must be in [0,8]")
    if not isinstance(ground, bool):
        raise ValueError("ground must be boolean")
    if ground:
        return BathLaw(beta, bits, 0, Fraction(0), Fraction(0), True)
    e_lower, e_upper = exp_interval(beta)
    p_lower, p_upper = 1 / (1 + e_upper), 1 / (1 + e_lower)
    threshold = (p_lower.numerator * (1 << bits)) // p_lower.denominator
    return BathLaw(beta, bits, threshold, p_lower, p_upper)


def sample_schedule(n_systems: int, law: BathLaw, seed: int) -> tuple[int, ...]:
    """One recorded schedule; not an observed population of independent trials."""
    n_systems = _integer("n_systems", n_systems, 1, MAX_SYSTEMS)
    if not isinstance(law, BathLaw):
        raise ValueError("A validated BathLaw is required")
    _integer("seed", seed, 0, (1 << 63) - 1)
    rng = random.Random(seed)
    if law.ground:
        return (0,) * n_systems
    return tuple(int(rng.getrandbits(law.bits) < law.threshold) for _ in range(n_systems))


def append_collision(circuit: QuantumCircuit, system: int, bath: int) -> None:
    """Emit U=-X_S iSWAP X_S with its full phase, using 14 Clifford gates.

    HS=Z_S/2, HE=-Z_E/2, g=1/sqrt(3), duration=pi*sqrt(3)/2.
    iSWAP = SWAP (S tensor S) CZ.  The final X,Z,X,Z word is -I;
    no unexported circuit-global-phase field is needed.
    """
    if system == bath or min(system, bath) < 0 or max(system, bath) >= circuit.num_qubits:
        raise ValueError("Distinct valid system and bath wires are required")
    circuit.x(system)
    circuit.h(bath)
    circuit.cx(system, bath)
    circuit.h(bath)
    circuit.s(system)
    circuit.s(bath)
    circuit.cx(system, bath)
    circuit.cx(bath, system)
    circuit.cx(system, bath)
    circuit.x(system)
    circuit.x(system)
    circuit.z(system)
    circuit.x(system)
    circuit.z(system)


def collision_circuit() -> QuantumCircuit:
    circuit = QuantumCircuit(2, name="tuned_full_xx_collision")
    append_collision(circuit, 0, 1)
    return circuit


def build_preparation(n_systems: int, bath_bits: Iterable[int], *, measure: bool = True) -> QuantumCircuit:
    n_systems = _integer("n_systems", n_systems, 1, MAX_SYSTEMS)
    choices = tuple(islice(bath_bits, n_systems + 1))
    if len(choices) != n_systems or any(type(bit) is not int or bit not in (0, 1) for bit in choices):
        raise ValueError("Exactly one integer bath bit is required for each system")
    if not isinstance(measure, bool):
        raise ValueError("measure must be boolean")
    circuit = QuantumCircuit(n_systems + 1, n_systems if measure else 0, name="tuned_bath_preparation")
    circuit.reset(range(n_systems + 1))
    for site, bit in enumerate(choices):
        if bit:
            circuit.x(n_systems)
        append_collision(circuit, site, n_systems)
        circuit.reset(n_systems)
    if measure:
        circuit.measure(range(n_systems), range(n_systems))
    if len(circuit.data) > MAX_INSTRUCTIONS:
        raise ValueError("Primitive instruction cap exceeded")
    return circuit


def exact_resource_counts(n_systems: int, choices: Iterable[int]) -> dict[str, int]:
    n_systems = _integer("n_systems", n_systems, 1, MAX_SYSTEMS)
    choices = tuple(islice(choices, n_systems + 1))
    if len(choices) != n_systems or any(type(bit) is not int or bit not in (0, 1) for bit in choices):
        raise ValueError("Invalid bath choices")
    x_extra = sum(choices)
    return {"x": 4 * n_systems + x_extra, "z": 2 * n_systems,
            "h": 2 * n_systems, "s": 2 * n_systems, "cx": 4 * n_systems,
            "reset": 2 * n_systems + 1, "measure": n_systems,
            "total": 17 * n_systems + 1 + x_extra,
            "logical_qubits": n_systems + 1, "output_bits": n_systems,
            "arbitrary_rotations": 0, "t_states": 0}


def observable_budget(law: BathLaw, *, sampling_error: Fraction | str = "0.03",
                      failure: Fraction | str = "0.05", total_error: Fraction | str = "0.05",
                      n_systems: int = 1) -> dict[str, object]:
    """One fixed individual-site Z mean; sampling is a future ideal-iid contract.

    Exact exp bounds certify the Hoeffding integer choice.  They do not certify
    Python's seeded PRNG as an independent population or any physical faults.
    """
    n_systems = _integer("n_systems", n_systems, 1, MAX_SYSTEMS)
    if not isinstance(law, BathLaw):
        raise ValueError("A validated BathLaw is required")
    eps, delta, target = _fraction(sampling_error), _fraction(failure), _fraction(total_error)
    if not 0 < eps <= 1 or not Fraction(1, 100) <= delta < 1 or not 0 < target <= 2:
        raise ValueError("Invalid bounded observable budget")
    if law.z_bias_upper + eps > target:
        raise ValueError("Finite bath-law bias and sampling allocation exceed total error")
    n = max(1, math.ceil(2 * math.log(2 / float(delta)) / float(eps * eps)))
    if n > 1_000_000:
        raise ValueError("Projected preparations exceed 1,000,000")
    for _ in range(16):
        exponent = n * eps * eps / 2
        if exponent > 8:
            raise ValueError("Exact sampling exponent exceeds interval domain")
        e_lower, _ = exp_interval(exponent)
        bound = 2 / e_lower
        if bound <= delta:
            break
        n += 1
        if n > 1_000_000:
            raise ValueError("Projected preparations exceed 1,000,000")
    else:
        raise ValueError("Bounded integer sampling allocation failed")
    return {"preparations": n, "sampling_error": eps, "failure_upper": bound,
            "failure_allowance": delta, "finite_z_bias_upper": law.z_bias_upper,
            "total_z_error_upper": law.z_bias_upper + eps, "total_error_allowance": target,
            "source_instructions_lower": n * (17 * n_systems + 1),
            "source_instructions_upper": n * (18 * n_systems + 1),
            "resets": n * (2 * n_systems + 1), "readouts": n * n_systems,
            "uniform_integer_draws": 0 if law.ground else n * n_systems,
            "success_probability": Fraction(1), "synthesis_bias": Fraction(0),
            "sampling_executed": False, "physical_confidence_certified": False}


def fraction_record(value: Fraction) -> dict[str, str]:
    return {"numerator": str(value.numerator), "denominator": str(value.denominator)}
