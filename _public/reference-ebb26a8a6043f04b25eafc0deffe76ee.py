# SPDX-License-Identifier: MIT
"""Independent bounded matrix references and actual emitted-source checks.

No dense matrix is used to build a quantum gate. Every allocating reference
entry checks its own bound rather than relying on one currently-small caller.
"""
from __future__ import annotations

from fractions import Fraction
import math

import numpy as np
from qiskit.quantum_info import DensityMatrix, Statevector, partial_trace
from scipy.linalg import expm

from .core import (Config, selected_steps, integer, bounded_integers, build_complete, build_segment,
                   error_contract, source_preflight)

MAX_REFERENCE_SYSTEM = 3
MAX_REFERENCE_TOTAL = 8
MAX_REFERENCE_WORK = 200_000_000
MAX_REFERENCE_MATRIX_ELEMENTS = 65_536


def _data_size(n):
    n = integer(n, "reference data qubits", 1, MAX_REFERENCE_SYSTEM)
    return 1 << n


def _selector_size(weights):
    size = len(weights)
    if not 2 <= size <= 16 or size & (size-1):
        raise ValueError("Bounded power-of-two coefficient table required")
    return size


def independent_coefficients(steps):
    """Rational Gaussian elimination of the moment system, not the product formula."""
    steps = bounded_integers(steps, "reference step", 1, 4096, 12)
    m = len(steps)
    if len(set(steps)) != m:
        raise ValueError("Distinct reference integer steps required")
    A = [[Fraction(1) if row == 0 else Fraction(1, k**(2*row))
          for k in steps] + [Fraction(int(row == 0))] for row in range(m)]
    for col in range(m):
        pivot = next(row for row in range(col, m) if A[row][col])
        A[col], A[pivot] = A[pivot], A[col]
        divisor = A[col][col]
        A[col] = [entry/divisor for entry in A[col]]
        for row in range(m):
            if row != col:
                factor = A[row][col]
                A[row] = [a-factor*b for a, b in zip(A[row], A[col])]
    return tuple(A[row][-1] for row in range(m))


def input_state(config):
    n, *_ = config.checked()
    size = _data_size(n)
    result = np.zeros(size, complex)
    if config.input_kind == "zero":
        result[0] = 1
    else:
        result[0], result[1] = 1/math.sqrt(2), 1j/math.sqrt(2)
    return result


def pauli_matrix(n, letters):
    size = _data_size(n)
    matrices = {"I": np.eye(2), "X": np.array([[0, 1], [1, 0]]),
                "Y": np.array([[0, -1j], [1j, 0]]), "Z": np.diag([1, -1])}
    if not 1 <= len(letters) <= n:
        raise ValueError("Bounded nonempty Pauli support required")
    pattern = dict(letters)
    if len(pattern) != len(letters) or any(not 0 <= q < n or p not in "XYZ" for q, p in letters):
        raise ValueError("Bounded literal Pauli letters required")
    result = np.array([[1]], complex)
    for wire in range(n-1, -1, -1):
        result = np.kron(result, matrices[pattern.get(wire, "I")])
    if result.shape != (size, size):
        raise AssertionError("Independent Pauli dimension mismatch")
    return result


def independent_hamiltonian_terms(config):
    n, _, _, _, J, h, g = config.checked()
    _data_size(n)
    answer = []
    for wire in range(n-1):
        if J:
            answer.append((J, pauli_matrix(n, ((wire, "Z"), (wire+1, "Z")))))
    for wire in range(n):
        if h:
            answer.append((h, pauli_matrix(n, ((wire, "X"),))))
    for wire in range(n):
        if g:
            answer.append((g, pauli_matrix(n, ((wire, "Z"),))))
    return tuple(answer)


def strang_matrix(config, step_count):
    n, _, r, time, *_ = config.checked()
    size = _data_size(n)
    step_count = integer(step_count, "reference Strang steps", 1, 4096)
    generators = independent_hamiltonian_terms(config)
    one = np.eye(size, dtype=complex)
    for layer in (generators, reversed(generators)):
        for coefficient, pauli in layer:
            theta = float(coefficient*time/(r*step_count*2))
            # Pauli exponential computed from P^2=I, independent of Qiskit.
            gate = math.cos(theta)*np.eye(size)-1j*math.sin(theta)*pauli
            one = gate @ one
    return np.linalg.matrix_power(one, step_count)


def prepare_matrix(weights):
    """Full independent real tree completion, bounded to at most four indices."""
    size = _selector_size(weights)
    if any(not isinstance(w, (Fraction, int)) or w < 0 for w in weights) or sum(weights) != 1:
        raise ValueError("Exact nonnegative normalized preparation weights required")
    q = (size-1).bit_length()
    result = np.eye(size, dtype=complex)
    for depth in range(q):
        target = q-1-depth
        for prefix in range(1 << depth):
            block = 1 << (q-depth)
            start = prefix*block
            left, right = sum(weights[start:start+block//2]), sum(weights[start+block//2:start+block])
            total = left+right
            if not total or not right:
                continue
            cosine, sine = math.sqrt(float(left/total)), math.sqrt(float(right/total))
            gate = np.eye(size, dtype=complex)
            for low_bits in range(1 << target):
                zero = (prefix << (target+1))+low_bits
                one = zero+(1 << target)
                gate[zero, zero], gate[one, one] = cosine, cosine
                gate[zero, one], gate[one, zero] = -sine, sine
            result = gate @ result
    return result


def reference_matrices(config):
    n, m, r, time, *_ = config.checked()
    size = _data_size(n)
    steps, _ = selected_steps(config)
    values = independent_coefficients(steps)
    alpha = sum(map(abs, values))
    if alpha > 2:
        raise ValueError("Reference refuses one-round normalization-two OAA")
    pad = (2-alpha)/2
    signed = values+((pad, -pad) if pad else ())
    branch_steps = steps+((0, 0) if pad else ())
    q = max(1, (len(signed)-1).bit_length())
    index_size = 1 << q
    if (size*index_size)**2 > MAX_REFERENCE_MATRIX_ELEMENTS:
        raise ValueError("Independent operator reference allocation exceeds the matrix cap")
    weights = tuple(abs(a)/2 for a in signed)+(Fraction(),)*(index_size-len(signed))
    branches = [strang_matrix(config, k) for k in steps]
    SELECT = np.zeros((size*index_size, size*index_size), complex)
    for label in range(index_size):
        unitary = branches[label] if label < len(steps) else np.eye(size)
        sign = -1 if label < len(signed) and signed[label] < 0 else 1
        SELECT[label*size:(label+1)*size, label*size:(label+1)*size] = sign*unitary
    P = np.kron(prepare_matrix(weights), np.eye(size))
    B = P.conj().T @ SELECT @ P
    R = np.eye(size*index_size, dtype=complex)
    R[:size, :size] *= -1
    G = -B @ R @ B.conj().T @ R @ B
    M = sum((float(a)*unitary for a, unitary in zip(values, branches)), np.zeros((size, size), complex))
    H = sum((float(c)*pauli for c, pauli in independent_hamiltonian_terms(config)),
            np.zeros((size, size), complex))
    U = expm(-1j*float(time)*H)
    return {"B": B, "G": G, "M": M, "U": U, "branches": branches,
            "coefficients": values, "steps": steps, "selector_qubits": q,
            "weights": weights, "alpha": alpha}


def clean_operator(circuit, n, selector_qubits):
    n = integer(n, "reference n", 1, MAX_REFERENCE_SYSTEM)
    q = integer(selector_qubits, "reference indices", 1, 4)
    total = integer(circuit.num_qubits, "reference total wires", n+q, MAX_REFERENCE_TOTAL)
    columns = 1 << (n+q)
    rows = 1 << total
    if columns*rows > MAX_REFERENCE_MATRIX_ELEMENTS or columns*rows*len(circuit.data) > MAX_REFERENCE_WORK:
        raise ValueError("Complete clean-domain source replay exceeds the preallocation work cap")
    if set(circuit.count_ops()) - {"h", "x", "z", "s", "sdg", "t", "tdg", "ry", "rz", "cx"}:
        raise ValueError("Only literal unitary source primitives are admitted")
    result = np.zeros((rows, columns), complex)
    for column in range(columns):
        initial = np.zeros(rows, complex)
        initial[column] = 1
        result[:, column] = Statevector(initial).evolve(circuit).data
    return result


def kraus_from_clean_operator(operator, n):
    size = _data_size(n)
    if operator.ndim != 2 or operator.shape[0] > 256 or operator.shape[1] > 128:
        raise ValueError("Bounded clean-domain matrix required")
    if operator.shape[0] % size:
        raise ValueError("Whole ancillary outcomes required")
    return tuple(operator[a*size:(a+1)*size, :size].copy()
                 for a in range(operator.shape[0]//size))


def superoperator(kraus):
    if not 1 <= len(kraus) <= 128:
        raise ValueError("Bounded complete Kraus list required")
    size = kraus[0].shape[0]
    if not 2 <= size <= 8 or any(k.shape != (size, size) for k in kraus):
        raise ValueError("Bounded square data operators required")
    return sum((np.kron(k.conj(), k) for k in kraus), np.zeros((size*size, size*size), complex))


def density_from_superoperator(channel, state):
    size = len(state)
    if not 2 <= size <= 8 or channel.shape != (size*size, size*size):
        raise ValueError("Bounded data state and superoperator required")
    density = np.outer(state, state.conj())
    return (channel @ density.reshape(-1, order="F")).reshape(size, size, order="F")


def direct_reset_density(circuit, n):
    _data_size(n)
    total = integer(circuit.num_qubits, "reset-reference wires", n, MAX_REFERENCE_TOTAL)
    if 4**total*len(circuit.data) > MAX_REFERENCE_WORK:
        raise ValueError("Complete reset replay exceeds the preallocation work cap")
    unmeasured = circuit.remove_final_measurements(inplace=False)
    if any(item.operation.name == "measure" for item in unmeasured.data):
        raise ValueError("Only terminal readouts are removed for the state check")
    result = DensityMatrix.from_instruction(unmeasured)
    if total > n:
        result = partial_trace(result, list(range(n, total)))
    return np.array(result.data, complex)


def trace_distance(a, b):
    if a.shape != b.shape or a.ndim != 2 or a.shape[0] > 8:
        raise ValueError("Bounded matched data matrices required")
    delta = (a-b+(a-b).conj().T)/2
    return float(sum(abs(np.linalg.eigvalsh(delta)))/2)


def simulation_admission(config, include_reset_replay=False):
    n, *_ = config.checked()
    _data_size(n)
    plan = source_preflight(config)
    q = plan["selector_qubits"]
    total = integer(plan["logical_qubits"], "source replay wires", n+q, MAX_REFERENCE_TOTAL)
    rows, columns = 1 << total, 1 << (n+q)
    G_actions = 3*plan["B_primitive_actions"]+2*plan["reflector_primitive_actions"]+4
    work = G_actions*rows*columns
    if rows*columns > MAX_REFERENCE_MATRIX_ELEMENTS or work > MAX_REFERENCE_WORK:
        raise ValueError("Case source replay exceeds the preallocation matrix/work caps")
    if include_reset_replay and 4**total*plan["complete_primitive_actions"] > MAX_REFERENCE_WORK:
        raise ValueError("Case complete reset replay exceeds its preallocation work cap")
    return {"source_replay_reserved": work, "logical_clean_columns": columns,
            "source_operator_rows": rows, "complete_source_actions": plan["complete_primitive_actions"]}


def check_case(config, include_reset_replay=False):
    admission = simulation_admission(config, include_reset_replay)
    data = reference_matrices(config)
    n, _, r, *_ = config.checked()
    q = data["selector_qubits"]
    B_source, G_source = build_segment(config), build_segment(config, amplified=True)
    actual_B, actual_G = clean_operator(B_source, n, q), clean_operator(G_source, n, q)
    expected_B, expected_G = np.zeros_like(actual_B), np.zeros_like(actual_G)
    logical = data["B"].shape[0]
    expected_B[:logical, :] = data["B"]
    expected_G[:logical, :] = data["G"]
    residual_B = float(np.max(abs(actual_B-expected_B)))
    residual_G = float(np.max(abs(actual_G-expected_G)))
    if max(residual_B, residual_G) > 5e-10:
        raise AssertionError("Complete clean-domain source/reference agreement failed")
    kraus = kraus_from_clean_operator(actual_G, n)
    completeness = sum((k.conj().T @ k for k in kraus), np.zeros_like(data["U"]))
    complete_channel = np.linalg.matrix_power(superoperator(kraus), r)
    expected_kraus = kraus_from_clean_operator(data["G"], n)
    expected_channel = np.linalg.matrix_power(superoperator(expected_kraus), r)
    state = input_state(config)
    observed = density_from_superoperator(complete_channel, state)
    intended_state = data["U"] @ state
    intended = np.outer(intended_state, intended_state.conj())
    Z = pauli_matrix(n, ((0, "Z"),))
    M_error = float(np.linalg.norm(data["M"]-expm(
        -1j*float(Fraction(config.time)/r)*sum(
            (float(c)*p for c, p in independent_hamiltonian_terms(config)),
            np.zeros_like(data["M"]))), 2))
    good = actual_G[:len(state), :len(state)]
    source_good_formula = 1.5*data["M"]-.5*data["M"] @ data["M"].conj().T @ data["M"]
    record = {
        "B_complete_clean_domain_residual": residual_B,
        "G_complete_clean_domain_residual": residual_G,
        "all_Kraus_outcome_count": len(kraus),
        "Kraus_completeness_residual": float(np.max(abs(completeness-np.eye(len(state))))),
        "complete_channel_reference_residual": float(np.max(abs(complete_channel-expected_channel))),
        "good_block_formula_residual": float(np.max(abs(good-source_good_formula))),
        "local_M_operator_error": M_error,
        "prepared_state_trace_distance": trace_distance(observed, intended),
        "prepared_Z_error": float(abs(np.trace(Z @ (observed-intended)))),
        "ideal_error_contract": error_contract(config, "channel"),
        "simulation_executed": True, "source_work_reserved": admission["source_replay_reserved"],
        "direct_reset_replay_executed": include_reset_replay,
    }
    if include_reset_replay:
        reset = direct_reset_density(build_complete(config), n)
        record["direct_reset_density_residual"] = float(np.max(abs(reset-observed)))
        if record["direct_reset_density_residual"] > 5e-10:
            raise AssertionError("Complete reset source does not match all-outcome Kraus composition")
    classical = sum((float(a)*np.kron(U.conj(), U) for a, U in
                     zip(data["coefficients"], data["branches"])),
                    np.zeros_like(complete_channel))
    classical = np.linalg.matrix_power(classical, r)
    signed_density = density_from_superoperator(classical, state)
    record["signed_classical_Z_error"] = float(abs(np.trace(Z @ (signed_density-intended))))
    record["signed_density_not_a_prepared_quantum_state"] = True
    record["classical_error_contract"] = error_contract(config, "classical")
    arrays = {"B_source": actual_B, "G_source": actual_G, "B_reference": expected_B,
              "G_reference": expected_G, "all_Kraus": np.array(kraus),
              "complete_channel": complete_channel, "expected_channel": expected_channel,
              "output_density": observed, "target_density": intended,
              "signed_classical_density": signed_density}
    return record, arrays
