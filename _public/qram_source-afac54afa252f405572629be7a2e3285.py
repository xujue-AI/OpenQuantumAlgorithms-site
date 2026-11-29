"""Original capped QRAMC/QRAMQ circuit generator.

Rosmanis arXiv:2601.15171v1 section 2.1 specifies addressed XOR on
classical input and addressed SWAP on quantum memory. This original
construction emits literal Clifford+T records, with explicit loading,
uncomputation, optional line routing, resets and readout.

UNVALIDATED_SOURCE is a conservative validation marker, not an execution
history. Consult the chapter's separate generation and fixture receipts.
Complete optimization pipelines and physical estimates remain pending.
The implementation uses only the Python standard library and is MIT licensed."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from math import isqrt
from typing import Iterable


STATUS = "UNVALIDATED_SOURCE"
UNITARIES = frozenset(("X", "H", "T", "TDG", "CX"))
EVENTS = UNITARIES | frozenset(("RESET", "MEASURE"))


def _integer(value: int, name: str, minimum: int, maximum: int) -> int:
    if type(value) is not int or not minimum <= value <= maximum:
        raise ValueError(f"{name} must be an exact integer in [{minimum},{maximum}]")
    return value


@dataclass(frozen=True)
class Caps:
    """Materialization caps; these confer no simulation/execution admission."""

    max_memory_bits: int = 64
    max_width: int = 128
    max_gates: int = 100_000
    max_rows: int = 16
    max_field: int = 31

    def validate(self) -> None:
        _integer(self.max_memory_bits, "max_memory_bits", 1, 64)
        _integer(self.max_width, "max_width", 1, 128)
        _integer(self.max_gates, "max_gates", 1, 100_000)
        _integer(self.max_rows, "max_rows", 1, 16)
        _integer(self.max_field, "max_field", 2, 31)


@dataclass(frozen=True)
class Gate:
    name: str
    wires: tuple[int, ...]
    stage: str


@dataclass(frozen=True)
class Layout:
    address: tuple[int, ...]
    interface: int
    bank: tuple[int, ...]
    payload_bits: int
    row: tuple[int, ...] = ()
    symbol: tuple[int, ...] = ()
    scratch: tuple[int, ...] = ()
    ingress: tuple[int, ...] = ()
    validity: tuple[int, ...] = ()
    egress: tuple[int, ...] = ()

    @property
    def capacity(self) -> int:
        return len(self.bank)

    @property
    def width(self) -> int:
        wires = self.address + (self.interface,) + self.bank + self.row + self.symbol + self.scratch + self.ingress + self.validity + self.egress
        return max(wires) + 1


@dataclass(frozen=True)
class Program:
    kind: str
    width: int
    layout: Layout
    gates: tuple[Gate, ...]
    logical_counts: tuple[tuple[str, int], ...]
    topology: str
    preflight_bound: int
    status: str = STATUS

    def as_dict(self) -> dict:
        """An export API, not a claim that an export or example has run."""
        if type(self.width) is not int or not 1 <= self.width <= 128 or len(self.gates) > 100_000:
            raise ValueError("export materialization cap exceeded")
        routed = Counter(g.name for g in self.gates)
        depth_last = [0] * self.width
        for gate in self.gates:
            layer = 1 + max(depth_last[q] for q in gate.wires)
            for q in gate.wires:
                depth_last[q] = layer
        return {
            "schema": "openquantum.qram-source.v1",
            "status": self.status,
            "acceptance": "HOLD",
            "physical_estimate": "NOT_PERFORMED",
            "kind": self.kind,
            "width": self.width,
            "topology": self.topology,
            "preflight_bound": self.preflight_bound,
            "layout": {
                "address": list(self.layout.address),
                "interface": self.layout.interface,
                "bank": list(self.layout.bank),
                "payload_bits": self.layout.payload_bits,
                "capacity": self.layout.capacity,
                "row": list(self.layout.row),
                "symbol": list(self.layout.symbol),
                "scratch": list(self.layout.scratch),
                "ingress": list(self.layout.ingress),
                "validity": list(self.layout.validity),
                "egress": list(self.layout.egress),
            },
            "logical_counts": dict(self.logical_counts),
            "routed_counts": dict(sorted(routed.items())),
            "serial_events": len(self.gates),
            "disjoint_wire_schedule_depth": max(depth_last),
            "source_T_demand": routed.get("T", 0) + routed.get("TDG", 0),
            "rotation_synthesis_error": "zero: only exact H/T/TDG/CX/X source",
            "gates": [dict(name=g.name, wires=list(g.wires), stage=g.stage) for g in self.gates],
        }


@dataclass(frozen=True)
class MembershipPayload:
    bits: tuple[int, ...]
    m: int
    p: int
    list_symbol_count: int
    input_payload_bits: int
    equality_comparisons: int
    pair_reductions: int
    membership_writes: int
    status: str = STATUS


def _bits_width(n: int) -> int:
    return (n - 1).bit_length()


def _core_layout(memory_bits: int, caps: Caps) -> Layout:
    caps.validate()
    n = _integer(memory_bits, "memory_bits", 1, caps.max_memory_bits)
    k = _bits_width(n)
    capacity = 1 << k
    return Layout(tuple(range(k)), k, tuple(range(k + 1, k + 1 + capacity)), n)


def _topology(topology: str) -> str:
    if topology not in ("all_to_all", "line"):
        raise ValueError("topology must be all_to_all or line")
    return topology


def _preflight(counts: Counter, width: int, topology: str, caps: Caps) -> int:
    """Bound before record allocation; restored placement for every remote CX."""
    caps.validate()
    _topology(topology)
    if width > caps.max_width:
        raise ValueError("width cap exceeded")
    for name, value in counts.items():
        if name not in EVENTS or type(value) is not int or value < 0:
            raise ValueError("invalid source-count contract")
    direct = sum(counts.values())
    # A remote CX at distance d uses 2(d-1) SWAPs and one CX. Each SWAP
    # uses three adjacent CXs. For a width-W line, d <= W-1.
    bound = direct if topology == "all_to_all" else direct + 6 * max(width - 2, 0) * counts.get("CX", 0)
    if bound > caps.max_gates:
        raise ValueError(f"conservative expanded-record cap exceeded: {bound}>{caps.max_gates}")
    return bound


def _append(records: list[Gate], name: str, wires: tuple[int, ...], stage: str) -> None:
    records.append(Gate(name, wires, stage))


def _cx(records: list[Gate], control: int, target: int, stage: str) -> None:
    _append(records, "CX", (control, target), stage)


def _swap(records: list[Gate], x: int, y: int, stage: str) -> None:
    _cx(records, x, y, stage)
    _cx(records, y, x, stage)
    _cx(records, x, y, stage)


def _ccx(records: list[Gate], a: int, b: int, t: int, stage: str) -> None:
    """Exact 15-record Toffoli; preserves absolute phase, not relative-phase CCX."""
    _append(records, "H", (t,), stage)
    _cx(records, b, t, stage)
    _append(records, "TDG", (t,), stage)
    _cx(records, a, t, stage)
    _append(records, "T", (t,), stage)
    _cx(records, b, t, stage)
    _append(records, "TDG", (t,), stage)
    _cx(records, a, t, stage)
    _append(records, "T", (b,), stage)
    _append(records, "T", (t,), stage)
    _append(records, "H", (t,), stage)
    _cx(records, a, b, stage)
    _append(records, "T", (a,), stage)
    _append(records, "TDG", (b,), stage)
    _cx(records, a, b, stage)


def _fredkin(records: list[Gate], c: int, x: int, y: int, stage: str) -> None:
    _cx(records, y, x, stage)
    _ccx(records, c, x, y, stage)
    _cx(records, y, x, stage)


def _logical_query_counts(kind: str, layout: Layout, enabled: bool = False) -> Counter:
    k_capacity = len(layout.address) * layout.capacity
    central_cx = 1 if kind == "classical" else 3
    counts = Counter({"H": 2 * k_capacity, "T": 4 * k_capacity, "TDG": 3 * k_capacity, "CX": 8 * k_capacity + central_cx})
    if enabled:
        if kind != "classical" or len(layout.validity) != 1:
            raise ValueError("only classical membership accepts one enable flag")
        counts.update({"H": 2, "T": 4, "TDG": 3, "CX": 5})
    return counts


def _query_records(kind: str, layout: Layout, enabled: bool = False) -> list[Gate]:
    records: list[Gate] = []
    for phase, order in (("query.permute", range(len(layout.address))), ("query.unpermute", reversed(range(len(layout.address))))):
        if phase == "query.unpermute":
            if kind == "classical":
                if enabled:
                    _ccx(records, layout.validity[0], layout.bank[0], layout.interface, "query.classical_xor_valid")
                else:
                    _cx(records, layout.bank[0], layout.interface, "query.classical_xor")
            else:
                _swap(records, layout.bank[0], layout.interface, "query.quantum_swap")
        for j in order:
            for index in range(layout.capacity):
                if not index & (1 << j):
                    _fredkin(records, layout.address[j], layout.bank[index], layout.bank[index ^ (1 << j)], phase)
    return records


def _route(records: Iterable[Gate], width: int, topology: str, caps: Caps) -> tuple[Gate, ...]:
    routed: list[Gate] = []
    for gate in records:
        if gate.name not in EVENTS or any(type(q) is not int or not 0 <= q < width for q in gate.wires):
            raise ValueError("invalid primitive")
        arity = 2 if gate.name == "CX" else 1
        if len(gate.wires) != arity or len(set(gate.wires)) != arity:
            raise ValueError("invalid primitive arity or repeated wire")
        if topology != "line" or gate.name != "CX" or abs(gate.wires[0] - gate.wires[1]) == 1:
            routed.append(gate)
        else:
            control, target = gate.wires
            step = 1 if control < target else -1
            edges = [(q, q + step) for q in range(control, target - step, step)]
            for x, y in edges:
                _swap(routed, x, y, gate.stage + ".route_in")
            _cx(routed, target - step, target, gate.stage)
            for x, y in reversed(edges):
                _swap(routed, x, y, gate.stage + ".route_out")
        if len(routed) > caps.max_gates:
            raise ValueError("expanded-record cap exceeded during emission")
    return tuple(routed)


def _finish(kind: str, layout: Layout, records: list[Gate], counts: Counter, topology: str, caps: Caps, bound: int) -> Program:
    observed = Counter(g.name for g in records)
    if +observed != +counts:
        raise ValueError("literal emission does not match preflight counts")
    routed = _route(records, layout.width, topology, caps)
    if len(routed) > bound:
        raise ValueError("routing exceeded preflight proof bound")
    return Program(kind, layout.width, layout, routed, tuple(sorted((k, v) for k, v in counts.items() if v)), topology, bound)


def build_query(kind: str, memory_bits: int, topology: str = "all_to_all", caps: Caps = Caps()) -> Program:
    """Net R_C or R_Q on a next-power-of-two bank; no initialization/reset."""
    if kind not in ("classical", "quantum"):
        raise ValueError("kind must be classical or quantum")
    layout = _core_layout(memory_bits, caps)
    counts = _logical_query_counts(kind, layout)
    bound = _preflight(counts, layout.width, topology, caps)
    return _finish(kind, layout, _query_records(kind, layout), counts, topology, caps, bound)


def inverse(program: Program, caps: Caps = Caps()) -> Program:
    """Literal inverse; refuses reset/readout. Routed placement is restored."""
    caps.validate()
    if type(program) is not Program or not 1 <= program.width <= caps.max_width or len(program.gates) > caps.max_gates:
        raise ValueError("inverse source cap or type violated")
    if any(g.name not in UNITARIES for g in program.gates):
        raise ValueError("nonunitary source has no inverse")
    adjoint = {"X": "X", "H": "H", "T": "TDG", "TDG": "T", "CX": "CX"}
    gates = tuple(Gate(adjoint[g.name], g.wires, "inverse." + g.stage) for g in reversed(program.gates))
    counts = Counter(dict(program.logical_counts))
    counts["T"], counts["TDG"] = counts.get("TDG", 0), counts.get("T", 0)
    return Program("inverse." + program.kind, program.width, program.layout, gates, tuple(sorted((k, v) for k, v in counts.items() if v)), program.topology, program.preflight_bound)


def basis_load(bits: tuple[int, ...], topology: str = "all_to_all", caps: Caps = Caps()) -> Program:
    """Destructive classical writes: reset each bank cell, then X on ones.

    This is allowed for classical input initialization/reload. It must not be
    applied to unknown quantum data. Address/interface are left unchanged.
    An initial/reload scan of N classical bits and N writes is separately due.
    """
    caps.validate()
    if type(bits) is not tuple or not 1 <= len(bits) <= caps.max_memory_bits or any(type(bit) is not int or bit not in (0, 1) for bit in bits):
        raise ValueError("bits must be a tuple of exact 0/1 integers")
    layout = _core_layout(len(bits), caps)
    counts = Counter({"RESET": layout.capacity, "X": sum(bits)})
    bound = _preflight(counts, layout.width, topology, caps)
    records = [Gate("RESET", (q,), "classical_load.reset") for q in layout.bank]
    records.extend(Gate("X", (layout.bank[j],), "classical_load.write") for j, bit in enumerate(bits) if bit)
    return _finish("classical_load", layout, records, counts, topology, caps, bound)


def zero_workspace(memory_bits: int, include_bank: bool, topology: str = "all_to_all", caps: Caps = Caps()) -> Program:
    """Initialize known-zero algorithm workspace; unknown bank must be excluded."""
    if type(include_bank) is not bool:
        raise ValueError("include_bank must be an exact bool")
    layout = _core_layout(memory_bits, caps)
    targets = layout.address + (layout.interface,) + (layout.bank if include_bank else ())
    counts = Counter({"RESET": len(targets)})
    bound = _preflight(counts, layout.width, topology, caps)
    return _finish("zero_workspace", layout, [Gate("RESET", (q,), "workspace.reset") for q in targets], counts, topology, caps, bound)


def quantum_transfer(memory_bits: int, topology: str = "all_to_all", caps: Caps = Caps()) -> Program:
    """Move N externally supplied quantum qubits into a known-zero bank.

    The ingress qubits contain the entire unknown state, including external
    entanglement. The bank's N targets are promised zero; no bank reset or
    cloning is performed. Padded bank cells must already be known zero.
    Preparation of the supplied state and the cleanliness promise are outside
    this transfer source and are prominent unresolved costs for generic input.
    """
    core = _core_layout(memory_bits, caps)
    ingress = tuple(range(core.width, core.width + memory_bits))
    layout = Layout(core.address, core.interface, core.bank, core.payload_bits, ingress=ingress)
    counts = Counter({"CX": 3 * memory_bits})
    bound = _preflight(counts, layout.width, topology, caps)
    records: list[Gate] = []
    for j, source in enumerate(ingress):
        _swap(records, source, layout.bank[j], "quantum_transfer.move")
    return _finish("quantum_transfer", layout, records, counts, topology, caps, bound)


def prepare_basis_address(memory_bits: int, address: int, topology: str = "all_to_all", caps: Caps = Caps()) -> Program:
    """X preparation on a promised-zero address. A superposition has its own cost."""
    layout = _core_layout(memory_bits, caps)
    value = _integer(address, "address", 0, layout.capacity - 1)
    records = [Gate("X", (q,), "address.prepare") for j, q in enumerate(layout.address) if value & (1 << j)]
    counts = Counter({"X": value.bit_count()})
    bound = _preflight(counts, layout.width, topology, caps)
    return _finish("basis_address", layout, records, counts, topology, caps, bound)


def complete_classical_draw(bits: tuple[int, ...], address: int, topology: str = "all_to_all", caps: Caps = Caps()) -> Program:
    """One initialized read/copy/unquery/draw, including every reset/readout.

    Address is a bounded classical value. For a coherent address preparation,
    replace this basis preparation with a separately charged source. Copy is
    computational-basis output copying under the classical-memory promise.
    It is not a service for cloning unknown quantum memory.
    """
    caps.validate()
    if type(bits) is not tuple or not 1 <= len(bits) <= caps.max_memory_bits or any(type(bit) is not int or bit not in (0, 1) for bit in bits):
        raise ValueError("invalid bounded classical payload")
    core = _core_layout(len(bits), caps)
    value = _integer(address, "address", 0, core.capacity - 1)
    layout = Layout(core.address, core.interface, core.bank, core.payload_bits, egress=(core.width,))
    query_counts = _logical_query_counts("classical", layout)
    counts = query_counts + query_counts
    # A query and its adjoint have equal aggregate T/TDG counts, not twice
    # the original asymmetric single-query counts.
    counts["T"] = counts["TDG"] = 7 * len(layout.address) * layout.capacity
    counts.update({"RESET": layout.width, "X": sum(bits) + value.bit_count(), "CX": 1, "MEASURE": 1})
    bound = _preflight(counts, layout.width, topology, caps)
    records = [Gate("RESET", (q,), "draw.reset") for q in range(layout.width)]
    records.extend(Gate("X", (layout.bank[j],), "draw.classical_write") for j, bit in enumerate(bits) if bit)
    records.extend(Gate("X", (q,), "draw.address_prepare") for j, q in enumerate(layout.address) if value & (1 << j))
    query = _query_records("classical", layout)
    records.extend(query)
    _cx(records, layout.interface, layout.egress[0], "draw.output_copy")
    adjoint = {"X": "X", "H": "H", "T": "TDG", "TDG": "T", "CX": "CX"}
    records.extend(Gate(adjoint[g.name], g.wires, "draw.unquery." + g.stage) for g in reversed(query))
    records.append(Gate("MEASURE", layout.egress, "draw.readout"))
    return _finish("complete_classical_draw", layout, records, counts, topology, caps, bound)


def readout(program: Program, wires: tuple[int, ...], caps: Caps = Caps()) -> Program:
    """Explicit individual measurements; no hidden bank/audit readouts."""
    caps.validate()
    if type(program) is not Program or not 1 <= program.width <= caps.max_width or program.layout.width != program.width:
        raise ValueError("invalid bounded readout program")
    if type(wires) is not tuple or len(wires) > program.width or len(set(wires)) != len(wires) or any(type(q) is not int or not 0 <= q < program.width for q in wires):
        raise ValueError("invalid readout wires")
    counts = Counter({"MEASURE": len(wires)})
    bound = _preflight(counts, program.width, program.topology, caps)
    return _finish("readout", program.layout, [Gate("MEASURE", (q,), "readout") for q in wires], counts, program.topology, caps, bound)


def _prime(p: int) -> bool:
    return p >= 2 and all(p % d for d in range(2, isqrt(p) + 1))


def _opi_layout(m: int, p: int, caps: Caps) -> Layout:
    caps.validate()
    _integer(m, "m", 1, caps.max_rows)
    _integer(p, "p", 2, caps.max_field)
    if not _prime(p):
        raise ValueError("OPI alphabet p must be prime")
    core = _core_layout(m * p, caps)
    row = tuple(range(core.width, core.width + _bits_width(m)))
    symbol = tuple(range(core.width + len(row), core.width + len(row) + _bits_width(p)))
    control_count = len(row) + len(symbol)
    start = core.width + control_count
    scratch = tuple(range(start, start + max(control_count - 2, 0)))
    validity = (start + len(scratch),)
    return Layout(core.address, core.interface, core.bank, core.payload_bits, row, symbol, scratch, validity=validity)


def _mcx(records: list[Gate], controls: tuple[int, ...], target: int, scratch: tuple[int, ...], stage: str) -> None:
    n = len(controls)
    if n == 0:
        _append(records, "X", (target,), stage)
    elif n == 1:
        _cx(records, controls[0], target, stage)
    elif n == 2:
        _ccx(records, controls[0], controls[1], target, stage)
    else:
        _ccx(records, controls[0], controls[1], scratch[0], stage + ".compute")
        for j in range(2, n - 1):
            _ccx(records, scratch[j - 2], controls[j], scratch[j - 1], stage + ".compute")
        _ccx(records, scratch[n - 3], controls[n - 1], target, stage + ".toggle")
        for j in reversed(range(2, n - 1)):
            _ccx(records, scratch[j - 2], controls[j], scratch[j - 1], stage + ".uncompute")
        _ccx(records, controls[0], controls[1], scratch[0], stage + ".uncompute")


def _address_counts(m: int, p: int, layout: Layout) -> Counter:
    n = len(layout.row) + len(layout.symbol)
    toggles = sum(value.bit_count() for value in range(m * p)) + m * p
    open_controls = sum(n - row.bit_count() - symbol.bit_count() for row in range(m) for symbol in range(p))
    counts = Counter({"X": 2 * open_controls})
    if n == 0:
        counts["X"] += toggles
    elif n == 1:
        counts["CX"] += toggles
    else:
        toffolis = toggles * (1 if n == 2 else 2 * n - 3)
        counts.update({"H": 2 * toffolis, "T": 4 * toffolis, "TDG": 3 * toffolis, "CX": 6 * toffolis})
    return counts


def _address_records(m: int, p: int, layout: Layout) -> list[Gate]:
    """T: on valid inputs address ^= row*p+symbol and validity ^= 1.

    This bounded basis-controlled construction is original and deliberately
    distinct from a claimed fast coherent multiplier. Scratch must start zero.
    All loop limits depend on m,p and not on membership-table values.
    """
    records: list[Gate] = []
    controls = layout.row + layout.symbol
    for row in range(m):
        for symbol in range(p):
            negative = tuple(q for j, q in enumerate(layout.row) if not row & (1 << j)) + tuple(q for j, q in enumerate(layout.symbol) if not symbol & (1 << j))
            for q in negative:
                _append(records, "X", (q,), "address.open")
            value = row * p + symbol
            for j, target in enumerate(layout.address):
                if value & (1 << j):
                    _mcx(records, controls, target, layout.scratch, "address.toggle")
            _mcx(records, controls, layout.validity[0], layout.scratch, "address.validity")
            for q in reversed(negative):
                _append(records, "X", (q,), "address.close")
    return records


def build_opi_membership(m: int, p: int, topology: str = "all_to_all", caps: Caps = Caps()) -> Program:
    """T† C_valid(R_C) T, with zero address/scratch/validity.

    Binary padding of row/symbol is extended by identity. The zero address
    contract is essential: T is an XOR translator, not a destructive overwrite.
    This is a membership primitive; G_i/filter/Fourier/decoder are not emitted.
    """
    layout = _opi_layout(m, p, caps)
    address_counts = _address_counts(m, p, layout)
    # Inverse T swaps T/TDG counts; the sum has equal T and TDG demand.
    counts = address_counts + _logical_query_counts("classical", layout, enabled=True)
    inverse_counts = Counter(address_counts)
    inverse_counts["T"], inverse_counts["TDG"] = inverse_counts.get("TDG", 0), inverse_counts.get("T", 0)
    counts += inverse_counts
    bound = _preflight(counts, layout.width, topology, caps)
    forward = _address_records(m, p, layout)
    adjoint = {"X": "X", "H": "H", "T": "TDG", "TDG": "T", "CX": "CX"}
    records = forward + _query_records("classical", layout, enabled=True) + [Gate(adjoint[g.name], g.wires, "address.inverse." + g.stage) for g in reversed(forward)]
    return _finish("opi_membership", layout, records, counts, topology, caps, bound)


def opi_basis_load(bits: tuple[int, ...], m: int, p: int, topology: str = "all_to_all", caps: Caps = Caps()) -> Program:
    """Dynamic table initialization on the full OPI adapter layout."""
    layout = _opi_layout(m, p, caps)
    if type(bits) is not tuple or len(bits) != m * p or any(type(bit) is not int or bit not in (0, 1) for bit in bits):
        raise ValueError("membership bits must be an exact tuple of length m*p")
    counts = Counter({"RESET": layout.capacity, "X": sum(bits)})
    bound = _preflight(counts, layout.width, topology, caps)
    records = [Gate("RESET", (q,), "opi_load.reset") for q in layout.bank]
    records.extend(Gate("X", (layout.bank[j],), "opi_load.write") for j, bit in enumerate(bits) if bit)
    return _finish("opi_classical_load", layout, records, counts, topology, caps, bound)


def opi_zero_workspace(m: int, p: int, include_bank: bool = False, topology: str = "all_to_all", caps: Caps = Caps()) -> Program:
    """Explicit zero initialization of the adapter, before label preparation."""
    if type(include_bank) is not bool:
        raise ValueError("include_bank must be an exact bool")
    layout = _opi_layout(m, p, caps)
    targets = layout.address + (layout.interface,) + layout.row + layout.symbol + layout.scratch + layout.validity + (layout.bank if include_bank else ())
    counts = Counter({"RESET": len(targets)})
    bound = _preflight(counts, layout.width, topology, caps)
    return _finish("opi_zero_workspace", layout, [Gate("RESET", (q,), "opi_workspace.reset") for q in targets], counts, topology, caps, bound)


def prepare_opi_labels(m: int, p: int, row: int, symbol: int, topology: str = "all_to_all", caps: Caps = Caps()) -> Program:
    """Promised-zero binary label preparation; padding labels are explicit."""
    layout = _opi_layout(m, p, caps)
    row_value = _integer(row, "row", 0, (1 << len(layout.row)) - 1)
    symbol_value = _integer(symbol, "symbol", 0, (1 << len(layout.symbol)) - 1)
    records = [Gate("X", (q,), "opi_labels.prepare") for j, q in enumerate(layout.row) if row_value & (1 << j)]
    records.extend(Gate("X", (q,), "opi_labels.prepare") for j, q in enumerate(layout.symbol) if symbol_value & (1 << j))
    counts = Counter({"X": row_value.bit_count() + symbol_value.bit_count()})
    bound = _preflight(counts, layout.width, topology, caps)
    return _finish("opi_basis_labels", layout, records, counts, topology, caps, bound)


def compose(programs: tuple[Program, ...], caps: Caps = Caps()) -> Program:
    """Cap a complete same-layout workflow before concatenating records."""
    caps.validate()
    if type(programs) is not tuple or not 1 <= len(programs) <= 64 or any(type(p) is not Program for p in programs):
        raise ValueError("compose needs one to 64 source programs")
    first = programs[0]
    if any(p.layout != first.layout or p.width != first.width or p.topology != first.topology or p.status != STATUS for p in programs):
        raise ValueError("composed layouts/topology/status must match exactly")
    if first.width > caps.max_width or sum(len(p.gates) for p in programs) > caps.max_gates:
        raise ValueError("composed workflow materialization cap exceeded")
    counts = Counter()
    for program in programs:
        counts.update(dict(program.logical_counts))
    gates = tuple(g for program in programs for g in program.gates)
    return Program("composed_workflow", first.width, first.layout, gates, tuple(sorted(counts.items())), first.topology, sum(p.preflight_bound for p in programs))


def repetition_counts(program: Program, repetitions: int, scans_per_draw: int | None = None, writes_per_draw: int | None = None) -> dict:
    """Account already authored complete draws; does not perform repetitions."""
    if type(program) is not Program or not 1 <= program.width <= 128 or len(program.gates) > 100_000 or program.status != STATUS:
        raise ValueError("invalid bounded source program")
    r = _integer(repetitions, "repetitions", 1, 1_000_000)
    if scans_per_draw is None:
        scans = program.layout.payload_bits if program.kind == "complete_classical_draw" else None
    else:
        scans = _integer(scans_per_draw, "scans_per_draw", program.layout.payload_bits if program.kind == "complete_classical_draw" else 0, 1 << 20)
    if writes_per_draw is None:
        writes = program.layout.payload_bits if program.kind == "complete_classical_draw" else None
    else:
        writes = _integer(writes_per_draw, "writes_per_draw", program.layout.payload_bits if program.kind == "complete_classical_draw" else 0, 1 << 20)
    actual = Counter(g.name for g in program.gates)
    return {
        "schema": "openquantum.qram-repeated-source-cost.v1",
        "status": STATUS,
        "acceptance": "HOLD",
        "source_kind": program.kind,
        "logical_qubits": program.width,
        "repetitions": r,
        "routed_gate_and_event_counts": {name: r * count for name, count in sorted(actual.items())},
        "total_records": r * len(program.gates),
        "classical_input_scans": None if scans is None else r * scans,
        "classical_input_writes": None if writes is None else r * writes,
        "classical_input_accounting": "complete classical draws default to N scans and N writes per draw and refuse lower overrides; null on a component means unknown, not zero",
        "source_T_demand": r * (actual.get("T", 0) + actual.get("TDG", 0)),
        "synthesis_error": "zero for authored exact gate alphabet",
        "physical_failure_budget": "UNSPECIFIED: no physical estimate",
        "input_preparation_and_readout": "only explicitly included program records are charged; caller must enumerate omitted coherent/preprocessing work",
        "application_success_or_sampling_confidence": "UNSPECIFIED: repetition count is an input, not an advantage or confidence certificate",
    }


def membership_from_lists(lists: tuple[tuple[int, ...], ...], p: int, caps: Caps = Caps()) -> MembershipPayload:
    """Explicit classical preprocessing; no free input-source transition.

    Retains one equality comparison for every (row,value,list entry) and one
    pair reduction for every additional list entry. Duplicate entries remain
    counted even though they do not change membership. Bit validation and
    Python construction work are additional classical costs, not timings.
    """
    if type(lists) is not tuple:
        raise ValueError("lists must be a tuple")
    layout = _opi_layout(len(lists), p, caps)
    if any(type(values) is not tuple or not 1 <= len(values) <= p or any(type(value) is not int or not 0 <= value < p for value in values) for values in lists):
        raise ValueError("each list must contain one to p exact valid field labels")
    count = sum(len(values) for values in lists)
    bits: list[int] = []
    for values in lists:
        for symbol in range(p):
            matches = [int(symbol == value) for value in values]
            member = matches[0]
            for match in matches[1:]:
                member |= match
            bits.append(member)
    return MembershipPayload(tuple(bits), len(lists), p, count, count * _bits_width(p), p * count, p * (count - len(lists)), layout.payload_bits)


def model_counts(kind: str, memory_bits: int, repetitions: int = 1) -> dict:
    """Count-only scale API, not materialization, runtime or physical evidence.

    Up to 2^20 input bits are described without allocating any circuit or
    quantum state. Line bound here uses the core layout only. OPI arithmetic,
    coherent address preparation and complete algorithm repetitions are absent.
    """
    if kind not in ("classical", "quantum"):
        raise ValueError("kind must be classical or quantum")
    n = _integer(memory_bits, "memory_bits", 1, 1 << 20)
    r = _integer(repetitions, "repetitions", 1, 1_000_000)
    k = _bits_width(n)
    capacity = 1 << k
    width = k + 1 + capacity
    central = 1 if kind == "classical" else 3
    kc = k * capacity
    counts = {"H": 2 * kc, "T": 4 * kc, "TDG": 3 * kc, "CX": 8 * kc + central}
    direct = 17 * kc + central
    line_bound = direct + 6 * max(width - 2, 0) * counts["CX"]
    return {
        "schema": "openquantum.qram-counts.v1",
        "status": STATUS,
        "acceptance": "HOLD",
        "kind": kind,
        "payload_bits": n,
        "capacity": capacity,
        "width": width,
        "input_source": "classical basis bank" if kind == "classical" else "algorithm workspace zero or externally supplied quantum bank",
        "primitive_model_queries_per_query": 1,
        "all_to_all_query_counts": counts,
        "all_to_all_query_records": direct,
        "line_query_record_upper_bound": line_bound,
        "literal_query_unquery_records": 2 * direct,
        "repeated_query_unquery_records": 2 * r * direct,
        "source_T_demand_query_unquery": 14 * r * kc,
        "default_primitive_success": "exact unitary map under declared input promise; unvalidated source",
        "loading_reloading": "classical: K resets+popcount(input) X and N scan/writes per load; quantum: supplied-state cost unknown, transfer emits 3N CX",
        "readout": "one individual measurement per requested bit per draw; caller must enumerate",
        "excluded": ["arbitrary coherent address preparation", "OPI arithmetic/filter/decoder", "application-level repetitions", "surface-code/factories", "physical faults", "classical timing"],
    }

