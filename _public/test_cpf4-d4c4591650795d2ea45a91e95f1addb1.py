import math
from fractions import Fraction as F
import numpy as np
import pytest
from qiskit import QuantumCircuit, qasm2
from qiskit.quantum_info import Operator, DensityMatrix
from scipy.linalg import expm
import cpf4 as m


def test_primary_coefficient_and_exact_free_words():
    record=m.exact_series_certificate()
    assert record['suzuki_agrees_through_degree']==4
    assert record['corrector_agrees_through_degree']==5
    assert record['one_B_degree5_cancelled_by_C4']
    assert abs(m.floating(m.P)-1/(4-4**(1/3)))<1e-15
    assert m.interval(m.C)[1]<0


def test_processed_formula_cancels_every_linear_B_fifth_order_word():
    g=m.word_series(m.corrector_word(),5)
    source=m.multiply_series(g,m.multiply_series(m.word_series(m.suzuki_word(),5),
                                               m.word_series(m.inverse_word(m.corrector_word()),5),5),5)
    for word,value in source.items():
        if len(word)==5 and word.count('B')<=1:
            assert value==m.Cubic.of(F(1,120))
    assert any(value!=m.Cubic.of(F(1,120))for word,value in source.items()
               if len(word)==5 and word.count('B')>=2)


@pytest.mark.parametrize('label',['Z','X','Y','ZZ','YX','YZX'])
def test_literal_pauli_rotations_on_every_complex_column(label):
    n=len(label);theta=0.217
    circuit=QuantumCircuit(n);m.append_pauli(circuit,label,theta)
    expected=math.cos(theta/2)*np.eye(2**n)-1j*math.sin(theta/2)*m.independent_pauli(label)
    assert np.max(np.abs(Operator(circuit).data-expected))<2e-15
    assert len(circuit.data)==m.pauli_cost(label)


@pytest.mark.parametrize('n,alpha,r',[(2,'1/5',1),(2,'1/5',4),(3,'1/5',2),(3,'1/20',4)])
def test_complete_interacting_circuit_reference_and_output(n,alpha,r):
    model=m.chain(n,alpha)
    assert model.as_dict()['cross_partition_anticommuting_support']
    record=m.check_case(model,repetitions=r)
    assert record['independent_partition_commutator_norm']>0
    assert record['circuit_word_residual']<2e-11
    assert record['reset_preparation_output_residual']<2e-11
    assert abs(sum(record['probabilities'])-1)<2e-12


def test_generic_complex_pauli_partition_is_not_pair_specialization():
    model=m.Model(3,(('YZI','1/3'),('IZY','-1/4')),
                    (('XII','1/5'),('IXI','2/7'),('IIX','-1/6')))
    record=m.check_case(model,time='-1/4',repetitions=2)
    assert record['circuit_word_residual']<2e-11
    assert record['ledger']['primitive_counts']['sdg']>0


def test_zero_time_and_zero_perturbation_keep_literal_source():
    model=m.chain(3,'0');record=m.check_case(model,time='0',repetitions=2)
    assert record['full_operator_error']<2e-12
    assert record['ledger']['actions']==m.predicted_actions(model,2)
    assert record['ledger']['primitive_counts']['rx']>0


def test_model_rejects_noncommuting_partition_and_identity():
    with pytest.raises(ValueError,match='internally'):
        m.Model(2,(('XI',1),('ZI',1)),(('IX',1),))
    with pytest.raises(ValueError,match='identity'):
        m.Model(2,(('II',1),),(('XI',1),))


@pytest.mark.parametrize('n',[4,32])
def test_every_direct_dense_helper_rejects_before_allocating(n,monkeypatch):
    def forbidden(*args,**kwargs):raise AssertionError('dense allocation reached')
    monkeypatch.setattr(m.np,'zeros',forbidden);monkeypatch.setattr(m.np,'eye',forbidden)
    with pytest.raises(ValueError,match='guard|admission'):
        m.independent_pauli('X'+'I'*(n-1))
    with pytest.raises(ValueError,match='guard|admission'):
        m.independent_parts(m.chain(n))
    with pytest.raises(ValueError,match='guard|admission'):
        m.independent_word(m.chain(n),m.suzuki_word(),F(1,4))
    with pytest.raises(ValueError,match='admission'):
        m.check_case(m.chain(n))


def test_materialization_rejects_before_quantum_allocation(monkeypatch):
    def forbidden(*args,**kwargs):raise AssertionError('quantum allocation reached')
    monkeypatch.setattr(m,'QuantumCircuit',forbidden)
    with pytest.raises(ValueError,match='materialization'):
        m.evolution(m.chain(32),repetitions=1024)


def test_selected_finite_contract_and_full_trial_counts():
    model=m.chain(3);selected=m.selected_steps(model)
    assert selected['accepted']
    assert F(selected['bound']['operator_upper_exact'])<=F(1,200)
    record=m.check_case(model,repetitions=selected['repetitions'])
    assert record['full_operator_error']<=float(F(selected['bound']['operator_upper_exact']))+2e-11
    contract=m.readout_contract(model)
    assert contract['complete_trials']==11778
    assert F(contract['source_plus_statistical_mean_error_exact'])<F(1,20)
    assert contract['total_actions']==contract['complete_trials']*record['ledger']['actions']
    assert contract['total_reset_bits']==contract['complete_trials']*3


def test_full_unmerged_chain_resource_formula():
    for n,r in [(2,1),(3,2),(8,4)]:
        model=m.chain(n);row=m.ledger(model,repetitions=r)
        assert row['actions']==r*(35*n-30)+203*n+(n+1)//2-168
        assert row['primitive_counts']['rx']==5*n*r+32*n
        assert row['primitive_counts']['rz']==10*(n-1)*r+56*(n-1)
        assert row['primitive_counts']['cx']==20*(n-1)*r+112*(n-1)
        assert row['primitive_counts']['reset']==row['primitive_counts']['measure']==n


def test_accuracy_matched_s4_has_its_own_domain_and_complete_cost():
    model=m.chain(3)
    baseline=m.selected_steps(model,method='s4')
    corrected=m.selected_steps(model,method='cpf4')
    assert baseline['accepted']and corrected['accepted']
    assert baseline['method']=='s4'and corrected['method']=='cpf4'
    for method,selected in [('s4',baseline),('cpf4',corrected)]:
        assert F(selected['bound']['operator_upper_exact'])<=F(1,200)
        record=m.check_case(model,repetitions=selected['repetitions'],method=method)
        assert record['full_operator_error']<=float(F(selected['bound']['operator_upper_exact']))+2e-11
        contract=m.readout_contract(model,method=method)
        assert contract['method']==method and contract['complete_trials']==11778
        assert contract['total_actions']==11778*record['ledger']['actions']


def test_unknown_method_is_not_silently_given_cpf4_selection():
    with pytest.raises(ValueError,match='method'):
        m.selected_steps(m.chain(2),method='other')


def test_full_qasm_matches_all_complex_columns_and_readout():
    model=m.chain(2);circuit=m.complete_trial(model,repetitions=1)
    parsed=qasm2.loads(m.dump_qasm(circuit))
    record=m.check_case(model,repetitions=1)
    state=np.array(record['state_real'])+1j*np.array(record['state_imag'])
    parsed_output=DensityMatrix(np.eye(4)/4).evolve(parsed.remove_final_measurements(inplace=False)).data
    assert np.max(np.abs(parsed_output-np.outer(state,state.conj())))<2e-13
    actual=m.evolution(model,repetitions=1)
    parsed_evolution=qasm2.loads(m.dump_qasm(actual))
    assert np.max(np.abs(Operator(actual).data-Operator(parsed_evolution).data))<2e-13
    measurements=[(parsed.find_bit(x.qubits[0]).index,parsed.find_bit(x.clbits[0]).index)
                  for x in parsed.data if x.operation.name=='measure']
    assert measurements==[(0,0),(1,1)]


def test_boundary_cancellation_and_wrong_boundaries_are_observable():
    model=m.chain(3);delta=F(1,4)
    g=m.independent_word(model,m.corrector_word(),delta)
    s=m.independent_word(model,m.suzuki_word(),delta)
    processed=g@s@g.conj().T
    assert np.max(np.abs(np.linalg.matrix_power(processed,2)-g@s@s@g.conj().T))<2e-13
    reference=g@s@s@g.conj().T
    assert np.linalg.norm(s@s-reference,2)>1e-8
    assert np.linalg.norm(g.conj().T@s@s@g-reference,2)>1e-8
