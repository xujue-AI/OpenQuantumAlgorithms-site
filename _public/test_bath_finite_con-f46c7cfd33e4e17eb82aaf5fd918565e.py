from fractions import Fraction
import math

import numpy as np
import pytest
from scipy.linalg import expm
from qiskit import QuantumCircuit, qasm2
from qiskit.quantum_info import DensityMatrix, Operator

from openquantum.simulation.bath_finite_contract import (
    append_collision, bath_law, build_preparation, collision_circuit,
    exact_resource_counts, exp_interval, observable_budget, sample_schedule,
)


@pytest.mark.parametrize("beta", ["0", "0.5", "1", "2", "8"])
def test_exact_rational_positive_taylor_encloses_independent_decimal(beta):
    from decimal import Decimal, localcontext
    lower, upper = exp_interval(beta)
    with localcontext() as ctx:
        ctx.prec = 100
        reference = Decimal(beta).exp()
        assert Decimal(lower.numerator) / Decimal(lower.denominator) <= reference
        assert reference <= Decimal(upper.numerator) / Decimal(upper.denominator)
    law = bath_law(beta, 20)
    assert law.probability <= law.probability_lower <= law.probability_upper
    assert law.z_bias_upper < Fraction(1, 100000)


def test_complete_full_xx_unitary_and_exported_global_phase():
    x = np.array([[0, 1], [1, 0]], complex)
    z = np.diag([1, -1])
    h = np.kron(np.eye(2), z) / 2 - np.kron(z, np.eye(2)) / 2 + np.kron(x, x) / math.sqrt(3)
    expected = expm(-1j * math.pi * math.sqrt(3) / 2 * h)
    circuit = collision_circuit()
    assert len(circuit.data) == 14
    assert circuit.global_phase == 0
    np.testing.assert_allclose(Operator(circuit).data, expected, atol=1e-14, rtol=0)
    replay = qasm2.loads(qasm2.dumps(circuit))
    np.testing.assert_allclose(Operator(replay).data, expected, atol=1e-14, rtol=0)
    assert set(circuit.count_ops()) == {"x", "z", "h", "s", "cx"}


@pytest.mark.parametrize("beta", ["0", "1", "8"])
def test_all_matrix_units_replaced_including_coherences(beta):
    u = Operator(collision_circuit()).data
    q = float(bath_law(beta).probability)
    operators = []
    for incoming, weight in enumerate([1 - q, q]):
        for outgoing in range(2):
            operators.append(math.sqrt(weight) * u[np.ix_([2 * outgoing, 2 * outgoing + 1],
                                                         [2 * incoming, 2 * incoming + 1])])
    np.testing.assert_allclose(sum(k.conj().T @ k for k in operators), np.eye(2), atol=1e-14)
    for a in range(2):
        for b in range(2):
            matrix_unit = np.zeros((2, 2), complex)
            matrix_unit[a, b] = 1
            actual = sum(k @ matrix_unit @ k.conj().T for k in operators)
            expected = np.diag([q, 1 - q]) if a == b else np.zeros((2, 2))
            np.testing.assert_allclose(actual, expected, atol=1e-14, rtol=0)


@pytest.mark.parametrize("n", [1, 2, 3])
def test_full_reset_preparation_and_joint_final_bath_zero(n):
    choices = tuple(j % 2 for j in range(n))
    measured = build_preparation(n, choices)
    unmeasured = build_preparation(n, choices, measure=False)
    initial = np.zeros(1 << (n + 1))
    initial[-1] = 1
    actual = DensityMatrix(initial).evolve(unmeasured).data
    expected = np.zeros_like(actual)
    index = sum((1 - bit) << j for j, bit in enumerate(choices))
    expected[index, index] = 1
    np.testing.assert_allclose(actual, expected, atol=1e-14, rtol=0)
    counts = exact_resource_counts(n, choices)
    assert len(measured.data) == counts["total"]
    assert len(unmeasured.data) == counts["total"] - n
    for gate in ("x", "z", "h", "s", "cx", "reset", "measure"):
        assert measured.count_ops().get(gate, 0) == counts[gate]
    measurements = [item for item in measured.data if item.operation.name == "measure"]
    assert [measured.find_bit(item.qubits[0]).index for item in measurements] == list(range(n))
    assert [measured.find_bit(item.clbits[0]).index for item in measurements] == list(range(n))


def test_complete_observable_contract_and_fresh_population_work():
    law = bath_law("1", 20)
    budget = observable_budget(law, n_systems=3)
    assert budget["failure_upper"] <= Fraction("0.05")
    assert budget["total_z_error_upper"] <= Fraction("0.05")
    n = budget["preparations"]
    assert budget["source_instructions_lower"] == n * 52
    assert budget["source_instructions_upper"] == n * 55
    assert budget["uniform_integer_draws"] == 3 * n
    assert budget["readouts"] == 3 * n
    assert budget["resets"] == 7 * n
    assert budget["synthesis_bias"] == 0
    assert budget["sampling_executed"] is False
    with pytest.raises(ValueError, match="allocation"):
        observable_budget(bath_law("1", 1))
    with pytest.raises(ValueError):
        observable_budget(law, sampling_error="0.000001")


def test_scalable_source_domain_and_invalid_inputs():
    law = bath_law("1")
    choices = sample_schedule(64, law, 20261118)
    circuit = build_preparation(64, choices)
    assert circuit.num_qubits == 65
    assert len(circuit.data) == exact_resource_counts(64, choices)["total"]
    assert choices == sample_schedule(64, law, 20261118)
    assert sample_schedule(3, bath_law("1", ground=True), 4) == (0, 0, 0)
    assert observable_budget(bath_law("1", ground=True))["uniform_integer_draws"] == 0
    for beta in (-1, "9", 1.0, True):
        with pytest.raises(ValueError):
            bath_law(beta)
    for n in (True, 0, 65):
        with pytest.raises(ValueError):
            build_preparation(n, ())
    for choices in ((True,), (2,), (), (0, 0)):
        with pytest.raises(ValueError):
            build_preparation(1, choices)
    with pytest.raises(ValueError):
        append_collision(QuantumCircuit(2), 0, 0)
    with pytest.raises(ValueError):
        exp_interval("1", 100)


@pytest.mark.parametrize("builder", [build_preparation, exact_resource_counts])
def test_oversized_iterables_are_not_materialized_before_admission(builder):
    visits = []
    def endless():
        while True:
            visits.append(0)
            yield 0
    with pytest.raises(ValueError):
        builder(1, endless())
    assert len(visits) == 2


def test_sampling_integer_correction_retains_preparation_cap(monkeypatch):
    import openquantum.simulation.bath_finite_contract as source
    law = bath_law("1")
    monkeypatch.setattr(source.math, "ceil", lambda _: 1_000_000)
    with pytest.raises(ValueError, match="1,000,000"):
        observable_budget(law, sampling_error="0.001")
