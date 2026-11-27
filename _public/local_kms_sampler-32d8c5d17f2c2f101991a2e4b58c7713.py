"""Original local heat-bath KMS channel for a fixed commuting Ising family.

H = (sum_i Z_i + sum_i Z_i Z_(i+1))/4, beta = 2 log(2).
Every update resets one chosen system spin and prepares its conditional
thermal mixture using a neighbor-controlled RY on a reusable environment,
CX(environment,spin), and environment discard/reset. No dense gate is used.

Random scan is an averaged KMS-symmetric channel; a recorded schedule is
conditional. This is not a reproduction of Fourier-filter or truncated-KMS
simulators, and not an efficient general noncommuting Gibbs algorithm.
All accuracy bounds here concern the exact ideal conditional probabilities.
Numerical gates are separately checked; synthesis and physical faults are
excluded. Source and density-reference limits are intentionally different.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from fractions import Fraction
import math
import random

import numpy as np
from qiskit import QuantumCircuit
from qiskit.quantum_info import DensityMatrix, partial_trace

MAX_SYSTEM = 12
MAX_ROUNDS = 4096
MAX_INSTRUCTIONS = 100_000
MAX_DENSE_SYSTEM = 3
MAX_DENSE_ROUNDS = 256
MAX_REPETITIONS = 1_000_000
PRIMITIVES = frozenset({"ry", "cx", "reset", "measure"})
METHOD_ID = "local-commuting-ising-heat-bath-kms-v1"


def _integer(value: object, name: str, lo: int, hi: int) -> int:
    if type(value) is not int or not lo <= value <= hi:
        raise ValueError(f"{name} must be a plain integer in [{lo},{hi}]")
    return value


@dataclass(frozen=True)
class Case:
    n: int
    rounds: int
    seed: int = 20261118

    def __post_init__(self) -> None:
        _integer(self.n, "n", 1, MAX_SYSTEM)
        _integer(self.rounds, "rounds", 0, MAX_ROUNDS)
        _integer(self.seed, "seed", 0, 2**64 - 1)
        # Worst interior update: three resets, four RY and five CX.
        if self.n + 1 + 12 * self.rounds + self.n > MAX_INSTRUCTIONS:
            raise ValueError("complete source exceeds 100000 primitive bound")


def neighbors(n: int, site: int) -> tuple[int, ...]:
    _integer(n, "n", 1, MAX_SYSTEM)
    _integer(site, "site", 0, n - 1)
    return tuple(j for j in (site - 1, site + 1) if 0 <= j < n)


def conditional_probability(n: int, site: int, neighbor_bits: int) -> Fraction:
    """Exact p(spin=1|neighbors): 2^e/(1+2^e), e=1+sum Z_neighbor."""
    adjacent = neighbors(n, site)
    _integer(neighbor_bits, "neighbor_bits", 0, 2**len(adjacent) - 1)
    exponent = 1 + sum(1 - 2 * ((neighbor_bits >> j) & 1)
                       for j in range(len(adjacent)))
    odds = Fraction(2**exponent) if exponent >= 0 else Fraction(1, 2**(-exponent))
    return odds / (1 + odds)


def append_ry_multiplexor(circuit: QuantumCircuit, controls: tuple[int, ...],
                          target: int, angles: tuple[float, ...]) -> None:
    """Explicit cyclic Gray/Walsh RY/CX construction, at most two controls."""
    if len(controls) > 2 or len(angles) != 2**len(controls):
        raise ValueError("multiplexor has at most two controls and a complete table")
    if len(set((*controls, target))) != len(controls) + 1:
        raise ValueError("distinct controls and target required")
    if not all(math.isfinite(a) for a in angles):
        raise ValueError("finite angles required")
    size = len(angles)
    if not controls:
        circuit.ry(angles[0], target)
        return
    gray = tuple(j ^ (j >> 1) for j in range(size))
    for j, word in enumerate(gray):
        angle = sum((-1 if (b & word).bit_count() % 2 else 1) * value
                    for b, value in enumerate(angles)) / size
        circuit.ry(angle, target)
        changed = word ^ gray[(j + 1) % size]
        circuit.cx(controls[changed.bit_length() - 1], target)


def build_local_update(n: int, site: int) -> QuantumCircuit:
    """One explicit channel update; environment wire n is reset/discarded."""
    adjacent = neighbors(n, site)
    circuit = QuantumCircuit(n + 1, name=f"heat_bath_{site}")
    circuit.reset(n)
    circuit.reset(site)
    angles = tuple(2 * math.asin(math.sqrt(float(conditional_probability(n, site, b))))
                   for b in range(2**len(adjacent)))
    append_ry_multiplexor(circuit, adjacent, n, angles)
    circuit.cx(n, site)
    circuit.reset(n)
    return circuit


def make_schedule(case: Case) -> tuple[int, ...]:
    """One recorded conditional schedule; fresh trials require fresh draws."""
    if type(case) is not Case:
        raise ValueError("Case required")
    rng = random.Random(case.seed)
    return tuple(rng.randrange(case.n) for _ in range(case.rounds))


def build_preparation(case: Case, *, schedule: tuple[int, ...] | None = None,
                      measure: bool = True) -> QuantumCircuit:
    if type(case) is not Case or type(measure) is not bool:
        raise ValueError("Case and boolean measure required")
    sites = make_schedule(case) if schedule is None else schedule
    if type(sites) is not tuple or len(sites) != case.rounds:
        raise ValueError("schedule must be a complete tuple")
    for site in sites:
        _integer(site, "schedule site", 0, case.n - 1)
    circuit = QuantumCircuit(case.n + 1, case.n if measure else 0,
                             name="local_heat_bath_preparation")
    circuit.reset(range(case.n + 1))
    for site in sites:
        circuit.compose(build_local_update(case.n, site), inplace=True)
    if measure:
        circuit.measure(range(case.n), range(case.n))
    if set(circuit.count_ops()) - PRIMITIVES or len(circuit.data) > MAX_INSTRUCTIONS:
        raise ValueError("source primitive closure/bound failed")
    circuit.metadata = {"method": METHOD_ID, "n_system": case.n,
                        "rounds": case.rounds, "schedule": list(sites),
                        "schedule_kind": "conditional recorded random-scan choices",
                        "environment": "reset/discard; no herald or postselection",
                        "input": "all-zero system from explicit reset",
                        "output": "system Z bits" if measure else "retained system density"}
    return circuit


def energy(n: int, state: int) -> Fraction:
    """Independent enumerated Hamiltonian energy, q0 is least-significant."""
    _integer(n, "dense n", 1, MAX_DENSE_SYSTEM)
    _integer(state, "basis state", 0, 2**n - 1)
    z = tuple(1 - 2 * ((state >> j) & 1) for j in range(n))
    return Fraction(sum(z) + sum(z[j] * z[j + 1] for j in range(n - 1)), 4)


def exact_gibbs(n: int) -> tuple[Fraction, ...]:
    """Normalized exact weights relative to E(0); no floating exponential."""
    _integer(n, "dense n", 1, MAX_DENSE_SYSTEM)
    shift = energy(n, 0)
    weights = []
    for state in range(2**n):
        exponent = -2 * (energy(n, state) - shift)
        if exponent.denominator != 1:
            raise AssertionError("fixed Ising energy differences must have half-unit spacing")
        power = exponent.numerator
        weights.append(Fraction(2**power) if power >= 0 else Fraction(1, 2**(-power)))
    total = sum(weights)
    return tuple(value / total for value in weights)


def exact_site_transition(n: int, site: int) -> tuple[tuple[Fraction, ...], ...]:
    """Reference columns from full Gibbs weights, independent of angle tables."""
    weights = exact_gibbs(n)
    _integer(site, "site", 0, n - 1)
    size = len(weights)
    result = [[Fraction(0) for _ in range(size)] for _ in range(size)]
    for x in range(size):
        pair = (x & ~(1 << site), x | (1 << site))
        denominator = weights[pair[0]] + weights[pair[1]]
        for y in pair:
            result[y][x] = weights[y] / denominator
    return tuple(tuple(row) for row in result)


def exact_averaged_probabilities(n: int, rounds: int) -> tuple[Fraction, ...]:
    _integer(n, "dense n", 1, MAX_DENSE_SYSTEM)
    _integer(rounds, "dense rounds", 0, MAX_DENSE_ROUNDS)
    transitions = tuple(exact_site_transition(n, site) for site in range(n))
    state = (Fraction(1),) + (Fraction(0),) * (2**n - 1)
    for _ in range(rounds):
        state = tuple(sum(transitions[i][y][x] * state[x]
                          for i in range(n) for x in range(2**n)) / n
                      for y in range(2**n))
    return state


def exact_conditional_probabilities(case: Case, sites: tuple[int, ...]) -> tuple[Fraction, ...]:
    _integer(case.n, "dense n", 1, MAX_DENSE_SYSTEM)
    _integer(case.rounds, "dense rounds", 0, MAX_DENSE_ROUNDS)
    if len(sites) != case.rounds:
        raise ValueError("complete schedule required")
    state = (Fraction(1),) + (Fraction(0),) * (2**case.n - 1)
    for site in sites:
        transition = exact_site_transition(case.n, site)
        state = tuple(sum(transition[y][x] * state[x] for x in range(2**case.n))
                      for y in range(2**case.n))
    return state


def reference_kraus(n: int, site: int) -> tuple[np.ndarray, ...]:
    """Four independent Kraus blocks, retaining coherent neighbor controls."""
    weights = exact_gibbs(n)
    operators = []
    for b in (0, 1):
        for a in (0, 1):
            operator = np.zeros((2**n, 2**n), complex)
            for x in range(2**n):
                if (x >> site) & 1 != a:
                    continue
                y = (x & ~(1 << site)) | (b << site)
                pair = (x & ~(1 << site), x | (1 << site))
                probability = weights[y] / (weights[pair[0]] + weights[pair[1]])
                operator[y, x] = math.sqrt(float(probability))
            operators.append(operator)
    return tuple(operators)


def sdk_local_channel(n: int, site: int, rho: np.ndarray) -> np.ndarray:
    _integer(n, "density n", 1, MAX_DENSE_SYSTEM)
    if np.shape(rho) != (2**n, 2**n):
        raise ValueError("density/matrix-unit dimensions differ from declared n")
    env_zero = np.array([[1, 0], [0, 0]], complex)
    joint = DensityMatrix(np.kron(env_zero, rho)).evolve(build_local_update(n, site))
    return partial_trace(joint, [n]).data


def sdk_preparation(case: Case, sites: tuple[int, ...]) -> np.ndarray:
    _integer(case.n, "density n", 1, MAX_DENSE_SYSTEM)
    _integer(case.rounds, "density rounds", 0, MAX_DENSE_ROUNDS)
    # External all-ones input makes every initial reset a tested operation.
    initial = np.zeros((2**(case.n + 1),) * 2, complex)
    initial[-1, -1] = 1
    joint = DensityMatrix(initial).evolve(build_preparation(case, schedule=sites, measure=False))
    return partial_trace(joint, [case.n]).data


def mixing_bound(n: int, rounds: int) -> Fraction:
    """Ideal Pauli-mean bias <= 2 n q^K by maximal-coupling contraction.

    tanh(beta*J)=1/3 exactly. Maximum neighbor degree is 0/1/2 for n=1/2/>2.
    This known-basis-input contract has no numeric-angle/synthesis allowance.
    """
    _integer(n, "n", 1, MAX_SYSTEM)
    _integer(rounds, "rounds", 0, MAX_ROUNDS)
    degree = min(2, n - 1)
    q = 1 - (1 - Fraction(degree, 3)) / n
    return min(Fraction(2), 2 * n * q**rounds)


def choose_rounds(n: int, algorithm_bias: Fraction = Fraction(1, 40)) -> int:
    _integer(n, "n", 1, MAX_SYSTEM)
    if type(algorithm_bias) is not Fraction or not 0 < algorithm_bias < 1:
        raise ValueError("algorithm bias must be an exact Fraction in (0,1)")
    for rounds in range(1, MAX_ROUNDS + 1):
        if mixing_bound(n, rounds) <= algorithm_bias:
            Case(n, rounds)
            return rounds
    raise ValueError("no bounded round count meets the ideal bias allowance")


def observable_values(n: int) -> tuple[int, ...]:
    _integer(n, "dense n", 1, MAX_DENSE_SYSTEM)
    mask = 1 if n == 1 else 3
    return tuple(-1 if (state & mask).bit_count() % 2 else 1 for state in range(2**n))


def fraction_record(value: Fraction) -> dict:
    return {"numerator_hex": hex(value.numerator), "denominator_hex": hex(value.denominator),
            "display": float(value)}


def resource_record(case: Case, circuit: QuantumCircuit, *, epsilon_stat: float = 0.025,
                    sampling_failure: float = 0.05) -> dict:
    """Account only a matching complete build_preparation output."""
    if type(case) is not Case or not isinstance(circuit, QuantumCircuit):
        raise ValueError("Case and matching QuantumCircuit required")
    metadata = circuit.metadata or {}
    if (circuit.num_qubits != case.n + 1 or circuit.num_clbits != case.n
            or metadata.get("method") != METHOD_ID or metadata.get("n_system") != case.n
            or metadata.get("rounds") != case.rounds or metadata.get("output") != "system Z bits"):
        raise ValueError("resource circuit must be this case's complete measured preparation")
    sites = metadata.get("schedule")
    if type(sites) is not list or len(sites) != case.rounds:
        raise ValueError("complete schedule metadata required")
    for site in sites:
        _integer(site, "resource schedule site", 0, case.n - 1)
    if not 0 < epsilon_stat < 1 or not 0 < sampling_failure < 1:
        raise ValueError("strictly positive bounded sampling allowances required")
    counts = dict(Counter(item.operation.name for item in circuit.data))
    if set(counts) - PRIMITIVES:
        raise ValueError("no opaque operations are allowed")
    if counts.get("reset") != case.n + 1 + 3 * case.rounds or counts.get("measure") != case.n:
        raise ValueError("complete reset/readout accounting does not match the case")
    repetitions = math.ceil(2 * math.log(2 / sampling_failure) / epsilon_stat**2)
    _integer(repetitions, "repetitions", 1, MAX_REPETITIONS)
    upper_per_trial = case.n + 1 + 12 * case.rounds + case.n
    return {
        "kind": "complete logical source workload; conditional ideal future sampling",
        "logical_qubits": case.n + 1, "output_bits": case.n,
        "source_counts_one_recorded_schedule": counts,
        "source_instructions_one_recorded_schedule": len(circuit.data),
        "source_dependency_depth": circuit.depth(),
        "initial_resets": case.n + 1, "update_resets": 3 * case.rounds,
        "system_readouts": case.n,
        "sampling": {"performed": False, "single_observable": "Z0" if case.n == 1 else "Z0 Z1",
                     "epsilon_stat": epsilon_stat, "failure_allowance": sampling_failure,
                     "iid_complete_preparations": repetitions,
                     "site_draws_per_preparation": case.rounds,
                     "fresh_trials_require_fresh_schedule": True,
                     "worst_case_complete_source_instructions": repetitions * upper_per_trial},
        "ideal_algorithm_bias_bound": fraction_record(mixing_bound(case.n, case.rounds)),
        "actual_rotation_synthesis": False, "physical_resource_estimate": None,
        "excluded": ["numeric angle realization certificate", "Clifford+T synthesis and T counts",
                     "initialization/reset/readout faults and timing", "routing and idle exposure",
                     "controller/random-bit generation latency", "magic-state factories/code distances",
                     "classical coefficient construction and reporting wall time", "hardware confidence"],
        "postselection": "none; every system outcome contributes; environment is reset/discarded",
    }


def validate_case(case: Case) -> dict:
    """Bounded SDK checks against separately enumerated rational/Kraus answers."""
    _integer(case.n, "validation n", 1, MAX_DENSE_SYSTEM)
    _integer(case.rounds, "validation rounds", 0, MAX_DENSE_ROUNDS)
    size = 2**case.n
    gibbs_exact = exact_gibbs(case.n)
    gibbs = np.diag([float(x) for x in gibbs_exact]).astype(complex)
    max_entry = max_kms = max_stationarity = max_completeness = 0.0
    for site in range(case.n):
        kraus = reference_kraus(case.n, site)
        max_completeness = max(max_completeness, float(np.max(np.abs(
            sum(k.conj().T @ k for k in kraus) - np.eye(size)))))
        actual_columns = []
        for col in range(size * size):
            unit = np.zeros((size, size), complex)
            unit[col % size, col // size] = 1
            actual = sdk_local_channel(case.n, site, unit)
            reference = sum(k @ unit @ k.conj().T for k in kraus)
            max_entry = max(max_entry, float(np.max(np.abs(actual - reference))))
            actual_columns.append(actual.reshape(-1, order="F"))
        superop = np.column_stack(actual_columns)
        # Heisenberg adjoint self-adjointness in the full KMS inner product.
        metric = np.diag(np.sqrt(np.outer(np.diag(gibbs).real,
                                        np.diag(gibbs).real)).reshape(-1, order="F"))
        max_kms = max(max_kms, float(np.max(np.abs(metric @ superop.conj().T - superop @ metric))))
        max_stationarity = max(max_stationarity, float(np.max(np.abs(sdk_local_channel(case.n, site, gibbs) - gibbs))))
    sites = make_schedule(case)
    actual_density = sdk_preparation(case, sites)
    conditional_exact = exact_conditional_probabilities(case, sites)
    conditional_density = np.diag([float(x) for x in conditional_exact])
    preparation_error = float(np.max(np.abs(actual_density - conditional_density)))
    averaged = exact_averaged_probabilities(case.n, case.rounds)
    values = observable_values(case.n)
    averaged_mean = sum(p * v for p, v in zip(averaged, values))
    target_mean = sum(p * v for p, v in zip(gibbs_exact, values))
    actual_bias = abs(averaged_mean - target_mean)
    bound = mixing_bound(case.n, case.rounds)
    if actual_bias > bound or max(max_entry, max_kms, max_stationarity, max_completeness, preparation_error) > 1e-11:
        raise AssertionError("fixed finite channel/reference/KMS/contraction guard failed")
    return {"n_system": case.n, "rounds": case.rounds, "schedule": list(sites),
            "source_schedule_is_conditional_not_averaged": True,
            "maximum_all_matrix_units_entry_error": max_entry,
            "maximum_full_quantum_kms_metric_error": max_kms,
            "maximum_gibbs_stationarity_error": max_stationarity,
            "maximum_kraus_completeness_error": max_completeness,
            "actual_complete_density_reference_error": preparation_error,
            "gibbs_probabilities": [fraction_record(x) for x in gibbs_exact],
            "conditional_probabilities": [fraction_record(x) for x in conditional_exact],
            "averaged_probabilities": [fraction_record(x) for x in averaged],
            "averaged_mean": fraction_record(averaged_mean), "gibbs_mean": fraction_record(target_mean),
            "averaged_mean_bias": fraction_record(actual_bias),
            "ideal_mean_bias_bound": fraction_record(bound),
            "classical_reference": "full energy enumeration, exact Gibbs weights, four Kraus outcomes and rational transitions",
            "numerical_guard": 1e-11, "numeric_angle_certificate": False,
            "sampling_performed": False, "synthesis_performed": False,
            "physical_estimate_performed": False, "general_noncommuting_sampler": False}
