# SPDX-License-Identifier: MIT
"""Finite-filter KMS sampler circuits for two explicitly bounded model families.

Ding--Li--Lin use fhat(nu)=q(nu)exp(-beta*nu/4) with even real q.
Here a smooth compact cutoff equals one at every reachable Bohr frequency;
q=c*cutoff with c=exp(-beta*Omega/4). No Fourier quadrature or opaque gate
is used: local spectral access is constructed directly. The intended inverse
temperature is exactly 4*ln(2), not an equality claimed for binary64 log(2).

The diagonal family has quarter-unit Ising coefficients, normalized proposals
X_j/sqrt(n), and G=0. The tilted family has H_j=.6 Z_j+.8 X_j,
A_j=Z_j/(2 sqrt(n)), and an explicit nonzero G_j. Both export elementary
RY/CX/H/Z, reset and measurement instructions. Tiny references are separate.
The digital step is not the exact Lindblad semigroup. Only the diagonal
known-basis-input contract has an exact population contraction proof here.
Numeric angle realization, synthesis and physical fault budgets are separate.
"""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
import math
from pathlib import Path
from typing import Iterable

MAX_SYSTEM = 12
MAX_DENSE_SYSTEM = 3
MAX_SWEEPS = 4096
MAX_OPERATIONS = 200_000
MAX_QASM_BYTES = 8 * 1024 * 1024
MAX_STREAM_SWEEPS = 100_000
MAX_STREAM_OPERATIONS = 1_500_000
MAX_STREAM_BYTES = 64 * 1024 * 1024
MAX_REPETITIONS = 1_000_000
BETA_DEFINITION = "4*ln(2)"
G_COEFFICIENT = Fraction(27, 2176)
PRIMITIVES = frozenset({"ry", "cx", "h", "z", "x", "reset", "measure"})


def _integer(value: object, name: str, lower: int, upper: int) -> int:
    if type(value) is not int or not lower <= value <= upper:
        raise ValueError(f"{name} must be an integer in [{lower}, {upper}]")
    return value


def _fraction(value: object, name: str, lower: Fraction, upper: Fraction) -> Fraction:
    if type(value) is not Fraction or not lower < value <= upper:
        raise ValueError(f"{name} must be a Fraction in ({lower}, {upper}]")
    return value


@dataclass(frozen=True)
class IsingModel:
    """H=(sum u_j Z_j + sum v_j Z_j Z_(j+1))/4, beta=4 ln(2)."""

    fields: tuple[int, ...]
    bonds: tuple[int, ...]

    def __post_init__(self) -> None:
        if type(self.fields) is not tuple or type(self.bonds) is not tuple:
            raise ValueError("fields and bonds must be immutable integer tuples")
        _integer(len(self.fields), "n", 1, MAX_SYSTEM)
        if len(self.bonds) != len(self.fields) - 1:
            raise ValueError("an open chain has n-1 bonds")
        for field in self.fields:
            _integer(field, "field units", 1, 4)
        for bond in self.bonds:
            _integer(bond, "bond units", -1, 1)

    @property
    def n(self) -> int:
        return len(self.fields)

    @property
    def frequency_bound_twice(self) -> int:
        return max(self.fields[j] + (abs(self.bonds[j - 1]) if j else 0)
                   + (abs(self.bonds[j]) if j + 1 < self.n else 0)
                   for j in range(self.n))


def default_ising(n: int) -> IsingModel:
    _integer(n, "n", 1, MAX_SYSTEM)
    return IsingModel((1,) * n, (1,) * (n - 1))


def rational_record(value: Fraction) -> dict:
    """Lossless bounded rational identity, without changing digit-limit policy."""
    return {"numerator_hex": hex(value.numerator),
            "denominator_hex": hex(value.denominator), "decimal": float(value)}


def _check_delta(delta: Fraction) -> Fraction:
    delta = _fraction(delta, "delta", Fraction(0), Fraction(1, 2))
    if delta.denominator > 1024:
        raise ValueError("delta denominator exceeds 1024")
    return delta


def local_controls(model: IsingModel, site: int) -> tuple[int, ...]:
    _integer(site, "site", 0, model.n - 1)
    return tuple(sorted({site} | ({site - 1} if site else set())
                        | ({site + 1} if site + 1 < model.n else set())))


def local_rate(model: IsingModel, site: int, pattern: int) -> Fraction:
    """Squared filtered jump coefficient, including proposal normalization 1/n."""
    controls = local_controls(model, site)
    _integer(pattern, "pattern", 0, (1 << len(controls)) - 1)
    z = {wire: 1 - 2 * ((pattern >> k) & 1) for k, wire in enumerate(controls)}
    field = model.fields[site]
    if site:
        field += model.bonds[site - 1] * z[site - 1]
    if site + 1 < model.n:
        field += model.bonds[site] * z[site + 1]
    frequency_twice = -z[site] * field
    exponent = model.frequency_bound_twice + frequency_twice
    if exponent < 0:
        raise ArithmeticError("local frequency exceeded the normalization bound")
    return Fraction(1, model.n * (1 << exponent))


@dataclass(frozen=True)
class Operation:
    name: str
    qubits: tuple[int, ...]
    angle: float | None = None
    bit: int | None = None

    def __post_init__(self) -> None:
        if self.name not in PRIMITIVES or type(self.qubits) is not tuple:
            raise ValueError("unsupported primitive grammar")
        arity = 2 if self.name == "cx" else 1
        if len(self.qubits) != arity or len(set(self.qubits)) != arity:
            raise ValueError("primitive has wrong or repeated wires")
        for qubit in self.qubits:
            _integer(qubit, "qubit", 0, MAX_SYSTEM)
        if self.name == "ry":
            if type(self.angle) not in (int, float) or not math.isfinite(self.angle):
                raise ValueError("RY carries a finite real angle")
        elif self.angle is not None:
            raise ValueError("only RY carries an angle")
        if self.name == "measure":
            _integer(self.bit, "measurement bit", 0, MAX_SYSTEM - 1)
        elif self.bit is not None:
            raise ValueError("only measurement carries an output bit")


def _multiplex_ry(controls: tuple[int, ...], target: int,
                  angles: tuple[float, ...]) -> list[Operation]:
    """Explicit cyclic Gray/Walsh RY--CX circuit; at most three controls."""
    if len(controls) > 3 or len(angles) != 1 << len(controls):
        raise ValueError("RY table must have at most three controls")
    if not controls:
        return [Operation("ry", (target,), angles[0])]
    count = len(angles)
    gray = tuple(j ^ (j >> 1) for j in range(count))
    result = []
    for j, word in enumerate(gray):
        angle = math.fsum(((-1 if (row & word).bit_count() & 1 else 1) * angles[row])
                          for row in range(count)) / count
        result.append(Operation("ry", (target,), angle))
        difference = word ^ gray[(j + 1) % count]
        control = controls[difference.bit_length() - 1]
        result.append(Operation("cx", (control, target)))
    return result


def ising_jump_operations(model: IsingModel, site: int,
                          delta: Fraction = Fraction(1, 4)) -> tuple[Operation, ...]:
    delta = _check_delta(delta)
    controls = local_controls(model, site)
    angles = tuple(2 * math.asin(math.sqrt(float(delta * local_rate(model, site, row))))
                   for row in range(1 << len(controls)))
    return tuple(_multiplex_ry(controls, model.n, angles)
                 + [Operation("cx", (model.n, site))])


def _matmul(a: tuple, b: tuple) -> tuple:
    return tuple(tuple(math.fsum(a[i][k] * b[k][j] for k in range(2))
                       for j in range(2)) for i in range(2))


def _transpose(a: tuple) -> tuple:
    return ((a[0][0], a[1][0]), (a[0][1], a[1][1]))


def _real_ry(angle: float) -> tuple:
    c, s = math.cos(angle / 2), math.sin(angle / 2)
    return ((c, -s), (s, c))


def _o2_operations(matrix: tuple, site: int, control: int | None = None) -> list[Operation]:
    """Preserve the entire real O(2) matrix, including determinant/sign phases."""
    determinant = matrix[0][0] * matrix[1][1] - matrix[0][1] * matrix[1][0]
    gram = _matmul(_transpose(matrix), matrix)
    error = max(abs(gram[i][j] - (1 if i == j else 0)) for i in range(2) for j in range(2))
    if error > 1e-10 or abs(abs(determinant) - 1) > 1e-10:
        raise ArithmeticError("fixed O(2) factor failed its numerical domain guard")
    angle = 2 * math.atan2(matrix[1][0], matrix[0][0])
    result = []
    if determinant < 0:
        if control is None:
            result.append(Operation("z", (site,)))
        else:
            result.extend((Operation("h", (site,)), Operation("cx", (control, site)),
                           Operation("h", (site,))))
    if control is None:
        result.append(Operation("ry", (site,), angle))
    else:
        result.extend((Operation("ry", (site,), angle / 2), Operation("cx", (control, site)),
                       Operation("ry", (site,), -angle / 2), Operation("cx", (control, site))))
    return result


def tilted_factors() -> dict:
    """Two-dimensional spectral/SVD factorization of the fixed nonzero-G model."""
    h_basis = ((2 / math.sqrt(5), -1 / math.sqrt(5)),
               (1 / math.sqrt(5), 2 / math.sqrt(5)))
    energy_jump = ((3 / 40, -1 / 40), (-2 / 5, -3 / 40))
    jump = _matmul(_matmul(h_basis, energy_jump), _transpose(h_basis))
    decay = _matmul(_transpose(jump), jump)
    discriminant = math.hypot(decay[0][0] - decay[1][1], 2 * decay[0][1])
    trace = decay[0][0] + decay[1][1]
    values = ((trace + discriminant) / 2, (trace - discriminant) / 2)
    angle = math.atan2(2 * decay[0][1], decay[0][0] - decay[1][1])
    right = _real_ry(angle)
    left_raw = _matmul(jump, right)
    left = tuple(tuple(left_raw[i][j] / math.sqrt(values[j]) for j in range(2))
                 for i in range(2))
    polar = _matmul(_transpose(right), left)
    return {"jump": jump, "decay": decay, "singular_squared": values,
            "right": right, "polar": polar}


def tilted_jump_operations(n: int, site: int,
                           delta: Fraction = Fraction(1, 16)) -> tuple[Operation, ...]:
    """Strang correction halves and the complete two-Kraus weak step.

    H=sum_j(.6Z+.8X), A_j=Z_j/(2sqrt(n)), G_j=-(27/2176)Y_j/n.
    Every O(2) factor and controlled determinant/sign is explicit.
    """
    _integer(n, "n", 1, MAX_SYSTEM)
    _integer(site, "site", 0, n - 1)
    delta = _check_delta(delta)
    factors = tilted_factors()
    effective = float(delta / n)
    correction = -effective * float(G_COEFFICIENT)
    angles = tuple(2 * math.asin(math.sqrt(effective * value))
                   for value in factors["singular_squared"])
    result = [Operation("ry", (site,), correction)]
    result.extend(_o2_operations(_transpose(factors["right"]), site))
    result.extend(_multiplex_ry((site,), n, angles))
    result.extend(_o2_operations(factors["polar"], site, control=n))
    result.extend(_o2_operations(factors["right"], site))
    result.append(Operation("ry", (site,), correction))
    return tuple(result)


def preparation_operations(model: IsingModel | int, sweeps: int, *, kind: str = "ising",
                           delta: Fraction = Fraction(1, 4), initial: str = "zero") -> tuple[Operation, ...]:
    n = model.n if type(model) is IsingModel else _integer(model, "n", 1, MAX_SYSTEM)
    if kind not in {"ising", "tilted"} or (kind == "ising" and type(model) is not IsingModel) or (kind == "tilted" and type(model) is not int):
        raise ValueError("ising requires IsingModel; tilted requires a bounded n")
    _integer(sweeps, "sweeps", 1, MAX_SWEEPS)
    delta = _check_delta(delta)
    if initial not in {"zero", "one", "plus"}:
        raise ValueError("initial must be zero, one or plus")
    rounds = tuple(ising_jump_operations(model, site, delta) if kind == "ising"
                   else tilted_jump_operations(n, site, delta) for site in range(n))
    total = n + 1 + (n if initial != "zero" else 0) + n
    total += sweeps * sum(len(stream) + 2 for stream in rounds)
    if total > MAX_OPERATIONS:
        raise ValueError("complete source exceeds 200,000 primitive operations")
    result = [Operation("reset", (j,)) for j in range(n + 1)]
    if initial != "zero":
        result.extend(Operation("x" if initial == "one" else "h", (j,)) for j in range(n))
    for _ in range(sweeps):
        for stream in rounds:
            result.append(Operation("reset", (n,)))
            result.extend(stream)
            result.append(Operation("reset", (n,)))
    result.extend(Operation("measure", (j,), bit=j) for j in range(n))
    if len(result) != total:
        raise ArithmeticError("complete preparation ledger disagrees with emitted instructions")
    return tuple(result)


def qasm_source(n: int, operations: Iterable[Operation]) -> str:
    _integer(n, "n", 1, MAX_SYSTEM)
    lines = ["OPENQASM 2.0;", 'include "qelib1.inc";', f"qreg q[{n + 1}];", f"creg c[{n}];"]
    count = 0
    for op in operations:
        count += 1
        if count > MAX_OPERATIONS or op.name not in PRIMITIVES:
            raise ValueError("source primitive/counter bound exceeded")
        if any(type(q) is not int or not 0 <= q <= n for q in op.qubits):
            raise ValueError("primitive has an invalid wire")
        if op.name == "ry":
            if op.angle is None or not math.isfinite(op.angle):
                raise ValueError("RY angle must be finite")
            lines.append(f"ry({op.angle:.17g}) q[{op.qubits[0]}];")
        elif op.name == "measure":
            if op.bit is None or not 0 <= op.bit < n:
                raise ValueError("measurement requires a system output bit")
            lines.append(f"measure q[{op.qubits[0]}] -> c[{op.bit}];")
        else:
            lines.append(op.name + " " + ",".join(f"q[{q}]" for q in op.qubits) + ";")
    source = "\n".join(lines) + "\n"
    if len(source.encode("ascii")) > MAX_QASM_BYTES:
        raise ValueError("QASM source exceeds 8 MiB")
    return source


def resource_record(n: int, operations: tuple[Operation, ...], *, repetitions: int = 1) -> dict:
    _integer(n, "n", 1, MAX_SYSTEM)
    _integer(repetitions, "repetitions", 1, MAX_REPETITIONS)
    if type(operations) is not tuple or not n + 1 + n <= len(operations) <= MAX_OPERATIONS:
        raise ValueError("resource stream must be a bounded complete operation tuple")
    for op in operations:
        if type(op) is not Operation or any(q > n for q in op.qubits) or (op.bit is not None and op.bit >= n):
            raise ValueError("resource stream has an invalid operation or wire")
    if any(op.name != "reset" or op.qubits != (j,) for j, op in enumerate(operations[:n + 1])):
        raise ValueError("complete resource stream requires the explicit initialization prefix")
    if any(op.name != "measure" or op.qubits != (j,) or op.bit != j for j, op in enumerate(operations[-n:])):
        raise ValueError("complete resource stream requires every final system readout")
    if any(op.name == "measure" for op in operations[:-n]):
        raise ValueError("only terminal system readouts are supported")
    counts = {name: sum(op.name == name for op in operations) for name in sorted(PRIMITIVES)}
    return {"logical_qubits": n + 1, "output_bits": n,
            "complete_source_primitives": len(operations), "primitive_counts": counts,
            "independent_complete_preparations": repetitions,
            "projected_complete_primitives": len(operations) * repetitions,
            "repetitions_status": "evaluated_count_projection_no_shots",
            "postselection": "none; all environment outcomes are discarded",
            "included": ["system/environment initial resets", "actual filtered jump dilation",
                         "both correction halves when present", "all environment resets", "input preparation",
                         "all system Z readouts", "all full independent repetitions"],
            "excluded": ["numeric coefficient/angle error certification", "Clifford+T synthesis",
                         "T count/depth", "routing/idle/controller latency", "reset/readout faults",
                         "factories/code distance", "physical runtime/qubits/failure",
                         "classical preprocessing and averaging wall time"],
            "physical_estimate_computed": False, "synthesis_sequence_generated": False,
            "hardware_confidence_certified": False}


def tilted_ideal_contract() -> dict:
    """Independently derived exact logical bound for the fixed nonzero-G case.

    Symmetric Bloch-generator eigenvalues are -9/128,-13/128,-11/64.
    With lambda<=11/64 and g=27/2176, weak+dissipative/correction splitting
    diamond discrepancy <= [(11/4)lambda^2+8g lambda] delta^2 < delta^2/10.
    exp(-x) <= (1+x/m)^(-m) makes the displayed bound an exact Fraction.
    """
    time, delta = Fraction(80), Fraction(1, 1024)
    sweeps = int(time / delta)
    _integer(sweeps, "streamed sweeps", 1, MAX_STREAM_SWEEPS)
    exponential_upper = (1 + Fraction(9, 128) * time / 1024) ** -1024
    mixing_upper = 2 * exponential_upper
    digital_upper = time * delta / 10
    bias = mixing_upper + digital_upper
    allowance = Fraction(1, 50)
    if bias > allowance:
        raise ArithmeticError("fixed ideal tilted preparation bound exceeds its allowance")
    sampling_error, failure = Fraction(3, 100), Fraction(1, 20)
    repetitions = math.ceil(2 * math.log(2 / float(failure)) / float(sampling_error)**2)
    return {"scope": "fixed one-qubit ideal finite-filter KMS circuit, any input, one Z mean",
            "beta_definition": BETA_DEFINITION, "delta": rational_record(delta), "sweeps": sweeps,
            "continuous_time": rational_record(time),
            "bloch_contraction_rate": rational_record(Fraction(9, 128)),
            "exact_exponential_mixing_upper": rational_record(mixing_upper),
            "exact_digital_telescope_upper": rational_record(digital_upper),
            "exact_ideal_preparation_bias_upper": rational_record(bias),
            "preparation_allowance": rational_record(allowance),
            "sampling_allowance": rational_record(sampling_error),
            "absolute_mean_error_target": rational_record(allowance + sampling_error),
            "sampling_failure": rational_record(failure), "repetitions": repetitions,
            "statistical_assumption": "future independent ideal Born readouts of complete preparations",
            "shots_performed": False, "numeric_source_angles_certified": False,
            "general_H_algorithm_completed": False, "physical_confidence_certified": False,
            "ideal_preparation_bound_passed": True}


def write_streamed_preparation(path: Path, model: IsingModel | int, sweeps: int, *,
                               kind: str = "ising", delta: Fraction = Fraction(1, 4),
                               initial: str = "zero", repetitions: int = 1) -> dict:
    """Stream a complete gzip QASM without a large circuit/density allocation.

    Bounds: n<=12, sweeps<=100000, actual primitives<=1500000, source<=64MiB.
    The target file must be absent. Partial failure bytes are preserved.
    """
    import gzip
    import hashlib
    n = model.n if type(model) is IsingModel else _integer(model, "n", 1, MAX_SYSTEM)
    if kind not in {"ising", "tilted"} or (kind == "ising" and type(model) is not IsingModel) or (kind == "tilted" and type(model) is not int):
        raise ValueError("ising requires IsingModel; tilted requires bounded n")
    _integer(sweeps, "sweeps", 1, MAX_STREAM_SWEEPS)
    _integer(repetitions, "repetitions", 1, MAX_REPETITIONS)
    delta = _check_delta(delta)
    if initial not in {"zero", "one", "plus"}:
        raise ValueError("initial must be zero, one or plus")
    rounds = tuple(ising_jump_operations(model, site, delta) if kind == "ising"
                   else tilted_jump_operations(n, site, delta) for site in range(n))
    expected = 2 * n + 1 + (n if initial != "zero" else 0)
    expected += sweeps * sum(len(stream) + 2 for stream in rounds)
    if expected > MAX_STREAM_OPERATIONS or 128 + 40 * expected > MAX_STREAM_BYTES:
        raise ValueError("stream admission exceeds operation/source byte bounds")
    counts = {name: 0 for name in sorted(PRIMITIVES)}
    source_hash = hashlib.sha256()
    source_bytes = 0
    with Path(path).open("xb") as raw:
        with gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as target:
            def emit(text: str, name: str | None = None) -> None:
                nonlocal source_bytes
                data = text.encode("ascii")
                if name is not None and len(data) > 40:
                    raise ArithmeticError("primitive line exceeded its admission bound")
                source_bytes += len(data)
                if source_bytes > MAX_STREAM_BYTES:
                    raise ValueError("source exceeded byte bound")
                source_hash.update(data)
                target.write(data)
                if name is not None:
                    counts[name] += 1

            def emit_op(op: Operation) -> None:
                if op.name == "ry":
                    line = f"ry({op.angle:.17g}) q[{op.qubits[0]}];\n"
                elif op.name == "measure":
                    line = f"measure q[{op.qubits[0]}] -> c[{op.bit}];\n"
                else:
                    line = op.name + " " + ",".join(f"q[{q}]" for q in op.qubits) + ";\n"
                emit(line, op.name)

            for line in ("OPENQASM 2.0;\n", 'include "qelib1.inc";\n', f"qreg q[{n + 1}];\n", f"creg c[{n}];\n"):
                emit(line)
            for j in range(n + 1):
                emit_op(Operation("reset", (j,)))
            if initial != "zero":
                for j in range(n):
                    emit_op(Operation("x" if initial == "one" else "h", (j,)))
            for _ in range(sweeps):
                for stream in rounds:
                    emit_op(Operation("reset", (n,)))
                    for op in stream:
                        emit_op(op)
                    emit_op(Operation("reset", (n,)))
            for j in range(n):
                emit_op(Operation("measure", (j,), bit=j))
    if sum(counts.values()) != expected:
        raise ArithmeticError("streamed complete-source counter mismatch")
    container_hash = hashlib.sha256()
    with Path(path).open("rb") as source:
        for block in iter(lambda: source.read(65536), b""):
            container_hash.update(block)
    return {"logical_qubits": n + 1, "output_bits": n, "complete_source_primitives": expected,
            "primitive_counts": counts, "compressed_bytes": Path(path).stat().st_size,
            "compressed_sha256": container_hash.hexdigest(), "source_bytes": source_bytes,
            "source_sha256": source_hash.hexdigest(), "independent_complete_preparations": repetitions,
            "projected_complete_primitives": repetitions * expected,
            "repetitions_status": "evaluated_count_projection_no_shots",
            "source_stream_materialized": True, "long_stream_simulated": False,
            "postselection": "none; all environment outcomes retained",
            "included": ["all initial resets", "input gates", "filtered-jump oracle and controlled polar unitary",
                         "both correction halves", "every environment reuse/reset", "system Z readouts",
                         "all independent complete preparations"],
            "excluded": ["numeric angle error certification", "Clifford+T synthesis", "routing/idle/controller latency",
                         "reset/readout physical error", "factories/code distance", "physical qubits/runtime/failure",
                         "classical coefficient/averaging wall time"],
            "physical_estimate_computed": False, "synthesis_sequence_generated": False,
            "hardware_confidence_certified": False}


def _dense(model: IsingModel) -> None:
    if model.n > MAX_DENSE_SYSTEM:
        raise ValueError("dense/exact references stop at three systems")


def _independent_energy_units(model: IsingModel, state: int) -> int:
    z = [1 - 2 * ((state >> j) & 1) for j in range(model.n)]
    return sum(u * z[j] for j, u in enumerate(model.fields)) + sum(
        v * z[j] * z[j + 1] for j, v in enumerate(model.bonds))


def exact_gibbs(model: IsingModel) -> tuple[Fraction, ...]:
    _dense(model)
    energies = tuple(_independent_energy_units(model, x) for x in range(1 << model.n))
    minimum = min(energies)
    weights = tuple(Fraction(1, 1 << (energy - minimum)) for energy in energies)
    total = sum(weights)
    return tuple(weight / total for weight in weights)


def exact_site_transition(model: IsingModel, site: int, delta: Fraction) -> tuple[tuple[Fraction, ...], ...]:
    """Independent complete-energy enumeration, not the local RY table helper."""
    _dense(model)
    _integer(site, "site", 0, model.n - 1)
    delta = _check_delta(delta)
    d = 1 << model.n
    energies = tuple(_independent_energy_units(model, x) for x in range(d))
    result = [[Fraction(0) for _ in range(d)] for _ in range(d)]
    for x in range(d):
        y = x ^ (1 << site)
        difference = energies[y] - energies[x]
        if difference % 2:
            raise ArithmeticError("quarter-unit flip frequency must be a half-integer")
        exponent = model.frequency_bound_twice + difference // 2
        probability = delta / (model.n * (1 << exponent))
        result[y][x] = probability
        result[x][x] = 1 - probability
    return tuple(tuple(row) for row in result)


def _fraction_matmul(a: tuple, b: tuple) -> tuple:
    d = len(a)
    return tuple(tuple(sum((a[i][k] * b[k][j] for k in range(d)), Fraction(0))
                       for j in range(d)) for i in range(d))


def _fraction_power(matrix: tuple, exponent: int) -> tuple:
    d = len(matrix)
    result = tuple(tuple(Fraction(i == j) for j in range(d)) for i in range(d))
    while exponent:
        if exponent & 1:
            result = _fraction_matmul(result, matrix)
        exponent >>= 1
        if exponent:
            matrix = _fraction_matmul(matrix, matrix)
    return result


def exact_sweep_transition(model: IsingModel, delta: Fraction = Fraction(1, 4)) -> tuple:
    _dense(model)
    d = 1 << model.n
    matrix = tuple(tuple(Fraction(i == j) for j in range(d)) for i in range(d))
    for site in range(model.n):
        matrix = _fraction_matmul(exact_site_transition(model, site, delta), matrix)
    return matrix


def exact_population_contract(model: IsingModel, *, delta: Fraction = Fraction(1, 4),
                              preparation_error: Fraction = Fraction(1, 50),
                              sampling_error: Fraction = Fraction(3, 100),
                              sampling_failure: Fraction = Fraction(1, 20),
                              block_sweeps: int = 8) -> dict:
    """Exact ideal diagonal-input mixing bound plus projected independent readouts."""
    _dense(model)
    delta = _check_delta(delta)
    preparation_error = _fraction(preparation_error, "preparation error", Fraction(0), Fraction(1))
    sampling_error = _fraction(sampling_error, "sampling error", Fraction(0), Fraction(1))
    sampling_failure = _fraction(sampling_failure, "sampling failure", Fraction(0), Fraction(1, 2))
    _integer(block_sweeps, "contraction block sweeps", 1, 16)
    matrix = _fraction_power(exact_sweep_transition(model, delta), block_sweeps)
    d = len(matrix)
    overlap = min(sum((min(matrix[z][x], matrix[z][y]) for z in range(d)), Fraction(0))
                  for x in range(d) for y in range(d))
    theta = 1 - overlap
    if theta >= 1:
        raise ValueError("exact contraction is not strict")
    low, high = 0, 1
    maximum_blocks = MAX_SWEEPS // block_sweeps
    while 2 * theta**high > preparation_error and high < maximum_blocks:
        high = min(maximum_blocks, 2 * high)
    if 2 * theta**high > preparation_error:
        raise ValueError("mixing contract exceeds the sweep bound")
    while low + 1 < high:
        middle = (low + high) // 2
        if 2 * theta**middle <= preparation_error:
            high = middle
        else:
            low = middle
    repetitions = math.ceil(2 * math.log(2 / float(sampling_failure)) / float(sampling_error)**2)
    _integer(repetitions, "repetitions", 1, MAX_REPETITIONS)
    return {"scope": "ideal exact-rate diagonal/basis input, one Z or mean-Z output",
            "beta_definition": BETA_DEFINITION, "sweeps": high * block_sweeps,
            "contraction_block_sweeps": block_sweeps, "contraction_blocks": high,
            "exact_dobrushin_theta": rational_record(theta),
            "exact_ideal_preparation_bias_upper": rational_record(2 * theta**high),
            "preparation_allowance": rational_record(preparation_error),
            "sampling_allowance": rational_record(sampling_error),
            "absolute_mean_error_target": rational_record(preparation_error + sampling_error),
            "sampling_failure": rational_record(sampling_failure), "repetitions": repetitions,
            "statistical_assumption": "future independent ideal Born readouts of complete preparations",
            "shots_performed": False, "arbitrary_coherent_input_mixing_proved": False,
            "numeric_source_angles_certified": False, "physical_confidence_certified": False,
            "ideal_population_bound_passed": True}


def _circuit(n: int, operations: tuple[Operation, ...]):
    from qiskit import QuantumCircuit
    circuit = QuantumCircuit(n + 1, n)
    for op in operations:
        if op.name == "ry":
            circuit.ry(op.angle, op.qubits[0])
        elif op.name == "measure":
            circuit.measure(op.qubits[0], op.bit)
        elif op.name == "cx":
            circuit.cx(*op.qubits)
        else:
            getattr(circuit, op.name)(op.qubits[0])
    return circuit


def _channel(kraus):
    import numpy as np
    return sum((np.kron(k.conj(), k) for k in kraus))


def _operator_kraus(n: int, operations: tuple[Operation, ...]):
    _integer(n, "dense system width", 1, MAX_DENSE_SYSTEM)
    from qiskit.quantum_info import Operator
    unitary = Operator(_circuit(n, operations)).data
    d = 1 << n
    return (unitary[:d, :d], unitary[d:, :d])


def independent_ising_kraus(model: IsingModel, site: int, delta: Fraction):
    import numpy as np
    transition = exact_site_transition(model, site, delta)
    d = len(transition)
    k0, k1 = np.zeros((d, d), complex), np.zeros((d, d), complex)
    for x in range(d):
        y = x ^ (1 << site)
        probability = float(transition[y][x])
        k0[x, x] = math.sqrt(1 - probability)
        k1[y, x] = math.sqrt(probability)
    return (k0, k1)


def check_ising(model: IsingModel, sweeps: int, delta: Fraction = Fraction(1, 4)) -> dict:
    import numpy as np
    from qiskit.quantum_info import DensityMatrix
    _dense(model)
    _integer(sweeps, "sweeps", 1, MAX_SWEEPS)
    sigma = np.diag([float(p) for p in exact_gibbs(model)]).astype(complex)
    root = np.diag(np.sqrt(np.diag(sigma).real))
    metric = np.kron(root, root)
    d = 1 << model.n
    actual_sweep = np.eye(d * d, dtype=complex)
    reference_sweep = np.eye(d * d, dtype=complex)
    channel_error = kraus_error = kms_error = completeness = 0.0
    for site in range(model.n):
        actual = _operator_kraus(model.n, ising_jump_operations(model, site, delta))
        reference = independent_ising_kraus(model, site, delta)
        s, r = _channel(actual), _channel(reference)
        kraus_error = max(kraus_error, *(float(np.max(np.abs(a - b))) for a, b in zip(actual, reference)))
        channel_error = max(channel_error, float(np.max(np.abs(s - r))))
        kms_error = max(kms_error, float(np.max(np.abs(metric @ s.conj().T - s @ metric))))
        completeness = max(completeness, float(np.max(np.abs(sum(k.conj().T @ k for k in actual) - np.eye(d)))))
        actual_sweep, reference_sweep = s @ actual_sweep, r @ reference_sweep
    initial = np.zeros((d, d), complex)
    initial[0, 0] = 1
    endpoint = (np.linalg.matrix_power(actual_sweep, sweeps) @ initial.reshape(-1, order="F")).reshape((d, d), order="F")
    reference_endpoint = (np.linalg.matrix_power(reference_sweep, sweeps) @ initial.reshape(-1, order="F")).reshape((d, d), order="F")
    stationarity = (actual_sweep @ sigma.reshape(-1, order="F")).reshape((d, d), order="F")
    tiny_operations = preparation_operations(model, 2, delta=delta)
    tiny_circuit = _circuit(model.n, tiny_operations).remove_final_measurements(inplace=False)
    joint = DensityMatrix.from_label("1" * (model.n + 1)).evolve(tiny_circuit).data
    tiny_reference = (np.linalg.matrix_power(reference_sweep, 2) @ initial.reshape(-1, order="F")).reshape((d, d), order="F")
    zero = np.diag([1, 0])
    reset_error = float(np.max(np.abs(joint - np.kron(zero, tiny_reference))))
    z = np.array([sum(1 - 2 * ((x >> j) & 1) for j in range(model.n)) / model.n for x in range(d)])
    result = {"n_system": model.n, "sweeps": sweeps, "kraus_entry_error": kraus_error,
              "channel_entry_error": channel_error, "kms_inner_product_error_each_site": kms_error,
              "kraus_completeness_error": completeness,
              "sweep_Gibbs_stationarity_entry_error": float(np.max(np.abs(stationarity - sigma))),
              "two_sweep_actual_reset_joint_entry_error": reset_error,
              "powered_endpoint_entry_error": float(np.max(np.abs(endpoint - reference_endpoint))),
              "numeric_endpoint_unhalved_trace_error_to_Gibbs": float(np.linalg.norm(endpoint - sigma, ord="nuc")),
              "numeric_mean_Z": float(np.dot(z, np.diag(endpoint).real)),
              "Gibbs_mean_Z": float(np.dot(z, np.diag(sigma).real)),
              "source_long_stream_evolved": False, "two_sweep_reset_stream_evolved": True,
              "all_environment_outcomes_retained": True, "shots_performed": False,
              "numeric_error_guard": 1e-10, "numeric_checks_certify_angles_or_physics": False}
    errors = [result[key] for key in ("kraus_entry_error", "channel_entry_error", "kms_inner_product_error_each_site",
              "kraus_completeness_error", "sweep_Gibbs_stationarity_entry_error",
              "two_sweep_actual_reset_joint_entry_error", "powered_endpoint_entry_error")]
    if max(errors) > 1e-10:
        raise ArithmeticError("finite-jump Ising independent numeric check failed")
    return result


def independent_tilted_kraus(delta: Fraction, n_normalization: int = 1):
    """Independent projector-filter and principal-square-root construction."""
    import numpy as np
    from scipy.linalg import expm
    _check_delta(delta)
    _integer(n_normalization, "n normalization", 1, MAX_SYSTEM)
    identity = np.eye(2, dtype=complex)
    x = np.array([[0, 1], [1, 0]], complex)
    z = np.diag([1, -1]).astype(complex)
    h, a = (3 * z + 4 * x) / 5, z / 2
    plus, minus = (identity + h) / 2, (identity - h) / 2
    jump = (plus @ a @ plus + minus @ a @ minus) / 4
    jump += (plus @ a @ minus) / 16 + minus @ a @ plus
    decay = jump.conj().T @ jump
    correction = 1j * (15 / 34) * (plus @ decay @ minus - minus @ decay @ plus)
    effective = float(delta / n_normalization)
    values, vectors = np.linalg.eigh(identity - effective * decay)
    if min(values) < 0:
        raise ValueError("weak-step domain failure")
    no_jump = vectors @ np.diag(np.sqrt(values)) @ vectors.conj().T
    half = expm(-1j * effective * correction / 2)
    kraus = (half @ no_jump @ half, half @ (math.sqrt(effective) * jump) @ half)
    beta_tanh = Fraction(255, 257)
    sigma = (identity - float(beta_tanh) * h) / 2
    generator = np.kron(jump.conj(), jump) - (np.kron(identity, decay) + np.kron(decay.T, identity)) / 2
    generator += -1j * (np.kron(identity, correction) - np.kron(correction.T, identity))
    return {"kraus": kraus, "jump": jump, "G": correction, "Gibbs": sigma,
            "generator": generator / n_normalization}


def check_tilted(sweeps: int = 2048, delta: Fraction = Fraction(1, 16)) -> dict:
    import numpy as np
    from qiskit.quantum_info import DensityMatrix
    from scipy.linalg import expm
    _integer(sweeps, "sweeps", 1, MAX_STREAM_SWEEPS)
    _check_delta(delta)
    actual = _operator_kraus(1, tilted_jump_operations(1, 0, delta))
    reference = independent_tilted_kraus(delta)
    s, r = _channel(actual), _channel(reference["kraus"])
    initial = np.full((2, 2), 0.5, complex)
    endpoint = (np.linalg.matrix_power(s, sweeps) @ initial.reshape(-1, order="F")).reshape((2, 2), order="F")
    exact = (np.linalg.matrix_power(r, sweeps) @ initial.reshape(-1, order="F")).reshape((2, 2), order="F")
    semigroup = (expm(float(delta) * sweeps * reference["generator"]) @ initial.reshape(-1, order="F")).reshape((2, 2), order="F")
    tiny = _circuit(1, preparation_operations(1, 2, kind="tilted", delta=delta, initial="plus")).remove_final_measurements(inplace=False)
    joint = DensityMatrix.from_label("11").evolve(tiny).data
    tiny_reference = (np.linalg.matrix_power(r, 2) @ initial.reshape(-1, order="F")).reshape((2, 2), order="F")
    result = {"n_system": 1, "sweeps": sweeps, "delta": rational_record(delta),
              "nonzero_G_Y_coefficient": rational_record(-G_COEFFICIENT),
              "kraus_entry_error": max(float(np.max(np.abs(a - b))) for a, b in zip(actual, reference["kraus"])),
              "channel_entry_error": float(np.max(np.abs(s - r))),
              "kraus_completeness_error": float(np.max(np.abs(sum(k.conj().T @ k for k in actual) - np.eye(2)))),
              "continuous_generator_Gibbs_entry_residual": float(np.max(np.abs(reference["generator"] @ reference["Gibbs"].reshape(-1, order="F")))),
              "finite_step_Gibbs_entry_residual": float(np.max(np.abs(r @ reference["Gibbs"].reshape(-1, order="F") - reference["Gibbs"].reshape(-1, order="F")))),
              "two_sweep_actual_reset_joint_entry_error": float(np.max(np.abs(joint - np.kron(np.diag([1, 0]), tiny_reference)))),
              "powered_endpoint_entry_error": float(np.max(np.abs(endpoint - exact))),
              "numeric_endpoint_unhalved_trace_error_to_Gibbs": float(np.linalg.norm(endpoint - reference["Gibbs"], ord="nuc")),
              "numeric_semigroup_unhalved_trace_error_to_Gibbs": float(np.linalg.norm(semigroup - reference["Gibbs"], ord="nuc")),
              "numeric_digital_vs_semigroup_unhalved_trace_error": float(np.linalg.norm(endpoint - semigroup, ord="nuc")),
              "numeric_mean_Z": float((endpoint[0, 0] - endpoint[1, 1]).real),
              "Gibbs_mean_Z": float(-Fraction(153, 257)),
              "long_source_stream_evolved": False, "two_sweep_reset_stream_evolved": True,
              "sweep_is_exact_Gibbs_preserving": False, "all_environment_outcomes_retained": True,
              "numeric_angles_or_Gibbs_bound_certified": False, "general_H_algorithm_completed": False,
              "physical_resources_computed": False, "shots_performed": False,
              "numeric_error_guard": 1e-10}
    errors = [result[key] for key in ("kraus_entry_error", "channel_entry_error", "kraus_completeness_error",
              "two_sweep_actual_reset_joint_entry_error", "powered_endpoint_entry_error")]
    if max(errors) > 1e-10 or result["continuous_generator_Gibbs_entry_residual"] > 1e-10:
        raise ArithmeticError("fixed nonzero-G KMS independent numeric check failed")
    return result
