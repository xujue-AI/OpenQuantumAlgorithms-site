# SPDX-License-Identifier: MIT
"""Explicit conditioned multiproduct source, exact coefficients and finite bounds.

The primary basis is arXiv1907.11679v2: its exact fixed-grid L1 program and
Table I's separate conditioning-constrained step-sum solutions. Quantum
materialization and dense reference admission are separate interfaces.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from fractions import Fraction
from functools import lru_cache
from itertools import combinations
import math
import random
import re
from numbers import Integral

from qiskit import QuantumCircuit

MAX_ORDER_TERMS = 12
MAX_SYSTEM_QUBITS = 32
MAX_SEGMENTS = 64
MAX_SOURCE_OPERATIONS = 500_000
MAX_OPTIMIZATION_SUPPORT = 24
MAX_OPTIMIZATION_BASES = 20_000
MAX_RATIONAL_BITS = 128
MAX_RATIONAL_TEXT = 128
MAX_RATIONAL_EXPONENT = 128
PUBLISHED_STEPS = {
    1: (1,),
    2: (1, 2),
    3: (1, 2, 4),
    4: (1, 2, 3, 7),
    5: (1, 2, 3, 5, 12),
    6: (1, 2, 3, 4, 6, 16),
    7: (1, 2, 3, 4, 5, 9, 22),
    8: (1, 2, 3, 4, 5, 6, 11, 29),
    9: (1, 2, 3, 4, 5, 6, 8, 14, 37),
    10: (1, 2, 3, 4, 5, 6, 7, 10, 18, 46),
    11: (1, 2, 3, 4, 5, 6, 7, 8, 12, 22, 56),
    12: (1, 2, 3, 4, 5, 6, 7, 8, 10, 14, 26, 66),
}
PRIMITIVES = frozenset({"h", "x", "z", "s", "sdg", "t", "tdg", "ry", "rz", "cx"})


def integer(value, name, low, high):
    if isinstance(value, bool) or not isinstance(value, Integral) or not low <= value <= high:
        raise ValueError(f"{name} must be an integer in [{low},{high}]")
    return int(value)


def rational(value, name):
    # Admission precedes Fraction's parser/conversion protocols. In particular,
    # a short exponent encoding must not request an unbounded integer power.
    if type(value) is int:
        if value.bit_length() > MAX_RATIONAL_BITS:
            raise ValueError(f"{name} exceeds the rational input cap")
    elif type(value) is Fraction:
        if max(value.numerator.bit_length(), value.denominator.bit_length()) > MAX_RATIONAL_BITS:
            raise ValueError(f"{name} exceeds the rational input cap")
        return value
    elif type(value) is str:
        if not 1 <= len(value) <= MAX_RATIONAL_TEXT:
            raise ValueError(f"{name} exceeds the rational encoding cap")
        encoded = value.strip()
        ratio = re.fullmatch(r"[+-]?[0-9]+/[0-9]+", encoded)
        decimal = re.fullmatch(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE]([+-]?[0-9]{1,3}))?", encoded)
        if ratio is None and decimal is None:
            raise ValueError(f"{name} needs a bounded ASCII rational encoding")
        if decimal is not None and decimal.group(1) is not None:
            if abs(int(decimal.group(1))) > MAX_RATIONAL_EXPONENT:
                raise ValueError(f"{name} exceeds the rational exponent cap")
        value = encoded
    else:
        raise ValueError(f"{name} must be a built-in int, Fraction or rational string")
    value = Fraction(value)
    if max(value.numerator.bit_length(), value.denominator.bit_length()) > MAX_RATIONAL_BITS:
        raise ValueError(f"{name} exceeds the rational input cap")
    return value


def bounded_integers(values, name, low, high, maximum, exact=None):
    """Admit bounded literal sequences before iteration or item conversion."""
    if type(values) not in (tuple, list, range):
        raise ValueError(f"{name} requires a literal tuple, list or range")
    try:
        size = len(values)
    except OverflowError as exc:
        raise ValueError(f"{name} exceeds its sequence count cap") from exc
    if not 1 <= size <= maximum or (exact is not None and size != exact):
        raise ValueError(f"{name} exceeds its sequence count cap")
    return tuple(integer(value, name, low, high) for value in values)


def ceil_fraction(value):
    return -(-value.numerator // value.denominator)


def _atan_interval(inverse, terms=24):
    x = Fraction(1, inverse)
    value = sum(((-1)**j * x**(2*j+1) / (2*j+1) for j in range(terms)), Fraction())
    next_term = x**(2*terms+1) / (2*terms+1)
    # An even-length alternating sum ends with a negative term.
    return value, value + next_term


@lru_cache(maxsize=1)
def pi_interval():
    a, b = _atan_interval(5), _atan_interval(239)
    return 16*a[0]-4*b[1], 16*a[1]-4*b[0]


def _sin_interval(low, high, terms):
    if not 0 < low <= high < 1 or terms % 2:
        raise ValueError("The positive monotone sine enclosure requires 0<x<1 and even terms")
    def partial(x):
        return sum(((-1)**j * x**(2*j+1) / math.factorial(2*j+1)
                    for j in range(terms)), Fraction())
    return partial(low), partial(high) + high**(2*terms+1)/math.factorial(2*terms+1)


@lru_cache(maxsize=MAX_ORDER_TERMS)
def chebyshev_steps(order_terms):
    """Finite Eq.10 instantiation with K=9m/10 and certified integer ceilings.

    The paper prints K<sqrt(8)m/pi. That printed inequality alone does not
    prove all-order uniqueness; every admitted finite instance checks it,
    its integer ceilings, distinctness and coefficient conditioning directly.
    """
    m = integer(order_terms, "order_terms", 1, MAX_ORDER_TERMS)
    pi_low, pi_high = pi_interval()
    scale = 10**24
    root_floor = math.isqrt(8*scale*scale)
    root_low, root_high = Fraction(root_floor, scale), Fraction(root_floor+1, scale)
    K = Fraction(9*m, 10)
    if not Fraction(9, 10)*pi_high < root_low:
        raise AssertionError("The explicitly chosen K does not satisfy the printed condition")
    steps, intervals = [], []
    for j in range(1, m+1):
        theta_low, theta_high = pi_low*(2*j-1)/(8*m), pi_high*(2*j-1)/(8*m)
        for sine_terms in (8, 12, 16):
            sine_low, sine_high = _sin_interval(theta_low, theta_high, sine_terms)
            low, high = K/sine_high, K/sine_low
            if ceil_fraction(low) == ceil_fraction(high):
                step = ceil_fraction(low)
                steps.append(step)
                intervals.append({
                    "j": j, "sine_terms": sine_terms,
                    "real_step_lower": str(low), "real_step_upper": str(high),
                    "certified_integer_ceiling": step,
                })
                break
        else:
            raise ValueError("Integer step ceiling remains ambiguous at the finite enclosure cap")
    if len(set(steps)) != m or min(steps) < 1:
        raise ValueError("The conditioned rule did not produce distinct positive integers")
    return tuple(steps), tuple(intervals)


@lru_cache(maxsize=MAX_ORDER_TERMS)
def conditioned_steps(order_terms):
    """Published Table I bottom nodes, with coefficients reconstructed exactly."""
    m = integer(order_terms, "order_terms", 1, MAX_ORDER_TERMS)
    steps = PUBLISHED_STEPS[m]
    values = coefficients(steps)
    alpha = sum(map(abs, values))
    if alpha > 2:
        raise AssertionError("Published conditioning-capped nodes failed exact verification")
    return steps, ({"recipe": "Table I bottom" if m > 1 else "one-term Strang baseline",
                    "primary": "arXiv1907.11679v2", "coefficient_l1": str(alpha),
                    "step_sum": sum(steps), "local_optimization_reproduced": False},)


def coefficients(steps):
    steps = bounded_integers(steps, "step", 1, 4096, MAX_ORDER_TERMS)
    if len(set(steps)) != len(steps):
        raise ValueError("Distinct bounded integer steps required")
    values = []
    for k in steps:
        value = Fraction(1)
        for other in steps:
            if other != k:
                value *= Fraction(k*k, k*k-other*other)
        values.append(value)
    if sum(values) != 1:
        raise AssertionError("Multiproduct normalization failed")
    for power in range(1, len(steps)):
        if sum(a/Fraction(k)**(2*power) for a, k in zip(values, steps)) != 0:
            raise AssertionError("Exact inverse-even-step moment cancellation failed")
    return tuple(values)


def _solve_fraction(matrix, rhs):
    size = len(rhs)
    rows = [list(row)+[value] for row, value in zip(matrix, rhs)]
    for col in range(size):
        pivot = next(row for row in range(col, size) if rows[row][col])
        rows[col], rows[pivot] = rows[pivot], rows[col]
        divisor = rows[col][col]
        rows[col] = [value/divisor for value in rows[col]]
        for row in range(size):
            if row != col:
                factor = rows[row][col]
                rows[row] = [a-factor*b for a, b in zip(rows[row], rows[col])]
    return tuple(rows[row][-1] for row in range(size))


def _optimization_domain(order_terms, support_max):
    m = integer(order_terms, "optimized order terms", 1, 6)
    support_max = integer(support_max, "optimization support maximum", m, MAX_OPTIMIZATION_SUPPORT)
    count = math.comb(support_max, m)
    if count > MAX_OPTIMIZATION_BASES:
        raise ValueError("Exact optimization support enumeration exceeds its separate cap")
    return m, support_max, count


@lru_cache(maxsize=64)
def optimize_l1(order_terms, support_max):
    """Exact bounded reproduction of the fixed-grid rational L1 program Eq.12.

    Enumerating the finite basic supports supplies a candidate. An exact dual
    feasible vector with matching objective independently certifies the full
    fixed-grid optimum, including unused indices.
    """
    m, support_max, count = _optimization_domain(order_terms, support_max)
    best = None
    for steps in combinations(range(1, support_max+1), m):
        values = coefficients(steps)
        alpha = sum(map(abs, values))
        key = (alpha, sum(steps), steps)
        if best is None or key < best[0]:
            best = key, values
    (alpha, cost, steps), values = best
    matrix = [[Fraction(1, k**(2*row)) for row in range(m)] for k in steps]
    dual = _solve_fraction(matrix, [Fraction(1 if a > 0 else -1) for a in values])
    slacks = tuple(sum(dual[row]/Fraction(k)**(2*row) for row in range(m))
                   for k in range(1, support_max+1))
    if max(map(abs, slacks)) > 1 or dual[0] != alpha:
        raise AssertionError("Exact fixed-grid primal/dual optimum certificate failed")
    return steps, {
        "recipe": "Eq12 fixed-grid coefficient-L1 optimum",
        "order_terms": m, "support_max": support_max,
        "all_basic_supports_evaluated": count, "coefficients": [str(a) for a in values],
        "coefficient_l1": str(alpha), "step_sum": cost,
        "dual": [str(y) for y in dual], "dual_values": [str(y) for y in slacks],
        "exact_fixed_grid_optimum_certified": True,
        "step_sum_objective": False, "global_integer_support_optimum": False,
    }


@lru_cache(maxsize=6)
def optimize_step_sum(order_terms):
    """Exact finite Table-I-bottom objective: min sum(k) subject to ||a||1<=2.

    A feasible larger support can be reduced to an L1-optimal basic solution
    on its own fixed index set: it has exactly m nonzero entries and no higher
    L1 norm. Dropping positive indices cannot increase the step sum. Thus it
    suffices to enumerate m-element supports. The known feasible table cost
    bounds every cheaper candidate's maximum index. A published table entry
    need not itself be the global optimum; the m=5 result improves that entry.
    """
    m = integer(order_terms, "step-sum optimized order", 1, 6)
    reference = PUBLISHED_STEPS[m]
    feasible_cost = sum(reference)
    support_max = feasible_cost-m*(m-1)//2
    _, _, count = _optimization_domain(m, support_max)
    best = None
    solved = 0
    for steps in combinations(range(1, support_max+1), m):
        cost = sum(steps)
        if cost > feasible_cost:
            continue
        solved += 1
        values = coefficients(steps)
        alpha = sum(map(abs, values))
        if alpha <= 2:
            key = (cost, alpha, steps)
            if best is None or key < best:
                best = key
    if best is None:
        raise AssertionError("The published feasible witness vanished")
    cost, alpha, steps = best
    if support_max < cost-m*(m-1)//2:
        raise AssertionError("The bounded support does not cover every cheaper candidate")
    return steps, {
        "recipe": "Table I bottom conditioning-capped step-sum optimization",
        "order_terms": m, "support_max": support_max,
        "all_basic_supports_reserved": count, "coefficient_l1": str(alpha),
        "cost_eligible_coefficient_systems_evaluated": solved,
        "step_sum": cost, "conditioning_cap": "2",
        "global_step_sum_minimum_certified": True,
        "proof": "Reduce any feasible larger support by its fixed-set L1 LP; any cheaper m-support has max(k)<=cost-1-m(m-1)/2.",
        "published_steps_match": steps == reference,
    }


@dataclass(frozen=True)
class Config:
    n: int = 2
    order_terms: int = 3
    segments: int = 1
    time: str = "1/4"
    J: str = "1"
    h: str = "2/3"
    g: str = "1/5"
    input_kind: str = "plus-i"
    recipe: str = "published"
    support_max: int = 0

    def checked(self):
        n = integer(self.n, "n", 1, MAX_SYSTEM_QUBITS)
        m = integer(self.order_terms, "order_terms", 1, MAX_ORDER_TERMS)
        r = integer(self.segments, "segments", 1, MAX_SEGMENTS)
        time, J, h, g = (rational(getattr(self, key), key) for key in ("time", "J", "h", "g"))
        if abs(time) > 4 or max(abs(J), abs(h), abs(g)) > 4:
            raise ValueError("Time/coupling source cap exceeded")
        if self.input_kind not in ("zero", "plus-i"):
            raise ValueError("Unknown literal input preparation")
        if self.recipe not in ("published", "step-sum", "l1", "chebyshev"):
            raise ValueError("Unknown conditioned coefficient recipe")
        if self.recipe == "l1":
            _optimization_domain(m, self.support_max)
        elif self.recipe == "step-sum" and m > 6:
            raise ValueError("Local exact step-sum optimization is capped at six terms")
        return n, m, r, time, J, h, g


def selected_steps(config):
    _, m, *_ = config.checked()
    if config.recipe == "published":
        return conditioned_steps(m)
    if config.recipe == "chebyshev":
        return chebyshev_steps(m)
    if config.recipe == "l1":
        steps, certificate = optimize_l1(m, config.support_max)
    else:
        steps, certificate = optimize_step_sum(m)
    return steps, (certificate,)


def terms(config):
    n, _, _, _, J, h, g = config.checked()
    answer = []
    if J:
        answer.extend((((q, "Z"), (q+1, "Z")), J) for q in range(n-1))
    if h:
        answer.extend((((q, "X"),), h) for q in range(n))
    if g:
        answer.extend((((q, "Z"),), g) for q in range(n))
    return tuple(answer)


def lambda_one(config):
    n, _, _, _, J, h, g = config.checked()
    return (n-1)*abs(J)+n*abs(h)+n*abs(g)


def taylor_tail(x, first_degree):
    if x < 0 or x >= first_degree+1:
        return None
    return x**first_degree / math.factorial(first_degree) / (1-x/(first_degree+1))


def error_contract(config, variant="channel"):
    n, m, r, time, *_ = config.checked()
    selected, _ = selected_steps(config)
    a = coefficients(selected)
    alpha = sum(map(abs, a))
    x = lambda_one(config)*abs(time)/r
    if variant == "channel":
        tail = taylor_tail(x, 2*m+1)
        if tail is None:
            return {"eligible": False, "reason": "Taylor tail ratio is not below one"}
        local = (alpha+1)*tail
        good = local*(3+Fraction(3, 2)*local+Fraction(1, 2)*local*local)
        total = min(Fraction(2), r*min(Fraction(2), 4*good))
        return {
            "eligible": alpha <= 2, "coefficient_l1": str(alpha),
            "local_M_minus_U_bound": str(local),
            "local_OAA_good_block_bound": str(good),
            "full_reset_channel_diamond_bound": str(total),
            "order": 2*m, "segments": r, "lambda_l1": str(lambda_one(config)),
            "exact_ideal_gate_premises": True,
            "angle_loading_backend_native_or_physical_certificate": False,
        }
    if variant == "classical":
        tail = taylor_tail(2*x, 2*m+1)
        if tail is None:
            return {"eligible": False, "reason": "Liouvillian Taylor tail ratio is not below one"}
        local = (alpha+1)*tail
        total = r*local*(1+local)**(r-1)
        return {
            "eligible": True, "coefficient_l1": str(alpha),
            "local_signed_channel_bound": str(local),
            "full_signed_channel_bound": str(total),
            "estimator_absolute_range": str(alpha**r),
            "order": 2*m, "segments": r, "lambda_l1": str(lambda_one(config)),
            "exact_ideal_gate_premises": True,
            "angle_loading_backend_native_or_physical_certificate": False,
        }
    raise ValueError("Unknown error contract")


def selected_segments(config, target="1/100", variant="channel"):
    target = rational(target, "target")
    if not 0 < target < 1:
        raise ValueError("Error target must lie strictly between zero and one")
    for count in range(1, MAX_SEGMENTS+1):
        proposed = Config(config.n, config.order_terms, count, config.time,
                          config.J, config.h, config.g, config.input_kind,
                          config.recipe, config.support_max)
        record = error_contract(proposed, variant)
        name = "full_reset_channel_diamond_bound" if variant == "channel" else "full_signed_channel_bound"
        if record["eligible"] and Fraction(record[name]) <= target:
            return count, record
    raise ValueError("Requested error remains unproved within the segment cap")


def _ccx7(circuit, a, b, target):
    # Project-original exact seven-T decomposition; literal primitive gates.
    circuit.h(target); circuit.cx(b, target); circuit.tdg(target)
    circuit.cx(a, target); circuit.t(target); circuit.cx(b, target)
    circuit.tdg(target); circuit.cx(a, target); circuit.t(b)
    circuit.t(target); circuit.h(target); circuit.cx(a, b)
    circuit.t(a); circuit.tdg(b); circuit.cx(a, b)


def _crz(circuit, angle, control, target):
    half = float(angle/2)
    circuit.rz(half, target); circuit.cx(control, target)
    circuit.rz(-half, target); circuit.cx(control, target)


def _cry(circuit, angle, control, target):
    circuit.ry(angle/2, target); circuit.cx(control, target)
    circuit.ry(-angle/2, target); circuit.cx(control, target)


def _compute_and(circuit, controls, work, inverse=False):
    if len(controls) < 2:
        return controls[0]
    instructions = [(controls[0], controls[1], work[0])]
    instructions.extend((work[j-2], controls[j], work[j-1]) for j in range(2, len(controls)))
    for a, b, target in (reversed(instructions) if inverse else instructions):
        _ccx7(circuit, a, b, target)
    return work[len(controls)-2]


def _controlled_ry(circuit, angle, controls, values, target, work):
    if not angle:
        return
    zeros = [wire for wire, bit in zip(controls, values) if not bit]
    for wire in zeros:
        circuit.x(wire)
    if not controls:
        circuit.ry(angle, target)
    elif len(controls) == 1:
        _cry(circuit, angle, controls[0], target)
    else:
        flag = _compute_and(circuit, controls, work)
        _cry(circuit, angle, flag, target)
        _compute_and(circuit, controls, work, inverse=True)
    for wire in reversed(zeros):
        circuit.x(wire)


def _append_inverse(circuit, body):
    if set(body.count_ops()) - PRIMITIVES:
        raise ValueError("Literal primitive unitary inverse required")
    inverse_names = {"s": "sdg", "sdg": "s", "t": "tdg", "tdg": "t"}
    for item in reversed(body.data):
        name = item.operation.name
        wires = [body.find_bit(q).index for q in item.qubits]
        if name in ("ry", "rz"):
            getattr(circuit, name)(-float(item.operation.params[0]), *wires)
        else:
            getattr(circuit, inverse_names.get(name, name))(*wires)
    circuit.global_phase -= float(body.global_phase)


def prepare_data(config):
    n, m, *_ = config.checked()
    steps, intervals = selected_steps(config)
    values = coefficients(steps)
    alpha = sum(map(abs, values))
    if alpha > 2:
        raise ValueError("One-round normalization-two OAA refuses coefficient norm above two")
    pad = (2-alpha)/2
    signed = values + ((pad, -pad) if pad else ())
    branch_steps = steps + ((0, 0) if pad else ())
    q = max(1, (len(signed)-1).bit_length())
    weights = tuple(abs(value)/2 for value in signed) + (Fraction(),)*(2**q-len(signed))
    if sum(weights) != 1:
        raise AssertionError("Preparation probability normalization failed")
    return {
        "steps": steps, "coefficients": values, "alpha": alpha,
        "signed_coefficients": signed, "branch_steps": branch_steps,
        "weights": weights, "selector_qubits": q, "work_qubits": q-1,
        "selection_certificate": intervals,
    }


def _append_prepare(circuit, selector, work, weights):
    q = len(selector)
    for depth in range(q):
        target = selector[q-1-depth]
        controls = list(reversed(selector[q-depth:q]))
        for prefix in range(2**depth):
            block = 2**(q-depth)
            start = prefix*block
            left = sum(weights[start:start+block//2])
            right = sum(weights[start+block//2:start+block])
            total = left+right
            angle = 0. if not total or not right else 2*math.atan2(
                math.sqrt(float(right)), math.sqrt(float(left)))
            values = [(prefix >> (depth-1-i)) & 1 for i in range(depth)]
            _controlled_ry(circuit, angle, controls, values, target, work)


def _append_pauli(circuit, pauli, angle, control=None):
    if not angle:
        return
    for wire, letter in pauli:
        if letter == "X":
            circuit.h(wire)
        elif letter == "Y":
            circuit.sdg(wire); circuit.h(wire)
    parity = [wire for wire, _ in pauli]
    for wire in parity[:-1]:
        circuit.cx(wire, parity[-1])
    if control is None:
        circuit.rz(float(angle), parity[-1])
    else:
        _crz(circuit, angle, control, parity[-1])
    for wire in reversed(parity[:-1]):
        circuit.cx(wire, parity[-1])
    for wire, letter in reversed(pauli):
        if letter == "X":
            circuit.h(wire)
        elif letter == "Y":
            circuit.h(wire); circuit.s(wire)


def _append_strang(circuit, hamiltonian_terms, time, steps, control=None):
    for _ in range(steps):
        for layer in (hamiltonian_terms, reversed(hamiltonian_terms)):
            for pauli, coefficient in layer:
                _append_pauli(circuit, pauli, coefficient*time/steps, control)


def _append_select(circuit, config, selector, work, plan):
    _, _, r, time, *_ = config.checked()
    hamiltonian_terms = terms(config)
    for label, (coefficient, steps) in enumerate(zip(plan["signed_coefficients"], plan["branch_steps"])):
        active = steps and time and hamiltonian_terms
        if not active and coefficient > 0:
            continue
        zeros = [wire for bit, wire in enumerate(selector) if not (label >> bit) & 1]
        for wire in zeros:
            circuit.x(wire)
        flag = _compute_and(circuit, selector, work)
        if coefficient < 0:
            circuit.z(flag)
        if active:
            _append_strang(circuit, hamiltonian_terms, time/r, steps, flag)
        _compute_and(circuit, selector, work, inverse=True)
        for wire in reversed(zeros):
            circuit.x(wire)


def _append_reflector(circuit, selector, work):
    for wire in selector:
        circuit.x(wire)
    flag = _compute_and(circuit, selector, work)
    circuit.z(flag)
    _compute_and(circuit, selector, work, inverse=True)
    for wire in reversed(selector):
        circuit.x(wire)


def _rotation_cost(pauli, controlled):
    return (4 if controlled else 1)+2*(len(pauli)-1)+sum(
        2 if letter == "X" else 4 if letter == "Y" else 0 for _, letter in pauli)


def source_preflight(config, method="channel"):
    n, m, r, time, *_ = config.checked()
    plan = prepare_data(config)
    q, w = plan["selector_qubits"], plan["work_qubits"]
    prep = QuantumCircuit(q+w)
    _append_prepare(prep, list(range(q)), list(range(q, q+w)), plan["weights"])
    hamiltonian_terms = terms(config)
    select_count = 0
    for label, (coefficient, steps) in enumerate(zip(plan["signed_coefficients"], plan["branch_steps"])):
        active = bool(steps and time and hamiltonian_terms)
        if not active and coefficient > 0:
            continue
        select_count += 2*(q-1)*15+2*(q-label.bit_count())+(coefficient < 0)
        if active:
            select_count += steps*2*sum(_rotation_cost(pauli, True) for pauli, _ in hamiltonian_terms)
    B_count = 2*len(prep.data)+select_count
    reflector_count = 2*q+2*(q-1)*15+1
    if method == "channel":
        body_count = r*(3*B_count+2*reflector_count+4)
        nonunitary_count = n+q+w+r*(q+w)+n
        qubits = n+q+w
    elif method == "lcu":
        if r != 1:
            raise ValueError("The heralded LCU trial is a single macrostep")
        body_count = B_count
        nonunitary_count = 2*(n+q+w)
        qubits = n+q+w
    else:
        raise ValueError("Unknown coherent source method")
    preparation_count = 2 if config.input_kind == "plus-i" else 0
    total = body_count+nonunitary_count+preparation_count
    if total > MAX_SOURCE_OPERATIONS:
        raise ValueError(f"Complete source preflight {total} exceeds {MAX_SOURCE_OPERATIONS}")
    return {
        "logical_qubits": qubits, "selector_qubits": q, "work_qubits": w,
        "PREPARE_primitive_actions": len(prep.data), "SELECT_primitive_actions": select_count,
        "B_primitive_actions": B_count, "reflector_primitive_actions": reflector_count,
        "complete_primitive_actions": total, "method": method,
        "source_generated": False, "simulation_executed": False,
    }


def build_segment(config, amplified=False):
    # This public unitary helper shares the complete configured-source cap;
    # it never allocates an oversized unguarded segment.
    preflight = source_preflight(config, "channel")
    n, _, _, *_ = config.checked()
    plan = prepare_data(config)
    q, w = plan["selector_qubits"], plan["work_qubits"]
    selector, work = list(range(n, n+q)), list(range(n+q, n+q+w))
    prep = QuantumCircuit(n+q+w, name="coefficient PREPARE")
    _append_prepare(prep, selector, work, plan["weights"])
    B = QuantumCircuit(n+q+w, name="conditioned MPF B")
    B.compose(prep, inplace=True)
    _append_select(B, config, selector, work, plan)
    _append_inverse(B, prep)
    if not amplified:
        if len(B.data) != preflight["B_primitive_actions"]:
            raise AssertionError("B count differs from independent scalar preflight")
        return B
    result = QuantumCircuit(n+q+w, name="complete one-round OAA")
    result.compose(B, inplace=True)
    _append_reflector(result, selector, work)
    _append_inverse(result, B)
    _append_reflector(result, selector, work)
    result.compose(B, inplace=True)
    # Literal XZXZ=-I retains the scalar minus without export ambiguity.
    result.x(selector[0]); result.z(selector[0])
    result.x(selector[0]); result.z(selector[0])
    if len(result.data) != 3*preflight["B_primitive_actions"]+2*preflight["reflector_primitive_actions"]+4:
        raise AssertionError("Amplified segment count differs from scalar preflight")
    return result


def build_complete(config, method="channel", measure=True):
    preflight = source_preflight(config, method)
    n, _, r, *_ = config.checked()
    qubits = preflight["logical_qubits"]
    circuit = QuantumCircuit(qubits, n if method == "channel" else qubits,
                             name=f"conditioned MPF {method}")
    for wire in range(qubits):
        circuit.reset(wire)
    if config.input_kind == "plus-i":
        circuit.h(0); circuit.s(0)
    body = build_segment(config, amplified=(method == "channel"))
    for _ in range(r if method == "channel" else 1):
        circuit.compose(body, inplace=True)
        if method == "channel":
            for wire in range(n, qubits):
                circuit.reset(wire)
    if measure:
        wires = range(n if method == "channel" else qubits)
        for wire in wires:
            circuit.measure(wire, wire)
    # Preflight counts include final readout; no hidden extra operations.
    expected = preflight["complete_primitive_actions"]-(n if method == "channel" else qubits) * (not measure)
    if len(circuit.data) != expected:
        raise AssertionError(f"Complete count drift: actual {len(circuit.data)}, expected {expected}")
    return circuit


def build_classical_trajectory(config, labels, measure=True):
    n, m, r, time, *_ = config.checked()
    labels = bounded_integers(labels, "label", 0, m-1, MAX_SEGMENTS, exact=r)
    selected, _ = selected_steps(config)
    cost = sum(selected[label] for label in labels)*2*sum(
        _rotation_cost(pauli, False) for pauli, _ in terms(config)) if time else 0
    if cost+2*n+2 > MAX_SOURCE_OPERATIONS:
        raise ValueError("Classical-trajectory materialization exceeds the source cap")
    circuit = QuantumCircuit(n, n, name="signed classical MPF trajectory")
    for wire in range(n):
        circuit.reset(wire)
    if config.input_kind == "plus-i":
        circuit.h(0); circuit.s(0)
    for label in labels:
        _append_strang(circuit, terms(config), time/r, selected[label])
    if measure:
        for wire in range(n):
            circuit.measure(wire, wire)
    return circuit


def draw_classical_schedules(config, seed, trials=16):
    """Bounded exact-rational rejection sampler for the signed branch protocol.

    Conditional on fresh ideal uniform bits it selects |a_j|/alpha exactly.
    A seeded Python stream provides reproducibility, not a certified uniform
    or independent hardware random-bit source.
    """
    _, _, r, *_ = config.checked()
    seed = integer(seed, "seed", 0, (1 << 64)-1)
    trials = integer(trials, "illustrative trials", 1, 128)
    steps, _ = selected_steps(config)
    values = coefficients(steps)
    alpha = sum(map(abs, values))
    probabilities = tuple(abs(a)/alpha for a in values)
    denominator = math.lcm(*(p.denominator for p in probabilities))
    numerators = tuple(p.numerator*(denominator//p.denominator) for p in probabilities)
    if sum(numerators) != denominator or denominator.bit_length() > 4096:
        raise ValueError("The bounded exact probability table is invalid")
    bits = denominator.bit_length()
    rng = random.Random(seed)
    total_bits, rejects = 0, 0
    schedules, product_signs, words = [], [], []
    for _ in range(trials):
        schedule, sign, trial_words = [], 1, []
        for _ in range(r):
            accepted = None
            recorded = []
            for _ in range(64):
                if total_bits+bits > 8_000_000:
                    raise ValueError("Illustrative random-bit reservation exceeded")
                word = rng.getrandbits(bits)
                total_bits += bits
                recorded.append(word)
                if word < denominator:
                    accepted = word
                    break
                rejects += 1
            if accepted is None:
                raise ValueError("Exact branch selection aborted after64 rejected words")
            cumulative = 0
            for label, mass in enumerate(numerators):
                cumulative += mass
                if accepted < cumulative:
                    schedule.append(label)
                    sign *= 1 if values[label] > 0 else -1
                    break
            trial_words.append(recorded)
        schedules.append(schedule)
        product_signs.append(sign)
        words.append(trial_words)
    return {
        "schedules": schedules, "product_signs": product_signs,
        "absolute_estimator_weight": str(alpha**r),
        "probabilities": [str(p) for p in probabilities],
        "common_denominator": str(denominator),
        "word_bit_width": bits, "total_random_bits": total_bits,
        "rejected_words": rejects, "random_words": words, "seed": seed,
        "maximum_rejections_per_pick": 64,
        "ideal_selection_abort_bound_per_pick": "1/18446744073709551616",
        "software_source": "Python random.Random",
        "software_uniformity_or_independence_certified": False,
        "quantum_execution": False,
        "estimator_rule": "alpha**segments * product(sign(a_j)) * measured Z outcome; no clipping",
    }


def counts(circuit):
    result = dict(Counter(item.operation.name for item in circuit.data))
    return {
        "logical_qubits": circuit.num_qubits, "classical_bits": circuit.num_clbits,
        "primitive_actions": len(circuit.data), "gate_counts": result,
        "dependency_depth": circuit.depth(),
        "resets": result.get("reset", 0), "readout_bits": result.get("measure", 0),
        "known_T_Tdagger": result.get("t", 0)+result.get("tdg", 0),
        "unsynthesized_rotation_occurrences": result.get("rz", 0)+result.get("ry", 0),
        "physical_qubits_runtime_or_routing": None,
    }


def resource_plan(config, statistical_error="3/100", statistical_failure="1/200"):
    epsilon = rational(statistical_error, "statistical_error")
    failure = rational(statistical_failure, "statistical_failure")
    # This finite planner binds the exact configured failure rather than
    # applying a generic floating logarithm rounded down.
    if failure != Fraction(1, 200) or not 0 < epsilon < 1:
        raise ValueError("This source profile fixes statistical failure to1/200")
    # exp(6)>400 is proved by a finite positive rational series.
    if sum((Fraction(6)**j/math.factorial(j) for j in range(19)), Fraction()) <= 400:
        raise AssertionError("Rational logarithm upper witness failed")
    channel = error_contract(config, "channel")
    classical = error_contract(config, "classical")
    samples = ceil_fraction(Fraction(12)/epsilon**2)
    signed_range = Fraction(classical["estimator_absolute_range"]) if classical["eligible"] else None
    classical_samples = None if signed_range is None else ceil_fraction(12*signed_range*signed_range/epsilon**2)
    return {
        "unconditional_channel": channel, "classical_signed_channel": classical,
        "statistical_error": str(epsilon), "statistical_failure": str(failure),
        "rational_log_upper": "6", "unconditional_full_trials": samples,
        "classical_full_trials": classical_samples,
        "all_trials_fresh": True, "allocated_trials_executed": False,
        "missing": ["IEEE/rotation-loader error certification", "native rotation synthesis",
                    "physical faults/factories/routing", "reset/controller/readout durations"],
    }
