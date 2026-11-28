# SPDX-License-Identifier: MIT
"""Original full modular/order circuits using a preserved optimized carry adder.

No quantum arithmetic matrix or modular-permutation oracle generates gates.
Every gate, projective measurement, correction, preparation and readout is
literal.  The input domain is x < N and clean arithmetic work.  Invalid/dirty
inputs have no modular arithmetic promise.  Exact sparse arithmetic executes
both outcomes before equal-channel compression; the subsequent literal IQFT
uses unnormalized binary64 arithmetic and has its own explicit diagnostics.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import asdict, dataclass
import cmath
import hashlib
import importlib.util
import math
import os
from pathlib import Path
import re
import stat
import sys

MAX_INTEGER_BITS = 12
MAX_PHASE_BITS = 24
MAX_QUBITS = 64
MAX_EVENTS = 500_000
MAX_EXACT_INPUTS = 256
MAX_EXACT_STATES = 4096
MAX_GATE_STATE_WORK = 25_000_000
MAX_SIM_PHASE_BITS = 6
MAX_REFERENCE_PHASE_BITS = 10
MAX_QASM_BYTES = 32 * 1024 * 1024

PRESERVED_PINS = {
    "preserved_one_and_adder.py": "f0afd1b0cb9b06e4fc0a714e78aac6547d58944601a1143ecd8fa32c1143dc76",
    "preserved_measured_reference.py": "9149bee02a0cdef1d3dde60e4aea21f1f909b257a0e2885266172b00ad9e05fd",
}


def _preserved(filename):
    path = Path(__file__).resolve().parent / filename
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as handle:
        info = os.fstat(handle.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_size > 128 * 1024:
            raise ValueError("Preserved ordinary bounded source required")
        raw = handle.read(128 * 1024 + 1)
    if len(raw) > 128 * 1024 or hashlib.sha256(raw).hexdigest() != PRESERVED_PINS[filename]:
        raise ValueError("Preserved source identity differs")
    # The module key includes its source and location: a previously imported
    # neighboring implementation cannot substitute for these actual bytes.
    name = "_measured_shor_" + hashlib.sha256(str(path).encode() + raw).hexdigest()
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    exec(compile(raw, str(path), "exec"), module.__dict__)
    return module


_adder = _preserved("preserved_one_and_adder.py")
_ref = _preserved("preserved_measured_reference.py")
Field = _ref.Cyclotomic16


def _int(name, value, low, high):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f"{name} must be an integer in [{low},{high}]")
    return value


def _instance(modulus, base):
    _int("modulus", modulus, 3, (1 << MAX_INTEGER_BITS) - 1)
    _int("base", base, 1, modulus - 1)
    if math.gcd(modulus, base) != 1:
        raise ValueError("Base must be coprime to modulus")
    return (modulus - 1).bit_length()


@dataclass(frozen=True)
class Event:
    name: str
    wires: tuple[int, ...]
    bit: int | None = None
    condition: int | None = None
    numerator: int = 0
    denominator_power: int = 0


@dataclass(frozen=True)
class Program:
    qubits: int
    classical_bits: int
    events: tuple[Event, ...]
    kind: str
    modulus: int
    base_or_constant: int
    integer_bits: int
    phase_bits: int = 0
    iqft_start: int | None = None
    controls: int = 0
    core_calls: int = 0
    helper_wires: tuple[int, ...] = ()
    work_wires: tuple[int, ...] = ()


def validate(program):
    if type(program) is not Program:
        raise ValueError("Program required")
    _int("quantum allocation", program.qubits, 1, MAX_QUBITS)
    _int("classical allocation", program.classical_bits, 1, MAX_PHASE_BITS + 1)
    _int("integer bits", program.integer_bits, 1, MAX_INTEGER_BITS)
    _int("phase bits", program.phase_bits, 0, MAX_PHASE_BITS)
    _int("controls", program.controls, 0, 2)
    _int("core calls", program.core_calls, 0, MAX_EVENTS)
    if type(program.kind) is not str or program.kind not in {"modular_add", "controlled_multiplier", "order_finding"}:
        raise ValueError("Known source kind required")
    for allocation in (program.helper_wires, program.work_wires):
        if type(allocation) is not tuple or len(allocation) > MAX_QUBITS or len(set(allocation)) != len(allocation):
            raise ValueError("Bounded distinct allocation tuple required")
        for wire in allocation: _int("allocated wire", wire, 0, program.qubits - 1)
    if type(program.events) is not tuple or len(program.events) > MAX_EVENTS:
        raise ValueError("Bounded immutable event sequence required")
    arity = {"h": 1, "x": 1, "t": 1, "tdg": 1, "s": 1, "sdg": 1,
             "z": 1, "cx": 2, "p": 1, "cp": 2, "reset": 1, "measure": 1,
             "feedback_end": 1}
    opened = False; active_helper = None; corrections = 0; terminal = False
    for index, event in enumerate(program.events):
        if type(event) is not Event or type(event.name) is not str or event.name not in arity or type(event.wires) is not tuple:
            raise ValueError("Literal event required")
        if len(event.wires) != arity[event.name] or len(set(event.wires)) != len(event.wires):
            raise ValueError("Event arity or repeated wires differ")
        for wire in event.wires:
            _int("wire", wire, 0, program.qubits - 1)
        if event.name in {"measure", "feedback_end"}:
            _int("classical write/boundary", event.bit, 0, program.classical_bits - 1)
        elif event.bit is not None:
            raise ValueError("Unitary event cannot write a bit")
        if event.condition is not None:
            _int("condition", event.condition, 0, program.classical_bits - 1)
            if event.name in {"measure", "reset", "feedback_end"}:
                raise ValueError("Only unitary correction bodies may be conditional")
        if event.name in {"p", "cp"}:
            _int("phase denominator power", event.denominator_power, 0, MAX_PHASE_BITS)
            _int("phase numerator", event.numerator, -(1 << MAX_PHASE_BITS), 1 << MAX_PHASE_BITS)
        elif event.numerator or event.denominator_power:
            raise ValueError("Nonphase gate cannot contain an angle")
        if event.condition is not None:
            if event.condition != 0 or not opened or terminal:
                raise ValueError("Correction must use the currently measured reusable bit zero")
            corrections += 1
        elif opened and event.name != "feedback_end":
            raise ValueError("Unclosed correction before unconditional work")
        if event.name == "measure":
            if event.bit == 0:
                if terminal or opened or (program.iqft_start is not None and index >= program.iqft_start):
                    raise ValueError("Invalid helper measurement location")
                if event.wires[0] not in program.helper_wires:
                    raise ValueError("Measured helper outside allocation")
                opened = True; active_helper = event.wires[0]; corrections = 0
            else:
                if opened or program.kind != "order_finding" or program.iqft_start is None or index < program.iqft_start:
                    raise ValueError("Only terminal clock readout may write nonzero bits")
                if event.wires[0] >= program.phase_bits or event.bit != event.wires[0] + 1:
                    raise ValueError("Terminal clock readout mapping differs")
                terminal = True
        elif event.name == "feedback_end":
            if not opened or event.bit != 0 or event.wires != (active_helper,) or corrections != 4:
                raise ValueError("Complete four-gate correction boundary required")
            opened = False; active_helper = None
        elif terminal:
            raise ValueError("Unitary work after terminal readout")
    if opened: raise ValueError("Unclosed correction at EOF")
    if program.iqft_start is not None:
        _int("IQFT offset", program.iqft_start, 0, len(program.events))
        if any(e.condition is not None or e.name in {"reset", "feedback_end"}
               for e in program.events[program.iqft_start:]):
            raise ValueError("IQFT suffix must be static with final readout only")


class Builder:
    def __init__(self, qubits):
        _int("builder allocation", qubits, 1, MAX_QUBITS)
        self.qubits = qubits
        self.events = []
        self.core_calls = 0

    def add(self, name, wires, *, bit=None, condition=None, numerator=0, denominator_power=0):
        arity = {"h":1,"x":1,"t":1,"tdg":1,"s":1,"sdg":1,"z":1,"cx":2,
                 "p":1,"cp":2,"reset":1,"measure":1,"feedback_end":1}
        if type(name) is not str or name not in arity or type(wires) not in {list,tuple} or len(wires)!=arity[name]:
            raise ValueError("Bounded literal wire sequence required")
        if len(set(wires)) != len(wires): raise ValueError("Distinct wires required")
        for wire in wires: _int("wire",wire,0,self.qubits-1)
        if bit is not None: _int("bit",bit,0,MAX_PHASE_BITS)
        if condition is not None: _int("condition",condition,0,0)
        if name in {"p","cp"}:
            _int("phase numerator",numerator,-(1<<MAX_PHASE_BITS),1<<MAX_PHASE_BITS)
            _int("phase denominator power",denominator_power,0,MAX_PHASE_BITS)
        elif numerator or denominator_power: raise ValueError("Unexpected phase parameters")
        if len(self.events) >= MAX_EVENTS:
            raise ValueError("Source materialization cap exceeded")
        self.events.append(Event(name, tuple(wires), bit, condition, numerator, denominator_power))

    def ccx(self, a, b, target):
        # Exact seven-T CCX, including the relative phase corrections.
        for name, wires in [
            ("h", (target,)), ("cx", (b, target)), ("tdg", (target,)),
            ("cx", (a, target)), ("t", (target,)), ("cx", (b, target)),
            ("tdg", (target,)), ("cx", (a, target)), ("t", (b,)),
            ("t", (target,)), ("h", (target,)), ("cx", (a, b)),
            ("t", (a,)), ("tdg", (b,)), ("cx", (a, b)),
        ]:
            self.add(name, wires)

    def controlled_swap(self, control, first, second):
        self.add("cx", (second, first))
        self.ccx(control, first, second)
        self.add("cx", (second, first))

    def constant_add(self, value, y, constant, helpers, controls, direction=1):
        for allocation in (y,constant,helpers,controls):
            if type(allocation) not in {tuple,list} or len(allocation)>MAX_INTEGER_BITS+1:
                raise ValueError("Bounded arithmetic wire sequence required")
        m = len(y)
        _int("constant-adder width",m,1,MAX_INTEGER_BITS+1)
        _int("constant",value,-(1<<m),(1<<m)-1)
        if type(direction) is not int or direction not in {-1,1}: raise ValueError("Direction must be plus or minus one")
        if len(constant)!=m or len(helpers)!=m-1 or len(controls)>2:
            raise ValueError("Constant-adder layout differs")
        allocation=(*y,*constant,*helpers,*controls)
        if len(set(allocation))!=len(allocation): raise ValueError("Arithmetic wires must be distinct")
        for wire in allocation: _int("arithmetic wire",wire,0,self.qubits-1)
        value %= 1 << m
        if value == 0:
            return
        bits = [q for i, q in enumerate(constant) if value >> i & 1]
        def prepare(sequence):
            for wire in sequence:
                if len(controls) == 2:
                    self.ccx(*controls, wire)
                elif len(controls) == 1:
                    self.add("cx", (*controls, wire))
                else:
                    self.add("x", (wire,))
        prepare(bits)
        if direction == -1:
            for wire in y:
                self.add("x", (wire,))
        mapping = (*constant, *y, *helpers)
        core = _adder.build_core(m, initialize_helpers=False)
        # Map the exact preserved source events, including every helper's
        # measurement and correction. Each grouped correction is completed
        # before the reusable feedback bit receives another result.
        active = False
        last_helper = None
        for event in core.events:
            if active and event.condition_bit is None:
                self.add("feedback_end", (last_helper,), bit=0)
                active = False
            wires = tuple(mapping[q] for q in event.wires)
            if event.name == "measure":
                last_helper = wires[0]
            self.add(event.name, wires, bit=0 if event.bit is not None else None,
                     condition=0 if event.condition_bit is not None else None)
            active = event.condition_bit is not None
        if active:
            self.add("feedback_end", (last_helper,), bit=0)
        self.core_calls += 1
        if direction == -1:
            for wire in y:
                self.add("x", (wire,))
        prepare(reversed(bits))

    def modular_add(self, modulus, value, y, flag, constant, helpers, controls, inverse=False):
        _int("modulus",modulus,3,(1<<MAX_INTEGER_BITS)-1)
        _int("constant",value,0,modulus-1)
        if type(inverse) is not bool: raise ValueError("Inverse flag must be Boolean")
        for allocation in (y,constant,helpers,controls):
            if type(allocation) not in {tuple,list} or len(allocation)>MAX_INTEGER_BITS+1:
                raise ValueError("Bounded modular layout required")
        n=(modulus-1).bit_length()
        if len(y)!=n+1 or len(constant)!=n+1 or len(helpers)!=n or len(controls)>2:
            raise ValueError("Modular layout differs")
        allocation=(*y,flag,*constant,*helpers,*controls)
        if len(set(allocation))!=len(allocation): raise ValueError("Modular wires must be distinct")
        for wire in allocation: _int("modular wire",wire,0,self.qubits-1)
        if value == 0:
            return
        sequence = [
            ("add", value, controls), ("add", -modulus, ()), ("cx", y[-1], flag),
            ("add", modulus, (flag,)), ("add", -value, controls),
            ("x", y[-1]), ("cx", y[-1], flag), ("x", y[-1]), ("add", value, controls),
        ]
        for item in reversed(sequence) if inverse else sequence:
            if item[0] == "add":
                self.constant_add(item[1], y, constant, helpers, item[2], -1 if inverse else 1)
            elif item[0] == "cx":
                self.add("cx", item[1:])
            else:
                self.add("x", item[1:])

    def multiplier(self, modulus, multiplier, control, x, y, flag, constant, helpers):
        n=_instance(modulus,multiplier)
        for allocation in (x,y,constant,helpers):
            if type(allocation) not in {tuple,list} or len(allocation)>MAX_INTEGER_BITS+1:
                raise ValueError("Bounded multiplier layout required")
        if len(x)!=n or len(y)!=n+1 or len(constant)!=n+1 or len(helpers)!=n:
            raise ValueError("Multiplier layout differs")
        allocation=(control,*x,*y,flag,*constant,*helpers)
        if len(set(allocation))!=len(allocation): raise ValueError("Multiplier wires must be distinct")
        for wire in allocation: _int("multiplier wire",wire,0,self.qubits-1)
        if multiplier == 1:
            return
        for bit, wire in enumerate(x):
            value = multiplier * pow(2, bit, modulus) % modulus
            self.modular_add(modulus, value, y, flag, constant, helpers, (control, wire))
        for first, second in zip(x, y):
            self.controlled_swap(control, first, second)
        inverse = pow(multiplier, -1, modulus)
        for bit, wire in reversed(list(enumerate(x))):
            value = inverse * pow(2, bit, modulus) % modulus
            self.modular_add(modulus, value, y, flag, constant, helpers, (control, wire), True)


def build_modular_add(modulus, value, controls=0, *, inverse=False, initialize=False):
    _int("modulus", modulus, 3, (1 << MAX_INTEGER_BITS) - 1)
    _int("constant", value, 0, modulus - 1)
    _int("controls", controls, 0, 2)
    if type(inverse) is not bool or type(initialize) is not bool:
        raise ValueError("Flags must be Boolean")
    n = (modulus - 1).bit_length(); m = n + 1
    y = tuple(range(controls, controls + m)); flag = controls + m
    constant = tuple(range(flag + 1, flag + 1 + m))
    helpers = tuple(range(flag + 1 + m, controls + 3 * n + 3))
    builder = Builder(controls + 3 * n + 3)
    if initialize:
        for wire in range(builder.qubits): builder.add("reset", (wire,))
    builder.modular_add(modulus, value, y, flag, constant, helpers, tuple(range(controls)), inverse)
    program = Program(builder.qubits, 1, tuple(builder.events), "modular_add", modulus,
                      value, n, controls=controls, core_calls=builder.core_calls,
                      helper_wires=helpers, work_wires=(y[-1], flag, *constant, *helpers))
    validate(program); return program


def build_multiplier(modulus, multiplier, *, initialize=False):
    n = _instance(modulus, multiplier)
    if type(initialize) is not bool: raise ValueError("initialize must be Boolean")
    if 720 * n * (n + 1) > MAX_EVENTS:
        raise ValueError("Multiplier source preflight exceeded")
    x = tuple(range(1, n + 1)); y = tuple(range(n + 1, 2 * n + 2))
    flag = 2 * n + 2; constant = tuple(range(flag + 1, flag + n + 2))
    helpers = tuple(range(3 * n + 4, 4 * n + 4))
    builder = Builder(4 * n + 4)
    if initialize:
        for wire in range(builder.qubits): builder.add("reset", (wire,))
    builder.multiplier(modulus, multiplier, 0, x, y, flag, constant, helpers)
    program = Program(builder.qubits, 1, tuple(builder.events), "controlled_multiplier",
                      modulus, multiplier, n, core_calls=builder.core_calls,
                      helper_wires=helpers, work_wires=(*y, flag, *constant, *helpers))
    validate(program); return program


def build_order(modulus=15, base=2, phase_bits=4, *, readout=True):
    n = _instance(modulus, base)
    _int("phase bits", phase_bits, 1, MAX_PHASE_BITS)
    if type(readout) is not bool: raise ValueError("readout must be Boolean")
    # Refuse before constructing the event list or any state allocation.
    if 720 * n * (n + 1) * phase_bits + 10 * phase_bits ** 2 > MAX_EVENTS:
        raise ValueError("Order source materialization preflight exceeded")
    q = phase_bits + 4 * n + 3
    builder = Builder(q)
    phase = tuple(range(phase_bits)); x = tuple(range(phase_bits, phase_bits + n))
    y = tuple(range(phase_bits + n, phase_bits + 2 * n + 1))
    flag = phase_bits + 2 * n + 1
    constant = tuple(range(flag + 1, flag + n + 2))
    helpers = tuple(range(phase_bits + 3 * n + 3, q))
    for wire in range(q): builder.add("reset", (wire,))
    builder.add("x", (x[0],))
    for wire in phase: builder.add("h", (wire,))
    for bit, control in enumerate(phase):
        builder.multiplier(modulus, pow(base, 1 << bit, modulus), control, x, y, flag, constant, helpers)
    iqft_start = len(builder.events)
    # Reverse the literal positive QFT, preserving its final bit reversal.
    for low in range(phase_bits // 2):
        first, second = low, phase_bits - low - 1
        for a, b in [(first, second), (second, first), (first, second)]: builder.add("cx", (a, b))
    for target in range(phase_bits):
        for control in range(target):
            builder.add("cp", (control, target), numerator=-1, denominator_power=target - control)
        builder.add("h", (target,))
    if readout:
        for bit in phase: builder.add("measure", (bit,), bit=1 + bit)
    program = Program(q, phase_bits + 1 if readout else 1, tuple(builder.events),
                      "order_finding", modulus, base, n, phase_bits, iqft_start,
                      core_calls=builder.core_calls, helper_wires=helpers,
                      work_wires=(*y, flag, *constant, *helpers))
    validate(program); return program


def counts(program):
    validate(program)
    mandatory = Counter(e.name for e in program.events if e.condition is None and e.name != "feedback_end")
    conditional = Counter(e.name for e in program.events if e.condition is not None)
    qclock = [0] * program.qubits; cclock = [0] * program.classical_bits
    active_condition = None; decision_tick = None
    for e in program.events:
        if e.name == "feedback_end":
            # Serialization fence: subsequent overwrite and carry use depend
            # on completion of the actual conditional corrections.
            cclock[e.bit] = max(cclock[e.bit], decision_tick or 0, *(qclock[q] for q in e.wires))
            active_condition = None; continue
        deps = [qclock[q] for q in e.wires]
        if e.condition is not None:
            if active_condition is None:
                decision_tick = cclock[e.condition] + 1
            active_condition = e.condition; deps.append(decision_tick)
        # A write to the reusable result bit is ordered after its earlier
        # read/decision, even when the newly measured carry wire differs.
        if e.name == "measure": deps.append(cclock[e.bit])
        tick = max(deps, default=0) + 1
        for wire in e.wires: qclock[wire] = tick
        if e.name == "measure": cclock[e.bit] = tick
        if e.condition is not None: cclock[e.condition] = max(cclock[e.condition], tick)
    return {
        "logical_qubits": program.qubits, "classical_bits": program.classical_bits,
        "carry_helpers": len(program.helper_wires), "optimized_core_calls": program.core_calls,
        "mandatory_counts": dict(sorted(mandatory.items())),
        "all_one_feedback_counts": dict(sorted(conditional.items())),
        "T_Tdg": mandatory["t"] + mandatory["tdg"],
        "minimum_executed_primitives": sum(mandatory.values()),
        "maximum_executed_primitives": sum(mandatory.values()) + sum(conditional.values()),
        "ideal_expected_primitives": sum(mandatory.values()) + sum(conditional.values()) / 2,
        "helper_measurements": sum(e.name == "feedback_end" for e in program.events),
        "serial_classical_decisions": sum(e.name == "feedback_end" for e in program.events),
        "unit_dependency_depth_all_one": max(qclock + cclock),
        "arbitrary_controlled_phase_gates": mandatory["cp"],
        "exact_logical_angle_model": "cp(-pi/2**k); arithmetic Clifford+T ideal",
        "physical_synthesis_and_feedback_model": None,
        "generation_executed": True, "simulation_executed": False,
    }


def _initial(program, initial):
    if initial is None: return {0: Field.one()}
    if type(initial) is not dict or not 1 <= len(initial) <= MAX_EXACT_INPUTS:
        raise ValueError("Initial exact sparse state must be a bounded dictionary")
    for value, amplitude in initial.items():
        _int("initial basis", value, 0, (1 << program.qubits) - 1)
        if not isinstance(amplitude, Field) or not amplitude:
            raise ValueError("Initial coefficients must be nonzero exact field values")
    norm = sum((a.conjugate() * a for a in initial.values()), Field.zero())
    if norm != Field.one(): raise ValueError("Initial exact norm must be one")
    return dict(initial)


def _float_apply(amplitudes, event):
    out = {}
    if event.name == "h":
        mask = 1 << event.wires[0]
        for value, amplitude in amplitudes.items():
            zero = value & ~mask; half = amplitude / math.sqrt(2)
            out[zero] = out.get(zero, 0j) + half
            out[zero | mask] = out.get(zero | mask, 0j) + (-half if value & mask else half)
    elif event.name == "cx":
        for value, amplitude in amplitudes.items():
            target = value ^ (1 << event.wires[1]) if value >> event.wires[0] & 1 else value
            out[target] = out.get(target, 0j) + amplitude
    elif event.name == "cp":
        phase = cmath.exp(1j * math.pi * event.numerator / (1 << event.denominator_power))
        for value, amplitude in amplitudes.items():
            out[value] = amplitude * phase if all(value >> q & 1 for q in event.wires) else amplitude
    else:
        raise ValueError("Unsupported literal IQFT event")
    # Preserve every raw binary64 entry, including computed zero/near-zero;
    # no normalization, pruning or probability clipping is performed.
    return out


def simulate(program, *, initial=None):
    validate(program)
    if program.phase_bits > MAX_SIM_PHASE_BITS:
        raise ValueError("Bounded order simulation permits at most six phase bits")
    if len(program.events) * max(1, 1 << program.phase_bits) * 4 > MAX_GATE_STATE_WORK:
        raise ValueError("Gate-state work preflight exceeded")
    amplitudes = _initial(program, initial)
    branches = None; measured_helper = None; work = 0; peak = len(amplitudes); merged = 0
    arithmetic_norm = None; floating = False; terminal = []
    for index, e in enumerate(program.events):
        if index == program.iqft_start:
            if branches is not None: raise ValueError("Arithmetic left an open measurement")
            arithmetic_norm = sum((a.conjugate() * a for a in amplitudes.values()), Field.zero())
            if arithmetic_norm != Field.one(): raise AssertionError("Arithmetic exact norm differs")
            if any(any(v >> q & 1 for q in program.work_wires) for v in amplitudes):
                raise AssertionError("Arithmetic work not restored before IQFT")
            amplitudes = {v: a.as_complex() for v, a in amplitudes.items()}
            floating = True
        if e.name == "measure" and all(x.name == "measure" and x.condition is None for x in program.events[index:]):
            terminal = program.events[index:]; break
        current = sum(len(b) for b in branches.values()) if branches is not None else len(amplitudes)
        work += current
        if work > MAX_GATE_STATE_WORK: raise ValueError("Actual gate-state work cap exceeded")
        if floating:
            amplitudes = _float_apply(amplitudes, e)
        elif e.name == "measure":
            if branches is not None or e.bit != 0: raise ValueError("One reusable feedback bit required")
            measured_helper = e.wires[0]
            branches = {m: {v: a for v, a in amplitudes.items() if (v >> measured_helper & 1) == m} for m in (0, 1)}
        elif e.name == "feedback_end":
            if branches is None or e.wires != (measured_helper,) or e.bit != 0:
                raise ValueError("Feedback boundary differs")
            if branches[0] != branches[1] or any(v >> measured_helper & 1 for v in branches[0]):
                raise AssertionError("Corrected outcome states differ or leave a dirty carry")
            # This is a proven equal-channel compression for this executed
            # exact state: rho0+rho1 = |sqrt(2)*psi0><sqrt(2)*psi0|.
            # Both literal projected branches and all correction gates ran.
            amplitudes = {v: a.sqrt2() for v, a in branches[0].items()}
            branches = None; measured_helper = None; merged += 1
        else:
            if e.condition is not None and branches is None: raise ValueError("Condition before measurement")
            event = _ref.Event(e.name, e.wires)
            if branches is None:
                amplitudes = _ref._field_apply(amplitudes, event)
            else:
                for outcome in (0, 1):
                    if e.condition is None or outcome == 1:
                        branches[outcome] = _ref._field_apply(branches[outcome], event)
        peak = max(peak, sum(len(b) for b in branches.values()) if branches is not None else len(amplitudes))
        if peak > MAX_EXACT_STATES: raise ValueError("Actual sparse support cap exceeded")
    if branches is not None: raise ValueError("Unclosed measured carry")
    if not floating:
        arithmetic_norm = sum((a.conjugate() * a for a in amplitudes.values()), Field.zero())
        if arithmetic_norm != Field.one(): raise AssertionError("Final exact norm differs")
    raw_mass = sum(abs(a if floating else a.as_complex()) ** 2 for a in amplitudes.values())
    return amplitudes, {
        "arithmetic_exact_norm_one": arithmetic_norm == Field.one(),
        "exact_equal_feedback_pairs": merged, "gate_state_visits": work,
        "peak_sparse_support": peak, "terminal_readout_events": len(terminal),
        "raw_output_mass": raw_mass, "raw_output_mass_defect": raw_mass - 1,
        "normalization_or_pruning_or_postselection": False,
        "cleanup_outcome_law": f"All {merged} historical helper results form an independent uniform product law; exact both-branch equality checked after each measured correction",
        "final_feedback_bit_law": "uniform and independent of subsequent quantum/clock readout" if merged else "zero, unwritten",
        "terminal_projector_scope": "Final commuting clock projectors evaluated from full raw amplitudes; no exponentially repeated collapsed arrays",
        "arithmetic_model": "Exact Q(zeta16) arithmetic over every literal primitive and both outcomes",
        "IQFT_model": "unrenormalized literal binary64 IQFT" if floating else None,
        "hardware_angle_synthesis_or_formal_certificate": False,
    }


def phase_reference(modulus, base, phase_bits):
    _instance(modulus, base); _int("reference phase bits", phase_bits, 1, MAX_REFERENCE_PHASE_BITS)
    dimension = 1 << phase_bits
    groups = {}
    for exponent in range(dimension):
        groups.setdefault(pow(base, exponent, modulus), []).append(exponent)
    answer = []
    for outcome in range(dimension):
        answer.append(sum(abs(sum(cmath.exp(-2j * math.pi * outcome * k / dimension)
                                  for k in exponents)) ** 2 for exponents in groups.values()) / dimension ** 2)
    return answer


def recover(outcome, phase_bits, modulus, base):
    _instance(modulus, base); _int("phase bits", phase_bits, 1, MAX_PHASE_BITS)
    _int("outcome", outcome, 0, (1 << phase_bits) - 1)
    numerator, denominator = outcome, 1 << phase_bits
    previous, current = 1, 0
    candidates = []; divisions = 0; products = 0; pow_calls = 0; pow_bits = 0; gcd_calls = 0
    for _ in range(2 * phase_bits + 2):
        if not denominator: break
        quotient, remainder = divmod(numerator, denominator); divisions += 1
        candidate = quotient * current + previous; products += 1
        if 1 < candidate < modulus: candidates.append(candidate)
        previous, current = current, candidate; numerator, denominator = denominator, remainder
    period = None; factors = []
    for candidate in candidates:
        pow_calls += 1; pow_bits += candidate.bit_length()
        if pow(base, candidate, modulus) == 1:
            period = candidate; break
    if period is not None and period % 2 == 0:
        pow_calls += 1; pow_bits += (period // 2).bit_length()
        halfway = pow(base, period // 2, modulus)
        for value in (halfway - 1, halfway + 1):
            gcd_calls += 1
            factor = math.gcd(value, modulus)
            if 1 < factor < modulus and modulus % factor == 0: factors.append(factor)
    return {
        "outcome": outcome, "candidate_denominators": candidates, "verified_period": period,
        "factors": sorted(set(factors)), "euclidean_divisions": divisions,
        "integer_products": products, "modular_pow_calls": pow_calls,
        "modular_pow_exponent_bits": pow_bits, "gcd_calls": gcd_calls,
        "classical_latency": None, "hidden_order_enumeration": False,
    }


def check_order(modulus=15, base=2, phase_bits=4, *, failure_allowance=0.01):
    if type(failure_allowance) not in {int, float} or not math.isfinite(failure_allowance) or not 0 < failure_allowance < 1:
        raise ValueError("Failure allowance must lie strictly between zero and one")
    program = build_order(modulus, base, phase_bits, readout=True)
    amplitudes, details = simulate(program)
    dimension = 1 << phase_bits; mask = dimension - 1
    probabilities = [0.0] * dimension
    dirty = 0.0
    for value, amplitude in amplitudes.items():
        p = abs(amplitude) ** 2; probabilities[value & mask] += p
        if any(value >> q & 1 for q in program.work_wires): dirty += p
    expected = phase_reference(modulus, base, phase_bits)
    maximum = max(abs(a - b) for a, b in zip(probabilities, expected))
    raw_tv = sum(abs(a - b) for a, b in zip(probabilities, expected)) / 2
    recovery = [recover(y, phase_bits, modulus, base) for y in range(dimension)]
    joint = [{"last_feedback": feedback,"clock_outcome":y,
              "raw_probability":probabilities[y]/2 if details["exact_equal_feedback_pairs"] else (probabilities[y] if feedback==0 else 0.0)}
             for feedback in (0,1) for y in range(dimension)]
    raw_success = sum(p for p, record in zip(probabilities, recovery) if record["factors"])
    ideal_success = sum(p for p, record in zip(expected, recovery) if record["factors"])
    if ideal_success <= 0: trials = None
    elif ideal_success >= 1: trials = 1
    else: trials = math.ceil(math.log(failure_allowance) / math.log1p(-ideal_success))
    if maximum > 2e-10 or dirty > 2e-10 or abs(details["raw_output_mass_defect"]) > 2e-10:
        raise AssertionError("Full output/readout disagrees with independent reference")
    return {
        "modulus": modulus, "base": base, "phase_bits": phase_bits,
        "probabilities": probabilities, "independent_reference": expected,
        "max_probability_discrepancy": maximum, "raw_TV": raw_tv,
        "dirty_work_mass": dirty, "simulation": details, "counts": counts(program),
        "recovery_records": recovery, "raw_factor_success": raw_success,
        "final_classical_joint_law":joint,
        "ideal_reference_factor_success": ideal_success, "ideal_serial_trials": trials,
        "requested_ideal_sampling_failure": failure_allowance,
        "reference_numerical_certificate": False, "physical_fault_allowance": None,
        "success_scope": "fixed base and strict CF verified-period/gcd recovery; no adaptive base or recursive complete factorization",
    }


def qasm3(program):
    validate(program)
    lines = ['OPENQASM 3.0;', 'include "stdgates.inc";',
             f'qubit[{program.qubits}] q;', f'bit[{program.classical_bits}] m;']
    opened = False
    for event in program.events:
        if event.name == "feedback_end":
            if not opened: raise ValueError("Unopened feedback boundary")
            lines.append("}"); opened = False; continue
        if event.condition is not None and not opened:
            lines.append(f"if (m[{event.condition}] == 1) {{"); opened = True
        elif event.condition is None and opened:
            raise ValueError("Unclosed conditional body")
        args = ", ".join(f"q[{q}]" for q in event.wires)
        if event.name == "measure": statement = f"m[{event.bit}] = measure {args};"
        elif event.name == "reset": statement = f"reset {args};"
        elif event.name in {"p", "cp"}:
            statement = f"{event.name}({event.numerator} * pi / {1 << event.denominator_power}) {args};"
        else: statement = f"{event.name} {args};"
        lines.append(("  " if opened else "") + statement)
    if opened: raise ValueError("Unclosed feedback at EOF")
    text = "\n".join(lines) + "\n"
    if len(text.encode()) > MAX_QASM_BYTES: raise ValueError("QASM byte cap exceeded")
    return text


def serialized(program):
    validate(program); return asdict(program)


def qiskit_circuit(program):
    validate(program)
    from qiskit import QuantumCircuit
    circuit = QuantumCircuit(program.qubits, program.classical_bits,
                             name="optimized measured modular Shor")
    index = 0
    def emit(event):
        if event.name == "measure": circuit.measure(event.wires[0], event.bit)
        elif event.name == "reset": circuit.reset(event.wires[0])
        elif event.name in {"p", "cp"}:
            getattr(circuit, event.name)(event.numerator * math.pi / (1 << event.denominator_power), *event.wires)
        else: getattr(circuit, event.name)(*event.wires)
    while index < len(program.events):
        e = program.events[index]
        if e.name == "feedback_end": index += 1; continue
        if e.condition is None: emit(e); index += 1
        else:
            with circuit.if_test((circuit.clbits[e.condition], 1)):
                while index < len(program.events) and program.events[index].name != "feedback_end":
                    emit(program.events[index]); index += 1
    return circuit
