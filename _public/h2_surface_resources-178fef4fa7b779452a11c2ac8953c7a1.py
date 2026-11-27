"""Source-bound compilation and conditional surface-code accounting for H2.

The large program is never flattened or simulated here.  Distinct one-qubit
words are checked with outward fixed-point intervals; each occurrence is
charged at its actual operand.  Global phase is retained analytically for the
already-controlled, unconditionally invoked body, not fitted from a matrix.
"""
from __future__ import annotations

from collections import Counter
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
from functools import lru_cache

SCALE = 10**90
MAX_INPUT_BYTES = 16 * 1024**2
MAX_SOURCE_OPERATIONS = 100_000
MAX_WORDS = 64
MAX_WORD_GATES = 4096
MAX_ROTATIONS = 10**12
CLIFFORDS = frozenset({"h", "x", "y", "z", "s", "sdg", "t", "tdg", "id"})
ROTATIONS = frozenset({"p", "ry", "rz"})
INVERSE = {"s": "sdg", "sdg": "s", "t": "tdg", "tdg": "t"}
PROFILE = {
    "physical_error_rate": 1e-4, "physical_gate_time_ns": 100,
    "physical_measurement_time_ns": 500, "physical_initialization_time_ns": 100,
    "code_cycle_time_ns": 1000, "reaction_time_ns": 10000,
    "controller_failure_per_decision": 1e-15, "memory_prefactor": .1,
    "initialization_residual_prefactor": .1, "memory_threshold": .01,
    "factory_pipeline_failure_bound": .01, "factory_feedback_rounds_reserved": 3,
    "maximum_code_distance": 49,
}
# A separate allocation, not a change to the frozen physical assumptions.
BUDGETS = {
    "synthesis_output_tv": Fraction(1, 4000),
    "memory_initialization_readout": Fraction(1, 4000),
    "accepted_magic_state_quality": Fraction(1, 4000),
    "factory_unavailability": Fraction(1, 4000),
    "quantum_controller": Fraction(21, 5000),
    "classical_recovery": Fraction(1, 20000),
}


def ratio(value: Fraction) -> list[int]:
    return [value.numerator, value.denominator]


def read_json(path: Path) -> tuple[dict, dict]:
    if path.is_symlink() or not path.is_file() or path.stat().st_size > MAX_INPUT_BYTES:
        raise ValueError("Bounded ordinary JSON input required")
    raw = path.read_bytes()
    if len(raw) > MAX_INPUT_BYTES:
        raise ValueError("JSON input grew beyond its cap")
    return json.loads(raw), {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def source_catalog(workload: dict) -> dict:
    """Recount real source bodies, remaps, resets, readout and multiplicities."""
    width, repetitions = workload["width"], workload["trials"]
    if (type(width) is not int or not 1 <= width <= 48
            or type(repetitions) is not int or not 1 <= repetitions <= 4095):
        raise ValueError("Source width/repetition domain exceeded")
    trial = workload["trial"]
    if not 1 <= len(trial["events"]) <= 512:
        raise ValueError("Source event cap exceeded")
    definitions = trial["definitions"]
    counts, rotations, named, cx = Counter(), Counter(), Counter(), Counter()
    touched = 0

    def feed(operation, multiplicity, mapping=None):
        nonlocal touched
        touched += 1
        if touched > 2_000_000:
            raise ValueError("Distinct source traversal cap exceeded")
        gate = operation["gate"]
        qubits = operation["qubits"]
        if gate not in CLIFFORDS | ROTATIONS | {"cx"}:
            raise ValueError("Unsupported or opaque source operation")
        if len(qubits) != (2 if gate == "cx" else 1):
            raise ValueError("Source operation arity differs")
        allowed_fields = {"gate", "qubits"}
        if gate in ROTATIONS:
            allowed_fields |= {"angle_hex"}
            witnesses = {k for k in ("angle_fraction", "pi_fraction") if k in operation}
            if len(witnesses) != 1:
                raise ValueError("One source angle witness is required")
            allowed_fields |= witnesses
        if set(operation) != allowed_fields:
            raise ValueError("Hidden source parameters or controls are unsupported")
        wires = tuple(qubits if mapping is None else [mapping[q] for q in qubits])
        if (len(set(wires)) != len(wires)
                or any(type(q) is not int or not 0 <= q < width for q in wires)):
            raise ValueError("Source operand is outside its width")
        counts[gate] += multiplicity
        if gate == "cx":
            cx[wires] += multiplicity
        elif gate in {"t", "tdg"}:
            named[gate, wires[0]] += multiplicity
        elif gate in ROTATIONS:
            text = operation["angle_hex"]
            angle = float.fromhex(text)
            if not math.isfinite(angle) or angle.hex() != text or abs(angle) > 8:
                raise ValueError("Canonical bounded binary angle required")
            rotations[gate, text, wires[0]] += multiplicity

    for event in trial["events"]:
        kind = event["kind"]
        if kind in {"reset", "measure"}:
            if type(event["wire"]) is not int or not 0 <= event["wire"] < width:
                raise ValueError("Source reset/readout operand is outside its width")
            counts[kind] += repetitions
        elif kind == "gate":
            feed(event["primitive"], repetitions)
        elif kind == "repeat":
            program = definitions[event["program"]]
            repeat = event["repeat"]
            if (type(repeat) is not int or not 1 <= repeat <= 2**16
                    or len(program["operations"]) > MAX_SOURCE_OPERATIONS):
                raise ValueError("Repeated source-body domain exceeded")
            mapping = event["qubits"]
            if (len(mapping) != program["width"] or len(set(mapping)) != len(mapping)
                    or any(type(q) is not int or not 0 <= q < width for q in mapping)):
                raise ValueError("Source repeat remap is outside its width")
            for operation in program["operations"]:
                feed(operation, repeat * repetitions, mapping)
        else:
            raise ValueError("Unknown source event")
    total_rotations = sum(rotations.values())
    if not 0 < total_rotations <= MAX_ROTATIONS:
        raise ValueError("Source rotation count exceeds accounting domain")
    return {
        "width": width, "trials": repetitions, "counts": dict(counts),
        "primitive_operations": sum(counts.values()), "rotations": total_rotations,
        "rotation_operands": [dict(gate=g, angle_hex=a, qubit=q, count=n)
                              for (g, a, q), n in sorted(rotations.items())],
        "named_t_operands": [dict(gate=g, qubit=q, count=n)
                             for (g, q), n in sorted(named.items())],
        "source_cx": sum(cx.values()),
        "restored_line_cx": sum(n * (1 + 6 * (abs(a-b)-1))
                                for (a, b), n in cx.items()),
        "cx_operands": [dict(control=a, target=b, count=n)
                        for (a, b), n in sorted(cx.items())],
    }


def _ceil(n: int, d: int) -> int:
    return -(-n // d)


def _fixed(value: Fraction) -> tuple[int, int]:
    n = value.numerator * SCALE
    return n // value.denominator, _ceil(n, value.denominator)


def _add(a, b):
    return a[0] + b[0], a[1] + b[1]


def _neg(a):
    return -a[1], -a[0]


def _mul(a, b):
    products = (a[0]*b[0], a[0]*b[1], a[1]*b[0], a[1]*b[1])
    return min(products) // SCALE, _ceil(max(products), SCALE)


ZERO, ONE = (0, 0), (SCALE, SCALE)


def _cadd(a, b):
    return _add(a[0], b[0]), _add(a[1], b[1])


def _cmul(a, b):
    return (_add(_mul(a[0], b[0]), _neg(_mul(a[1], b[1]))),
            _add(_mul(a[0], b[1]), _mul(a[1], b[0])))


def _mmul(a, b):
    return [[_cadd(_cmul(a[i][0], b[0][j]), _cmul(a[i][1], b[1][j]))
             for j in range(2)] for i in range(2)]


def _trig(angle: Fraction, sine=False):
    """Rational Taylor polynomial plus a Lagrange remainder, rounded outwards."""
    if abs(angle) > 8:
        raise ValueError("Trigonometric certificate domain exceeded")
    term = angle if sine else Fraction(1)
    total = term
    for k in range(1, 81):
        a = 2*k + (1 if sine else 0)
        term *= -(angle*angle) / (a*(a-1))
        total += term
    degree = 163 if sine else 162
    remainder = abs(angle)**degree / math.factorial(degree)
    lower = _fixed(total-remainder)[0]
    upper = _fixed(total+remainder)[1]
    return lower, upper


def _gate(name: str):
    q = math.isqrt(2*SCALE*SCALE)
    root_half = q//2, _ceil(q+1, 2)
    z, o, i = (ZERO, ZERO), (ONE, ZERO), (ZERO, ONE)
    minus_o, minus_i = (_neg(ONE), ZERO), (ZERO, _neg(ONE))
    if name == "h":
        r, nr = (root_half, ZERO), (_neg(root_half), ZERO)
        return [[r, r], [r, nr]]
    if name == "x": return [[z, o], [o, z]]
    if name == "y": return [[z, minus_i], [i, z]]
    if name == "z": return [[o, z], [z, minus_o]]
    if name == "s": return [[o, z], [z, i]]
    if name == "sdg": return [[o, z], [z, minus_i]]
    if name in {"t", "tdg"}:
        diagonal = root_half, root_half if name == "t" else _neg(root_half)
        return [[o, z], [z, diagonal]]
    if name == "id": return [[o, z], [z, o]]
    raise ValueError("Unsupported native word operation")


def inverse_word(gates: list[str]) -> list[str]:
    return [INVERSE.get(gate, gate) for gate in reversed(gates)]


def gate_word(word: dict, gate: str, angle_hex: str) -> tuple[list[str], Fraction]:
    angle = Fraction.from_float(float.fromhex(angle_hex))
    expected = abs(float.fromhex(angle_hex)).hex()
    if word["angle_hex"] != expected:
        raise ValueError("Native word has a different captured magnitude")
    gates = list(word["gates"])
    phase = Fraction.from_float(float.fromhex(word["global_phase_hex"]))
    if angle < 0:
        gates, phase = inverse_word(gates), -phase
    if gate == "p":
        phase += angle / 2
    elif gate == "ry":
        gates = ["sdg", "h", *gates, "h", "s"]
    elif gate != "rz":
        raise ValueError("Only P/RY/RZ gate substitutions are defined")
    return gates, phase


def word_error_bound(word: dict, gate: str, angle_hex: str) -> Fraction:
    """Frobenius upper bound implies an operator bound for every input."""
    gates, phase = gate_word(word, gate, angle_hex)
    if len(gates) > MAX_WORD_GATES or set(gates) - CLIFFORDS:
        raise ValueError("Native word exceeds its bounded Clifford+T domain")
    actual = _gate("id")
    for name in gates:
        actual = _mmul(_gate(name), actual)
    scalar = _trig(phase), _trig(phase, True)
    actual = [[_cmul(scalar, value) for value in row] for row in actual]
    angle = Fraction.from_float(float.fromhex(angle_hex))
    z, o = (ZERO, ZERO), (ONE, ZERO)
    if gate == "p":
        target = [[o, z], [z, (_trig(angle), _trig(angle, True))]]
    else:
        c, s = _trig(angle/2), _trig(angle/2, True)
        if gate == "rz":
            target = [[(c, _neg(s)), z], [z, (c, s)]]
        else:
            target = [[(c, ZERO), (_neg(s), ZERO)], [(s, ZERO), (c, ZERO)]]
    square = 0
    for i in range(2):
        for j in range(2):
            for actual_axis, target_axis in zip(actual[i][j], target[i][j]):
                difference = _add(actual_axis, _neg(target_axis))
                square += max(abs(difference[0]), abs(difference[1]))**2
    root = math.isqrt(square)
    if root*root < square:
        root += 1
    return Fraction(root, SCALE)


def compile_rz_words(catalog: dict, synthesis_budget: Fraction = BUDGETS["synthesis_output_tv"]) -> dict:
    """At most 64 one-qubit native calls; no fallback or large program flattening."""
    from qiskit.synthesis.discrete_basis.ross_selinger import gridsynth_rz
    from importlib.metadata import version
    if version("qiskit") != "2.6.2":
        raise ValueError("This generator is pinned to Qiskit 2.6.2")
    magnitudes = sorted({abs(float.fromhex(r["angle_hex"])).hex()
                         for r in catalog["rotation_operands"]
                         if float.fromhex(r["angle_hex"]) != 0})
    if not 1 <= len(magnitudes) <= MAX_WORDS:
        raise ValueError("Distinct native compilation cap exceeded")
    per_gate = synthesis_budget / (2*catalog["rotations"])
    words = []
    for angle_hex in magnitudes:
        circuit = gridsynth_rz(float.fromhex(angle_hex), float(per_gate/4))
        gates = [entry.operation.name for entry in circuit.data]
        if (len(gates) > MAX_WORD_GATES or set(gates)-CLIFFORDS
                or any(entry.operation.params for entry in circuit.data)):
            raise ValueError("Compiler returned an unsupported word")
        words.append({"angle_hex": angle_hex, "gates": gates,
                      "global_phase_hex": float(circuit.global_phase).hex()})
    return {"schema": "openquantum.h2.native_rz_words.v1", "words": words,
            "qiskit_version": version("qiskit"), "native_calls": len(words),
            "per_rotation_operator_allowance": ratio(per_gate),
            "whole_output_synthesis_tv_budget": ratio(synthesis_budget)}


def compiled_ledger(catalog: dict, captured: dict) -> dict:
    """Check each signed source case, then charge every literal substitution."""
    words = {word["angle_hex"]: word for word in captured["words"]}
    if not 1 <= len(words) <= MAX_WORDS or len(words) != len(captured["words"]):
        raise ValueError("Unique bounded native word catalogue required")
    cases = sorted({(r["gate"], r["angle_hex"]) for r in catalog["rotation_operands"]})
    errors, certificates = {}, []
    for gate, text in cases:
        magnitude = abs(float.fromhex(text)).hex()
        if float.fromhex(text) == 0:
            error = Fraction()
        else:
            if magnitude not in words:
                raise ValueError("A source angle is missing from the native catalogue")
            error = word_error_bound(words[magnitude], gate, text)
        errors[gate, text] = error
        certificates.append({"gate": gate, "angle_hex": text,
                             "operator_error_upper": ratio(error)})
    width = catalog["width"]
    macros = Counter({"cx": catalog["restored_line_cx"], "initial_reset": 4*width-1,
                      "reset": catalog["counts"]["reset"]-width,
                      "measure": catalog["counts"]["measure"],
                      "trial_control": catalog["trials"]})
    macros["frame"] = sum(catalog["counts"].get(g, 0) for g in ("h", "x", "y", "z", "s", "sdg", "id"))
    for row in catalog["named_t_operands"]:
        macros[f'{row["gate"]}_q{row["qubit"]}'] += row["count"]
    coherent_error, known_phase = Fraction(), Fraction()
    for row in catalog["rotation_operands"]:
        gate, text, q, occurrences = row["gate"], row["angle_hex"], row["qubit"], row["count"]
        if type(occurrences) is not int or not 1 <= occurrences <= MAX_ROTATIONS:
            raise ValueError("Positive bounded rotation multiplicity required")
        magnitude = abs(float.fromhex(text)).hex()
        if float.fromhex(text) == 0:
            gates, phase = ["id"], Fraction()
        else:
            gates, phase = gate_word(words[magnitude], gate, text)
        for name, count in Counter(gates).items():
            macros[f"{name}_q{q}" if name in {"t", "tdg"} else "frame"] += count*occurrences
        coherent_error += occurrences*errors[gate, text]
        known_phase += occurrences*phase
    synthesis_tv = min(Fraction(1), 2*coherent_error)
    return {
        "schema": "openquantum.h2.compiled_ledger.v1", "source_catalog": catalog,
        "macro_counts": dict(sorted(macros.items())),
        "compiled_t_occurrences": sum(n for name, n in macros.items()
                                      if name.startswith(("t_q", "tdg_q"))),
        "signed_case_certificates": certificates,
        "coherent_operator_error_sum_upper": ratio(coherent_error),
        "whole_output_synthesis_tv_upper": ratio(synthesis_tv),
        "synthesis_budget_satisfied": synthesis_tv <= BUDGETS["synthesis_output_tv"],
        "known_whole_output_global_phase_fraction": ratio(known_phase),
        "phase_handling": "Analytically tracked uniform scalar on this complete trial; further controlling a compiled body requires its conditional phase",
        "certificate_method": "90-decimal outward integer intervals, exact rational Taylor polynomials and Lagrange remainders; no fitted phase or fixed binary64 guard",
    }


def retry_cap(states: int, allowance: Fraction) -> int:
    if type(states) is not int or states < 0:
        raise ValueError("Bounded nonnegative state count required")
    if states == 0:
        return 0
    for cap in range(1, 17):
        if Fraction(states, 100**cap) <= allowance:
            return cap
    raise ValueError("Frozen factory retry cap exceeded")


def macro_cost(distance: int, name: str, factory_ns: int, cap: int) -> dict:
    """Same serialized instrument macros as the frozen de99 physical profile."""
    if distance not in range(3, 50, 2) or factory_ns < 0 or not 0 <= cap <= 16:
        raise ValueError("Physical model domain exceeded")
    dtime = distance*1000
    init, destructive = 100+dtime+10000, 500+10000
    parity = 2*init+dtime+destructive
    cnot = 3*parity+20000
    if name == "initial_reset": values = (init, 0, 1, 1)
    elif name == "reset": values = (parity+20000+dtime, 1, 2, 5)
    elif name == "measure": values = (parity, 1, 2, 3)
    elif name == "cx": values = (cnot, 3, 6, 11)
    elif name in {"frame", "trial_control"}: values = (10000, 0, 0, 1)
    elif name.startswith(("t_q", "tdg_q")):
        q = int(name.split("_q")[1])
        if not 0 <= q < 48 or not 1 <= cap <= 16:
            raise ValueError("T port domain exceeded")
        cnots, inverse = 3*(q+1)+1, int(name.startswith("tdg"))
        overhead = 3*(100+500+10000)+10000
        values = (cap*(factory_ns+overhead)+cnots*cnot+destructive+10000+init+inverse*10000,
                  3*cnots+1, 6*cnots+1, 11*cnots+3+inverse+4*cap)
    else:
        raise ValueError("Unknown physical macro")
    return dict(zip(("time_ns", "readouts", "preparations", "decisions"), values))


def majority_error(distance: int) -> Fraction:
    """Exact majority sum, rounded upwards at 90 decimal places."""
    p = Fraction(1, 10000)
    parity = (1-(1-2*p)**distance)/2
    exact = sum((math.comb(distance, k)*parity**k*(1-parity)**(distance-k)
                 for k in range((distance+1)//2, distance+1)), Fraction())
    return Fraction(_ceil(exact.numerator*SCALE, exact.denominator), SCALE)


@lru_cache(maxsize=1)
def distillation_weight_counts() -> tuple[tuple[int, ...], tuple[int, ...]]:
    """All 32768 Z-error patterns for the 15-to-1 punctured RM check.

    The four-bit syndrome has the fifteen nonzero columns of F2^4.
    Syndrome-zero patterns are accepted; their odd parity is logical Z.
    This is an operational Pauli-error model, not a generic infidelity map.
    """
    accepted, bad = [0]*16, [0]*16
    syndromes = [0]*(1 << 15)
    for mask in range(1 << 15):
        if mask:
            low = mask & -mask
            syndromes[mask] = syndromes[mask ^ low] ^ low.bit_length()
        if syndromes[mask] == 0:
            weight = mask.bit_count()
            accepted[weight] += 1
            if weight % 2:
                bad[weight] += 1
    return tuple(accepted), tuple(bad)


def distillation_probabilities(error: Fraction) -> tuple[Fraction, Fraction]:
    """Acceptance and joint accepted-bad probability for independent Z faults."""
    if not isinstance(error, Fraction) or not 0 <= error <= 1:
        raise ValueError("An exact probability in [0,1] is required")
    accepted, bad = distillation_weight_counts()
    monomials = [error**k * (1-error)**(15-k) for k in range(16)]
    return (sum((n*p for n, p in zip(accepted, monomials)), Fraction()),
            sum((n*p for n, p in zip(bad, monomials)), Fraction()))


def operational_factory(factory: dict, distance: int) -> dict:
    """Condition a concrete two-logical-round geometry on operational errors.

    QDK supplies area/time.  Accepted-state quality is bounded independently:
    exact raw-state Z-error postselection plus a conservative union bound over
    every reserved factory patch-cycle, initialization and decoded readout.
    Correct classical decoding is conditional on the separately charged
    controller fault model.  No generic state infidelity is union bounded.
    """
    quantum_cycle = distance*PROFILE["code_cycle_time_ns"]
    steps = factory["pipeline_time_ns"] // quantum_cycle
    if (factory["pipeline_time_ns"] % quantum_cycle or steps not in {22, 24, 26}
            or factory["physical_qubits"] % (2*distance*distance-1)):
        raise ValueError("A captured two-logical-round factory geometry is required")
    tiles = factory["physical_qubits"] // (2*distance*distance-1)
    expected_tiles = {22: {527}, 24: {351, 516}, 26: {340}}[steps]
    if tiles not in expected_tiles:
        raise ValueError("Factory geometry does not match sixteen first-round units and one final unit")
    p = Fraction(1, 10000)
    # Reset bit-flip error p followed by independent Pauli-depolarizing H and
    # physical T errors p. The Bloch vector stays on the |T> axis, hence the
    # output is exactly a T/ZT mixture, not an arbitrary infidelity assumption.
    raw_error = (1-(1-2*p)*(1-Fraction(4, 3)*p)**2)/2
    raw_stage_ns = 3*100 + distance*1000 + 3*10000
    charged_time = factory["pipeline_time_ns"] + raw_stage_ns
    a1, b1 = distillation_probabilities(raw_error)
    q1 = b1/a1
    a2, b2 = distillation_probabilities(q1)
    first_round_supply = a1**16 + 16*a1**15*(1-a1)
    ideal_accept = first_round_supply*a2
    ideal_bad = first_round_supply*b2
    cycles = _ceil(charged_time, 1000)
    exposure = Fraction(1, 10)*Fraction(1, 100)**((distance+1)//2)
    # Keeping all factory tiles live for the whole pipeline is conservative.
    # The readout count deliberately allows one decoded read per patch-cycle.
    readouts_upper = tiles*cycles
    faults = tiles*cycles*exposure + tiles*exposure + readouts_upper*majority_error(distance)
    acceptance_lower = ideal_accept-faults
    if acceptance_lower <= 0 or 1-ideal_accept+faults > Fraction(1, 100):
        raise ValueError("Factory cannot satisfy the frozen one-percent pipeline-readiness bound")
    quality = min(Fraction(1), (ideal_bad+faults)/acceptance_lower)
    quality_float_upper = math.nextafter(float(quality), math.inf)
    return {
        **factory,
        "accepted_state_error_bound": quality_float_upper,
        "qdk_reported_error_rate": factory["accepted_state_error_bound"],
        "charged_pipeline_time_ns": charged_time,
        "raw_preparation_and_encoding_time_ns": raw_stage_ns,
        "raw_preparation_batch_controller_decisions": 3,
        "raw_states_per_pipeline_attempt": 240,
        "raw_physical_preparation_operations_per_pipeline": {"reset": 240, "h": 240, "t": 240},
        "raw_preparation_schedule": "Three parallel broadcast batches reset/H/physical-T, followed by encoded injection; all 240 input states are prepared, not free resources",
        "raw_noise_model": "Reset bit-flip probability p; independent Pauli-depolarizing H/T probability p, Bloch contraction 1-4p/3; this gives an exact T/ZT mixture",
        "operational_quality_upper_exact": ratio(quality),
        "factory_tiles": tiles, "distillation_rounds": 2,
        "parallel_first_round_units": 16, "final_round_units": 1,
        "raw_injected_state_z_error_probability": ratio(raw_error),
        "ideal_pipeline_acceptance": ratio(ideal_accept),
        "factory_logical_fault_union_bound": ratio(faults),
        "full_pipeline_rejection_upper": ratio(1-ideal_accept+faults),
        "operational_model": "Explicit noisy reset/H/T raw-state preparation; exact syndrome-zero/odd-parity postselection; uniform active/idle factory patch-cycle and residual initialization scenarios; decoded readouts and correct controller conditionality stated explicitly",
        "quality_is_generic_infidelity": False,
    }


def physical_ledger(compiled: dict, distance: int, factory: dict) -> dict:
    """Exact schedule and fault-budget arithmetic using a concrete factory."""
    if (type(factory["pipeline_time_ns"]) is not int or factory["pipeline_time_ns"] < 1
            or type(factory["physical_qubits"]) is not int or factory["physical_qubits"] < 1
            or type(factory["accepted_state_error_bound"]) not in (float, int)
            or not math.isfinite(factory["accepted_state_error_bound"])
            or not 0 < factory["accepted_state_error_bound"] < 1):
        raise ValueError("Concrete positive factory calibration required")
    macros = compiled["macro_counts"]
    if (not isinstance(macros, dict) or not macros or len(macros) > 128
            or any(type(n) is not int or not 0 <= n <= 10**18 for n in macros.values())):
        raise ValueError("Bounded nonnegative macro counts required")
    states = compiled["compiled_t_occurrences"]
    cap = retry_cap(states, BUDGETS["factory_unavailability"])
    rows, runtime, reads, preparations, decisions = [], 0, 0, 0, 0
    for name, count in macros.items():
        cost = macro_cost(distance, name, factory.get("charged_pipeline_time_ns", factory["pipeline_time_ns"]), cap)
        if name.startswith(("t_q", "tdg_q")):
            cost["decisions"] += cap*factory.get("raw_preparation_batch_controller_decisions", 0)
        rows.append({"operation": name, "count": count, **cost})
        runtime += count*cost["time_ns"]
        reads += count*cost["readouts"]
        preparations += count*cost["preparations"]
        decisions += count*cost["decisions"]
    patches = 4*compiled["source_catalog"]["width"]-1
    exposure = Fraction(1, 10)*Fraction(1, 100)**((distance+1)//2)
    port_hold = 3*(100+500+10000)+10000+3*macro_cost(distance, "cx", 0, cap)["time_ns"]
    memory = patches*_ceil(runtime, 1000)*exposure + states*_ceil(port_hold, 1000)*exposure
    initialization, readout = preparations*exposure, reads*majority_error(distance)
    controller = Fraction(decisions, 10**15)
    quality = states*Fraction.from_float(factory["accepted_state_error_bound"])
    availability = Fraction(states, 100**cap)
    memory_total = memory+initialization+readout
    feasible = (memory_total <= BUDGETS["memory_initialization_readout"]
                and quality <= BUDGETS["accepted_magic_state_quality"]
                and controller <= BUDGETS["quantum_controller"]
                and compiled["synthesis_budget_satisfied"])
    components = {"data_workspace_and_port_exposure": memory,
                  "initialization_scenario": initialization, "readout_scenario": readout,
                  "controller_scenario": controller, "accepted_state_quality": quality,
                  "factory_unavailability": availability}
    return {
        "distance": distance, "factory": factory, "factory_retry_cap": cap,
        "data_workspace_patches": patches,
        "physical_qubits": patches*(2*distance*distance-1)+factory["physical_qubits"],
        "quantum_protocol_runtime_ns": runtime,
        "quantum_protocol_runtime_days": runtime / (86400*10**9),
        "classical_recovery_work": (
            f'{compiled["source_catalog"]["trials"]} folds, at most '
            f'{compiled["source_catalog"]["trials"]*(compiled["source_catalog"]["trials"]-1)//2}'
            ' insertion comparisons/shifts, and one bounded rational interval cosine decode'),
        "classical_recovery_time_is_separately_measured": True,
        "classical_recovery_failure_allowance": ratio(BUDGETS["classical_recovery"]),
        "fault_components": {k: ratio(v) for k, v in components.items()},
        "quantum_fault_union_bound": ratio(memory_total+controller+quality),
        "factory_availability_union_bound": ratio(availability),
        "feasible_at_declared_allocation": feasible,
        "macro_ledger": rows,
        "readouts_including_scratch": reads,
        "preparations_including_scratch": preparations,
        "controller_decisions": decisions,
        "worst_case_raw_magic_states_prepared": states*cap*factory.get("raw_states_per_pipeline_attempt", 0),
        "operational_quality_assumption": "Each accepted T state has bad-state probability <= qT, or an equivalent injection channel-error bound. Generic state infidelity alone is insufficient.",
    }


def qdk_model_points(compiled: dict, cache_dir: Path, distances=(17, 19, 21, 23)) -> list[dict]:
    """Bounded native macro accounting with source-compatible factory models.

    Four physical/logical unit kinds give only 34 one-to-three-round pipeline
    multisets at each fixed distance.  We retain captured two-logical-round
    geometries and correct their quality with the independent operational
    bound.  No large quantum program, QASM importer or PSSPC runs.
    """
    from importlib.metadata import version
    from qdk.qre import ErrorComposition, LOGICAL, Trace, constant_function, linear_function
    from qdk.qre.instruction_ids import T
    from qdk.qre.models import GateBased, RoundBasedFactory, SurfaceCode
    if version("qdk") != "1.34.0":
        raise ValueError("This native interface is pinned to QDK 1.34.0")
    if (not isinstance(distances, (list, tuple)) or not 1 <= len(distances) <= 24
            or len(set(distances)) != len(distances)
            or any(d not in range(3, 50, 2) for d in distances)):
        raise ValueError("Bounded odd-distance catalogue required")
    points = []
    for distance in distances:
        ctx = GateBased(error_rate=1e-4, gate_time=100, measurement_time=500).context()
        query = RoundBasedFactory.q(
            code_query=SurfaceCode.q(distance=distance, code_cycle_override=1000,
                                     error_correction_threshold=.01),
            cache_dir=cache_dir / f"d{distance}")
        for index, supply in enumerate(query.enumerate(ctx)):
            if index >= 34:
                raise ValueError("Fixed-distance factory frontier exceeded the bounded pipeline catalogue")
            native_factory = supply[T]
            factory = {
                "qdk_candidate_index": index,
                "pipeline_time_ns": int(native_factory.expect_time()),
                "physical_qubits": int(native_factory.expect_space()),
                "accepted_state_error_bound": float(native_factory.expect_error_rate()),
            }
            try:
                factory = operational_factory(factory, distance)
            except ValueError:
                continue
            point = physical_ledger(compiled, distance, factory)
            point["native_macro_estimate_executed"] = False
            if not point["feasible_at_declared_allocation"]:
                points.append(point)
                continue
            patches = point["data_workspace_patches"]
            patch_size = 2*distance*distance-1
            trace, nodes = Trace(patches), []
            read_error = float(majority_error(distance))
            init_error = float(Fraction(1, 10)*Fraction(1, 100)**((distance+1)//2))
            for i, row in enumerate(point["macro_ledger"]):
                identifier = 2**40+i
                error = (row["readouts"]*read_error + row["preparations"]*init_error
                         + row["decisions"]*1e-15)
                nodes.append(ctx.add_instruction(
                    identifier, encoding=LOGICAL, arity=None,
                    time=constant_function(row["time_ns"]), space=linear_function(patch_size),
                    error_rate=constant_function(error)))
                block = trace.add_block(repetitions=row["count"])
                block.add_operation(identifier, list(range(patches)))
            nodes.append(supply.node_index(T))
            states = compiled["compiled_t_occurrences"]
            trace.increment_resource_state(T, states)
            components = {k: Fraction(*value) for k, value in point["fault_components"].items()}
            extra_quality = states*(factory["accepted_state_error_bound"]-factory["qdk_reported_error_rate"])
            trace.increment_base_error(float(components["data_workspace_and_port_exposure"])+extra_quality)
            isa = ctx.make_isa(*nodes)
            if point["quantum_protocol_runtime_ns"] >= 2**64 or states >= 2**64:
                raise ValueError("Native integer ABI domain exceeded")
            result = trace.estimate(isa, max_error=.0047, composition=ErrorComposition.UnionBound)
            if result is None:
                raise RuntimeError("Native model refused an arithmetically feasible point")
            expected_error = float(Fraction(*point["quantum_fault_union_bound"]))
            if not math.isclose(float(result.error), expected_error, rel_tol=1e-10, abs_tol=1e-18):
                raise RuntimeError("Native model error differs from the exact operational ledger")
            runtime_difference = int(result.runtime)-point["quantum_protocol_runtime_ns"]
            rounding_bound = int(math.ulp(float(point["quantum_protocol_runtime_ns"]))*(2*len(nodes)+4))
            if abs(runtime_difference) > rounding_bound or int(result.qubits) != point["physical_qubits"]:
                raise RuntimeError("Native time/space differs from the explicit macro ledger")
            used_factory = result.factories.get(T)
            if used_factory is None or used_factory.copies != 1:
                raise RuntimeError("Serialized model did not reserve exactly one factory")
            point.update({
                "native_macro_estimate_executed": True,
                "native_result": {"qubits": int(result.qubits), "runtime_ns": int(result.runtime),
                                  "error": float(result.error), "factory_copies": used_factory.copies,
                                  "runtime_difference_ns": runtime_difference,
                                  "allowed_float_rounding_ns": rounding_bound},
                "native_trace_sha256": hashlib.sha256(trace.to_json().encode()).hexdigest(),
                "native_backend": "QDK 1.34 direct macro Trace + custom logical ISA + captured round-based factory; operational quality correction and explicit source resets/readout/controller/routing; no import/PSSPC/flattening",
            })
            points.append(point)
    return points


def native_qasm(workload: dict, captured: dict) -> str:
    """Scalable, repeated-body Clifford+T source with known scalar metadata.

    Global phases appear explicitly in the source; the phase fraction ledger
    remains authoritative.  The body is already controlled and never gets an
    additional control modifier in this application.  All R*width readouts
    have distinct classical destinations, rather than retaining only the last
    repetition.  Shared definitions reduce file size, not quantum occurrences.
    """
    words = {word["angle_hex"]: (i, word) for i, word in enumerate(captured["words"])}
    if not 1 <= len(words) <= MAX_WORDS:
        raise ValueError("Bounded native word definitions required")
    lines = ['OPENQASM 3.0;', 'include "stdgates.inc";', 'gate identity a {}']
    for _, (i, word) in sorted(words.items(), key=lambda pair: pair[1][0]):
        if len(word["gates"]) > MAX_WORD_GATES or set(word["gates"])-CLIFFORDS:
            raise ValueError("Native QASM word domain exceeded")
        lines.append(f'gate native_rz_{i} a {{')
        lines.append(f'  gphase({float.fromhex(word["global_phase_hex"]):.17g});')
        lines.extend(f'  {"identity" if gate == "id" else gate} a;' for gate in word["gates"])
        lines.append('}')

    def operation(op, wires, indent="  "):
        gate = op["gate"]
        operands = [wires[q] for q in op["qubits"]]
        if gate not in ROTATIONS:
            return [indent+f'{"identity" if gate == "id" else gate} '+', '.join(operands)+';']
        angle = float.fromhex(op["angle_hex"])
        if angle == 0:
            return [indent+f'identity {operands[0]};']
        magnitude = abs(angle).hex()
        if magnitude not in words:
            raise ValueError("Native QASM source angle is not in the catalogue")
        index, _ = words[magnitude]
        call = f'{"inv @ " if angle < 0 else ""}native_rz_{index} {operands[0]};'
        if gate == "p":
            return [indent+f'gphase({angle/2:.17g});', indent+call]
        if gate == "ry":
            return [indent+f'sdg {operands[0]};', indent+f'h {operands[0]};', indent+call,
                    indent+f'h {operands[0]};', indent+f's {operands[0]};']
        return [indent+call]

    trial = workload["trial"]
    for alias, program in trial["definitions"].items():
        wires = [f'a{i}' for i in range(program["width"])]
        lines.append(f'gate compiled_{alias} '+', '.join(wires)+' {')
        for op in program["operations"]:
            lines.extend(operation(op, wires))
        lines.append('}')
    width, repetitions = workload["width"], workload["trials"]
    lines.extend([f'qubit[{width}] q;', f'bit[{width*repetitions}] c;',
                  f'for int shot in [0:{repetitions-1}] {{'])
    wires = [f'q[{i}]' for i in range(width)]
    for event in trial["events"]:
        if event["kind"] == "reset":
            lines.append(f'  reset q[{event["wire"]}];')
        elif event["kind"] == "measure":
            lines.append(f'  c[shot*{width}+{event["clbit"]}] = measure q[{event["wire"]}];')
        elif event["kind"] == "gate":
            lines.extend(operation(event["primitive"], wires))
        elif event["kind"] == "repeat":
            args = ', '.join(f'q[{i}]' for i in event["qubits"])
            lines.extend([f'  for int power in [0:{event["repeat"]-1}] {{',
                          f'    compiled_{event["program"]} {args};', '  }'])
        else:
            raise ValueError("Unsupported source event in native QASM")
    lines.append('}')
    text = '\n'.join(lines)+'\n'
    if len(text.encode()) > 16*1024**2:
        raise ValueError("Native QASM materialization cap exceeded")
    return text
