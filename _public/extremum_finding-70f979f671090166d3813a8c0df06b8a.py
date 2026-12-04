# SPDX-License-Identifier: MIT
"""Explicit table-oracle quantum minimum/maximum finding.

The adaptive controller never calls the rank reference or an exhaustive optimum.
The input is an explicitly loaded nonnegative integer table, not a free QRAM.
All trials reset and read every index, value and work wire.  The source gates
are X, H, Z, CX, T and Tdg; clean conjunction chains lower every CCX literally.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from fractions import Fraction
import math
import time

import numpy as np
from qiskit import QuantumCircuit, qasm3
from qiskit.quantum_info import Statevector

MAX_TABLE_ITEMS = 2048
MAX_VALUE_BITS = 16
MAX_GENERATED_WIRES = 64
MAX_SOURCE_OPERATIONS = 500_000
MAX_SIMULATED_WIRES = 12
MAX_SIMULATED_ATTEMPTS = 20_000
MAX_EXACT_ITEMS = 16
MAX_EXACT_BUDGET = 1200
MAX_EXACT_STATES = 100_000
SPAN_GROWTH = Fraction(6, 5)


def qasm3_text(circuit: QuantumCircuit) -> str:
    """Export bounded numeric circuits, explicitly retaining their global phase.

    The pinned Qiskit exporter omits this circuit field. OpenQASM3 gphase
    retains the signed operator, including its meaning if later controlled.
    This is an explicit serialization regression, not a full QASM3 importer.
    """
    phase = float(circuit.global_phase)
    if not math.isfinite(phase):
        raise ValueError("QASM export requires a finite numeric global phase")
    text = qasm3.dumps(circuit)
    if phase:
        lines = text.splitlines()
        lines.insert(2, f"gphase({phase:.17g});")
        text = "\n".join(lines)+"\n"
    return text


def _integer(value: int, name: str, minimum: int = 0) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{name} must be an integer >= {minimum}")
    return value


@dataclass(frozen=True)
class ValueTable:
    values: tuple[int, ...]
    value_bits: int | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.values, (tuple, list)):
            raise ValueError("values must be a bounded tuple or list of integers")
        values = tuple(self.values)
        if not values or len(values) & (len(values) - 1):
            raise ValueError("table size must be a positive power of two")
        if len(values) > MAX_TABLE_ITEMS:
            raise ValueError("explicit table exceeds materialization bound")
        for value in values:
            _integer(value, "table value")
        bits = max(1, max(values).bit_length()) if self.value_bits is None else self.value_bits
        _integer(bits, "value_bits", 1)
        if bits > MAX_VALUE_BITS or any(value >= 1 << bits for value in values):
            raise ValueError("table values exceed the declared bit width")
        object.__setattr__(self, "values", values)
        object.__setattr__(self, "value_bits", bits)
        if self.num_qubits > MAX_GENERATED_WIRES:
            raise ValueError("table oracle exceeds source wire bound")

    @property
    def size(self) -> int:
        return len(self.values)

    @property
    def index_bits(self) -> int:
        return self.size.bit_length() - 1

    @property
    def work_bits(self) -> int:
        return max(self.index_bits + self.value_bits - 2, 0)

    @property
    def num_qubits(self) -> int:
        return self.index_bits + self.value_bits + 2 + self.work_bits

    def better(self, candidate: int, threshold: int, mode: str = "minimum") -> bool:
        _index(self, candidate)
        _index(self, threshold)
        _mode(mode)
        a, b = self.values[candidate], self.values[threshold]
        return (a < b if mode == "minimum" else a > b) or (a == b and candidate < threshold)

    def metadata(self) -> dict:
        return {
            "values": list(self.values), "items": self.size,
            "index_bits": self.index_bits, "value_bits": self.value_bits,
            "work_bits": self.work_bits, "total_wires": self.num_qubits,
            "tie_break": "lowest index among equal extrema",
            "input_model": "explicit integer table; every nonzero word has a literal reversible lookup",
            "classical_loading_reads": self.size,
            "classical_loading_bits": self.size * self.value_bits,
            "loading_advantage_scope": "input enumeration can already solve this classical table problem; no input-free advantage",
        }


def _mode(mode: str) -> None:
    if mode not in ("minimum", "maximum"):
        raise ValueError("mode must be minimum or maximum")


def _index(table: ValueTable, index: int) -> None:
    _integer(index, "index")
    if index >= table.size:
        raise ValueError("index lies outside table")


def _layout(table: ValueTable) -> tuple[list[int], list[int], int, int, list[int]]:
    n, b = table.index_bits, table.value_bits
    return list(range(n)), list(range(n, n+b)), n+b, n+b+1, list(range(n+b+2, table.num_qubits))


def _ccx(circuit: QuantumCircuit, a: int, b: int, target: int) -> None:
    """The phase-preserving seven-T, six-CX Toffoli construction."""
    circuit.h(target)
    circuit.cx(b, target)
    circuit.tdg(target)
    circuit.cx(a, target)
    circuit.t(target)
    circuit.cx(b, target)
    circuit.tdg(target)
    circuit.cx(a, target)
    circuit.t(b)
    circuit.t(target)
    circuit.h(target)
    circuit.cx(a, b)
    circuit.t(a)
    circuit.tdg(b)
    circuit.cx(a, b)


def _mcx(circuit: QuantumCircuit, controls: list[int], target: int, work: list[int]) -> None:
    k = len(controls)
    if len(set(controls + [target])) != k+1:
        raise ValueError("controlled-X operands overlap")
    if k == 0:
        circuit.x(target)
    elif k == 1:
        circuit.cx(controls[0], target)
    elif k == 2:
        _ccx(circuit, controls[0], controls[1], target)
    else:
        if len(work) < k-2 or set(work[:k-2]) & set(controls+[target]):
            raise ValueError("insufficient distinct clean conjunction work")
        _ccx(circuit, controls[0], controls[1], work[0])
        for j in range(2, k-1):
            _ccx(circuit, work[j-2], controls[j], work[j-1])
        _ccx(circuit, work[k-3], controls[-1], target)
        for j in reversed(range(2, k-1)):
            _ccx(circuit, work[j-2], controls[j], work[j-1])
        _ccx(circuit, controls[0], controls[1], work[0])


def _pattern_x(circuit: QuantumCircuit, pattern: list[tuple[int, int]], target: int,
               work: list[int]) -> None:
    opened = [q for q, bit in pattern if bit == 0]
    for q in opened:
        circuit.x(q)
    _mcx(circuit, [q for q, _ in pattern], target, work)
    for q in reversed(opened):
        circuit.x(q)


def _less_patterns(wires: list[int], threshold: int) -> list[list[tuple[int, int]]]:
    result = []
    for j in reversed(range(len(wires))):
        if (threshold >> j) & 1:
            result.append([(wires[k], (threshold >> k) & 1)
                           for k in reversed(range(j+1, len(wires)))] + [(wires[j], 0)])
    return result


def _greater_patterns(wires: list[int], threshold: int) -> list[list[tuple[int, int]]]:
    result = []
    for j in reversed(range(len(wires))):
        if not (threshold >> j) & 1:
            result.append([(wires[k], (threshold >> k) & 1)
                           for k in reversed(range(j+1, len(wires)))] + [(wires[j], 1)])
    return result


def _compare_patterns(table: ValueTable, threshold: int, mode: str) -> list[list[tuple[int, int]]]:
    index, value, _, _, _ = _layout(table)
    target = table.values[threshold]
    result = (_less_patterns if mode == "minimum" else _greater_patterns)(value, target)
    equal = [(q, (target >> j) & 1) for j, q in enumerate(value)]
    result.extend(equal + term for term in _less_patterns(index, threshold))
    return result


def _mcx_count(controls: int) -> int:
    return 1 if controls < 2 else 15 * (2*controls-3)


def _mcx_operations(controls: int) -> Counter:
    if controls == 0:
        return Counter(x=1)
    if controls == 1:
        return Counter(cx=1)
    k = 2*controls-3
    return Counter(h=2*k, cx=6*k, t=4*k, tdg=3*k)


def oracle_operations(table: ValueTable, threshold: int, mode: str = "minimum") -> Counter:
    """Algebraic primitive counts, without materializing a quantum array."""
    _index(table, threshold)
    _mode(mode)
    lookup = Counter()
    n = table.index_bits
    for index, value in enumerate(table.values):
        if value:
            lookup.update(_mcx_operations(n))
            lookup.update(_mcx_operations(n))
            lookup.update(cx=value.bit_count(), x=2*(n-index.bit_count()))
    comparison = Counter()
    for pattern in _compare_patterns(table, threshold, mode):
        comparison.update(_mcx_operations(len(pattern)))
        comparison.update(x=2*sum(bit == 0 for _, bit in pattern))
    answer = lookup + lookup + comparison + comparison
    answer.update(z=1)
    return answer


def diffusion_operations(n: int) -> Counter:
    _integer(n, "index_bits")
    answer = Counter(h=2*n, x=2*n)
    if n == 1:
        answer.update(z=1)
    elif n > 1:
        answer.update(h=2)
        answer.update(_mcx_operations(n-1))
    return answer


def _lookup_count(table: ValueTable) -> int:
    n = table.index_bits
    return sum(2*_mcx_count(n) + value.bit_count() + 2*(n-index.bit_count())
               for index, value in enumerate(table.values) if value)


def _oracle_count(table: ValueTable, threshold: int, mode: str) -> int:
    patterns = _compare_patterns(table, threshold, mode)
    return 2*_lookup_count(table) + 2*sum(
        _mcx_count(len(pattern)) + 2*sum(bit == 0 for _, bit in pattern)
        for pattern in patterns) + 1


def _diffusion_count(n: int) -> int:
    phase = 0 if n == 0 else 1 if n == 1 else 2+_mcx_count(n-1)
    return 4*n + phase


def _lookup(circuit: QuantumCircuit, table: ValueTable) -> None:
    index, value, _, lookup_flag, work = _layout(table)
    for word, entry in enumerate(table.values):
        if entry == 0:
            continue
        pattern = [(q, (word >> j) & 1) for j, q in enumerate(index)]
        opened = [q for q, bit in pattern if bit == 0]
        for q in opened:
            circuit.x(q)
        _mcx(circuit, index, lookup_flag, work)
        for j, q in enumerate(value):
            if (entry >> j) & 1:
                circuit.cx(lookup_flag, q)
        _mcx(circuit, index, lookup_flag, work)
        for q in reversed(opened):
            circuit.x(q)


def _oracle(circuit: QuantumCircuit, table: ValueTable, threshold: int, mode: str) -> None:
    _, _, predicate, _, work = _layout(table)
    patterns = _compare_patterns(table, threshold, mode)
    _lookup(circuit, table)
    for pattern in patterns:
        _pattern_x(circuit, pattern, predicate, work)
    circuit.z(predicate)
    for pattern in reversed(patterns):
        _pattern_x(circuit, pattern, predicate, work)
    _lookup(circuit, table)


def _diffuse(circuit: QuantumCircuit, table: ValueTable) -> None:
    index, _, _, _, work = _layout(table)
    for q in index:
        circuit.h(q)
        circuit.x(q)
    if not index:
        circuit.global_phase += math.pi
    elif len(index) == 1:
        circuit.z(index[0])
    else:
        circuit.h(index[-1])
        _mcx(circuit, index[:-1], index[-1], work)
        circuit.h(index[-1])
    for q in reversed(index):
        circuit.x(q)
        circuit.h(q)
    # The zero-state phase flip constructs I-2|s><s|, not the required D.
    circuit.global_phase += math.pi


def build_lookup(table: ValueTable) -> QuantumCircuit:
    if _lookup_count(table) > MAX_SOURCE_OPERATIONS:
        raise ValueError("lookup exceeds primitive source bound")
    circuit = QuantumCircuit(table.num_qubits, name="literal_table_lookup")
    _lookup(circuit, table)
    return circuit


def build_phase_oracle(table: ValueTable, threshold: int, mode: str = "minimum") -> QuantumCircuit:
    _index(table, threshold)
    _mode(mode)
    if _oracle_count(table, threshold, mode) > MAX_SOURCE_OPERATIONS:
        raise ValueError("phase oracle exceeds primitive source bound")
    circuit = QuantumCircuit(table.num_qubits, name=f"{mode}_comparison_{threshold}")
    _oracle(circuit, table, threshold, mode)
    return circuit


def build_diffusion(table: ValueTable) -> QuantumCircuit:
    circuit = QuantumCircuit(table.num_qubits, name="positive_uniform_reflection")
    _diffuse(circuit, table)
    return circuit


def build_trial(table: ValueTable, threshold: int, iterations: int,
                mode: str = "minimum", *, measure: bool = True) -> QuantumCircuit:
    _index(table, threshold)
    _mode(mode)
    _integer(iterations, "iterations")
    if not isinstance(measure, bool):
        raise ValueError("measure must be Boolean")
    count = table.index_bits + (1+int(measure))*table.num_qubits + iterations*(
        _oracle_count(table, threshold, mode) + _diffusion_count(table.index_bits))
    if count > MAX_SOURCE_OPERATIONS:
        raise ValueError("trial exceeds primitive source bound")
    circuit = QuantumCircuit(table.num_qubits, table.num_qubits if measure else 0,
                             name=f"{mode}_y{threshold}_j{iterations}")
    circuit.reset(range(table.num_qubits))
    if table.index_bits:
        circuit.h(range(table.index_bits))
    for _ in range(iterations):
        _oracle(circuit, table, threshold, mode)
        _diffuse(circuit, table)
    if measure:
        circuit.measure(range(table.num_qubits), range(table.num_qubits))
    if len(circuit.data) != count:
        raise RuntimeError("literal primitive ledger differs from preflight count")
    return circuit


def source_ledger(circuit: QuantumCircuit) -> dict:
    counts = Counter(instruction.operation.name for instruction in circuit.data)
    if set(counts) - {"x", "h", "z", "cx", "t", "tdg", "reset", "measure"}:
        raise ValueError("source contains an opaque or unsupported operation")
    return {"quantum_wires": circuit.num_qubits, "classical_bits": circuit.num_clbits,
            "operations": dict(sorted(counts.items())), "primitive_operations": len(circuit.data),
            "dependency_depth": circuit.depth(), "global_phase_radians": float(circuit.global_phase),
            "t_or_tdg": counts["t"]+counts["tdg"], "arbitrary_rotations": 0,
            "reset_included": counts["reset"], "readout_included": counts["measure"],
            "synthesis": "literal exact Clifford+T construction; no continuous-angle mean-fit",
            "physical_resources": None,
            "physical_scope": "requires separate routed surface-code/factory/controller model; source counts are not physical cycles"}


def query_budget(size: int) -> int:
    _integer(size, "size", 1)
    if size > MAX_TABLE_ITEMS:
        raise ValueError("query budget exceeds explicit-table domain")
    square = 264*264*size
    root = math.isqrt(square)
    return root + (root*root < square) + 2


def _ceil(value: Fraction) -> int:
    return -(-value.numerator // value.denominator)


def span_levels(size: int) -> tuple[Fraction, ...]:
    _integer(size, "size", 1)
    if size > MAX_TABLE_ITEMS:
        raise ValueError("span schedule exceeds explicit-table domain")
    cap = math.isqrt(size)
    cap += cap*cap < size
    levels = [Fraction(1)]
    while levels[-1] < cap:
        levels.append(min(levels[-1]*SPAN_GROWTH, Fraction(cap)))
    return tuple(levels)


def exact_marked_probability(size: int, marked: int, iterations: int) -> Fraction:
    """Independent two-dimensional Grover recurrence over rational amplitudes."""
    _integer(size, "size", 1)
    _integer(marked, "marked")
    _integer(iterations, "iterations")
    if marked > size or size > MAX_TABLE_ITEMS or iterations > 64:
        raise ValueError("rational Grover law exceeds its marked/size/iteration domain")
    r = Fraction(marked, size)
    good = bad = Fraction(1)
    for _ in range(iterations):
        good, bad = (1-2*r)*good+2*(1-r)*bad, -2*r*good+(1-2*r)*bad
    answer = r*good*good
    if not 0 <= answer <= 1 or r*good*good+(1-r)*bad*bad != 1:
        raise RuntimeError("rational Grover law lost normalization")
    return answer


def exact_rank_output(size: int, budget_units: int) -> dict:
    """Exact finite output-rank law, independent of table and circuit emitter.

    Initial index/verification costs one unit. Each stage first draws/looks up a
    uniform index; only a failed pretest performs a j-iterate Grover trial and
    one more verification. Integer table ties are ranked by (value,index).
    This diagnostic is never used by the adaptive controller.
    """
    _integer(size, "size", 1)
    _integer(budget_units, "budget_units", 1)
    if size > MAX_EXACT_ITEMS or budget_units > MAX_EXACT_BUDGET:
        raise ValueError("exact rank reference exceeds its size/budget bound")
    levels = span_levels(size)
    if size*len(levels)*budget_units > MAX_EXACT_STATES:
        raise ValueError("exact rank state domain exceeds its bound")
    layers: list[dict[tuple[int, int], Fraction]] = [dict() for _ in range(budget_units)]
    layers[-1] = {(rank, 0): Fraction(1, size) for rank in range(size)}
    terminal = [Fraction(0) for _ in range(size)]
    visited = 0

    def add(remaining: int, rank: int, level: int, probability: Fraction) -> None:
        if probability:
            key = (rank, level)
            layers[remaining][key] = layers[remaining].get(key, Fraction(0)) + probability

    for remaining in reversed(range(budget_units)):
        for (rank, level), mass in layers[remaining].items():
            visited += 1
            if rank == 0 or remaining == 0:
                terminal[rank] += mass
                continue
            # A uniform pretest can improve to any lower rank.
            for new_rank in range(rank):
                add(remaining-1, new_rank, 0, mass/size)
            uniform_failure = mass*Fraction(size-rank, size)
            choices = _ceil(levels[level])
            next_level = min(level+1, len(levels)-1)
            for j in range(choices):
                portion = uniform_failure/choices
                if j+1 > remaining-1:
                    terminal[rank] += portion
                    continue
                success = exact_marked_probability(size, rank, j)
                after = remaining-j-2
                for new_rank in range(rank):
                    add(after, new_rank, 0, portion*success/rank)
                add(after, rank, next_level, portion*(1-success))
        layers[remaining].clear()
    if sum(terminal) != 1:
        raise RuntimeError("exact rank output law lost probability")
    return {"rank_probabilities": terminal, "failure_probability": 1-terminal[0],
            "states_visited": visited, "span_levels": levels,
            "reference": "exact Fraction Grover recurrence and independent rank-process propagation"}


def ideal_trial_probabilities(table: ValueTable, threshold: int, iterations: int,
                              mode: str = "minimum") -> np.ndarray:
    if table.num_qubits > MAX_SIMULATED_WIRES:
        raise ValueError("trial simulation exceeds its independent wire bound")
    circuit = build_trial(table, threshold, iterations, mode, measure=False)
    probabilities = np.abs(np.asarray(Statevector.from_instruction(circuit).data))**2
    clean_mass = float(probabilities[:table.size].sum())
    if abs(float(probabilities.sum())-1) > 5e-12 or abs(clean_mass-1) > 5e-12:
        raise RuntimeError("actual trial lost normalization or clean workspace")
    # The categorical sampler normalizes only host roundoff, recorded above.
    return probabilities/probabilities.sum()


def run_extremum(table: ValueTable, *, mode: str = "minimum", failure_budget: float = .05,
                 seed: int = 7, budget_units: int | None = None, repeats: int | None = None) -> dict:
    """Run the bounded adaptive controller using actual ideal circuit laws.

    Each distinct threshold/j circuit is evaluated once and cached. Every
    independent modeled Born readout and its complete quantum source workload
    is retained and charged; this is CPU simulation, not a hardware experiment.
    """
    _mode(mode)
    _integer(seed, "seed")
    if not isinstance(failure_budget, (float, int)) or isinstance(failure_budget, bool) or not 0 < failure_budget < 1:
        raise ValueError("failure_budget must lie in (0,1)")
    _budget = query_budget(table.size) if budget_units is None else budget_units
    _integer(_budget, "budget_units", 1)
    ideal_allocation = Fraction(str(failure_budget))*Fraction(9, 10)
    required_repeats = 1
    while Fraction(1, 2**required_repeats) > ideal_allocation:
        required_repeats += 1
    _repeats = required_repeats if repeats is None else repeats
    _integer(_repeats, "repeats", 1)
    if _repeats > 64 or _budget*_repeats > MAX_SIMULATED_ATTEMPTS:
        raise ValueError("adaptive simulation exceeds its attempt/repetition bound")
    if table.num_qubits > MAX_SIMULATED_WIRES:
        raise ValueError("adaptive simulation exceeds its independent wire bound")
    started = time.perf_counter()
    rng = np.random.default_rng(seed)
    levels = span_levels(table.size)
    cache: dict[tuple[int, int], tuple[np.ndarray, dict]] = {}
    runs, records = [], []
    operation_totals: Counter = Counter()
    compilation_seconds = validation_seconds = 0.
    best = None
    query_units = oracle_calls = lookups = updates = 0

    def draw(threshold: int, j: int, run: int, stage: str, used: int) -> int:
        nonlocal oracle_calls, lookups, compilation_seconds, validation_seconds
        key = (threshold, j)
        if key not in cache:
            compile_started = time.perf_counter()
            ledger = source_ledger(build_trial(table, threshold, j, mode))
            compilation_seconds += time.perf_counter()-compile_started
            validation_started = time.perf_counter()
            probabilities = ideal_trial_probabilities(table, threshold, j, mode)
            validation_seconds += time.perf_counter()-validation_started
            cache[key] = probabilities, ledger
        probabilities, ledger = cache[key]
        outcome = int(rng.choice(len(probabilities), p=probabilities))
        if outcome >= table.size:
            raise RuntimeError("sampled nonzero work-register output")
        oracle_calls += j
        lookups += 1
        operation_totals.update(ledger["operations"])
        records.append({"run": run, "stage": stage, "threshold_index": threshold,
                        "iterations": j, "outcome_index": outcome,
                        "outcome_value": table.values[outcome], "query_units_before": used,
                        "complete_primitive_operations": ledger["primitive_operations"],
                        "readout_probability": float(probabilities[outcome])})
        return outcome

    for run in range(_repeats):
        current = draw(0, 0, run, "initial", 0)
        used, level = 1, 0
        while used < _budget:
            proposed = draw(current, 0, run, "uniform-pretest", used)
            used += 1
            if table.better(proposed, current, mode):
                current, level = proposed, 0
                updates += 1
                continue
            j = int(rng.integers(_ceil(levels[level])))
            if j+1 > _budget-used:
                break
            proposed = draw(current, j, run, "grover", used)
            used += j+1
            if table.better(proposed, current, mode):
                current, level = proposed, 0
                updates += 1
            else:
                level = min(level+1, len(levels)-1)
        query_units += used
        runs.append({"run": run, "final_index": current, "final_value": table.values[current],
                     "used_query_units": used, "reserved_query_units": _budget})
        if best is None or table.better(current, best, mode):
            best = current
    guaranteed = _budget >= query_budget(table.size)
    return {"mode": mode, "seed": seed, "table": table.metadata(), "runs": runs,
            "records": records, "returned_index": best, "returned_value": table.values[best],
            "query_units": query_units, "phase_oracle_calls": oracle_calls,
            "quantum_value_lookup_calls": 2*oracle_calls, "classical_value_queries": lookups,
            "threshold_updates": updates, "measured_preparations": len(records),
            "unique_simulated_kernels": len(cache), "primitive_counts": dict(operation_totals),
            "primitive_operations": sum(operation_totals.values()),
            "host_validation_wall_seconds": time.perf_counter()-started,
            "offline_unique_kernel_compilation_wall_seconds": compilation_seconds,
            "ideal_kernel_validation_wall_seconds": validation_seconds,
            "compiled_kernels": len(cache),
            "failure_budget": float(failure_budget),
            "ideal_failure_bound": 2.0**(-_repeats) if guaranteed else None,
            "requested_failure_target_met_under_ideal_bound": guaranteed and Fraction(1, 2**_repeats) <= ideal_allocation,
            "physical_failure_allocation": .1*float(failure_budget),
            "fixed_query_budget_theorem_applies": guaranteed,
            "query_budget_derivation": "expected comparison/verification work <=132sqrt(N)+1; Markov at264sqrt(N)+2; independent repeats",
            "physical_resources": None,
            "excluded_from_observed_wall_time": "physical quantum execution, syndrome extraction, factory supply and controller hardware",
            "simulation_scope": "fresh modeled Born records from cached actual literal circuit laws; no hardware shots"}


def policy_source_envelope(table: ValueTable, *, mode: str = "minimum", repeats: int = 5,
                           budget_units: int | None = None) -> dict:
    _mode(mode)
    _integer(repeats, "repeats", 1)
    budget = query_budget(table.size) if budget_units is None else _integer(budget_units, "budget_units", 1)
    worst_oracle = max(_oracle_count(table, y, mode) for y in range(table.size))
    grover = worst_oracle + _diffusion_count(table.index_bits)
    preparation_readout = 2*table.num_qubits + table.index_bits
    units = repeats*budget
    oracle_maxima = Counter()
    for threshold in range(table.size):
        for name, count in oracle_operations(table, threshold, mode).items():
            oracle_maxima[name] = max(oracle_maxima[name], count)
    per_query = oracle_maxima + diffusion_operations(table.index_bits)
    upper_counts = Counter({name: units*count for name, count in per_query.items()})
    upper_counts.update(reset=units*table.num_qubits, measure=units*table.num_qubits,
                        h=units*table.index_bits)
    return {"reserved_comparison_verification_units": units,
            "phase_oracle_calls_upper_bound": units,
            "quantum_value_lookup_calls_upper_bound": 2*units,
            "classical_value_queries_upper_bound": units,
            "complete_measured_preparations_upper_bound": units,
            "classical_threshold_decisions_upper_bound": units+repeats-1,
            "worst_literal_oracle_operations": worst_oracle,
            "literal_diffusion_operations": _diffusion_count(table.index_bits),
            "complete_source_operations_upper_bound": sum(upper_counts.values()),
            "coupled_total_operations_bound": units*(grover+preparation_readout),
            "reset_operations_upper_bound": units*table.num_qubits,
            "readout_operations_upper_bound": units*table.num_qubits,
            "table_classical_loading_bits": table.size*table.value_bits,
            "unique_kernel_compilations_upper_bound": min(units, table.size*_ceil(span_levels(table.size)[-1])),
            "classical_kernel_construction": "Each emitted kernel scans all table entries and expands its literal lookup/comparison; source construction is not a free oracle",
            "primitive_counts_upper_bound": dict(sorted(upper_counts.items())),
            "t_or_tdg_upper_bound": upper_counts["t"]+upper_counts["tdg"],
            "envelope_scope": "componentwise maxima over all threshold circuits; not a simulated single worst-case path",
            "asymptotic_source_work": "O(repeats * sqrt(N) * (N*(n+b)+(n+b)^2)) for this explicit-table oracle; no free-QRAM scaling",
            "excluded": ["physical controller hardware latency", "surface-code factory/routing/fault model", "formal proof replay"],
            "physical_resources": None}
