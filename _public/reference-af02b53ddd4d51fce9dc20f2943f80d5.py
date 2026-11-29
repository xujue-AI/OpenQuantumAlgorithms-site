# SPDX-License-Identifier: MIT
"""Independent bounded reference for structured repeated-midpoint access.

Authoring is not execution evidence.  This module never imports the model,
native compiler, circuit builder, SDK or a generated word table.  It reads
declared scalars and descriptor attributes; all NumPy/SciPy imports occur only
after local scalar, array and cumulative-work admission.  Those local checks
do not replace a fresh externally reviewed source/runtime/job admission.

The intended structured completion is defined on initially zero comparator
trace and clean helpers.  Logical selectors may be occupied.  The reference
retains every physical output row, but asserts no ideal reflection theorem on
arbitrary dirty helpers.  Native replay can separately check a finite full
operator.  Fixed T/Tdg are ideal discrete gates, not binary64 pi rotations.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from fractions import Fraction
import math
import os

MAX_KERNEL_WIRES = 12
MAX_FULL_OPERATOR_WIRES = 6
MAX_ARRAY_ENTRIES = 4096
MAX_CLEAN_ARRAY_ENTRIES = 16384
MAX_PRIMITIVES = 200000
MAX_LOGICAL_REFERENCE_BITS = 6
MAX_INVOCATION_UPDATES = 180000000
BUDGET_ENVIRONMENT = "STRUCTURED_DYSON_REFERENCE_MAX_UPDATES"
_DEFAULT_BUDGET = None


class ReferenceRefusal(ValueError):
    """The declared finite reference or replay scope was exceeded."""


def _integer(value, name, low, high):
    if type(value) is not int or not low <= value <= high:
        raise ReferenceRefusal(f"{name} must be an integer in [{low},{high}]")
    return value


def _exact(value, name):
    if type(value) is int:
        value = Fraction(value)
    if type(value) is not Fraction:
        raise ReferenceRefusal(f"{name} requires an exact integer or Fraction")
    if abs(value) > 8 or max(abs(value.numerator).bit_length(), value.denominator.bit_length()) > 128:
        raise ReferenceRefusal(f"{name} exceeds the rational-input admission")
    return value


@dataclass
class ReplayBudget:
    """Per-invocation declared work, not measured FLOPs or an error certificate."""

    maximum: int = MAX_INVOCATION_UPDATES
    primitive_updates: int = field(default=0, init=False)
    reference_work: int = field(default=0, init=False)
    literal_calls: int = field(default=0, init=False)
    reference_calls: int = field(default=0, init=False)

    def __post_init__(self):
        _integer(self.maximum, "work maximum", 1, MAX_INVOCATION_UPDATES)

    @classmethod
    def from_environment(cls):
        text = os.environ.get(BUDGET_ENVIRONMENT)
        if text is None:
            return cls()
        if not text or len(text) > 9 or not text.isascii() or not text.isdecimal():
            raise ReferenceRefusal("reference budget environment must be a bounded integer")
        return cls(int(text))

    @property
    def consumed(self):
        return self.primitive_updates + self.reference_work

    def record(self):
        return {"maximum": self.maximum, "consumed": self.consumed,
                "primitive_updates": self.primitive_updates,
                "reference_work_upper_estimate": self.reference_work,
                "literal_calls": self.literal_calls, "reference_calls": self.reference_calls,
                "primitive_slot_rule": "len(operations)*2**n_qubits*column_count",
                "wall_cpu_limits_supplied_externally": True,
                "measured_FLOPs": False, "floating_error_certified": False}


def _budget(value):
    global _DEFAULT_BUDGET
    if value is None:
        if _DEFAULT_BUDGET is None:
            _DEFAULT_BUDGET = ReplayBudget.from_environment()
        return _DEFAULT_BUDGET
    if type(value) is not ReplayBudget:
        raise ReferenceRefusal("budget must be a reference-owned ReplayBudget")
    return value


def _reserve(budget, literal=0, reference=0, literal_call=False, reference_call=False):
    _integer(literal, "literal reservation", 0, MAX_INVOCATION_UPDATES)
    _integer(reference, "reference reservation", 0, MAX_INVOCATION_UPDATES)
    invocation, caller = _budget(None), _budget(budget)
    ledgers = (invocation,) if invocation is caller else (invocation, caller)
    for ledger in ledgers:
        _integer(ledger.maximum, "work maximum", 1, MAX_INVOCATION_UPDATES)
        if ledger.consumed + literal + reference > ledger.maximum:
            raise ReferenceRefusal("cumulative primitive/reference work budget exceeded")
    for ledger in ledgers:
        ledger.primitive_updates += literal
        ledger.reference_work += reference
        ledger.literal_calls += int(literal_call)
        ledger.reference_calls += int(reference_call)


def invocation_budget_record():
    return _budget(None).record()


@dataclass(frozen=True)
class Primitive:
    name: str
    wires: tuple[int, ...]
    angle: float | None = None


@dataclass(frozen=True)
class LiteralProgram:
    name: str
    n_qubits: int
    operations: tuple
    global_phase: float = 0.0


def _program(program, max_primitives):
    _integer(max_primitives, "primitive cap", 0, MAX_PRIMITIVES)
    width = _integer(getattr(program, "n_qubits", None), "kernel wires", 1, MAX_KERNEL_WIRES)
    operations = getattr(program, "operations", None)
    if type(operations) is not tuple or len(operations) > max_primitives:
        raise ReferenceRefusal("a bounded immutable operation tuple is required")
    phase = getattr(program, "global_phase", None)
    if type(phase) is not float or not math.isfinite(phase) or abs(phase) > 1000000:
        raise ReferenceRefusal("a finite bounded binary64 global phase is required")
    rotations, fixed = {"ry", "rz", "p"}, {"h", "x", "z", "s", "sdg", "t", "tdg", "cx"}
    for op in operations:
        name, wires, angle = getattr(op, "name", None), getattr(op, "wires", None), getattr(op, "angle", None)
        if type(name) is not str or name not in rotations | fixed:
            raise ReferenceRefusal("unsupported or opaque primitive")
        arity = 2 if name == "cx" else 1
        if (type(wires) is not tuple or len(wires) != arity or len(set(wires)) != arity
                or any(type(w) is not int or not 0 <= w < width for w in wires)):
            raise ReferenceRefusal("invalid little-endian primitive operands")
        if name in rotations:
            if type(angle) is not float or not math.isfinite(angle) or abs(angle) > 1000000:
                raise ReferenceRefusal("rotation needs a finite bounded binary64 angle")
        elif angle is not None:
            raise ReferenceRefusal("fixed discrete primitive must have no angle")
    return width, operations, phase


def _indices(indices, dimension, maximum):
    if (type(indices) is not tuple or not indices or len(set(indices)) != len(indices)
            or any(type(i) is not int or not 0 <= i < dimension for i in indices)):
        raise ReferenceRefusal("nonempty distinct bounded input columns are required")
    if len(indices) == dimension and dimension > 1 << MAX_FULL_OPERATOR_WIRES:
        raise ReferenceRefusal("full operators are confined to six wires")
    if dimension * len(indices) > maximum:
        raise ReferenceRefusal("input columns exceed their distinct array admission")
    return indices


def clean_input_indices(n_data, n_qubits, *, control_wire=None):
    """Independent all-data/all-control map with every workspace bit zero."""
    _integer(n_data, "clean data wires", 1, 2)
    _integer(n_qubits, "clean kernel wires", n_data, MAX_KERNEL_WIRES)
    if control_wire is not None:
        _integer(control_wire, "outer control", n_data, n_qubits - 1)
        if control_wire != n_qubits - 1:
            raise ReferenceRefusal("external control must be the highest wire")
    data = tuple(range(1 << n_data))
    return data if control_wire is None else data + tuple((1 << control_wire) + i for i in data)


def _native_action(state, operations, phase, np):
    rows = np.arange(state.shape[0], dtype=np.int64)
    half_root = 1 / math.sqrt(2)
    t_phase = complex(half_root, half_root)
    for op in operations:
        name, wires, theta = op.name, op.wires, op.angle
        if name == "cx":
            control, target = wires
            lo = rows[(((rows >> control) & 1) == 1) & (((rows >> target) & 1) == 0)]
            hi = lo ^ (1 << target)
            saved = state[lo].copy()
            state[lo], state[hi] = state[hi], saved
            continue
        target = wires[0]
        lo = rows[((rows >> target) & 1) == 0]
        hi = lo | (1 << target)
        a, b = state[lo].copy(), state[hi].copy()
        if name == "h":
            state[lo], state[hi] = half_root * (a + b), half_root * (a - b)
        elif name == "x":
            state[lo], state[hi] = b, a
        elif name == "z":
            state[hi] = -b
        elif name == "s":
            state[hi] = 1j * b
        elif name == "sdg":
            state[hi] = -1j * b
        elif name == "t":
            state[hi] = t_phase * b
        elif name == "tdg":
            state[hi] = t_phase.conjugate() * b
        elif name == "p":
            state[hi] = complex(math.cos(theta), math.sin(theta)) * b
        elif name == "rz":
            p = complex(math.cos(theta / 2), math.sin(theta / 2))
            state[lo], state[hi] = p.conjugate() * a, p * b
        elif name == "ry":
            c, s = math.cos(theta / 2), math.sin(theta / 2)
            state[lo], state[hi] = c * a - s * b, s * a + c * b
    if phase:
        state *= complex(math.cos(phase), math.sin(phase))
    return state


def _literal_columns(program, indices, budget, max_primitives, maximum):
    width, operations, phase = _program(program, max_primitives)
    dimension = 1 << width
    _indices(indices, dimension, maximum)
    _reserve(budget, len(operations) * dimension * len(indices),
             dimension * len(indices) if phase else 0, literal_call=True)
    import numpy as np

    state = np.zeros((dimension, len(indices)), dtype=complex)
    state[list(indices), np.arange(len(indices))] = 1
    return _native_action(state, operations, phase, np)


def literal_columns(program, indices, *, budget=None, max_primitives=MAX_PRIMITIVES):
    """Generic occupied-input columns, at most 4096 entries in total."""
    return _literal_columns(program, indices, budget, max_primitives, MAX_ARRAY_ENTRIES)


def literal_clean_columns(program, n_data, *, control_wire=None, budget=None, max_primitives=MAX_PRIMITIVES):
    """The separately proposed <=16384-entry complete clean-input schedule."""
    width = _integer(getattr(program, "n_qubits", None), "clean kernel wires", 1, MAX_KERNEL_WIRES)
    indices = clean_input_indices(n_data, width, control_wire=control_wire)
    return _literal_columns(program, indices, budget, max_primitives, MAX_CLEAN_ARRAY_ENTRIES)


def literal_operator(program, *, budget=None, max_primitives=MAX_PRIMITIVES):
    width = _integer(getattr(program, "n_qubits", None), "full operator wires", 1, MAX_FULL_OPERATOR_WIRES)
    return literal_columns(program, tuple(range(1 << width)), budget=budget, max_primitives=max_primitives)


def _literal_apply(program, columns, budget, max_primitives, maximum, expected_columns=None):
    width, operations, phase = _program(program, max_primitives)
    shape, dimension = getattr(columns, "shape", None), 1 << width
    if (type(shape) is not tuple or len(shape) != 2 or shape[0] != dimension
            or not 1 <= shape[1] <= dimension or shape[0] * shape[1] > maximum
            or (expected_columns is not None and shape[1] != expected_columns)):
        raise ReferenceRefusal("coherent columns exceed their declared array scope")
    if shape[1] == dimension and width > MAX_FULL_OPERATOR_WIRES:
        raise ReferenceRefusal("full coherent operators are confined to six wires")
    _reserve(budget, len(operations) * dimension * shape[1],
             dimension * shape[1] if phase else 0, literal_call=True)
    import numpy as np

    if type(columns) is not np.ndarray or not np.all(np.isfinite(columns)):
        raise ReferenceRefusal("finite NumPy coherent columns are required")
    return _native_action(columns.astype(complex, copy=True), operations, phase, np)


def literal_apply(program, columns, *, budget=None, max_primitives=MAX_PRIMITIVES):
    return _literal_apply(program, columns, budget, max_primitives, MAX_ARRAY_ENTRIES)


def literal_apply_isometry(program, columns, n_data, *, control_wire=None, budget=None, max_primitives=MAX_PRIMITIVES):
    """Apply again to all retained rows of an admitted clean-origin isometry.

    Output leakage is deliberately not zeroed or normalized.  The column count
    must remain the complete all-data/all-control clean-input count.
    """
    width = _integer(getattr(program, "n_qubits", None), "clean kernel wires", 1, MAX_KERNEL_WIRES)
    count = len(clean_input_indices(n_data, width, control_wire=control_wire))
    return _literal_apply(program, columns, budget, max_primitives, MAX_CLEAN_ARRAY_ENTRIES, count)


def descriptor_inverse(program):
    width, operations, phase = _program(program, MAX_PRIMITIVES)
    exchange = {"s": "sdg", "sdg": "s", "t": "tdg", "tdg": "t"}
    result = tuple(Primitive(exchange.get(op.name, op.name), op.wires,
                             None if op.angle is None else -op.angle)
                   for op in reversed(operations))
    return LiteralProgram("literal realized inverse", width, result, -phase)


@dataclass(frozen=True)
class ReferenceConfig:
    n_data: int = 1
    omega: Fraction = Fraction(2)
    g: Fraction = Fraction(1, 5)
    edge: Fraction = Fraction()
    t: Fraction = Fraction(1, 16)
    segments: int = 1
    grid: int = 2
    degree: int = 2

    @property
    def tau(self):
        return self.t / self.segments


def _configuration(value):
    fields = {name: getattr(value, name, None) for name in
              ("n_data", "omega", "g", "edge", "t", "segments", "grid", "degree")}
    for name, low, high in (("n_data", 1, 2), ("segments", 1, 64), ("grid", 1, 16), ("degree", 0, 2)):
        fields[name] = _integer(fields[name], name, low, high)
    if fields["grid"] & (fields["grid"] - 1):
        raise ReferenceRefusal("structured reference requires a power-of-two grid")
    for name in ("omega", "g", "edge", "t"):
        fields[name] = _exact(fields[name], name)
    if fields["t"] < 0:
        raise ReferenceRefusal("reference time must be nonnegative")
    config = ReferenceConfig(**fields)
    if config.t and _terms(config):
        a = _lambda(config) * config.tau
        mass = sum((a ** k / math.factorial(k) for k in range(config.degree + 1)), Fraction())
        if mass > 2:
            raise ReferenceRefusal("normalization-two mass admission failed")
    return config


def _terms(config):
    terms = [(config.g, (wire,)) for wire in range(config.n_data) if config.g]
    terms += [(config.edge, (wire, wire + 1)) for wire in range(config.n_data - 1) if config.edge]
    return tuple(terms)


def _lambda(config):
    return config.n_data * abs(config.g) + (config.n_data - 1) * abs(config.edge)


def factor_probabilities(value):
    """Exact independent degree/term factor probabilities, with no word table."""
    config = _configuration(value)
    terms, lam = _terms(config), _lambda(config)
    if not config.t or not terms:
        return {"shortcut": True, "degree": (Fraction(1),), "term": (Fraction(1),), "mass": Fraction(1)}
    a = lam * config.tau
    natural = tuple(a ** k / math.factorial(k) for k in range(config.degree + 1))
    mass = sum(natural, Fraction())
    degree = tuple(weight / 2 for weight in natural) + ((2 - mass) / 4,) * 2
    degree += (Fraction(),) * ((1 << (len(degree) - 1).bit_length()) - len(degree))
    term = tuple(abs(coefficient) / lam for coefficient, _ in terms)
    term += (Fraction(),) * ((1 << (len(term) - 1).bit_length()) - len(term))
    if sum(degree, Fraction()) != 1 or sum(term, Fraction()) != 1:
        raise ReferenceRefusal("independent factor normalization differs")
    return {"shortcut": False, "degree": degree, "term": term, "mass": mass}


def _matrix_inputs(config, np):
    dimension = 1 << config.n_data
    a = np.zeros((dimension, dimension), dtype=complex)
    b = np.zeros_like(a)
    paulis = []
    for index in range(dimension):
        a[index, index] = float(config.omega * sum(1 - 2 * ((index >> q) & 1)
                                                 for q in range(config.n_data)))
    for coefficient, support in _terms(config):
        matrix = np.zeros_like(a)
        mask = sum(1 << q for q in support)
        for column in range(dimension):
            matrix[column ^ mask, column] = 1
        b += float(coefficient) * matrix
        paulis.append(matrix)
    return a, b, tuple(paulis)


def _fast(config, time, np):
    phases = []
    for index in range(1 << config.n_data):
        theta = float(config.omega * time * sum(1 - 2 * ((index >> q) & 1)
                                               for q in range(config.n_data)))
        phases.append(complex(math.cos(theta), -math.sin(theta)))
    return np.diag(phases)


def dense_hamiltonian(value, *, budget=None):
    config = _configuration(value)
    d = 1 << config.n_data
    _reserve(budget, reference=4 * d * d * (1 + len(_terms(config))), reference_call=True)
    import numpy as np

    a, b, _ = _matrix_inputs(config, np)
    return a + b


def finite_polynomial(value, *, budget=None):
    """Independent per-cell exponential coefficient convolution by total degree."""
    config = _configuration(value)
    d, kmax = 1 << config.n_data, config.degree
    _reserve(budget, reference=config.grid * (kmax + 1) ** 2 * d ** 3, reference_call=True)
    import numpy as np

    identity = np.eye(d, dtype=complex)
    _, b, _ = _matrix_inputs(config, np)
    coefficients = [identity] + [np.zeros_like(identity) for _ in range(kmax)]
    h = config.tau / config.grid
    for cell in range(config.grid):
        fast = _fast(config, config.tau * Fraction(2 * cell + 1, 2 * config.grid), np)
        bj = fast.conj().T @ b @ fast
        local = [identity]
        for degree in range(1, kmax + 1):
            local.append((-1j * float(h) / degree) * bj @ local[-1])
        previous = coefficients
        coefficients = [sum((local[degree] @ previous[total - degree]
                             for degree in range(total + 1)), np.zeros_like(identity))
                        for total in range(kmax + 1)]
    return sum(coefficients, np.zeros_like(identity))


def continuous_target(value, *, total=True, budget=None):
    config = _configuration(value)
    if type(total) is not bool:
        raise ReferenceRefusal("total must be boolean")
    d = 1 << config.n_data
    _reserve(budget, reference=64 * d ** 3, reference_call=True)
    import numpy as np
    from scipy.linalg import expm

    a, b, _ = _matrix_inputs(config, np)
    return expm(-1j * float(config.t if total else config.tau) * (a + b))


def ordered_midpoint_target(value, *, total=True, budget=None):
    config = _configuration(value)
    if type(total) is not bool:
        raise ReferenceRefusal("total must be boolean")
    d = 1 << config.n_data
    _reserve(budget, reference=(64 * config.grid + config.segments) * d ** 3, reference_call=True)
    import numpy as np
    from scipy.linalg import expm

    _, b, _ = _matrix_inputs(config, np)
    interaction = np.eye(d, dtype=complex)
    h = config.tau / config.grid
    for cell in range(config.grid):
        fast = _fast(config, config.tau * Fraction(2 * cell + 1, 2 * config.grid), np)
        bj = fast.conj().T @ b @ fast
        interaction = expm(-1j * float(h) * bj) @ interaction
    segment = _fast(config, config.tau, np) @ interaction
    result = np.eye(d, dtype=complex)
    for _ in range(config.segments if total else 1):
        result = segment @ result
    return result


@dataclass(frozen=True)
class ReferenceLayout:
    """Reference-owned physical map; the model is not imported to validate it."""

    n_qubits: int
    data_wires: tuple[int, ...]
    degree_wires: tuple[int, ...]
    clock_registers: tuple[tuple[int, ...], ...]
    term_registers: tuple[tuple[int, ...], ...]
    trace_wires: tuple[int, ...]
    helper_wires: tuple[int, ...]
    control_wire: int | None = None

    @property
    def logical_wires(self):
        return self.degree_wires + tuple(w for register in self.clock_registers for w in register) + tuple(
            w for register in self.term_registers for w in register)

    @property
    def clean_work_wires(self):
        return self.trace_wires + self.helper_wires


def _layout(value, config):
    if type(value) is not ReferenceLayout:
        raise ReferenceRefusal("a reference-owned explicit layout is required")
    _integer(value.n_qubits, "physical reference wires", config.n_data, MAX_KERNEL_WIRES)
    fields = (value.data_wires, value.degree_wires, value.trace_wires, value.helper_wires)
    if any(type(register) is not tuple for register in fields):
        raise ReferenceRefusal("role wire lists must be immutable tuples")
    if (type(value.clock_registers) is not tuple or type(value.term_registers) is not tuple
            or any(type(register) is not tuple for register in value.clock_registers + value.term_registers)):
        raise ReferenceRefusal("clock/term registers must be immutable tuple pairs")
    logical, work = value.logical_wires, value.clean_work_wires
    control = () if value.control_wire is None else (value.control_wire,)
    wires = value.data_wires + logical + work + control
    if (len(wires) != value.n_qubits or len(set(wires)) != len(wires)
            or any(type(w) is not int or not 0 <= w < value.n_qubits for w in wires)
            or value.data_wires != tuple(range(config.n_data))
            or logical != tuple(range(config.n_data, config.n_data + len(logical)))):
        raise ReferenceRefusal("roles must cover disjoint little-endian data/logical/work/control wires")
    if value.control_wire is not None and value.control_wire != value.n_qubits - 1:
        raise ReferenceRefusal("external control must be highest")
    if len(logical) > MAX_LOGICAL_REFERENCE_BITS:
        raise ReferenceRefusal("bounded intended completion admits at most six logical selector bits")
    shortcut = not config.t or not _terms(config)
    if shortcut:
        if logical or work or value.clock_registers or value.term_registers:
            raise ReferenceRefusal("shortcuts must not claim unused selector/work registers")
        return value
    q = config.grid.bit_length() - 1
    term_bits = (len(_terms(config)) - 1).bit_length()
    degree_bits = (config.degree + 2).bit_length()
    if (len(value.degree_wires) != degree_bits
            or len(value.clock_registers) != config.degree
            or len(value.term_registers) != config.degree
            or any(len(register) != q for register in value.clock_registers)
            or any(len(register) != term_bits for register in value.term_registers)):
        raise ReferenceRefusal("factor register widths differ from independent input admission")
    return value


def _read_register(index, wires):
    return sum(((index >> wire) & 1) << bit for bit, wire in enumerate(wires))


def _tree_rotations(probabilities, wires):
    """Binary-tree completion, independent of the source Gray-Walsh sequence."""
    result = []
    for local_target in range(len(wires) - 1, -1, -1):
        span = 1 << local_target
        higher = wires[local_target + 1:]
        for prefix in range(1 << len(higher)):
            start = prefix << (local_target + 1)
            left = sum(probabilities[start:start + span], Fraction())
            right = sum(probabilities[start + span:start + 2 * span], Fraction())
            mass = left + right
            theta = 0.0 if not mass else 2 * math.atan2(math.sqrt(float(right / mass)),
                                                      math.sqrt(float(left / mass)))
            if mass and ((left and not float(left / mass)) or (right and not float(right / mass))):
                raise ReferenceRefusal("positive conditional probability underflows binary64")
            result.append((wires[local_target], higher, prefix, theta))
    return tuple(result)


def _pair_rotation(state, target, controls, prefix, theta, np):
    rows = np.arange(state.shape[0], dtype=np.int64)
    selected = ((rows >> target) & 1) == 0
    for bit, control in enumerate(controls):
        selected &= ((rows >> control) & 1) == ((prefix >> bit) & 1)
    lo = rows[selected]
    hi = lo | (1 << target)
    a, b = state[lo].copy(), state[hi].copy()
    c, s = math.cos(theta / 2), math.sin(theta / 2)
    state[lo], state[hi] = c * a - s * b, s * a + c * b


def _prepare_rotations(config, layout):
    factors = factor_probabilities(config)
    rotations = list(_tree_rotations(factors["degree"], layout.degree_wires))
    for register in layout.clock_registers:
        # H is a complete unitary, not an RY(pi/2) completion.
        rotations.extend((wire, (), 0, None) for wire in register)
    for register in layout.term_registers:
        rotations.extend(_tree_rotations(factors["term"], register))
    return tuple(rotations)


def _prepare_action(state, rotations, np, inverse=False):
    sequence = reversed(rotations) if inverse else rotations
    for target, controls, prefix, theta in sequence:
        if theta is None:
            rows = np.arange(state.shape[0], dtype=np.int64)
            lo = rows[((rows >> target) & 1) == 0]
            hi = lo | (1 << target)
            a, b = state[lo].copy(), state[hi].copy()
            state[lo], state[hi] = (a + b) / math.sqrt(2), (a - b) / math.sqrt(2)
        else:
            _pair_rotation(state, target, controls, prefix, -theta if inverse else theta, np)


def _selected_blocks(config, layout, np):
    """Bounded logical-label completion; no producer order/sort table is read."""
    d, labels = 1 << config.n_data, 1 << len(layout.logical_wires)
    identity = np.eye(d, dtype=complex)
    _, _, paulis = _matrix_inputs(config, np)
    terms = _terms(config)
    blocks = []
    for label in range(labels):
        basis = label << config.n_data
        degree = _read_register(basis, layout.degree_wires)
        if degree == config.degree + 1:
            blocks.append(identity.copy())
            continue
        if degree == config.degree + 2:
            blocks.append(-identity)
            continue
        if degree > config.degree:
            blocks.append(identity.copy())
            continue
        tokens = [(_read_register(basis, layout.clock_registers[slot]),
                   _read_register(basis, layout.term_registers[slot]), slot)
                  for slot in range(degree)]
        # Python's stable sort supplies the independent equal-time convention.
        tokens.sort(key=lambda token: token[0])
        product, sign = identity.copy(), 1
        for cell, term, _ in tokens:
            time = config.tau * Fraction(2 * cell + 1, 2 * config.grid)
            fast = _fast(config, time, np)
            selected = identity if term >= len(terms) else paulis[term]
            if term < len(terms) and terms[term][0] < 0:
                sign *= -1
            product = (fast.conj().T @ selected @ fast) @ product
        blocks.append(((-1j) ** degree) * sign * product)
    return tuple(blocks)


def _select_action(state, blocks, d, controlled, inverse=False):
    logical_dimension = len(blocks)
    branch = 1 if controlled else 0
    view = state.reshape(2 if controlled else 1, logical_dimension, d, state.shape[1])
    for label, block in enumerate(blocks):
        matrix = block.conj().T if inverse else block
        view[branch, label] = matrix @ view[branch, label]


def _reflection_action(state, data_dimension, logical_dimension, controlled):
    for branch in range(2 if controlled else 1):
        start = branch * logical_dimension * data_dimension
        state[start:start + data_dimension] *= -1


def _w_action(state, rotations, blocks, d, controlled, np, inverse=False):
    _prepare_action(state, rotations, np)
    _select_action(state, blocks, d, controlled, inverse)
    _prepare_action(state, rotations, np, inverse=True)


def _intended_action(config, layout, state, stage, np):
    controlled = layout.control_wire is not None
    d, logical_dimension = 1 << config.n_data, 1 << len(layout.logical_wires)
    if not config.t:
        return state
    boundary = _fast(config, config.tau, np)
    if not _terms(config):
        if stage in {"lab_segment", "evolution"}:
            branch = 1 if controlled else 0
            view = state.reshape(2 if controlled else 1, d, state.shape[1])
            for _ in range(config.segments if stage == "evolution" else 1):
                view[branch] = boundary @ view[branch]
        return state
    rotations = _prepare_rotations(config, layout)
    blocks = _selected_blocks(config, layout, np)
    if stage == "prepare":
        _prepare_action(state, rotations, np)
    elif stage == "select":
        _select_action(state, blocks, d, controlled)
    elif stage == "reflection":
        _reflection_action(state, d, logical_dimension, controlled)
    elif stage == "block_encoding":
        _w_action(state, rotations, blocks, d, controlled, np)
    else:
        for _ in range(config.segments if stage == "evolution" else 1):
            _w_action(state, rotations, blocks, d, controlled, np)
            _reflection_action(state, d, logical_dimension, controlled)
            _w_action(state, rotations, blocks, d, controlled, np, inverse=True)
            _reflection_action(state, d, logical_dimension, controlled)
            _w_action(state, rotations, blocks, d, controlled, np)
            if controlled:
                state[logical_dimension * d:] *= -1
            else:
                state *= -1
            if stage in {"lab_segment", "evolution"}:
                view = state.reshape(2 if controlled else 1, logical_dimension, d, state.shape[1])
                for label in range(logical_dimension):
                    branch = 1 if controlled else 0
                    view[branch, label] = boundary @ view[branch, label]
    return state


def independent_columns(value, explicit_layout, indices, *, stage="evolution", budget=None):
    """Intended completion on occupied logical selectors with work initially zero."""
    config = _configuration(value)
    layout = _layout(explicit_layout, config)
    if stage not in {"prepare", "clock_sort", "select", "reflection", "block_encoding", "oaa", "lab_segment", "evolution"}:
        raise ReferenceRefusal("unknown intended component stage")
    full_dimension = 1 << layout.n_qubits
    clean = clean_input_indices(config.n_data, layout.n_qubits, control_wire=layout.control_wire)
    maximum = MAX_CLEAN_ARRAY_ENTRIES if indices == clean else MAX_ARRAY_ENTRIES
    _indices(indices, full_dimension, maximum)
    work_mask = sum(1 << wire for wire in layout.clean_work_wires)
    if any(index & work_mask for index in indices):
        raise ReferenceRefusal("intended completion requires zero trace and clean helpers")
    if stage == "clock_sort":
        return _independent_sort_columns(config, layout, indices, budget)
    logical_width = config.n_data + len(layout.logical_wires)
    bare, branches = 1 << logical_width, 2 if layout.control_wire is not None else 1
    reduced_dimension = bare * branches
    reduced_indices = tuple((index & (bare - 1)) + (bare if layout.control_wire is not None
                             and (index >> layout.control_wire) & 1 else 0) for index in indices)
    steps = config.segments if stage == "evolution" else 1
    reservation = steps * (32 * (len(layout.logical_wires) + config.degree + 1) * reduced_dimension * len(indices)
                           + 64 * (1 << len(layout.logical_wires)) * (1 << config.n_data) ** 3)
    _reserve(budget, reference=reservation, reference_call=True)
    import numpy as np

    state = np.zeros((reduced_dimension, len(indices)), dtype=complex)
    state[list(reduced_indices), np.arange(len(indices))] = 1
    _intended_action(config, layout, state, stage, np)
    result = np.zeros((full_dimension, len(indices)), dtype=complex)
    result[:bare] = state[:bare]
    if branches == 2:
        result[1 << layout.control_wire:(1 << layout.control_wire) + bare] = state[bare:]
    return result


def independent_clean_columns(value, explicit_layout, *, stage="evolution", budget=None):
    config = _configuration(value)
    layout = _layout(explicit_layout, config)
    return independent_columns(config, layout, clean_input_indices(config.n_data, layout.n_qubits,
                               control_wire=layout.control_wire), stage=stage, budget=budget)


def independent_reduced_operator(value, explicit_layout, *, stage="evolution", budget=None):
    """Complete reduced logical operator at <=6 wires; helpers are not simulated."""
    config = _configuration(value)
    layout = _layout(explicit_layout, config)
    if stage not in {"prepare", "select", "reflection", "block_encoding", "oaa", "lab_segment", "evolution"}:
        raise ReferenceRefusal("unknown reduced component stage or retained-trace sort request")
    width = config.n_data + len(layout.logical_wires) + int(layout.control_wire is not None)
    _integer(width, "reduced full operator wires", 1, MAX_FULL_OPERATOR_WIRES)
    dimension = 1 << width
    steps = config.segments if stage == "evolution" else 1
    _reserve(budget, reference=steps * 64 * (len(layout.logical_wires) + config.degree + 1) * dimension ** 2,
             reference_call=True)
    import numpy as np

    state = np.eye(dimension, dtype=complex)
    return _intended_action(config, layout, state, stage, np)


def target_isometry(value, n_qubits, *, control_wire=None, midpoint=False, budget=None):
    config = _configuration(value)
    if type(midpoint) is not bool:
        raise ReferenceRefusal("midpoint must be boolean")
    indices = clean_input_indices(config.n_data, n_qubits, control_wire=control_wire)
    _indices(indices, 1 << n_qubits, MAX_CLEAN_ARRAY_ENTRIES)
    target = ordered_midpoint_target(config, budget=budget) if midpoint else continuous_target(config, budget=budget)
    import numpy as np

    d = 1 << config.n_data
    result = np.zeros((1 << n_qubits, len(indices)), dtype=complex)
    if control_wire is None:
        result[:d] = target
    else:
        result[:d, :d] = np.eye(d, dtype=complex)
        result[1 << control_wire:(1 << control_wire) + d, d:] = target
    return result


def _array(value, np, *, clean=False):
    maximum = MAX_CLEAN_ARRAY_ENTRIES if clean else MAX_ARRAY_ENTRIES
    if (type(value) is not np.ndarray or value.ndim != 2 or min(value.shape) < 1
            or value.size > maximum or (clean and value.shape[1] > 8)
            or not np.all(np.isfinite(value))):
        raise ReferenceRefusal("finite bounded two-dimensional array required")
    return value


def spectral_error(left, right, *, clean=False, budget=None):
    if type(clean) is not bool:
        raise ReferenceRefusal("clean comparison scope must be boolean")
    shape = getattr(left, "shape", None)
    if type(shape) is not tuple or len(shape) != 2 or min(shape) < 1:
        raise ReferenceRefusal("a bounded matrix shape is required")
    maximum = MAX_CLEAN_ARRAY_ENTRIES if clean else MAX_ARRAY_ENTRIES
    if (shape[0] * shape[1] > maximum or (clean and shape[1] > 8)
            or getattr(right, "shape", None) != shape):
        raise ReferenceRefusal("spectral comparison exceeds its equal-shape array admission")
    _reserve(budget, reference=64 * shape[0] * shape[1] * min(shape), reference_call=True)
    import numpy as np

    _array(left, np, clean=clean)
    _array(right, np, clean=clean)
    return float(np.linalg.svd(left - right, compute_uv=False)[0])


def max_entry_error(left, right, *, clean=False, budget=None):
    """Maximum absolute entry discrepancy for raw saved-array equality only.

    This is not an operator norm, an isometry error or a backend certificate.
    The clean flag selects the separately admitted complete clean-array shape
    ceiling; the caller must already authenticate its canonical column map.
    Exact reference/isometry metrics retain their separate SVD calculations.
    """
    if type(clean) is not bool:
        raise ReferenceRefusal("clean comparison scope must be boolean")
    shape = getattr(left, "shape", None)
    if (type(shape) is not tuple or len(shape) != 2
            or any(type(size) is not int or size < 1 for size in shape)):
        raise ReferenceRefusal("a bounded matrix shape is required")
    maximum = MAX_CLEAN_ARRAY_ENTRIES if clean else MAX_ARRAY_ENTRIES
    entries = shape[0] * shape[1]
    if (entries > maximum or (clean and shape[1] > 8)
            or getattr(right, "shape", None) != shape):
        raise ReferenceRefusal("entry comparison exceeds its equal-shape array admission")
    _reserve(budget, reference=8 * entries, reference_call=True)
    import numpy as np

    if (type(left) is not np.ndarray or type(right) is not np.ndarray
            or left.dtype.kind != "c" or right.dtype.kind != "c"):
        raise ReferenceRefusal("finite complex NumPy arrays are required")
    _array(left, np, clean=clean)
    _array(right, np, clean=clean)
    error = float(np.max(np.abs(left - right)))
    if not math.isfinite(error):
        raise ReferenceRefusal("finite entrywise discrepancy is required")
    return error


def clean_isometry_metrics(observed, target, clean_rows, *, budget=None):
    shape = getattr(observed, "shape", None)
    if type(shape) is not tuple or len(shape) != 2 or getattr(target, "shape", None) != shape:
        raise ReferenceRefusal("isometry arrays need equal bounded shapes")
    _indices(clean_rows, shape[0], MAX_CLEAN_ARRAY_ENTRIES)
    if (len(clean_rows) != shape[1] or shape[1] > 8
            or shape[0] * shape[1] > MAX_CLEAN_ARRAY_ENTRIES):
        raise ReferenceRefusal("all clean columns must be retained")
    _reserve(budget, reference=128 * shape[0] * shape[1] ** 2, reference_call=True)
    import numpy as np

    _array(observed, np, clean=True)
    _array(target, np, clean=True)
    mask = np.ones(shape[0], dtype=bool)
    mask[list(clean_rows)] = False
    leakage = observed[mask]
    effect = leakage.conj().T @ leakage
    leakage_norm = 0.0 if not leakage.size else float(np.linalg.svd(leakage, compute_uv=False)[0])
    return {"input_isometry_max_singular_error": spectral_error(observed, target, clean=True, budget=budget),
            "signal_max_singular_error": spectral_error(observed[list(clean_rows)], target[list(clean_rows)], budget=budget),
            "leakage_amplitude_max_singular": leakage_norm,
            "leakage_probability_operator_upper_diagnostic": leakage_norm ** 2,
            "leakage_effect": effect, "all_workspace_output_rows_retained": True,
            "phase_alignment_or_postselection": False, "floating_error_certified": False}


def clean_work_metrics(observed, work_wires, *, budget=None):
    shape = getattr(observed, "shape", None)
    if (type(shape) is not tuple or len(shape) != 2 or shape[1] > 8
            or shape[0] * shape[1] > MAX_CLEAN_ARRAY_ENTRIES):
        raise ReferenceRefusal("clean-work diagnostic exceeds its array admission")
    if (type(work_wires) is not tuple or len(set(work_wires)) != len(work_wires)
            or any(type(w) is not int or w < 0 or (1 << w) >= shape[0] for w in work_wires)):
        raise ReferenceRefusal("invalid work mask")
    _reserve(budget, reference=64 * shape[0] * shape[1] ** 2, reference_call=True)
    import numpy as np

    _array(observed, np, clean=True)
    rows = np.arange(shape[0], dtype=np.int64)
    mask = sum(1 << w for w in work_wires)
    dirty = observed[(rows & mask) != 0]
    error = 0.0 if not dirty.size else float(np.linalg.svd(dirty, compute_uv=False)[0])
    return {"dirty_trace_or_helper_amplitude_diagnostic": error,
            "all_output_rows_retained": True, "floating_error_certified": False,
            "arbitrary_initial_dirty_helpers_claimed": False}


def controlled_clean_metrics(controlled, standalone, n_data, *, budget=None):
    shape = getattr(standalone, "shape", None)
    d = 1 << _integer(n_data, "control data wires", 1, 2)
    if (type(shape) is not tuple or len(shape) != 2 or shape[1] != d
            or getattr(controlled, "shape", None) != (2 * shape[0], 2 * d)
            or 2 * shape[0] * 2 * d > MAX_CLEAN_ARRAY_ENTRIES):
        raise ReferenceRefusal("controlled clean comparison requires all branches and data columns")
    _reserve(budget, reference=16 * shape[0] * d, reference_call=True)
    import numpy as np

    _array(controlled, np, clean=True)
    _array(standalone, np, clean=True)
    bare = shape[0]
    idle = np.zeros((bare, d), dtype=complex)
    idle[:d] = np.eye(d, dtype=complex)
    zero = np.zeros_like(idle)
    return {"idle_clean_identity_error": spectral_error(controlled[:bare, :d], idle, clean=True, budget=budget),
            "active_clean_standalone_error": spectral_error(controlled[bare:, d:], standalone, clean=True, budget=budget),
            "cross_control_error": max(spectral_error(controlled[:bare, d:], zero, clean=True, budget=budget),
                                       spectral_error(controlled[bare:, :d], zero, clean=True, budget=budget)),
            "coherent_control_phase_alignment": False,
            "arbitrary_initial_dirty_helpers_claimed": False}


def controlled_block_metrics(controlled, standalone, *, budget=None):
    """Compare finite actual dirty-workspace operators, without an ideal R claim."""
    shape = getattr(standalone, "shape", None)
    if (type(shape) is not tuple or len(shape) != 2 or shape[0] != shape[1]
            or shape[0] < 1 or shape[0] & (shape[0] - 1)
            or 2 * shape[0] > 1 << MAX_FULL_OPERATOR_WIRES
            or getattr(controlled, "shape", None) != (2 * shape[0], 2 * shape[0])):
        raise ReferenceRefusal("full controlled comparison is confined to six wires")
    _reserve(budget, reference=16 * shape[0] ** 2, reference_call=True)
    import numpy as np

    _array(controlled, np)
    _array(standalone, np)
    bare = shape[0]
    identity, zero = np.eye(bare, dtype=complex), np.zeros((bare, bare), dtype=complex)
    return {"idle_full_workspace_identity_error": spectral_error(controlled[:bare, :bare], identity, budget=budget),
            "active_full_workspace_standalone_error": spectral_error(controlled[bare:, bare:], standalone, budget=budget),
            "cross_control_error": max(spectral_error(controlled[:bare, bare:], zero, budget=budget),
                                       spectral_error(controlled[bare:, :bare], zero, budget=budget)),
            "actual_operator_comparison_only": True,
            "ideal_dirty_helper_reflection_theorem_claimed": False,
            "coherent_control_phase_alignment": False}


def _sort_tokens(tokens, degree):
    if type(tokens) is not tuple or len(tokens) > 2:
        raise ReferenceRefusal("bounded immutable token tuple is required")
    _integer(degree, "classical prefix degree", 0, len(tokens))
    if any(type(token) is not tuple or len(token) != 2
           or any(type(x) is not int or not 0 <= x <= 65535 for x in token) for token in tokens):
        raise ReferenceRefusal("sorting diagnostics admit two bounded clock/term tokens")
    return tokens


def stable_prefix_sort(tokens, degree):
    """Independent classical strict-comparison schedule and stable target."""
    _sort_tokens(tokens, degree)
    current, trace, schedule = list(tokens), [], []
    for end in range(len(tokens) - 1, 0, -1):
        for left in range(end):
            enabled = left + 1 < degree
            bit = int(enabled and current[left][0] > current[left + 1][0])
            if bit:
                current[left], current[left + 1] = current[left + 1], current[left]
            trace.append(bit)
            schedule.append((left, left + 1))
    expected = tuple(sorted(tokens[:degree], key=lambda token: token[0])) + tokens[degree:]
    if tuple(current) != expected:
        raise ReferenceRefusal("independent compare schedule disagrees with stable prefix sorting")
    return {"tokens": tuple(current), "trace": tuple(trace), "schedule": tuple(schedule),
            "strict_comparison": True, "stable_equal_times": True}


def reverse_recorded_sort(tokens, trace, degree):
    _sort_tokens(tokens, degree)
    if type(trace) is not tuple:
        raise ReferenceRefusal("bounded immutable recorded sort required")
    schedule = tuple((left, left + 1) for end in range(len(tokens) - 1, 0, -1) for left in range(end))
    if len(trace) != len(schedule) or any(type(bit) is not int or bit not in (0, 1) for bit in trace):
        raise ReferenceRefusal("trace bit count differs")
    current, restored = list(tokens), list(trace)
    for index in range(len(schedule) - 1, -1, -1):
        left, right = schedule[index]
        if restored[index]:
            current[left], current[right] = current[right], current[left]
        restored[index] ^= int(right < degree and current[left][0] > current[right][0])
    return tuple(current), tuple(restored)


def _write_register(index, wires, value):
    for bit, wire in enumerate(wires):
        index = (index & ~(1 << wire)) | (((value >> bit) & 1) << wire)
    return index


def _independent_sort_columns(config, layout, indices, budget):
    """Boolean stable sort expected output, with the trace retained explicitly."""
    _reserve(budget, reference=16 * (1 << layout.n_qubits) * len(indices), reference_call=True)
    outputs = []
    for index in indices:
        target = index
        if layout.trace_wires:
            degree = _read_register(index, layout.degree_wires)
            active_degree = degree if degree <= config.degree else 0
            tokens = tuple((_read_register(index, clock), _read_register(index, term))
                           for clock, term in zip(layout.clock_registers, layout.term_registers, strict=True))
            expected = stable_prefix_sort(tokens, active_degree)
            if len(expected["trace"]) != len(layout.trace_wires):
                raise ReferenceRefusal("independent sort trace layout differs")
            for token, clock, term in zip(expected["tokens"], layout.clock_registers,
                                          layout.term_registers, strict=True):
                target = _write_register(target, clock, token[0])
                target = _write_register(target, term, token[1])
            target = _write_register(target, layout.trace_wires,
                                     sum(bit << i for i, bit in enumerate(expected["trace"])))
        outputs.append(target)
    import numpy as np

    result = np.zeros((1 << layout.n_qubits, len(indices)), dtype=complex)
    result[outputs, np.arange(len(indices))] = 1
    return result


def analytic_return_amplitude(value, *, passes=1, input_kind="zero", budget=None):
    """One-spin X/Z return amplitude, independent of expm and circuit source."""
    config = _configuration(value)
    _integer(passes, "consumer access passes", 1, 4)
    if config.n_data != 1 or config.edge:
        raise ReferenceRefusal("analytic fringe fixture is one spin with no edge term")
    if input_kind not in {"zero", "plus_i"}:
        raise ReferenceRefusal("analytic input must be zero or the declared H/S plus_i state")
    _reserve(budget, reference=128, reference_call=True)
    radius = math.sqrt(float(config.omega ** 2 + config.g ** 2))
    time = float(config.t * passes)
    if radius == 0:
        return complex(1, 0)
    real = math.cos(radius * time)
    imaginary = -float(config.omega) * math.sin(radius * time) / radius if input_kind == "zero" else 0.0
    return complex(real, imaginary)


def analytic_fringe(value, *, passes=1, input_kind="zero", quadrature="real", budget=None):
    if quadrature not in {"real", "imag"}:
        raise ReferenceRefusal("quadrature must be real or imag")
    amplitude = analytic_return_amplitude(value, passes=passes, input_kind=input_kind, budget=budget)
    return amplitude.real if quadrature == "real" else amplitude.imag


def all_sector_z_expectation(state, wire, *, budget=None):
    """Raw Z marginal over every selector/helper row, with no normalization."""
    shape = getattr(state, "shape", None)
    if (type(shape) is not tuple or len(shape) != 2 or shape[1] != 1
            or shape[0] < 2 or shape[0] & (shape[0] - 1) or shape[0] > 1 << MAX_KERNEL_WIRES
            or shape[0] > MAX_ARRAY_ENTRIES):
        raise ReferenceRefusal("one bounded complete consumer column is required")
    _integer(wire, "readout wire", 0, shape[0].bit_length() - 2)
    _reserve(budget, reference=8 * shape[0], reference_call=True)
    import numpy as np

    _array(state, np)
    rows = np.arange(shape[0], dtype=np.int64)
    probabilities = np.abs(state[:, 0]) ** 2
    expectation = float(np.sum((1 - 2 * ((rows >> wire) & 1)) * probabilities))
    return {"expectation": expectation, "raw_norm_squared": float(np.sum(probabilities)),
            "every_output_row_retained": True, "phase_alignment_or_postselection": False,
            "sampling_trials_executed": 0, "floating_error_certified": False}
