# SPDX-License-Identifier: MIT
"""Original stochastic real-QSP filters with complete trial accounting.

The ensemble is Eq.37--39 of Martyn and Rall (2025),
doi:10.1038/s41534-025-01003-2. Tail polynomials are sampled classically;
their success maps, rather than individually normalized output states, are
mixed. This module reuses our real-phase fitter and exact signed-Pauli access.
It does not reuse the authors' code (available by request), implement a generic
complex-function compiler, or claim a physical advantage from mean degree.
"""
from __future__ import annotations

from bisect import bisect_right
from collections import Counter
from dataclasses import dataclass
from fractions import Fraction
from functools import reduce
import math
import random
from typing import Sequence

import numpy as np
from qiskit import QuantumCircuit, transpile
from qiskit.quantum_info import Operator, Statevector

if __package__:
    from . import qsp, qsp_certificate as qc, qsp_phase_generation as phase_fit
    from . import lcu
else:
    import qsp
    import qsp_certificate as qc
    import qsp_phase_generation as phase_fit
    import lcu

MAX_DEGREE = 32
MAX_SYSTEM_QUBITS = 32
MAX_TERMS = 8
MAX_SOURCE_OPERATIONS = 200_000
MAX_DENSE_QUBITS = 6
MAX_DENSE_OPERATIONS = 5_000
MAX_SAMPLE_COUNT = 4096
MAX_SELECTOR_REDRAWS = 32
MAX_FRACTION_BITS = 256
ROTATION_BASIS = ("h", "x", "z", "s", "sdg", "t", "tdg", "rx", "ry", "rz", "cx")


def _integer(value, name, minimum, maximum):
    if isinstance(value, bool) or not isinstance(value, int) or not minimum <= value <= maximum:
        raise ValueError(f"{name} must be an integer in {minimum}..{maximum}")
    return value


def _fraction(value) -> Fraction:
    if isinstance(value, bool) or not isinstance(value, (int, float, str, Fraction)):
        raise ValueError("coefficients must be finite bounded rational or binary64 values")
    if isinstance(value, str) and len(value) > 160:
        raise ValueError("coefficient text exceeds its bound")
    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError("nonfinite coefficient")
    try:
        value = Fraction(value)
    except (ValueError, ZeroDivisionError, OverflowError) as exc:
        raise ValueError("invalid rational coefficient") from exc
    if max(abs(value.numerator).bit_length(), value.denominator.bit_length()) > MAX_FRACTION_BITS:
        raise ValueError("coefficient exceeds the rational bit bound")
    return value


def _upper(value: Fraction) -> float:
    result = float(value)
    return math.nextafter(result, math.inf) if Fraction.from_float(result) < value else result


@dataclass(frozen=True)
class PolynomialMember:
    tail_index: int
    probability: Fraction
    coefficients: tuple[Fraction, ...]

    @property
    def degree(self):
        return len(self.coefficients) - 1


@dataclass(frozen=True)
class PolynomialEnsemble:
    coefficients: tuple[Fraction, ...]
    cutoff: int
    members: tuple[PolynomialMember, ...]

    @property
    def degree(self):
        return len(self.coefficients) - 1

    @property
    def expected_degree(self):
        return sum((m.probability * m.degree for m in self.members), Fraction())

    def as_record(self):
        return {
            "degree": self.degree, "cutoff": self.cutoff,
            "coefficients_exact": [str(x) for x in self.coefficients],
            "expected_degree_exact": str(self.expected_degree),
            "expected_degree": float(self.expected_degree),
            "members": [{"tail_index": m.tail_index, "degree": m.degree,
                         "probability_exact": str(m.probability),
                         "coefficients_exact": [str(x) for x in m.coefficients]}
                        for m in self.members],
            "ensemble_semantics": "sum p_j P_j(A) rho P_j(A)^dagger; no branch normalization before mixing",
        }


def polynomial_ensemble(coefficients: Sequence, cutoff: int) -> PolynomialEnsemble:
    """Finite Eq.37--39 construction; all coefficient/probability algebra is exact."""
    if not isinstance(coefficients, Sequence) or not 2 <= len(coefficients) <= MAX_DEGREE + 1:
        raise ValueError("supply a bounded nonconstant Chebyshev polynomial")
    values = tuple(_fraction(x) for x in coefficients)
    d = len(values) - 1
    cutoff = _integer(cutoff, "cutoff", 0, d - 1)
    if not values[-1] or cutoff % 2 != d % 2:
        raise ValueError("cutoff must retain the nonzero requested degree's parity")
    if any(values[k] for k in range(d + 1) if k % 2 != d % 2):
        raise ValueError("real-QSP ensemble requires definite polynomial parity")
    tail = sum((abs(x) for x in values[cutoff + 1:]), Fraction())
    if not tail:
        raise ValueError("stochastic ensemble has no nonzero tail")
    members = []
    for k in range(cutoff + 1, d + 1):
        if not values[k]:
            continue
        probability = abs(values[k]) / tail
        c = list(values[:cutoff + 1]) + [Fraction()] * (k - cutoff)
        c[k] = values[k] / probability
        if sum(map(abs, c), Fraction()) > Fraction(1, 2):
            raise ValueError("each member must have coefficient-l1 norm at most one half")
        members.append(PolynomialMember(k, probability, tuple(c)))
    return PolynomialEnsemble(values, cutoff, tuple(members))


def geometric_coefficients(degree: int = 12, *, strength=Fraction(1, 4), ratio=Fraction(1, 2)):
    """Even analytic family c_(2j)=strength*ratio**j; no phase table is frozen."""
    degree = _integer(degree, "degree", 2, MAX_DEGREE)
    if degree % 2:
        raise ValueError("geometric family has even degree")
    a, r = _fraction(strength), _fraction(ratio)
    if not 0 < r < 1 or not 0 < a <= (1 - r) / 2:
        raise ValueError("geometric family must be contractive with l1 bound <=1/2")
    return tuple(a * r ** (k // 2) if k % 2 == 0 else Fraction() for k in range(degree + 1))


def geometric_contract(plan: PolynomialEnsemble, *, strength=Fraction(1, 4), ratio=Fraction(1, 2)):
    """Exact finite tail/mixing bound, conditioned on the declared analytic family."""
    a, r = _fraction(strength), _fraction(ratio)
    if plan.coefficients != geometric_coefficients(plan.degree, strength=a, ratio=r):
        raise ValueError("plan coefficients do not match the claimed geometric target")
    epsilon = a * r ** (plan.degree // 2 + 1) / (1 - r)
    low_tail = a * r ** (plan.cutoff // 2 + 1) / (1 - r)
    finite_tail = low_tail - epsilon
    member_error = low_tail + finite_tail
    norm = a / (1 - r)
    stochastic = member_error ** 2 + 2 * norm * epsilon
    deterministic = 2 * norm * epsilon + epsilon ** 2
    return {
        "target": "a*((1+r)-2*r*x^2)/((1+r)^2-4*r*x^2) on [-1,1]",
        "strength_exact": str(a), "ratio_exact": str(r),
        "infinite_tail_exact": str(epsilon), "member_error_upper_exact": str(member_error),
        "target_norm_upper_exact": str(norm),
        "stochastic_cp_error_upper_exact": str(stochastic),
        "stochastic_cp_error_upper": _upper(stochastic),
        "deterministic_cp_error_upper_exact": str(deterministic),
        "deterministic_cp_error_upper": _upper(deterministic),
        "bound_scope": "unnormalized success CP maps for any Hermitian contraction and normalized input; exact target polynomials, before loading/phase/realization/synthesis faults",
        "proof": "|T_k|<=1; exact geometric tail; expand sum p_j(P_j-F)rho(P_j-F)^dagger plus the two mean-error cross terms",
        "normalized_postselection_bound_transferred": False,
    }


def choose_geometric_ensemble(cp_error=.02, *, max_degree=MAX_DEGREE):
    """Finite exact search for smallest mean degree meeting a logical CP bound.

    This optimizes only query degree within the declared even-polynomial domain,
    not physical resources, classical preprocessing or a hardware architecture.
    """
    target = _fraction(cp_error)
    maximum = _integer(max_degree, "maximum degree", 2, MAX_DEGREE)
    if not 0 < target < 1:
        raise ValueError("requested logical CP error must lie in(0,1)")
    candidates = []
    for degree in range(2, maximum+1, 2):
        coefficients = geometric_coefficients(degree)
        for cutoff in range(0, degree, 2):
            plan = polynomial_ensemble(coefficients, cutoff)
            if Fraction(geometric_contract(plan)["stochastic_cp_error_upper_exact"]) <= target:
                candidates.append(plan)
    if not candidates:
        raise ValueError("requested CP error exceeds the bounded degree domain's accuracy")
    return min(candidates, key=lambda p:(p.expected_degree,p.degree,p.cutoff))


def choose_geometric_deterministic(cp_error=.02, *, max_degree=MAX_DEGREE):
    """Smallest even deterministic truncation meeting the SAME logical CP target."""
    target = _fraction(cp_error)
    maximum = _integer(max_degree, "maximum degree", 2, MAX_DEGREE)
    if not 0 < target < 1:
        raise ValueError("requested logical CP error must lie in(0,1)")
    for degree in range(2, maximum+1, 2):
        plan = polynomial_ensemble(geometric_coefficients(degree), 0)
        if Fraction(geometric_contract(plan)["deterministic_cp_error_upper_exact"]) <= target:
            return degree
    raise ValueError("deterministic target exceeds the bounded degree domain's accuracy")


def _monomial_lipschitz(coefficients):
    """Safe operator bound from exact monomial telescoping, not scalar differentiation."""
    d = len(coefficients) - 1
    t0, t1 = [Fraction(1)], [Fraction(), Fraction(1)]
    result = [Fraction()] * (d + 1)
    for k, value in enumerate(coefficients):
        if k == 0:
            tk = t0
        elif k == 1:
            tk = t1
        else:
            tk = [Fraction()] * (k + 1)
            for j, x in enumerate(t1):
                tk[j + 1] += 2 * x
            for j, x in enumerate(t0):
                tk[j] -= x
            t0, t1 = t1, tk
        for j, x in enumerate(tk):
            result[j] += value * x
    return sum((j * abs(x) for j, x in enumerate(result)), Fraction())


@dataclass(frozen=True)
class PhasePolynomial:
    coefficients: tuple[Fraction, ...]
    phases: tuple[float, ...]
    fit_record: dict
    interval_record: dict

    @property
    def degree(self):
        return len(self.phases) - 1


def certify_polynomial_phases(coefficients, phases, *, precision=80):
    """Reuse the pinned interval arithmetic for a supplied exact polynomial target."""
    c = tuple(_fraction(x) for x in coefficients)
    p = tuple(phases)
    if len(c) != len(p) or len(p) - 1 > MAX_DEGREE:
        raise ValueError("phase/target degree mismatch")
    if any(isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x) or abs(x) > qc.MAX_PHASE_MAGNITUDE for x in p):
        raise ValueError("phases outside the unchanged interval-helper domain")
    monomial, trig_degrees = qc._qsp_monomial_intervals(tuple(map(float, p)), precision)
    achieved = qc._monomial_to_chebyshev(monomial)
    zero = qc.DecimalInterval.point(0, precision)
    total = zero
    for k in range(max(len(achieved), len(c))):
        observed = achieved[k] if k < len(achieved) else zero
        expected = qc.DecimalInterval.rational(c[k], precision) if k < len(c) else zero
        total += (observed - expected).abs_upper()
    return {
        "uniform_error_upper_decimal": str(total.hi),
        "uniform_error_upper": qc._outward_float(total.hi),
        "degree": len(p) - 1, "decimal_precision": precision,
        "phase_trig_taylor_degrees": trig_degrees,
        "scope": "exact binary64 phase values, exact Hermitian-involution signal, exact rational target; excludes access realization, compiler/synthesis and physical faults",
        "formal_proof_assistant": None,
    }


def fit_polynomial(coefficients, *, seed=17, tolerance=1e-10, max_seconds=30.0):
    c = tuple(_fraction(x) for x in coefficients)
    phases, report = phase_fit.fit_real_qsp_phases(
        list(map(float, c)), tolerance=tolerance, seed=seed,
        max_restarts=4, max_nfev=1500, max_seconds=max_seconds)
    certificate = certify_polynomial_phases(c, phases)
    if certificate["uniform_error_upper"] > 1e-7:
        raise ValueError("fitted phase polynomial failed the independent interval allowance")
    return PhasePolynomial(c, phases, report, certificate)


def fit_ensemble(plan: PolynomialEnsemble, *, seed=17, tolerance=1e-10, max_seconds=30.0):
    return tuple(fit_polynomial(m.coefficients, seed=seed + j, tolerance=tolerance,
                                max_seconds=max_seconds) for j, m in enumerate(plan.members))


def _terms(values):
    values = tuple(values)
    if not 1 <= len(values) <= MAX_TERMS:
        raise ValueError("explicit generator allows one to eight Pauli terms")
    if any(not isinstance(value, (tuple,list)) or len(value) != 2 for value in values):
        raise ValueError("each Pauli term is a coefficient/label pair")
    n = len(values[0][1]) if isinstance(values[0][1], str) else 0
    _integer(n, "system width", 1, MAX_SYSTEM_QUBITS)
    clean = []
    for coefficient, label in values:
        if (isinstance(coefficient, bool) or not isinstance(coefficient, (int, float))
                or not math.isfinite(coefficient) or coefficient == 0):
            raise ValueError("Pauli coefficients must be nonzero finite real values")
        if not isinstance(label, str) or len(label) != n or set(label) - set("IXYZ"):
            raise ValueError("invalid equal-width Pauli labels")
        clean.append((float(coefficient), label))
    return tuple(clean)


def signal_family(n: int):
    """H_n=I+X^n+Z^n; three explicit global strings, alpha=3 held fixed."""
    n = _integer(n, "system width", 1, MAX_SYSTEM_QUBITS)
    return ((1.0, "I" * n), (1.0, "X" * n), (1.0, "Z" * n))


def source_operation_bound(n: int, term_count: int, degree: int):
    _integer(n, "system width", 1, MAX_SYSTEM_QUBITS)
    _integer(term_count, "term count", 1, MAX_TERMS)
    _integer(degree, "degree", 0, MAX_DEGREE)
    m = (term_count - 1).bit_length()
    # Conservative counts cover no-ancilla MCX/controlled-RY/RZ lowering for m<=3.
    # The post-materialization primitive count is independently checked too.
    per_pauli = 16 if m <= 1 else 32 if m == 2 else 64
    return degree * (term_count * (per_pauli * n + 32 * m + 32) + 2 ** (m + 6)) + (degree + 1) * 2 ** (m + 5) + 2 * (n + m + 1) + 4


def _exact_pauli_access(terms):
    """Keep LCU's32-spin PREPARE, with literal Clifford signs in SELECT.

    The sign construction is the existing original implementation in
    retargetable_qsp.py. Its16-spin wrapper remains unchanged; this new
    independently guarded generator permits32 systems and at most8 terms.
    """
    loading = lcu.build_pauli_lcu(terms)
    n, m = loading.n_system, loading.n_index
    index = list(range(n, n + m))
    select = QuantumCircuit(n + m, name="stochastic_QSP_exact_SELECT")
    for label, (coefficient, pauli) in enumerate(terms):
        zeros = [q for k, q in enumerate(index) if not label & (1 << k)]
        if zeros:
            select.x(zeros)
        if coefficient < 0:
            if m == 0:
                select.z(0); select.x(0); select.z(0); select.x(0)
            elif m == 1:
                select.z(index[0])
            else:
                select.h(index[-1]); select.mcx(index[:-1], index[-1]); select.h(index[-1])
        for target, letter in enumerate(reversed(pauli)):
            if letter == "I":
                continue
            if m == 0:
                getattr(select, letter.lower())(target)
            else:
                if letter == "Y":
                    select.sdg(target)
                elif letter == "Z":
                    select.h(target)
                select.mcx(index, target)
                if letter == "Y":
                    select.s(target)
                elif letter == "Z":
                    select.h(target)
        if zeros:
            select.x(zeros)
    access = QuantumCircuit(n + m, name="stochastic_QSP_Hermitian_access")
    access.compose(loading.prepare, qubits=index, inplace=True)
    access.compose(select, inplace=True)
    access.compose(loading.prepare.inverse(), qubits=index, inplace=True)
    access.metadata = {**loading.circuit.metadata,
                       "sign_construction": "exact Clifford zero-pattern phase; no binary64 pi sign angle"}
    return loading.prepare, select, access


def build_filter(terms, polynomial: PhasePolynomial):
    terms = _terms(terms)
    if not isinstance(polynomial, PhasePolynomial):
        raise ValueError("use an independently checked PhasePolynomial")
    certificate = certify_polynomial_phases(polynomial.coefficients, polynomial.phases)
    if certificate["uniform_error_upper"] > 1e-7:
        raise ValueError("supplied phase polynomial exceeds interval allowance")
    n, d = len(terms[0][1]), polynomial.degree
    if source_operation_bound(n, len(terms), d) > MAX_SOURCE_OPERATIONS:
        raise ValueError("primitive source-operation preflight exceeds its cap")
    preparation, select, access = _exact_pauli_access(terms)
    loading = qc.certify_prepared_pauli_weights(terms, preparation)
    m = access.num_qubits - n
    flag = access.num_qubits
    core = QuantumCircuit(flag + 1, name=f"stochastic_QSP_degree_{d}")
    core.h(flag)
    for k, phi in enumerate(reversed(polynomial.phases)):
        qsp._signed_projector_phase(core, list(range(n, flag)), flag, phi)
        if k < d:
            core.compose(access, qubits=list(range(flag)), inplace=True)
    core.h(flag)
    eta = (Fraction(certificate["uniform_error_upper_decimal"])
           + _monomial_lipschitz(polynomial.coefficients)
           * Fraction(loading["weight_l1_error_upper_decimal"]))
    core.metadata = {
        "n_system": n, "n_index": m, "degree": d, "block_encoding_calls": d,
        "Hamiltonian_terms": [[coefficient,label] for coefficient,label in terms],
        "projector_phase_calls": d + 1, "normalization_alpha": access.metadata["normalization"],
        "phase_interval": certificate, "loading_interval": loading,
        "polynomial_lipschitz_upper_exact": str(_monomial_lipschitz(polynomial.coefficients)),
        "logical_block_error_upper_exact": str(eta), "logical_block_error_upper": _upper(eta),
        "sign_construction": access.metadata["sign_construction"],
        "target_coefficients_exact": [str(x) for x in polynomial.coefficients],
        "phase_fit_one_time_wall_seconds": polynomial.fit_record.get("wall_seconds"),
        "physical_synthesis_performed": False,
        "excluded": ["floating nested-control realization", "compiler/synthesis", "reset/readout and physical faults"],
    }
    return core


def lower_filter(core: QuantumCircuit):
    if not isinstance(core, QuantumCircuit) or len(core.data) > MAX_SOURCE_OPERATIONS:
        raise ValueError("source core exceeds its bounded domain")
    lowered = transpile(core, basis_gates=list(ROTATION_BASIS), optimization_level=0,
                        qubits_initially_zero=False, seed_transpiler=7)
    if len(lowered.data) > MAX_SOURCE_OPERATIONS or set(lowered.count_ops()) - set(ROTATION_BASIS):
        raise ValueError("lowered primitive source exceeds its cap or basis")
    lowered.metadata = dict(core.metadata or {})
    lowered.metadata["primitive_global_phase"] = float(lowered.global_phase)
    return lowered


def build_trial(core: QuantumCircuit, *, input_mode="zero"):
    n = (core.metadata or {}).get("n_system")
    _integer(n, "system width", 1, MAX_SYSTEM_QUBITS)
    if input_mode not in ("zero", "one", "plus", "plus_i"):
        raise ValueError("input mode is not an implemented preparation")
    core = lower_filter(core)
    trial = QuantumCircuit(core.num_qubits, core.num_qubits, name=core.name + "_full_trial")
    trial.reset(range(core.num_qubits))
    if input_mode == "one":
        trial.x(0)
    elif input_mode in ("plus", "plus_i"):
        trial.h(0)
        if input_mode == "plus_i":
            trial.s(0)
    trial.compose(core, inplace=True)
    trial.measure(range(n, core.num_qubits), range(n, core.num_qubits))
    trial.measure(range(n), range(n))
    trial.metadata = {**core.metadata, "input_mode": input_mode,
                      "readout_order": "all success ancillas, then all data",
                      "score": "+/-1 from data q0 if all ancillas zero; zero for every rejection",
                      "readout_mapping": "q[j] -> c[j]; data bits least significant"}
    if len(trial.data) > MAX_SOURCE_OPERATIONS:
        raise ValueError("complete measured trial exceeds source cap")
    return trial


def require_small(core):
    if core.num_qubits > MAX_DENSE_QUBITS or len(core.data) > MAX_DENSE_OPERATIONS:
        raise ValueError("dense validation is separate: at most six total wires and5000 operations")


def success_block(core):
    require_small(core)
    n = core.metadata["n_system"]
    dimension = 1 << n
    return Operator(core).data[:dimension, :dimension]


def trial_probabilities(trial):
    require_small(trial)
    state = Statevector.from_int(0, 1 << trial.num_qubits).evolve(trial.remove_final_measurements(inplace=False))
    return np.abs(state.data) ** 2


def joint_readout(plan: PolynomialEnsemble, trials):
    """Weighted raw classical records, preserving all rejection outcomes."""
    trials = tuple(trials)
    if len(trials) != len(plan.members) or len({t.num_qubits for t in trials}) != 1:
        raise ValueError("one equal-width complete trial is required per member")
    probabilities = [trial_probabilities(t) for t in trials]
    return sum((float(m.probability) * p for m, p in zip(plan.members, probabilities)),
               np.zeros_like(probabilities[0]))


def _integer_weights(plan):
    denominator = math.lcm(*(m.probability.denominator for m in plan.members))
    if denominator.bit_length() > 4096:
        raise ValueError("exact selector exceeds its4096-bit integer cap")
    weights = [int(m.probability * denominator) for m in plan.members]
    divisor = reduce(math.gcd, weights)
    weights = [w // divisor for w in weights]
    return weights, sum(weights)


def sample_members(plan, count=32, *, seed=17):
    """Deterministic seeded integer roulette; no probability rounding."""
    count = _integer(count, "sample count", 1, MAX_SAMPLE_COUNT)
    seed = _integer(seed, "seed", 0, 2**32 - 1)
    weights, total = _integer_weights(plan)
    cumulative, value = [], 0
    for weight in weights:
        value += weight
        cumulative.append(value)
    bits = (total-1).bit_length()
    rejection = Fraction(2**bits-total,2**bits)
    rng, chosen, attempts = random.Random(seed), [], 0
    for _ in range(count):
        for _ in range(MAX_SELECTOR_REDRAWS):
            draw = rng.getrandbits(bits)
            attempts += 1
            if draw < total:
                chosen.append(bisect_right(cumulative, draw))
                break
        else:
            raise RuntimeError("bounded integer-selector redraw limit reached")
    return {"member_indices": chosen, "seed": seed, "integer_weights": weights,
            "draw_attempts": attempts, "random_bits_per_candidate": bits,
            "rejection_probability_exact": str(rejection),
            "selector_overflow_probability_per_choice_exact": str(rejection**MAX_SELECTOR_REDRAWS),
            "source": "random.Random.getrandbits with rejection; exact probabilities conditional on ideal uniform bits",
            "actual_quantum_shots_sampled": False}


def trial_ledger(core, trial):
    n = core.metadata["n_system"]
    counts = Counter(trial.count_ops())
    return {"quantum_wires": trial.num_qubits, "classical_readout_bits": trial.num_clbits,
            "polynomial_degree": core.metadata["degree"],
            "target_coefficients_exact": core.metadata["target_coefficients_exact"],
            "logical_block_error_upper_exact": core.metadata["logical_block_error_upper_exact"],
            "task_identity": {"Hamiltonian_terms":core.metadata["Hamiltonian_terms"],
                              "normalization_alpha":core.metadata["normalization_alpha"],
                              "input_mode":trial.metadata["input_mode"],
                              "output":"unconditional Z0 on ancillary success, zero on rejection"},
            "source_operations": len(trial.data), "dependency_depth": trial.depth(),
            "counts": dict(counts), "arbitrary_rotations": sum(counts[x] for x in ("rx", "ry", "rz")),
            "initial_resets": trial.num_qubits, "final_measurements": trial.num_qubits,
            "preparation_gates": {"zero":0, "one":1, "plus":1, "plus_i":2}[trial.metadata["input_mode"]],
            "data_wires": n, "block_encoding_calls": core.metadata["block_encoding_calls"],
            "projector_phase_calls": core.metadata["projector_phase_calls"],
            "all_rejected_trials_charged": True, "continuous_rotations_synthesized": False,
            "source_includes": ["Pauli coefficient PREPARE", "signed controlled SELECT", "inverse PREPARE", "every phase/control", "input resets/preparation", "success readout", "all data readout"],
            "physical_model_status": "separate conditional complete-instrument model; no PSSPC reset-dropping import",
            "one_time_phase_fit_wall_seconds": core.metadata.get("phase_fit_one_time_wall_seconds"),
            "classical_preprocessing_scope": "phase fitting measured once per polynomial, excluded from per-trial gate counts; interval/generation totals recorded by producer",
            "unmeasured_classical_costs": ["integer branch selection walltime", "classical readout processing latency"]}


def workload_ledger(plan, ledgers, deterministic, *, statistical_error=.025,
                    statistical_failure=.02, physical_failure=.02, source_bias_budget=.02):
    """One unconditional bounded score; same sampling target for both methods."""
    if not 0 < statistical_error < 1 or not 0 < statistical_failure < 1 or not 0 < physical_failure < 1:
        raise ValueError("finite positive workload budgets are required")
    if len(ledgers) != len(plan.members):
        raise ValueError("one source ledger per polynomial member")
    if any(l["task_identity"] != deterministic["task_identity"] for l in ledgers):
        raise ValueError("comparison must use the same Hamiltonian/input/output task")
    target_error = _fraction(source_bias_budget)
    baseline_degree = deterministic["polynomial_degree"]
    if deterministic["target_coefficients_exact"] != list(map(str,geometric_coefficients(baseline_degree))):
        raise ValueError("deterministic baseline is not a truncation of the same infinite target")
    ideal = geometric_contract(plan)
    stochastic_source_error = (Fraction(ideal["stochastic_cp_error_upper_exact"])
                               + sum((m.probability*(Fraction(l["logical_block_error_upper_exact"])
                                                      + Fraction(l["logical_block_error_upper_exact"])**2)
                                      for m,l in zip(plan.members,ledgers)),Fraction()))
    baseline_plan = polynomial_ensemble(geometric_coefficients(baseline_degree),0)
    baseline_error = Fraction(geometric_contract(baseline_plan)["deterministic_cp_error_upper_exact"])
    eta = Fraction(deterministic["logical_block_error_upper_exact"])
    baseline_error += eta + eta**2
    if max(stochastic_source_error,baseline_error) > target_error:
        raise ValueError("source errors exceed the stated matched accuracy budget")
    minimal_baseline = choose_geometric_deterministic(target_error)
    shots = math.ceil(2 * math.log(2 / statistical_failure) / statistical_error ** 2)
    weights, total = _integer_weights(plan)
    bits = (total-1).bit_length()
    rejection = Fraction(2**bits-total,2**bits)
    keys = set().union(*(l["counts"] for l in ledgers))
    expected = {k: sum((m.probability * l["counts"].get(k, 0) for m, l in zip(plan.members, ledgers)), Fraction()) for k in keys}
    return {"output_contract": "unconditional score in[-1,1]: ancilla rejection=0, accepted Z0 outcome=+/-1",
            "source_bias_budget":float(target_error),
            "stochastic_logical_source_error_upper_exact":str(stochastic_source_error),
            "deterministic_logical_source_error_upper_exact":str(baseline_error),
            "deterministic_baseline_degree":baseline_degree,
            "minimal_accuracy_matched_deterministic_degree":minimal_baseline,
            "deterministic_baseline_is_minimal":baseline_degree==minimal_baseline,
            "statistical_error": statistical_error, "statistical_failure": statistical_failure,
            "shots_required": shots, "physical_failure_budget": physical_failure,
            "physical_failure_budget_per_trial": physical_failure / shots,
            "expected_stochastic_counts_per_trial_exact": {k:str(v) for k,v in expected.items()},
            "expected_stochastic_source_operations_per_trial_exact": str(sum((m.probability*l["source_operations"] for m,l in zip(plan.members,ledgers)),Fraction())),
            "stochastic_worst_case_source_operations": shots * max(l["source_operations"] for l in ledgers),
            "deterministic_source_operations": shots * deterministic["source_operations"],
            "stochastic_quantum_trial_counts_projected": True, "actual_quantum_trials_executed": 0,
            "selector_integer_weights": weights, "selector_uniform_integer_range": total,
            "selector_redraw_cap_per_trial": MAX_SELECTOR_REDRAWS,
            "selector_comparisons_upper_per_trial": max(1, len(plan.members).bit_length()),
            "selector_uniform_bits_per_candidate": bits,
            "selector_overflow_probability_bound_conditional_uniform_bits": _upper(rejection**MAX_SELECTOR_REDRAWS),
            "whole_selector_failure_upper_exact": str(shots*rejection**MAX_SELECTOR_REDRAWS),
            "hoeffding_failure_at_rounded_shot_count": 2*math.exp(-shots*statistical_error**2/2),
            "physical_comparison_claimed": False,
            "assumptions": ["future independent branch choices and Born readouts", "phase/loading/error contracts enforced separately", "every trial, including rejects, runs the full recorded source", "physical distance/factory sizing must cover the worst branch and whole shot count"]}
