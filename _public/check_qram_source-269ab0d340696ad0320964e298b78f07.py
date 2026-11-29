"""Independent bounded CPU checker for the QRAM circuit source.

Direct reference maps do not use the generator's bank permutation, gate
tiles, router, cost functions or address arithmetic. Replay interprets
literal X/H/T/TDG/CX records, with absolute complex comparisons and no
fitted phase, normalization or opaque quantum-memory operation.

RESET is supported only for a definite computational-basis bit. An
entangled or indefinite reset is refused rather than simulated by
discarding a branch. The checker authenticates adjacent source bytes.
Passing these bounded fixtures is not full optimization, formal proof,
hardware validation or a physical resource estimate."""

from __future__ import annotations

import hashlib
import importlib.util
import math
from pathlib import Path
import stat
import sys
from types import SimpleNamespace
import unittest

producer = None

EXPECTED_PRODUCER_BYTES = 33093
EXPECTED_PRODUCER_SHA256 = "b2cacb846ff40b1be5c50ba9b0c33cc3862052b5a52a33e05bfdb3e03dc6b5f4"
PRODUCER_MODULE_NAME = "_openquantum_qram_download_source_v1"


MAX_WIDTH = 12
MAX_AMPLITUDES = 4096
MAX_GATES = 100_000
MAX_RECORD_AMPLITUDE_VISITS = 32_000_000
MAX_COHORT_RECORD_AMPLITUDE_VISITS = 160_000_000
COHORT_RECORD_AMPLITUDE_RESERVATION = 0
ABSOLUTE_TOLERANCE = 2e-11
T_PHASE = complex(math.sqrt(0.5), math.sqrt(0.5))
ALLOWED_ARITY = {"X": 1, "H": 1, "T": 1, "TDG": 1, "CX": 2, "RESET": 1}


class CheckRefusal(ValueError):
    """The proposed input exceeds the checker's stated domain or cap."""


class _VerifiedBytesLoader:
    """Execute only the already authenticated adjacent source bytes.

    Supplying a loader prevents exec_module from reopening a changed file
    after the size/hash check. No module execution occurs during checker
    import; the loader is called only by unittest setUpClass.
    """

    def __init__(self, path: Path, payload: bytes) -> None:
        self.path = str(path)
        self.payload = payload

    def create_module(self, spec):
        return None

    def exec_module(self, module) -> None:
        code = compile(self.payload, self.path, "exec", dont_inherit=True)
        exec(code, module.__dict__)


def load_pinned_producer():
    """Bounded adjacent-file loading compatible with Python -I -S -B.

    An exact source change requires a new content pin; sys.path, environment
    search paths and an installed qram_source package are not consulted.
    """
    candidate = Path(__file__).resolve().parent / "qram_source.py"
    if candidate.is_symlink():
        raise CheckRefusal("producer must be the pinned adjacent regular file")
    metadata = candidate.stat(follow_symlinks=False)
    if not stat.S_ISREG(metadata.st_mode) or metadata.st_size != EXPECTED_PRODUCER_BYTES:
        raise CheckRefusal("producer type or exact size pin differs")
    # The byte limit is independently checked before the read. A growth race
    # reads at most one sentinel byte beyond the expected size, then refuses.
    with candidate.open("rb") as stream:
        payload = stream.read(EXPECTED_PRODUCER_BYTES + 1)
    if len(payload) != EXPECTED_PRODUCER_BYTES or hashlib.sha256(payload).hexdigest() != EXPECTED_PRODUCER_SHA256:
        raise CheckRefusal("producer exact bytes/hash pin differs")
    if PRODUCER_MODULE_NAME in sys.modules:
        raise CheckRefusal("pinned producer module name already occupied")
    loader = _VerifiedBytesLoader(candidate, payload)
    spec = importlib.util.spec_from_file_location(PRODUCER_MODULE_NAME, str(candidate), loader=loader)
    if spec is None or spec.loader is not loader:
        raise CheckRefusal("pinned producer loader unavailable")
    module = importlib.util.module_from_spec(spec)
    # Dataclasses resolve their defining module through sys.modules. Register
    # it before executing the verified bytes, with cleanup on an import error.
    sys.modules[PRODUCER_MODULE_NAME] = module
    try:
        loader.exec_module(module)
    except BaseException:
        sys.modules.pop(PRODUCER_MODULE_NAME, None)
        raise
    return module


def _integer(value: object, name: str) -> int:
    if type(value) is not int:
        raise CheckRefusal(f"{name} must be an exact int")
    return value


def bounded_shape(program: object) -> tuple[int, tuple]:
    """Check width and source length before allocating the replay result buffer."""
    width = _integer(program.width, "width")
    if not 1 <= width <= MAX_WIDTH:
        raise CheckRefusal("width outside the 1..12 checker domain")
    if 1 << width > MAX_AMPLITUDES:
        raise CheckRefusal("amplitude cap exceeded")
    gates = program.gates
    if type(gates) is not tuple or len(gates) > MAX_GATES:
        raise CheckRefusal("literal tuple required within the gate cap")
    if len(gates) * (1 << width) > MAX_RECORD_AMPLITUDE_VISITS:
        raise CheckRefusal("literal record-amplitude work cap exceeded")
    for gate in gates:
        if type(gate.name) is not str or gate.name not in ALLOWED_ARITY:
            raise CheckRefusal("unknown or nonunitary measurement primitive")
        if type(gate.wires) is not tuple or len(gate.wires) != ALLOWED_ARITY[gate.name]:
            raise CheckRefusal("primitive arity mismatch")
        if len(set(gate.wires)) != len(gate.wires):
            raise CheckRefusal("duplicate primitive wires")
        if any(type(wire) is not int or not 0 <= wire < width for wire in gate.wires):
            raise CheckRefusal("wire outside bounded source width")
        if type(gate.stage) is not str:
            raise CheckRefusal("stage must be a string")
    return width, gates


def layout_fields(program: object) -> tuple[tuple[int, ...], int, tuple[int, ...]]:
    width, _ = bounded_shape(program)
    layout = program.layout
    address = layout.address
    bank = layout.bank
    interface = _integer(layout.interface, "interface")
    if type(address) is not tuple or type(bank) is not tuple:
        raise CheckRefusal("layout banks and address must be tuples")
    if not bank or len(bank) & (len(bank) - 1):
        raise CheckRefusal("bank capacity must be a positive power of two")
    if 1 << len(address) != len(bank):
        raise CheckRefusal("address width must cover exactly the capacity")
    declared = address + (interface,) + bank
    for name in ("row", "symbol", "scratch", "ingress", "validity", "egress"):
        extra = getattr(layout, name, ())
        if type(extra) is not tuple:
            raise CheckRefusal("extra layout registers must be tuples")
        declared += extra
    if len(set(declared)) != len(declared):
        raise CheckRefusal("overlapping layout registers")
    if any(type(wire) is not int or not 0 <= wire < width for wire in declared):
        raise CheckRefusal("layout wire outside the checker width")
    payload = _integer(layout.payload_bits, "payload_bits")
    if not 1 <= payload <= len(bank):
        raise CheckRefusal("invalid logical payload length")
    return address, interface, bank


def basis_state(width: int, index: int) -> list[complex]:
    if type(width) is not int or not 1 <= width <= MAX_WIDTH:
        raise CheckRefusal("basis width cap")
    if type(index) is not int or not 0 <= index < 1 << width:
        raise CheckRefusal("basis index outside the declared width")
    state = [0j] * (1 << width)
    state[index] = 1 + 0j
    return state


def _validate_state(width: int, state: object) -> None:
    if type(width) is not int or not 1 <= width <= MAX_WIDTH:
        raise CheckRefusal("state width cap")
    if type(state) not in (tuple, list) or len(state) != 1 << width:
        raise CheckRefusal("state shape differs from the bounded width")
    if len(state) > MAX_AMPLITUDES:
        raise CheckRefusal("state amplitude cap")
    for amplitude in state:
        if type(amplitude) not in (int, float, complex):
            raise CheckRefusal("state amplitude must be a number")
        value = complex(amplitude)
        if not math.isfinite(value.real) or not math.isfinite(value.imag):
            raise CheckRefusal("nonfinite state amplitude")


def run_literals(program: object, state: object) -> list[complex]:
    """Replay primitive records. Nothing is dropped based on amplitude size."""
    global COHORT_RECORD_AMPLITUDE_RESERVATION
    width, gates = bounded_shape(program)
    # Reserve conservatively before the replay result buffer and gate
    # execution. Input fixtures may already exist under their separate array
    # caps. Failed state/reset checks retain the reservation. There is no
    # reset/refund API; over-cap reservations stay exhausted.
    COHORT_RECORD_AMPLITUDE_RESERVATION += len(gates) * (1 << width)
    if COHORT_RECORD_AMPLITUDE_RESERVATION > MAX_COHORT_RECORD_AMPLITUDE_VISITS:
        raise CheckRefusal("monotone cohort record-amplitude work cap exceeded")
    _validate_state(width, state)
    result = [complex(value) for value in state]
    for gate in gates:
        target = gate.wires[-1]
        target_mask = 1 << target
        if gate.name == "CX":
            control_mask = 1 << gate.wires[0]
            for index in range(len(result)):
                if index & control_mask and not index & target_mask:
                    paired = index | target_mask
                    result[index], result[paired] = result[paired], result[index]
        elif gate.name == "X":
            for index in range(len(result)):
                if not index & target_mask:
                    paired = index | target_mask
                    result[index], result[paired] = result[paired], result[index]
        elif gate.name == "H":
            root_half = math.sqrt(0.5)
            for index in range(len(result)):
                if not index & target_mask:
                    paired = index | target_mask
                    zero, one = result[index], result[paired]
                    result[index] = (zero + one) * root_half
                    result[paired] = (zero - one) * root_half
        elif gate.name in ("T", "TDG"):
            phase = T_PHASE if gate.name == "T" else T_PHASE.conjugate()
            for index in range(len(result)):
                if index & target_mask:
                    result[index] *= phase
        elif gate.name == "RESET":
            support_bits = {
                bool(index & target_mask)
                for index, amplitude in enumerate(result)
                if amplitude != 0j
            }
            if len(support_bits) != 1:
                raise CheckRefusal("RESET needs a definite nonzero basis bit")
            if True in support_bits:
                for index in range(len(result)):
                    if not index & target_mask:
                        result[index] = result[index | target_mask]
                        result[index | target_mask] = 0j
        else:
            raise CheckRefusal("unreachable unknown primitive")
    return result


def encoded(register: tuple[int, ...], value: int) -> int:
    if type(value) is not int or not 0 <= value < 1 << len(register):
        raise CheckRefusal("register value outside its binary width")
    return sum(((value >> offset) & 1) << wire for offset, wire in enumerate(register))


def decoded(index: int, register: tuple[int, ...]) -> int:
    return sum(((index >> wire) & 1) << offset for offset, wire in enumerate(register))


def reference_query_index(index: int, program: object, kind: str) -> int:
    """Direct contract map; no bank-permutation network is reused."""
    address, interface, bank = layout_fields(program)
    selected = bank[decoded(index, address)]
    selected_bit = (index >> selected) & 1
    bus_bit = (index >> interface) & 1
    if kind == "classical":
        return index ^ (selected_bit << interface)
    if kind == "quantum":
        if selected_bit != bus_bit:
            return index ^ (1 << selected) ^ (1 << interface)
        return index
    raise CheckRefusal("unknown reference service")


def reference_opi_index(index: int, program: object, m: int, p: int) -> int:
    """A row/symbol lookup with promised zero address and clean scratch."""
    address, interface, bank = layout_fields(program)
    validity = program.layout.validity
    if len(validity) != 1:
        raise CheckRefusal("OPI source needs one explicit validity flag")
    if decoded(index, address) != 0 or decoded(index, program.layout.scratch) != 0 or decoded(index, validity) != 0:
        raise CheckRefusal("OPI reference requires zero address, scratch and validity")
    row = decoded(index, program.layout.row)
    symbol = decoded(index, program.layout.symbol)
    if row >= m or symbol >= p:
        return index
    selected_bit = (index >> bank[row * p + symbol]) & 1
    return index ^ (selected_bit << interface)


def direct_permutation(state: object, mapping) -> list[complex]:
    """Apply a independently specified full permutation without renormalizing."""
    if type(state) not in (list, tuple) or not 1 <= len(state) <= MAX_AMPLITUDES:
        raise CheckRefusal("reference state cap")
    result = [0j] * len(state)
    seen = set()
    for index, amplitude in enumerate(state):
        destination = mapping(index)
        if type(destination) is not int or not 0 <= destination < len(state):
            raise CheckRefusal("reference destination outside the state")
        if destination in seen:
            raise CheckRefusal("reference operation is not bijective")
        seen.add(destination)
        result[destination] = complex(amplitude)
    return result


def promised_opi_reference(state: object, program: object, m: int, p: int) -> list[complex]:
    """Use the direct lookup only on exact support of the clean-input state."""
    _validate_state(program.width, state)
    result = [0j] * len(state)
    seen = set()
    for index, amplitude in enumerate(state):
        if amplitude == 0j:
            continue
        destination = reference_opi_index(index, program, m, p)
        if destination in seen:
            raise CheckRefusal("OPI clean-input map collided")
        seen.add(destination)
        result[destination] = complex(amplitude)
    return result


def coherent_state(width: int, fixed: int, variables: tuple[int, ...], tag: int) -> list[complex]:
    """Deterministic complex witness; its construction is a checker fixture."""
    if type(width) is not int or not 1 <= width <= MAX_WIDTH:
        raise CheckRefusal("coherent fixture width cap")
    if type(variables) is not tuple or len(set(variables)) != len(variables):
        raise CheckRefusal("coherent fixture variables must be unique")
    if any(type(wire) is not int or not 0 <= wire < width for wire in variables):
        raise CheckRefusal("coherent fixture wire cap")
    mask = sum(1 << wire for wire in variables)
    if type(fixed) is not int or not 0 <= fixed < 1 << width or fixed & mask:
        raise CheckRefusal("coherent fixed bits overlap the variables")
    result = [0j] * (1 << width)
    norm_square = 0.0
    for label in range(1 << len(variables)):
        amplitude = complex((17 * label + tag) % 11 - 5, (29 * label + 3 * tag) % 13 - 6)
        if amplitude == 0j:
            amplitude = 1 + 0j
        index = fixed | encoded(variables, label)
        result[index] = amplitude
        norm_square += abs(amplitude) ** 2
    factor = math.sqrt(norm_square)
    return [value / factor for value in result]


def bank_bits_index(program: object, bits: tuple[int, ...]) -> int:
    _, _, bank = layout_fields(program)
    if len(bits) != program.layout.payload_bits or any(type(bit) is not int or bit not in (0, 1) for bit in bits):
        raise CheckRefusal("dynamic table differs from the logical payload")
    return sum(bit << bank[offset] for offset, bit in enumerate(bits))


def combined(program: object, gates: tuple) -> object:
    """A checker-local literal mutation/composition, without producer helpers."""
    return SimpleNamespace(width=program.width, layout=program.layout, gates=gates)


def maximum_absolute_difference(actual: object, expected: object) -> float:
    if len(actual) != len(expected):
        raise CheckRefusal("comparison shapes differ")
    return max((abs(a - b) for a, b in zip(actual, expected)), default=0.0)


class AuthoredQramChecks(unittest.TestCase):
    """All methods are authored proposals, with no outcomes recorded here."""

    @classmethod
    def setUpClass(cls) -> None:
        global producer
        producer = load_pinned_producer()

    def assertAbsolute(self, actual, expected) -> None:
        self.assertLessEqual(maximum_absolute_difference(actual, expected), ABSOLUTE_TOLERANCE)

    def _compare_query(self, program, state, kind) -> None:
        actual = run_literals(program, state)
        expected = direct_permutation(state, lambda index: reference_query_index(index, program, kind))
        self.assertAbsolute(actual, expected)

    def test_classical_all_columns_two_bit_bank(self) -> None:
        program = producer.build_query("classical", 2)
        for index in range(1 << program.width):
            with self.subTest(index=index):
                self._compare_query(program, basis_state(program.width, index), "classical")

    def test_quantum_all_columns_two_bit_bank(self) -> None:
        program = producer.build_query("quantum", 2)
        for index in range(1 << program.width):
            with self.subTest(index=index):
                self._compare_query(program, basis_state(program.width, index), "quantum")

    def test_classical_coherent_address_all_to_all(self) -> None:
        program = producer.build_query("classical", 3)
        fixed = bank_bits_index(program, (1, 0, 1))
        variables = program.layout.address + (program.layout.interface,)
        self._compare_query(program, coherent_state(program.width, fixed, variables, 2), "classical")

    def test_classical_coherent_address_line(self) -> None:
        program = producer.build_query("classical", 3, topology="line")
        fixed = bank_bits_index(program, (0, 1, 1))
        variables = program.layout.address + (program.layout.interface,)
        self._compare_query(program, coherent_state(program.width, fixed, variables, 3), "classical")

    def test_quantum_entangled_register_all_to_all(self) -> None:
        program = producer.build_query("quantum", 3)
        variables = tuple(range(program.width))
        self._compare_query(program, coherent_state(program.width, 0, variables, 5), "quantum")

    def test_quantum_entangled_register_line(self) -> None:
        program = producer.build_query("quantum", 3, topology="line")
        variables = tuple(range(program.width))
        self._compare_query(program, coherent_state(program.width, 0, variables, 7), "quantum")

    def test_line_matches_unrouted_absolute(self) -> None:
        for kind in ("classical", "quantum"):
            plain = producer.build_query(kind, 4)
            routed = producer.build_query(kind, 4, topology="line")
            self.assertEqual(plain.layout, routed.layout)
            fixed = bank_bits_index(plain, (1, 1, 0, 1)) if kind == "classical" else 0
            variables = plain.layout.address + (plain.layout.interface,) if kind == "classical" else tuple(range(plain.width))
            state = coherent_state(plain.width, fixed, variables, 11)
            self.assertAbsolute(run_literals(plain, state), run_literals(routed, state))

    def test_query_inverse_coherent_cleanup(self) -> None:
        for kind in ("classical", "quantum"):
            program = producer.build_query(kind, 3, topology="line")
            inverse_program = producer.inverse(program)
            joined = combined(program, program.gates + inverse_program.gates)
            fixed = bank_bits_index(program, (1, 0, 1)) if kind == "classical" else 0
            variables = program.layout.address + (program.layout.interface,) if kind == "classical" else tuple(range(program.width))
            state = coherent_state(program.width, fixed, variables, 13)
            self.assertAbsolute(run_literals(joined, state), state)

    def test_every_line_cx_is_adjacent(self) -> None:
        for kind in ("classical", "quantum"):
            program = producer.build_query(kind, 3, topology="line")
            bounded_shape(program)
            for gate in program.gates:
                if gate.name == "CX":
                    self.assertEqual(abs(gate.wires[0] - gate.wires[1]), 1)

    def test_two_dynamic_tables_load_into_same_layout(self) -> None:
        first = producer.basis_load((1, 0, 1))
        second = producer.basis_load((0, 1, 0))
        self.assertEqual(first.layout, second.layout)
        variables = first.layout.address + (first.layout.interface,)
        initial = coherent_state(first.width, 0, variables, 17)
        expected_first = coherent_state(first.width, bank_bits_index(first, (1, 0, 1)), variables, 17)
        expected_second = coherent_state(first.width, bank_bits_index(second, (0, 1, 0)), variables, 17)
        self.assertAbsolute(run_literals(first, initial), expected_first)
        self.assertAbsolute(run_literals(second, initial), expected_second)

    def test_basis_reload_preserves_coherent_workspace(self) -> None:
        program = producer.basis_load((0, 1, 0), topology="line")
        variables = program.layout.address + (program.layout.interface,)
        before = coherent_state(program.width, bank_bits_index(program, (1, 0, 1)), variables, 19)
        after = coherent_state(program.width, bank_bits_index(program, (0, 1, 0)), variables, 19)
        self.assertAbsolute(run_literals(program, before), after)

    def test_loader_acts_only_on_bank(self) -> None:
        bits = (1, 0, 1)
        program = producer.basis_load(bits)
        bank = set(program.layout.bank)
        self.assertEqual(sum(gate.name == "RESET" for gate in program.gates), len(bank))
        self.assertEqual(sum(gate.name == "X" for gate in program.gates), sum(bits))
        self.assertTrue(all(set(gate.wires) <= bank for gate in program.gates))

    def test_quantum_transfer_moves_entanglement_and_cleans_ingress(self) -> None:
        program = producer.quantum_transfer(2, topology="line")
        # A passive reference wire is a checker fixture, not a new preparation
        # capability claimed for the unknown input in the algorithm source.
        spectator = program.width
        extended = SimpleNamespace(width=program.width + 1, layout=program.layout, gates=program.gates)
        variables = program.layout.address + (program.layout.interface,) + program.layout.ingress + (spectator,)
        initial = coherent_state(extended.width, 0, variables, 43)

        def transfer_index(index):
            destination = index
            for source, target in zip(program.layout.ingress, program.layout.bank):
                if ((index >> source) & 1) != ((index >> target) & 1):
                    destination ^= (1 << source) | (1 << target)
            return destination

        expected = direct_permutation(initial, transfer_index)
        actual = run_literals(extended, initial)
        self.assertAbsolute(actual, expected)
        ingress_mask = sum(1 << wire for wire in program.layout.ingress)
        self.assertEqual(sum(abs(amplitude) ** 2 for index, amplitude in enumerate(actual) if index & ingress_mask), 0)
        for gate in program.gates:
            if gate.name == "CX":
                self.assertEqual(abs(gate.wires[0] - gate.wires[1]), 1)

    def test_quantum_transfer_inverse_restores_supplied_state(self) -> None:
        program = producer.quantum_transfer(2)
        inverse_program = producer.inverse(program)
        variables = program.layout.address + (program.layout.interface,) + program.layout.ingress
        initial = coherent_state(program.width, 0, variables, 47)
        joined = combined(program, program.gates + inverse_program.gates)
        self.assertAbsolute(run_literals(joined, initial), initial)

    def test_single_memory_bit_needs_no_address_wire(self) -> None:
        for kind in ("classical", "quantum"):
            program = producer.build_query(kind, 1)
            self.assertEqual(program.layout.address, ())
            for index in range(1 << program.width):
                self._compare_query(program, basis_state(program.width, index), kind)

    def test_quantum_padding_slot_receives_bus(self) -> None:
        program = producer.build_query("quantum", 3)
        address = encoded(program.layout.address, 3)
        initial_index = address | (1 << program.layout.interface)
        expected_index = address | (1 << program.layout.bank[3])
        self.assertAbsolute(run_literals(program, basis_state(program.width, initial_index)), basis_state(program.width, expected_index))

    def test_classical_zero_padding_slot_is_identity(self) -> None:
        program = producer.build_query("classical", 3)
        index = encoded(program.layout.address, 3) | (1 << program.layout.interface)
        initial = basis_state(program.width, index)
        self.assertAbsolute(run_literals(program, initial), initial)

    def test_complete_classical_draw_cleanup_and_terminal_readout(self) -> None:
        bits = (1, 0, 1)
        for topology in ("all_to_all", "line"):
            for address in range(4):
                program = producer.complete_classical_draw(bits, address, topology=topology)
                self.assertEqual(len(program.layout.egress), 1)
                readout_wire = program.layout.egress[0]
                measured = tuple(index for index, gate in enumerate(program.gates) if gate.name == "MEASURE")
                self.assertEqual(measured, (len(program.gates) - 1,))
                self.assertEqual(program.gates[-1].wires, (readout_wire,))
                prefix = combined(program, program.gates[:-1])
                layout_fields(prefix)
                self.assertEqual(sum(gate.name == "RESET" for gate in prefix.gates), program.width)
                initial_resets = prefix.gates[: program.width]
                self.assertTrue(all(gate.name == "RESET" for gate in initial_resets))
                self.assertEqual({gate.wires[0] for gate in initial_resets}, set(range(program.width)))
                loaded = bank_bits_index(prefix, bits)
                output_bit = bits[address] if address < len(bits) else 0
                expected_index = loaded | encoded(program.layout.address, address) | (output_bit << readout_wire)
                actual = run_literals(prefix, basis_state(program.width, 0))
                self.assertAbsolute(actual, basis_state(program.width, expected_index))
                born_one = sum(abs(amplitude) ** 2 for index, amplitude in enumerate(actual) if index & (1 << readout_wire))
                self.assertLessEqual(abs(born_one - output_bit), ABSOLUTE_TOLERANCE)
                if topology == "all_to_all":
                    k = len(program.layout.address)
                    capacity = len(program.layout.bank)
                    one_query = 17 * k * capacity + 1
                    expected_unitaries = 2 * one_query + 1 + sum(bits) + address.bit_count()
                    self.assertEqual(sum(gate.name != "RESET" for gate in prefix.gates), expected_unitaries)
                    self.assertEqual(len(program.gates), expected_unitaries + program.width + 1)
                else:
                    for gate in prefix.gates:
                        if gate.name == "CX":
                            self.assertEqual(abs(gate.wires[0] - gate.wires[1]), 1)

    def test_opi_two_tables_all_valid_rows_symbols(self) -> None:
        program = producer.build_opi_membership(2, 2)
        for bits in ((1, 0, 0, 1), (0, 1, 1, 0)):
            fixed = bank_bits_index(program, bits)
            for row in range(2):
                for symbol in range(2):
                    for bus in range(2):
                        index = fixed | encoded(program.layout.row, row) | encoded(program.layout.symbol, symbol) | (bus << program.layout.interface)
                        initial = basis_state(program.width, index)
                        expected = promised_opi_reference(initial, program, 2, 2)
                        self.assertAbsolute(run_literals(program, initial), expected)

    def test_opi_invalid_symbol_is_identity(self) -> None:
        program = producer.build_opi_membership(1, 3)
        fixed = bank_bits_index(program, (1, 0, 1))
        for bus in range(2):
            index = fixed | encoded(program.layout.symbol, 3) | (bus << program.layout.interface)
            initial = basis_state(program.width, index)
            self.assertAbsolute(run_literals(program, initial), initial)

    def test_opi_coherent_lookup_and_clean_address(self) -> None:
        program = producer.build_opi_membership(2, 2, topology="line")
        fixed = bank_bits_index(program, (1, 0, 1, 0))
        variables = program.layout.row + program.layout.symbol + (program.layout.interface,)
        initial = coherent_state(program.width, fixed, variables, 23)
        expected = promised_opi_reference(initial, program, 2, 2)
        self.assertAbsolute(run_literals(program, initial), expected)

    def test_opi_reference_declines_dirty_address_or_validity(self) -> None:
        program = producer.build_opi_membership(1, 3)
        clean = bank_bits_index(program, (1, 0, 1))
        for dirty_wire in (program.layout.address[0], program.layout.validity[0]):
            with self.assertRaises(CheckRefusal):
                reference_opi_index(clean | (1 << dirty_wire), program, 1, 3)

    def test_nonempty_clean_scratch_mcx_components(self) -> None:
        # These are isolated literal MCX components, without any memory bank.
        # The reference uses only the boolean AND of explicit controls.
        for count in range(3, 6):
            controls = tuple(range(count))
            target = count
            scratch = tuple(range(count + 1, 2 * count - 1))
            width = 2 * count - 1
            records = []
            producer._mcx(records, controls, target, scratch, "component.mcx")
            program = SimpleNamespace(width=width, gates=tuple(records))
            bounded_shape(program)
            control_mask = sum(1 << wire for wire in controls)

            def direct_and_index(index):
                return index ^ (1 << target) if index & control_mask == control_mask else index

            for label in range(1 << count):
                for target_bit in range(2):
                    index = encoded(controls, label) | (target_bit << target)
                    initial = basis_state(width, index)
                    expected = direct_permutation(initial, direct_and_index)
                    self.assertAbsolute(run_literals(program, initial), expected)
            initial = coherent_state(width, 0, controls + (target,), 59 + count)
            expected = direct_permutation(initial, direct_and_index)
            self.assertAbsolute(run_literals(program, initial), expected)

    def test_address_only_invalid_row_and_scratch_component(self) -> None:
        # Helper-only width-8 layout: no QRAM bank or actual m=3,p=2 adapter
        # is instantiated, and layout_fields is deliberately not called.
        layout = SimpleNamespace(address=(0, 1, 2), row=(3, 4), symbol=(5,), scratch=(6,), validity=(7,))
        records = producer._address_records(3, 2, layout)
        program = SimpleNamespace(width=8, gates=tuple(records))
        bounded_shape(program)
        self.assertEqual(len(records), 607)

        def direct_address_index(index):
            row = decoded(index, layout.row)
            symbol = decoded(index, layout.symbol)
            if row >= 3:
                return index
            value = row * 2 + symbol
            return index ^ encoded(layout.address, value) ^ (1 << layout.validity[0])

        for row in range(4):
            for symbol in range(2):
                for address in range(8):
                    index = encoded(layout.row, row) | encoded(layout.symbol, symbol) | encoded(layout.address, address)
                    initial = basis_state(program.width, index)
                    expected = direct_permutation(initial, direct_address_index)
                    self.assertAbsolute(run_literals(program, initial), expected)
        variables = layout.address + layout.row + layout.symbol + layout.validity
        initial = coherent_state(program.width, 0, variables, 67)
        expected = direct_permutation(initial, direct_address_index)
        self.assertAbsolute(run_literals(program, initial), expected)

    def test_classical_list_preprocessing_bits_and_work_counts(self) -> None:
        payload = producer.membership_from_lists(((0, 1), (1,)), 2)
        self.assertEqual(payload.bits, (1, 1, 0, 1))
        self.assertEqual(payload.list_symbol_count, 3)
        self.assertEqual(payload.input_payload_bits, 3)
        self.assertEqual(payload.equality_comparisons, 6)
        self.assertEqual(payload.pair_reductions, 2)
        self.assertEqual(payload.membership_writes, 4)

    def test_negative_missing_final_primitive_is_detected(self) -> None:
        program = producer.build_query("quantum", 3)
        state = coherent_state(program.width, 0, tuple(range(program.width)), 29)
        expected = direct_permutation(state, lambda index: reference_query_index(index, program, "quantum"))
        damaged = combined(program, program.gates[:-1])
        self.assertGreater(maximum_absolute_difference(run_literals(damaged, state), expected), 1e-5)

    def test_negative_missing_bank_unquery_is_detected(self) -> None:
        program = producer.build_query("quantum", 4)
        retained = tuple(gate for gate in program.gates if not gate.stage.startswith("query.unpermute"))
        self.assertLess(len(retained), len(program.gates))
        damaged = combined(program, retained)
        state = coherent_state(program.width, 0, tuple(range(program.width)), 53)
        expected = direct_permutation(state, lambda index: reference_query_index(index, program, "quantum"))
        self.assertGreater(maximum_absolute_difference(run_literals(damaged, state), expected), 1e-5)

    def test_negative_copy_does_not_implement_quantum_swap(self) -> None:
        program = producer.build_query("quantum", 1)
        bank = program.layout.bank[0]
        interface = program.layout.interface
        copy = combined(program, (producer.Gate("CX", (bank, interface), "negative-copy"),))
        state = coherent_state(program.width, 0, tuple(range(program.width)), 31)
        expected = direct_permutation(state, lambda index: reference_query_index(index, program, "quantum"))
        self.assertGreater(maximum_absolute_difference(run_literals(copy, state), expected), 1e-5)

    def test_negative_unaccounted_phase_is_detected(self) -> None:
        program = producer.build_query("quantum", 2)
        phase = producer.Gate("T", (program.layout.interface,), "negative-phase")
        damaged = combined(program, program.gates + (phase,))
        state = coherent_state(program.width, 0, tuple(range(program.width)), 37)
        expected = direct_permutation(state, lambda index: reference_query_index(index, program, "quantum"))
        self.assertGreater(maximum_absolute_difference(run_literals(damaged, state), expected), 1e-5)

    def test_entangled_bank_reset_is_refused(self) -> None:
        program = producer.basis_load((1, 0))
        initial = coherent_state(program.width, 0, tuple(range(program.width)), 41)
        with self.assertRaises(CheckRefusal):
            run_literals(program, initial)

    def test_checker_rejects_width_before_state_allocation(self) -> None:
        program = SimpleNamespace(width=13, gates=())
        with self.assertRaises(CheckRefusal):
            bounded_shape(program)

    def test_checker_declines_generation_only_f5_adapter_width(self) -> None:
        # This checks the consumer boundary only. No F5 source is generated and
        # no result for the actual 47-wire generator is inferred from it.
        program = SimpleNamespace(width=47, gates=())
        with self.assertRaises(CheckRefusal):
            bounded_shape(program)

    def test_checker_rejects_excess_records(self) -> None:
        gate = producer.Gate("X", (0,), "excess")
        program = SimpleNamespace(width=1, gates=(gate,) * (MAX_GATES + 1))
        with self.assertRaises(CheckRefusal):
            bounded_shape(program)

    def test_checker_rejects_record_amplitude_work_before_buffers(self) -> None:
        gate = producer.Gate("X", (0,), "work-boundary")
        program = SimpleNamespace(width=12, gates=(gate,) * 10_000)
        with self.assertRaises(CheckRefusal):
            bounded_shape(program)

    def test_checker_rejects_opaque_service_primitive(self) -> None:
        gate = producer.Gate("QRAM", (0,), "opaque")
        program = SimpleNamespace(width=1, gates=(gate,))
        with self.assertRaises(CheckRefusal):
            bounded_shape(program)

    def test_invalid_producer_inputs_are_refused(self) -> None:
        for kind, size in (("other", 2), ("classical", 0), ("quantum", -1)):
            with self.assertRaises((TypeError, ValueError)):
                producer.build_query(kind, size)
        with self.assertRaises((TypeError, ValueError)):
            producer.build_opi_membership(2, 4)
        draw = producer.complete_classical_draw((1, 0), 1)
        costs = producer.repetition_counts(draw, 3)
        self.assertEqual(costs["classical_input_scans"], 6)
        self.assertEqual(costs["classical_input_writes"], 6)
        with self.assertRaises(ValueError):
            producer.repetition_counts(draw, 3, scans_per_draw=1)
        with self.assertRaises(ValueError):
            producer.repetition_counts(draw, 3, writes_per_draw=1)
        component = producer.repetition_counts(producer.build_query("classical", 2), 1)
        self.assertIsNone(component["classical_input_scans"])
        self.assertIsNone(component["classical_input_writes"])


if __name__ == "__main__":
    unittest.main()
