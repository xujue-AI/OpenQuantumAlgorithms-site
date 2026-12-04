# SPDX-License-Identifier: MIT
"""Bounded original double-window modular exponentiation.

Lookup is a literal row-XOR gate network. The default clean AND chain reuses
the lookup word's always-zero high bit and explicitly allocates any further
predicate scratch. No arithmetic matrix or unit-cost memory oracle is used.
Arithmetic has a modular interpretation only for x<N and zero workspace.
Dirty inputs have a reversible extension, with no modular-output promise.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from functools import lru_cache
import cmath
import math
from typing import Iterator

from qiskit import QuantumCircuit, transpile
from qiskit.circuit import Gate, Measure, Reset
from qiskit.circuit.library import (
    XGate, CXGate, CCXGate, MCXGate, SwapGate, CSwapGate, HGate,
    PhaseGate, CPhaseGate, ZGate, SGate, SdgGate, TGate, TdgGate,
)
from qiskit.transpiler.passes.synthesis import HLSConfig

from .shor import validate_instance, qft_gate
from .shor_ripple import ripple_adder_gate
from .phase_safe_qasm import dumps_phase_safe

MAX_SOURCE_OPERATIONS = 100_000
MAX_LOWERED_OPERATIONS = 500_000
MAX_SOURCE_QUBITS = 64
MAX_PHASE_BITS = 24
MAX_WINDOW_BITS = 4
MAX_SPARSE_STATES = 8192
MAX_GATE_STATE_WORK = 4_000_000
MAX_BOOLEAN_INPUTS = 4096
MAX_SOURCE_DEPTH = 24


def _integer(name, value, low, high):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f"{name} must be an integer in [{low}, {high}]")
    return value


def _backend(value):
    if value not in {"clean_and", "canonical_mcx"}:
        raise ValueError("lookup backend must be clean_and or canonical_mcx")
    return value


def lookup_scratch(address_bits, backend="clean_and"):
    _integer("address bits", address_bits, 1, 2 * MAX_WINDOW_BITS + 1)
    _backend(backend)
    return max(0, address_bits - 3) if backend == "clean_and" else 0


@dataclass(frozen=True)
class Layout:
    phase: tuple[int, ...]
    x: tuple[int, ...]
    accumulator: tuple[int, ...]
    borrow: int
    table_word: tuple[int, ...]
    carry: int
    predicate_scratch: tuple[int, ...]

    @property
    def workspace(self):
        return (*self.accumulator, self.borrow, *self.table_word,
                self.carry, *self.predicate_scratch)


def order_layout(modulus, phase_bits, exponent_window=2, value_window=2,
                 backend="clean_and"):
    _integer("modulus", modulus, 3, 1 << 12)
    n = (modulus - 1).bit_length()
    _integer("phase bits", phase_bits, 1, MAX_PHASE_BITS)
    _integer("exponent window", exponent_window, 1, MAX_WINDOW_BITS)
    _integer("value window", value_window, 1, MAX_WINDOW_BITS)
    _backend(backend)
    e = min(phase_bits, exponent_window)
    v = min(n, value_window)
    extra = lookup_scratch(e + v, backend)
    phase = tuple(range(phase_bits))
    x = tuple(range(phase_bits, phase_bits + n))
    y = tuple(range(x[-1] + 1, x[-1] + n + 2))
    flag = y[-1] + 1
    word = tuple(range(flag + 1, flag + n + 2))
    carry = word[-1] + 1
    scratch = tuple(range(carry + 1, carry + 1 + extra))
    if carry + 1 + extra > MAX_SOURCE_QUBITS:
        raise ValueError("Source width cap exceeded")
    return Layout(phase, x, y, flag, word, carry, scratch)


def _mcx(circuit, controls, target):
    if not controls:
        circuit.x(target)
    elif len(controls) == 1:
        circuit.cx(controls[0], target)
    elif len(controls) == 2:
        circuit.ccx(*controls, target)
    else:
        circuit.mcx(list(controls), target)


def _row_xor(circuit, controls, targets, scratch, backend):
    if not targets:
        return
    q = len(controls)
    if backend == "canonical_mcx" or q <= 2:
        for target in targets:
            _mcx(circuit, controls, target)
        return
    if len(scratch) < q - 2:
        raise ValueError("Clean predicate scratch is too narrow")
    circuit.ccx(controls[0], controls[1], scratch[0])
    for j in range(1, q - 2):
        circuit.ccx(scratch[j - 1], controls[j + 1], scratch[j])
    for target in targets:
        circuit.ccx(scratch[q - 3], controls[-1], target)
    for j in reversed(range(1, q - 2)):
        circuit.ccx(scratch[j - 1], controls[j + 1], scratch[j])
    circuit.ccx(controls[0], controls[1], scratch[0])


def append_lookup(circuit, rows, address, word, extra_scratch=(), *,
                  backend="clean_and"):
    """XOR a table row into word; restore address and predicate scratch.

    rows <2**(len(word)-1). For clean_and with >=3 address bits, word[-1]
    is borrowed as a CLEAN predicate bit. Extra scratch also starts/ends0.
    Dirty LOW output bits are allowed. canonical_mcx permits a dirty high
    output bit too and needs no scratch. This is not a QRAM assumption.
    """
    _backend(backend)
    if not isinstance(circuit, QuantumCircuit) or circuit.num_qubits > MAX_SOURCE_QUBITS:
        raise ValueError("Lookup requires a bounded QuantumCircuit")
    address, word, extra_scratch = tuple(address), tuple(word), tuple(extra_scratch)
    _integer("address bits", len(address), 1, 2 * MAX_WINDOW_BITS + 1)
    if len(rows) != 1 << len(address) or not word:
        raise ValueError("Lookup table shape mismatch")
    if len(set((*address, *word, *extra_scratch))) != len(address) + len(word) + len(extra_scratch):
        raise ValueError("Lookup wires must be disjoint")
    for wire in (*address, *word, *extra_scratch):
        _integer("lookup wire", wire, 0, circuit.num_qubits - 1)
    _integer("lookup word bits", len(word), 2, 13)
    limit = 1 << (len(word) - 1)
    for value in rows:
        _integer("lookup residue", value, 0, limit - 1)
    if len(extra_scratch) < lookup_scratch(len(address), backend):
        raise ValueError("Insufficient declared clean predicate scratch")
    scratch = (word[-1], *extra_scratch)
    for row, value in enumerate(rows):
        targets = [word[b] for b in range(len(word) - 1) if value >> b & 1]
        if not targets:
            continue
        zeros = [address[b] for b in range(len(address)) if not (row >> b & 1)]
        for wire in zeros:
            circuit.x(wire)
        _row_xor(circuit, address, targets, scratch, backend)
        for wire in reversed(zeros):
            circuit.x(wire)


def lookup_gate(rows, word_bits, *, backend="clean_and"):
    q = (len(rows) - 1).bit_length()
    if len(rows) != 1 << q:
        raise ValueError("Table length must be a nontrivial power of two")
    _integer("word bits", word_bits, 2, 13)
    extra = lookup_scratch(q, backend)
    circuit = QuantumCircuit(q + word_bits + extra, name=f"Lookup{q}x{word_bits}")
    append_lookup(circuit, tuple(rows), range(q), range(q, q + word_bits),
                  range(q + word_bits, circuit.num_qubits), backend=backend)
    return circuit.to_gate()


def _constant_add(circuit, constant, target, word, carry, controls=()):
    value = constant % (1 << len(target))
    bits = [word[b] for b in range(len(word)) if value >> b & 1]
    for wire in bits:
        _mcx(circuit, controls, wire)
    circuit.append(ripple_adder_gate(len(target)), [*word, *target, carry])
    for wire in reversed(bits):
        _mcx(circuit, controls, wire)


def append_lookup_modadd(circuit, modulus, rows, address, accumulator,
                         borrow, word, carry, extra_scratch=(), *,
                         backend="clean_and", inverse=False):
    """Y<-Y+rows[address] modN on Y<N and all work initially zero.

    The address must be read-only throughout the modular add. Five ripple
    additions and six literal table reads/unreads are materialized.
    """
    _integer("modulus", modulus, 3, 1 << 12)
    if type(inverse) is not bool:
        raise ValueError("inverse must be bool")
    if not isinstance(circuit, QuantumCircuit) or circuit.num_qubits > MAX_SOURCE_QUBITS:
        raise ValueError("Modular add requires a bounded QuantumCircuit")
    n = (modulus - 1).bit_length()
    if len(accumulator) != n + 1 or len(word) != n + 1:
        raise ValueError("Modular-add word width mismatch")
    for row in rows:
        _integer("table residue", row, 0, modulus - 1)
    wires = (*address, *accumulator, borrow, *word, carry, *extra_scratch)
    if len(wires) != len(set(wires)):
        raise ValueError("Modular-add wires must be disjoint")
    for wire in wires:
        _integer("modular-add wire", wire, 0, circuit.num_qubits - 1)
    # Construct in the caller's wire space so inverse is the exact literal
    # network, including negative-control masks and restored borrow.
    sub = QuantumCircuit(circuit.num_qubits, name="LookupModAdd")
    def query():
        append_lookup(sub, rows, address, word, extra_scratch, backend=backend)
    adder = ripple_adder_gate(n + 1)
    query(); sub.append(adder, [*word, *accumulator, carry]); query()
    _constant_add(sub, -modulus, accumulator, word, carry)
    sub.cx(accumulator[-1], borrow)
    _constant_add(sub, modulus, accumulator, word, carry, [borrow])
    query(); sub.append(adder.inverse(), [*word, *accumulator, carry]); query()
    sub.x(accumulator[-1]); sub.cx(accumulator[-1], borrow); sub.x(accumulator[-1])
    query(); sub.append(adder, [*word, *accumulator, carry]); query()
    circuit.compose(sub.inverse() if inverse else sub, inplace=True)


def exponent_multipliers(modulus, base, exponent_bits, exponent_offset):
    validate_instance(modulus, base)
    _integer("exponent bits", exponent_bits, 1, MAX_WINDOW_BITS)
    _integer("exponent offset", exponent_offset, 0, MAX_PHASE_BITS - 1)
    return tuple(pow(base, e * (1 << exponent_offset), modulus)
                 for e in range(1 << exponent_bits))


def multiplication_rows(modulus, multipliers, value_bits, value_offset,
                        *, inverse=False, controlled=False):
    _integer("modulus", modulus, 3, 1 << 12)
    if type(inverse) is not bool or type(controlled) is not bool:
        raise ValueError("inverse and controlled must be bool")
    _integer("value bits", value_bits, 1, MAX_WINDOW_BITS)
    _integer("value offset", value_offset, 0, 11)
    e_width = (len(multipliers) - 1).bit_length()
    if len(multipliers) != 1 << e_width:
        raise ValueError("Multiplier table shape mismatch")
    coefficients = tuple(pow(c, -1, modulus) for c in multipliers) if inverse else tuple(multipliers)
    if any(not 1 <= c < modulus or math.gcd(c, modulus) != 1 for c in coefficients):
        raise ValueError("Every multiplier must be a modular unit")
    rows = []
    for cbit in range(2 if controlled else 1):
        for v in range(1 << value_bits):
            for coefficient in coefficients:
                rows.append(coefficient * v * (1 << value_offset) % modulus
                            if not controlled or cbit else 0)
    return tuple(rows)


def _source_bound(n, phase_bits, exponent_window, value_window, backend):
    e = min(phase_bits, exponent_window)
    v = min(n, value_window)
    q = e + v
    row_cost = 2 * q + n + (2 * (q - 2) if backend == "clean_and" and q >= 3 else 0)
    lookup = (1 << q) * row_cost
    modular_add = 6 * lookup + 30 * (n + 1) + 4 * (n + 1) + 4
    windows = math.ceil(phase_bits / exponent_window)
    value_windows = math.ceil(n / value_window)
    width = phase_bits + 3 * n + 4 + lookup_scratch(q, backend)
    overhead = width + 3 * phase_bits + 1 + phase_bits * (phase_bits - 1) // 2 + phase_bits // 2
    return 2 * windows * value_windows * modular_add + windows * n + overhead


@lru_cache(maxsize=64)
def windowed_multiplier_gate(modulus, base, exponent_bits=2,
                             exponent_offset=0, value_window=2, *,
                             backend="clean_and", controlled=False):
    n = validate_instance(modulus, base)
    _integer("value window", value_window, 1, MAX_WINDOW_BITS)
    if type(controlled) is not bool:
        raise ValueError("controlled must be bool")
    multipliers = exponent_multipliers(modulus, base, exponent_bits, exponent_offset)
    _backend(backend)
    qmax = exponent_bits + min(n, value_window) + int(controlled)
    # A direct block call must receive the same bounded admission as a full
    # order-finding generator, including an outer-control address bit.
    qcost = 2 * qmax + n + (2 * (qmax - 2) if backend == "clean_and" and qmax >= 3 else 0)
    estimate = 2 * math.ceil(n / value_window) * (6 * (1 << qmax) * qcost + 34 * (n + 1) + 4) + n
    if estimate > MAX_SOURCE_OPERATIONS:
        raise ValueError("Conservative window block materialization bound exceeded")
    extra = lookup_scratch(qmax, backend)
    control = 0 if controlled else None
    start = int(controlled)
    exponent = tuple(range(start, start + exponent_bits))
    x = tuple(range(exponent[-1] + 1, exponent[-1] + n + 1))
    y = tuple(range(x[-1] + 1, x[-1] + n + 2))
    flag = y[-1] + 1
    word = tuple(range(flag + 1, flag + n + 2))
    carry = word[-1] + 1
    scratch = tuple(range(carry + 1, carry + 1 + extra))
    circuit = QuantumCircuit(carry + 1 + extra, name=f"WMult{modulus}@{exponent_offset}")
    if circuit.num_qubits > MAX_SOURCE_QUBITS:
        raise ValueError("Window multiplier width cap exceeded")
    chunks = [(j, x[j:j + value_window]) for j in range(0, n, value_window)]
    for inverse in (False, True):
        if inverse:
            for a, b in zip(x, y[:n]):
                if controlled:
                    circuit.cswap(control, a, b)
                else:
                    circuit.swap(a, b)
        for offset, chunk in (reversed(chunks) if inverse else chunks):
            rows = multiplication_rows(modulus, multipliers, len(chunk), offset,
                                       inverse=inverse, controlled=controlled)
            address = (*exponent, *chunk, *((control,) if controlled else ()))
            append_lookup_modadd(circuit, modulus, rows, address, y, flag, word,
                                 carry, scratch, backend=backend, inverse=inverse)
    # Count the actual expansion before handing a reusable custom gate out.
    source_operations(circuit)
    return circuit.to_gate()


def build_order_finding_windowed(modulus=15, base=2, phase_bits=4, *,
                                exponent_window=2, value_window=2,
                                backend="clean_and", initialize=True,
                                measure=True):
    n = validate_instance(modulus, base)
    layout = order_layout(modulus, phase_bits, exponent_window, value_window, backend)
    bound = _source_bound(n, phase_bits, exponent_window, value_window, backend)
    if bound > MAX_SOURCE_OPERATIONS:
        raise ValueError(f"Conservative source materialization bound {bound} exceeds {MAX_SOURCE_OPERATIONS}")
    if type(initialize) is not bool or type(measure) is not bool:
        raise ValueError("initialize and measure must be bool")
    width = layout.carry + 1 + len(layout.predicate_scratch)
    circuit = QuantumCircuit(width, phase_bits if measure else 0,
                             name=f"WindowedOrder({base},{modulus})")
    if initialize:
        for wire in range(width):
            circuit.reset(wire)
    circuit.x(layout.x[0])
    for wire in layout.phase:
        circuit.h(wire)
    for offset in range(0, phase_bits, exponent_window):
        exponent = layout.phase[offset:offset + exponent_window]
        multipliers = exponent_multipliers(modulus, base, len(exponent), offset)
        if all(c == 1 for c in multipliers):
            continue  # Exact valid-domain identity; table construction still counted.
        gate = windowed_multiplier_gate(modulus, base, len(exponent), offset,
                                        value_window, backend=backend)
        used_extra = lookup_scratch(len(exponent) + min(n, value_window), backend)
        circuit.append(gate, [*exponent, *layout.x, *layout.accumulator,
                              layout.borrow, *layout.table_word, layout.carry,
                              *layout.predicate_scratch[:used_extra]])
    circuit.append(qft_gate(phase_bits).inverse(), layout.phase)
    if measure:
        for bit, wire in enumerate(layout.phase):
            circuit.measure(wire, bit)
    source_operations(circuit)
    return circuit


_STANDARD = {
    "x": XGate, "cx": CXGate, "ccx": CCXGate, "swap": SwapGate,
    "cswap": CSwapGate, "h": HGate, "p": PhaseGate, "cp": CPhaseGate,
    "z": ZGate, "s": SGate, "sdg": SdgGate, "t": TGate, "tdg": TdgGate,
}
BOOLEAN_NAMES = frozenset({"x", "cx", "ccx", "mcx", "swap", "cswap"})


def source_operations(circuit):
    """Flatten only actual bounded defined gates, retaining scalar phases.

    MCX is accepted only as the canonical positive-control gate. It is an
    explicit controlled-X source gate, not modular arithmetic. The default
    AND backend has no MCX source gates.
    """
    if circuit.num_parameters or circuit.num_qubits > MAX_SOURCE_QUBITS:
        raise ValueError("Bound all parameters and obey the source width cap")
    result = []
    def visit(current, mapping, classical, depth):
        if depth > MAX_SOURCE_DEPTH:
            raise ValueError("Source definition depth exceeded")
        phase = float(current.global_phase)
        if not math.isfinite(phase):
            raise ValueError("Nonfinite scalar phase")
        if phase:
            result.append(("gphase", (), (), (phase,)))
        for item in current.data:
            op = item.operation
            wires = tuple(mapping[current.find_bit(w).index] for w in item.qubits)
            cbits = tuple(classical[current.find_bit(w).index] for w in item.clbits)
            cls = _STANDARD.get(op.name)
            if cls is not None:
                expected = cls(*op.params)
                if (type(op) not in {cls, type(expected)} or op.base_class is not cls
                        or op.num_qubits != expected.num_qubits or op.num_clbits):
                    raise ValueError("Spoofed standard source gate")
                params = tuple(float(p) for p in op.params)
                if not all(math.isfinite(p) for p in params):
                    raise ValueError("Nonfinite standard angle")
                result.append((op.name, wires, cbits, params))
            elif op.name == "mcx" and op.base_class is MCXGate:
                if (type(op) is not MCXGate or op.ctrl_state != (1 << op.num_ctrl_qubits) - 1
                        or len(wires) != op.num_ctrl_qubits + 1 or op.params):
                    raise ValueError("Only canonical positive MCX is admitted")
                result.append(("mcx", wires, (), ()))
            elif op.base_class is Reset and type(op) in {Reset, type(Reset())}:
                result.append(("reset", wires, (), ()))
            elif op.base_class is Measure and type(op) in {Measure, type(Measure())}:
                result.append(("measure", wires, cbits, ()))
            elif type(op) is Gate and op.definition is not None:
                visit(op.definition, wires, cbits, depth + 1)
            else:
                raise ValueError(f"Opaque, dynamic or untrusted source gate {op.name!r}")
            if len(result) > MAX_SOURCE_OPERATIONS:
                raise ValueError("Actual source operation cap exceeded")
    visit(circuit, tuple(range(circuit.num_qubits)), tuple(range(circuit.num_clbits)), 0)
    return tuple(result)


def _boolean_step(value, name, wires):
    if name == "x":
        return value ^ (1 << wires[0])
    if name in {"cx", "ccx", "mcx"}:
        return value ^ (1 << wires[-1]) if all(value >> w & 1 for w in wires[:-1]) else value
    if name == "cswap" and not (value >> wires[0] & 1):
        return value
    a, b = wires[-2:]
    return value ^ ((1 << a) | (1 << b)) if ((value >> a) ^ (value >> b)) & 1 else value


def simulate_boolean(circuit, basis_values):
    if len(basis_values) > MAX_BOOLEAN_INPUTS:
        raise ValueError("Boolean input batch cap exceeded")
    ops = source_operations(circuit)
    if len(ops) * len(basis_values) > MAX_GATE_STATE_WORK:
        raise ValueError("Boolean operation-input work cap exceeded")
    values = list(basis_values)
    for value in values:
        _integer("basis value", value, 0, (1 << circuit.num_qubits) - 1)
    for name, wires, _, params in ops:
        if name not in BOOLEAN_NAMES:
            raise ValueError("Boolean simulation admits only phase-free Boolean gates")
        values = [_boolean_step(value, name, wires) for value in values]
    return values


def sparse_state(circuit, *, initial_basis=0):
    _integer("initial basis", initial_basis, 0, (1 << circuit.num_qubits) - 1)
    amplitudes = {initial_basis: 1 + 0j}
    work = 0
    peak = 1
    coherent_started = False
    terminal_readout = False
    for name, wires, cbits, params in source_operations(circuit):
        if terminal_readout and name != "measure":
            raise ValueError("Only terminal measurements are admitted")
        work += len(amplitudes)
        if work > MAX_GATE_STATE_WORK:
            raise ValueError("Sparse operation-state work cap exceeded")
        if name == "measure":
            terminal_readout = True
            continue  # Exact complete state retained; final law computed separately.
        updated = {}
        if name == "reset":
            if coherent_started or len(amplitudes) != 1:
                raise ValueError("Sparse simulator only executes initial basis-state resets")
            value, amplitude = next(iter(amplitudes.items()))
            updated[value & ~(1 << wires[0])] = amplitude
        elif name in BOOLEAN_NAMES:
            for value, amplitude in amplitudes.items():
                target = _boolean_step(value, name, wires)
                updated[target] = updated.get(target, 0j) + amplitude
        elif name == "h":
            coherent_started = True
            if 2 * len(amplitudes) > MAX_SPARSE_STATES:
                raise ValueError("Conservative next-H support bound exceeded")
            mask = 1 << wires[0]
            for value, amplitude in amplitudes.items():
                zero = value & ~mask
                updated[zero] = updated.get(zero, 0j) + amplitude / math.sqrt(2)
                updated[zero | mask] = updated.get(zero | mask, 0j) + (-amplitude if value & mask else amplitude) / math.sqrt(2)
        else:
            coherent_started = True
            angle = params[0] if name in {"p", "cp", "gphase"} else {
                "z": math.pi, "s": math.pi / 2, "sdg": -math.pi / 2,
                "t": math.pi / 4, "tdg": -math.pi / 4}[name]
            factor = cmath.exp(1j * angle)
            for value, amplitude in amplitudes.items():
                updated[value] = amplitude * factor if all(value >> w & 1 for w in wires) else amplitude
        amplitudes = {value: amp for value, amp in updated.items() if amp != 0}
        peak = max(peak, len(amplitudes))
        if len(amplitudes) > MAX_SPARSE_STATES:
            raise ValueError("Sparse support cap exceeded; no amplitudes were truncated")
    return amplitudes, {"peak_support": peak, "operation_state_applications": work,
                        "dense_statevector_allocated": False, "amplitude_truncation": False}


def literal_circuit(circuit):
    flat = QuantumCircuit(circuit.num_qubits, circuit.num_clbits, name=circuit.name)
    for name, wires, cbits, params in source_operations(circuit):
        if name == "gphase": flat.global_phase += params[0]
        elif name == "reset": flat.reset(wires[0])
        elif name == "measure": flat.measure(wires[0], cbits[0])
        elif name == "mcx": flat.mcx(list(wires[:-1]), wires[-1])
        else: getattr(flat, name)(*params, *wires)
    return flat


def lower_for_export(circuit):
    """Bounded deterministic standard lowering, not RS/QDK synthesis.

    False initial-zero policy prevents reuse of occupied spectators. MCX
    lowering is explicitly ancilla-free. Dyadic phase gates remain p gates;
    their approximation into Clifford+T is not executed here.
    """
    source = literal_circuit(circuit)
    projected = 0
    for item in source.data:
        name = item.operation.name
        if name == "mcx":
            q = item.operation.num_ctrl_qubits
            projected += 16 * q * q + 64 * q + 64
        else:
            projected += {"ccx": 15, "cswap": 17, "swap": 3, "cp": 5}.get(name, 1)
    if projected > MAX_LOWERED_OPERATIONS:
        raise ValueError("Conservative lowered export admission exceeded")
    flat = transpile(source, basis_gates=["x", "h", "s", "sdg", "t", "tdg", "p", "cx"],
                     optimization_level=0, qubits_initially_zero=False,
                     hls_config=HLSConfig(mcx=["noaux_v24"]), seed_transpiler=7)
    if len(flat.data) > MAX_LOWERED_OPERATIONS:
        raise ValueError("Lowered export operation cap exceeded")
    return flat


def qasm_source(circuit):
    source = literal_circuit(circuit)
    if any(item.operation.name == "mcx" for item in source.data):
        source = lower_for_export(source)
    return dumps_phase_safe(source, max_qubits=MAX_SOURCE_QUBITS,
                            max_operations=MAX_LOWERED_OPERATIONS)


def qasm_lowered(circuit):
    """Export already-literal standard lowering under its separate500k cap.

    A lowered stream can exceed the100k SOURCE cap because each source CCX
    expands into actual elementary gates. The shared canonical-only serializer
    validates this stream directly; no custom definition bypass is accepted.
    """
    return dumps_phase_safe(circuit, max_qubits=MAX_SOURCE_QUBITS,
                            max_operations=MAX_LOWERED_OPERATIONS)


def count_source(circuit):
    ops = source_operations(circuit)
    counts = Counter(op[0] for op in ops)
    return {"total_qubits": circuit.num_qubits, "classical_bits": circuit.num_clbits,
            "source_gate_counts": dict(sorted(counts.items())), "source_operations": len(ops),
            "non_source_primitive_matrices": False, "oracle_unit_cost_assumed": False,
            "mcx_is_materialized_controlled_x_source": "mcx" in counts,
            "initial_reset_count": counts["reset"], "final_readout_count": counts["measure"]}


def table_ledger(modulus, base, phase_bits, exponent_window=2, value_window=2,
                 backend="clean_and"):
    """Actual classical data and quantum lookup/add invocations.

    Data are charged once per constructed source. A read/unread is an actual
    gate network each time; classically cached rows are not free quantum RAM.
    This records logical table construction, not a processor latency bound.
    """
    n = validate_instance(modulus, base)
    order_layout(modulus, phase_bits, exponent_window, value_window, backend)
    tables, windows = [], []
    active = 0
    for offset in range(0, phase_bits, exponent_window):
        e_width = min(exponent_window, phase_bits - offset)
        coeff = exponent_multipliers(modulus, base, e_width, offset)
        skipped = all(value == 1 for value in coeff)
        windows.append({"exponent_offset": offset, "exponent_bits": e_width,
                        "multipliers": list(coeff), "skipped_identity_window": skipped,
                        "pow_input_exponents": [e * (1 << offset) for e in range(1 << e_width)]})
        if skipped:
            continue
        active += 1
        for inverse in (False, True):
            for j in range(0, n, value_window):
                v_width = min(value_window, n - j)
                rows = multiplication_rows(modulus, coeff, v_width, j, inverse=inverse)
                q = e_width + v_width
                nonzero = [(a, b) for a, b in enumerate(rows) if b]
                masks = 2 * sum(q - a.bit_count() for a, _ in nonzero)
                targets = sum(b.bit_count() for _, b in nonzero)
                chain = 2 * (q - 2) * len(nonzero) if backend == "clean_and" and q >= 3 else 0
                lookup_ops = masks + targets + chain
                tables.append({"exponent_offset": offset, "value_offset": j,
                               "exponent_bits": e_width, "value_bits": v_width,
                               "inverse_multiplier": inverse, "rows": list(rows),
                               "stored_residue_bits": len(rows) * n,
                               "actual_nonzero_rows": len(nonzero),
                               "one_lookup_source_operations": lookup_ops,
                               "one_lookup_negative_mask_x": masks,
                               "one_lookup_target_flips": targets,
                               "one_lookup_and_compute_uncompute": chain,
                               "lookup_calls": 6, "ripple_add_calls": 5})
    modadds = len(tables)
    return {"windows": windows, "tables": tables,
            "active_exponent_windows": active,
            "distinct_required_multiplier_values": sum(len(row["multipliers"]) for row in windows),
            "distinct_required_inverse_multiplier_values": sum(len(row["multipliers"]) for row in windows if not row["skipped_identity_window"]),
            "table_entries": sum(len(row["rows"]) for row in tables),
            "stored_table_bits": sum(row["stored_residue_bits"] for row in tables),
            "modular_add_calls": modadds, "lookup_calls": 6 * modadds,
            "ripple_add_calls": 5 * modadds, "actual_arithmetic_swaps": active * n,
            "logical_table_storage_counted_once": True,
            "distinct_data_counts_are_actual_cpu_call_counts": False,
            "actual_preprocessing_latency_is_hardware_calibration": False,
            "physical_lookup_cost_claimed": False,
            "measurement_unlookup_implemented": False,
            "alternating_buffer_variant_implemented": False}


def _pow_counted(base, exponent, modulus):
    """Ordinary binary modular exponentiation with actual multiply counts."""
    result, value, count = 1, base % modulus, 0
    while exponent:
        if exponent & 1:
            result = result * value % modulus; count += 1
        exponent >>= 1
        if exponent:
            value = value * value % modulus; count += 1
    return result, count


def _gcd_counted(a, b):
    divisions = 0
    while b:
        a, b = b, a % b
        divisions += 1
    return abs(a), divisions


def recover_factors(outcome, phase_bits, modulus, base):
    """Actual CF/power/gcd recovery; no order enumeration or trial division."""
    validate_instance(modulus, base)
    _integer("phase bits", phase_bits, 1, MAX_PHASE_BITS)
    _integer("outcome", outcome, 0, (1 << phase_bits) - 1)
    numerator, denominator = outcome, 1 << phase_bits
    q_old, q_new = 1, 0
    candidates = []
    cf_divisions = 0
    while denominator:
        quotient, remainder = divmod(numerator, denominator)
        q_old, q_new = q_new, quotient * q_new + q_old
        if 1 < q_new < modulus:
            candidates.append(q_new)
        numerator, denominator = denominator, remainder
        cf_divisions += 1
    verified = None
    pow_muls, gcd_divisions, divisor_moduli = 0, 0, 0
    factors = []
    for period in candidates:
        value, count = _pow_counted(base, period, modulus)
        pow_muls += count
        if value != 1:
            continue
        verified = period
        if period % 2:
            break
        halfway, count = _pow_counted(base, period // 2, modulus)
        pow_muls += count
        for value in (halfway - 1, halfway + 1):
            factor, divisions = _gcd_counted(modulus, value)
            gcd_divisions += divisions
            if 1 < factor < modulus:
                divisor_moduli += 1
                if modulus % factor == 0:
                    factors.append(factor)
        factors = sorted(set(factors))
        break
    return {"outcome": outcome, "continued_fraction_candidates": candidates,
            "verified_period": verified, "factors": factors,
            "cf_integer_divisions": cf_divisions,
            "cf_multiply_add_updates": cf_divisions,
            "modular_multiplications": pow_muls,
            "gcd_integer_divisions": gcd_divisions,
            "divisor_verification_moduli": divisor_moduli,
            "classical_order_enumeration_used": False,
            "classical_trial_division_used": False}


def independent_joint_reference(modulus, base, phase_bits, layout):
    """Direct finite Fourier sum, never called by a circuit builder."""
    _integer("reference phase bits", phase_bits, 1, 8)
    dimension = 1 << phase_bits
    amplitudes = {}
    for phase in range(dimension):
        for exponent in range(dimension):
            data = pow(base, exponent, modulus)
            key = phase | (data << layout.x[0])
            amplitudes[key] = amplitudes.get(key, 0j) + cmath.exp(-2j * math.pi * exponent * phase / dimension) / dimension
    return amplitudes


def validate_small_case(modulus=15, base=2, phase_bits=4, *, exponent_window=2,
                        value_window=2, backend="clean_and"):
    circuit = build_order_finding_windowed(modulus, base, phase_bits,
                                          exponent_window=exponent_window,
                                          value_window=value_window, backend=backend)
    actual, metrics = sparse_state(circuit)
    layout = order_layout(modulus, phase_bits, exponent_window, value_window, backend)
    reference = independent_joint_reference(modulus, base, phase_bits, layout)
    keys = set(actual) | set(reference)
    l2_error = math.sqrt(sum(abs(actual.get(k, 0j) - reference.get(k, 0j))**2 for k in keys))
    max_error = max(abs(actual.get(k, 0j) - reference.get(k, 0j)) for k in keys)
    dirty_weight = sum(abs(a)**2 for k, a in actual.items()
                       if any(k >> wire & 1 for wire in layout.workspace))
    norm = sum(abs(a)**2 for a in actual.values())
    if l2_error > 1e-11 or dirty_weight != 0 or abs(norm - 1) > 1e-11:
        raise AssertionError("Windowed source disagrees with full Fourier reference or clean-work contract")
    probabilities = [0.0] * (1 << phase_bits)
    for key, amplitude in actual.items():
        probabilities[key & ((1 << phase_bits) - 1)] += abs(amplitude)**2
    return {"modulus": modulus, "base": base, "phase_bits": phase_bits,
            "exponent_window": exponent_window, "value_window": value_window,
            "backend": backend, "total_qubits": circuit.num_qubits,
            "full_complex_l2_error": l2_error, "max_complex_amplitude_error": max_error,
            "global_phase_fit_used": False, "dirty_workspace_probability": dirty_weight,
            "state_norm": norm, "phase_probabilities": probabilities,
            "sparse_metrics": metrics, "source_counts": count_source(circuit),
            "initial_state_contract": "All wires reset; actual simulator executes those resets on a basis input",
            "arbitrary_dirty_density_reset_simulated": False,
            "device_shots_executed": False, "formal_proof_reproduced": False}
