# SPDX-License-Identifier: MIT
"""Bounded OpenQASM 3 export with explicit scalar phases.

The pinned Qiskit exporter omits ``QuantumCircuit.global_phase``.  Its
omission also affects custom gate definitions.  This adapter deliberately
accepts only canonical standard-library gates, reset, measurement, barriers,
and bounded if/else blocks.  Custom, composite, open-control and other
instructions must first be lowered by a phase-preserving compiler with its
own explicit bounds.  No lowering, synthesis, simulation, or optional QASM 3
importer is invoked here.

For circuits without feedback, the output is the pinned Qiskit text with a
built-in, zero-wire ``gphase`` immediately after the language declaration.
For feedback, each block's scalar is emitted inside that block.  This keeps
the original branches and bit mappings rather than moving their phases out
of a condition.  Scalars carry no additional gate/resource charge.
"""
from __future__ import annotations

import math

from qiskit import QuantumCircuit, qasm3
from qiskit.circuit import Barrier, ClassicalRegister, Clbit, Measure, Reset
from qiskit.circuit.controlflow import IfElseOp
from qiskit.circuit.library import (
    CCXGate, CHGate, CPhaseGate, CRXGate, CRYGate, CRZGate, CSwapGate,
    CXGate, CYGate, CZGate, HGate, IGate, PhaseGate, RXGate,
    RYGate, RZGate, SGate, SdgGate, SXGate, SwapGate, TGate, TdgGate,
    XGate, YGate, ZGate,
)

# These names are supplied by the pinned Qiskit stdgates.inc mapping.
# U-family aliases are deliberately excluded: the OpenQASM 3 built-in U's
# whole-phase convention differs from Qiskit's UGate, and raw U/u2/u3 export
# does not correct it.  Safely lower Euler gates to literal P/RY first.  Other
# unsupported names are also refused, never exported via a custom definition.
_GATES = {
    "id": IGate, "x": XGate, "y": YGate, "z": ZGate, "h": HGate,
    "s": SGate, "sdg": SdgGate, "t": TGate, "tdg": TdgGate, "sx": SXGate,
    "rx": RXGate, "ry": RYGate, "rz": RZGate, "p": PhaseGate,
    "cx": CXGate, "cy": CYGate, "cz": CZGate, "ch": CHGate,
    "cp": CPhaseGate, "crx": CRXGate, "cry": CRYGate, "crz": CRZGate,
    "swap": SwapGate, "ccx": CCXGate, "cswap": CSwapGate,
}
LITERAL_GATE_NAMES = frozenset(_GATES)


def _number(value, label):
    if isinstance(value, bool):
        raise ValueError(f"{label} must be a finite bound number")
    try:
        result = float(value)
    except (TypeError, ValueError, OverflowError) as error:
        raise ValueError(f"{label} must be a finite bound number") from error
    if not math.isfinite(result):
        raise ValueError(f"{label} must be a finite bound number")
    return result


def _limit(value, name, upper):
    if type(value) is not int or not 1 <= value <= upper:
        raise ValueError(f"{name} must be an integer in [1, {upper}]")
    return value


def _canonical_gate(operation):
    cls = _GATES.get(operation.name)
    if cls is None:
        raise ValueError(f"Unsupported or composite operation {operation.name!r}; lower it safely first")
    parameters = [_number(value, "gate parameter") for value in operation.params]
    try:
        expected = cls(*parameters)
    except (TypeError, ValueError) as error:
        raise ValueError("Literal operation has a noncanonical parameter signature") from error
    # Singleton builtins and their mutable variants have two concrete types.
    # A plain Gate named 'x', or a subclass spoofing base_class, is rejected.
    if (type(operation) not in {cls, type(expected)} or operation.base_class is not cls
            or operation.name != expected.name or operation.num_qubits != expected.num_qubits
            or operation.num_clbits != 0 or operation.params != expected.params):
        raise ValueError("Literal operation must be the canonical Qiskit standard gate")
    if hasattr(operation, "ctrl_state") and operation.ctrl_state != (1 << operation.num_ctrl_qubits)-1:
        raise ValueError("Open controls must first be lowered phase-preservingly")
    return parameters


def _condition(condition, available_bits):
    if type(condition) is not tuple or len(condition) != 2:
        raise ValueError("Only a bound Clbit/register equality condition is supported")
    target, value = condition
    if isinstance(target, Clbit):
        if type(value) not in {int, bool} or int(value) not in (0, 1) or target not in available_bits:
            raise ValueError("Single-bit equality must use an available bit and zero or one")
        return (target,), int(value)
    if isinstance(target, ClassicalRegister):
        bits = tuple(target)
        if (type(value) is not int or not bits or len(bits) > 128
                or not 0 <= value < (1 << len(bits)) or any(bit not in available_bits for bit in bits)):
            raise ValueError("Register equality must use available bits and a bound unsigned value")
        return bits, value
    raise ValueError("Only Clbit/register equality conditions are supported")


def _validate(circuit, max_qubits, max_clbits, max_operations):
    if not isinstance(circuit, QuantumCircuit) or not 1 <= circuit.num_qubits <= max_qubits:
        raise ValueError("Export requires a bounded QuantumCircuit")
    if circuit.num_clbits > max_clbits:
        raise ValueError("Classical-bit export bound exceeded")
    total, feedback = 0, False
    active = set()

    def visit(block, depth):
        nonlocal total, feedback
        if depth > 16 or id(block) in active:
            raise ValueError("Feedback block nesting/cycle bound exceeded")
        if block.num_parameters:
            raise ValueError("Export requires fully bound circuit parameters")
        _number(block.global_phase, "global phase")
        active.add(id(block))
        for item in block.data:
            total += 1
            if total > max_operations:
                raise ValueError("Total literal export-operation bound exceeded")
            operation = item.operation
            if type(operation) is IfElseOp:
                feedback = True
                _condition(operation.condition, set(block.clbits))
                if not 1 <= len(operation.blocks) <= 2:
                    raise ValueError("Feedback needs a true block and optional false block")
                for child in operation.blocks:
                    if child.num_qubits != len(item.qubits) or child.num_clbits != len(item.clbits):
                        raise ValueError("Feedback block wire mappings do not match its instruction")
                    visit(child, depth+1)
            elif operation.name == "reset":
                if (type(operation) not in {Reset, type(Reset())} or operation.base_class is not Reset
                        or len(item.qubits) != 1 or item.clbits):
                    raise ValueError("Reset must be a canonical single-wire operation")
            elif operation.name == "measure":
                if (type(operation) not in {Measure, type(Measure())} or operation.base_class is not Measure
                        or len(item.qubits) != 1 or len(item.clbits) != 1):
                    raise ValueError("Measurement must map one quantum wire to one classical bit")
            elif operation.name == "barrier":
                if type(operation) is not Barrier or item.clbits or not item.qubits:
                    raise ValueError("Barrier must be a canonical nonempty quantum-wire barrier")
            else:
                _canonical_gate(operation)
                if item.clbits or len(item.qubits) != operation.num_qubits:
                    raise ValueError("Literal gate has a noncanonical wire signature")
        active.remove(id(block))

    visit(circuit, 0)
    return feedback


def _feedback_text(circuit):
    """Render only already-validated literal operations and if/else blocks."""
    lines = ["OPENQASM 3.0;", 'include "stdgates.inc";']
    if circuit.num_clbits:
        lines.append(f"bit[{circuit.num_clbits}] c;")
    lines.append(f"qubit[{circuit.num_qubits}] q;")

    def render(block, qmap, cmap, indent):
        phase = _number(block.global_phase, "global phase")
        if phase != 0:
            lines.append(f"{indent}gphase({phase!r});")
        for item in block.data:
            operation = item.operation
            qindices = [qmap[block.find_bit(bit).index] for bit in item.qubits]
            cindices = [cmap[block.find_bit(bit).index] for bit in item.clbits]
            if type(operation) is IfElseOp:
                bits, value = _condition(operation.condition, set(block.clbits))
                conditions = [f"c[{cmap[block.find_bit(bit).index]}] == {(value >> i) & 1}"
                              for i, bit in enumerate(bits)]
                lines.append(indent+"if ("+" && ".join(conditions)+") {")
                render(operation.blocks[0], qindices, cindices, indent+"  ")
                if len(operation.blocks) == 2:
                    lines.append(indent+"} else {")
                    render(operation.blocks[1], qindices, cindices, indent+"  ")
                lines.append(indent+"}")
            elif operation.name == "measure":
                lines.append(f"{indent}c[{cindices[0]}] = measure q[{qindices[0]}];")
            elif operation.name == "reset":
                lines.append(f"{indent}reset q[{qindices[0]}];")
            elif operation.name == "barrier":
                lines.append(indent+"barrier "+", ".join(f"q[{i}]" for i in qindices)+";")
            else:
                name = operation.name
                params = _canonical_gate(operation)
                suffix = "("+", ".join(repr(value) for value in params)+")" if params else ""
                lines.append(indent+name+suffix+" "+", ".join(f"q[{i}]" for i in qindices)+";")

    render(circuit, list(range(circuit.num_qubits)), list(range(circuit.num_clbits)), "")
    return "\n".join(lines)+"\n"


def dumps_phase_safe(circuit: QuantumCircuit, *, max_qubits: int = 128,
                     max_operations: int = 2_000_000, max_clbits: int = 4096) -> str:
    """Export a bound literal circuit, retaining each whole scalar phase.

    The operation bound sums all feedback branch instructions.  The maximum
    accepted dimensions are 128 quantum wires, 4096 classical bits, two
    million instructions and sixteen nested feedback blocks.  Unsupported
    composite instructions are rejected even when their overall scalar is
    zero.  No optional importer round trip or hardware/formal claim is made.
    """
    _limit(max_qubits, "max_qubits", 128)
    _limit(max_clbits, "max_clbits", 4096)
    _limit(max_operations, "max_operations", 2_000_000)
    feedback = _validate(circuit, max_qubits, max_clbits, max_operations)
    if feedback:
        return _feedback_text(circuit)
    rendered = qasm3.dumps(circuit)
    declaration, separator, remainder = rendered.partition("\n")
    if not separator or declaration != "OPENQASM 3.0;" or "\ngate " in rendered:
        raise RuntimeError("Pinned Qiskit exporter emitted an unexpected declaration or custom definition")
    phase = _number(circuit.global_phase, "global phase")
    return rendered if phase == 0 else f"{declaration}\ngphase({phase!r});\n{remainder}"
