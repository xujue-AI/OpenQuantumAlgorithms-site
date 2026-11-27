from fractions import Fraction as F
import itertools,math
import numpy as np
import pytest
from qiskit import QuantumCircuit,qasm2
from qiskit.quantum_info import Operator
from scipy.linalg import expm
import cpf4 as m


def model_a(inner=1):
    return m.Model(2,(('IX','1/2'),('IZ','3/4')),(('ZX','1/5'),),
                   access_backend='s4-partitions',inner_steps=inner)


def model_b(inner=1):
    return m.Model(2,(('ZX','3/4'),),(('IX','1/5'),('IZ','3/10')),
                   access_backend='s4-partitions',inner_steps=inner)


def model_both(inner=1):
    return m.Model(2,(('IX','1/2'),('IZ','3/4')),(('YI','1/5'),('ZZ','1/10')),
                   access_backend='s4-partitions',inner_steps=inner)


def test_multiterm_palindromic_s4_matches_every_free_word_through_degree_four():
    def second(scale):return [('A',scale/2),('B',scale/2),('C',scale),('B',scale/2),('A',scale/2)]
    word=second(m.P)+second(m.P)+second(m.Q)+second(m.P)+second(m.P)
    series=m.word_series(word,4)
    assert 4*m.P**3+m.Q**3==m.ZERO
    for degree in range(5):
        for letters in itertools.product('ABC',repeat=degree):
            assert series.get(''.join(letters),m.ZERO)==m.Cubic.of(F(1,math.factorial(degree)))


@pytest.mark.parametrize('make',[model_a,model_b,model_both])
@pytest.mark.parametrize('method',['s4','cpf4'])
def test_noncommuting_access_full_complex_operator_and_reset_output(make,method):
    model=make();assert not model.as_dict()['internally_commuting_partitions']
    record=m.check_case(model,time='1/2',repetitions=2,method=method)
    assert record['circuit_word_residual']<2e-11
    assert record['reset_preparation_output_residual']<2e-11
    assert record['independent_partition_commutator_norm']>0
    assert abs(sum(record['probabilities'])-1)<2e-12
    row=record['ledger'];assert row['actions']==m.predicted_actions(model,2,method)
    bound=row['finite_bound']
    assert F(bound['partition_access_upper_exact'])>0
    assert bound['partition_access_eligible']
    if bound['eligible']:
        assert record['full_operator_error']<=float(F(bound['operator_upper_exact']))+2e-11


@pytest.mark.parametrize('time',['1/2','-1/4'])
def test_identity_phase_pair_preserves_full_scalar_and_qasm(time):
    model=m.Model(1,(('I','1/3'),),(('I','1/5'),),access_backend='s4-partitions')
    circuit=m.evolution(model,time=time,repetitions=2)
    desired=np.exp(-1j*float(F(time)*(F(1,3)+F(1,5))))*np.eye(2)
    assert np.max(np.abs(Operator(circuit).data-desired))<2e-13
    parsed=qasm2.loads(m.dump_qasm(circuit))
    assert np.max(np.abs(Operator(parsed).data-desired))<2e-13
    assert float(circuit.global_phase)==0
    assert circuit.count_ops()['u1']==circuit.count_ops()['rz']
    record=m.ledger(model,time=time,repetitions=2)
    assert record['explicit_identity_phase_pairs']==circuit.count_ops()['u1']
    assert record['arbitrary_rotation_occurrences']==len(circuit.data)


def test_identity_and_noncommuting_terms_have_real_gates_and_independent_answer():
    model=m.Model(2,(('II','1/7'),('IX','1/2'),('IZ','1/3')),
                    (('ZX','1/5'),),access_backend='s4-partitions')
    record=m.check_case(model,time='1/4',repetitions=2)
    assert record['circuit_word_residual']<2e-11
    assert record['ledger']['primitive_counts']['u1']>0
    assert record['ledger']['global_phase']==0


def test_inner_refinement_has_counted_cost_and_exact_fourth_power_bound():
    one,two=model_a(1),model_a(2)
    assert m.partition_cost(two,'A')==2*m.partition_cost(one,'A')
    assert m.partition_cost(two,'B')==m.partition_cost(one,'B')
    b1=m.partition_access_bound(one,'1/2',2);b2=m.partition_access_bound(two,'1/2',2)
    assert b1['total']==16*b2['total']
    exact=expm(-1j*0.25*m.independent_parts(one)[0])
    for model,bound in [(one,b1),(two,b2)]:
        matrix=m.independent_partition_access(model,'A',F(1,4))
        circuit=QuantumCircuit(2)
        for label,value,scale in m.partition_rotations(model,'A',m.ONE):
            low,high=m.angle_interval(scale,value,F(1,4))
            m.append_pauli(circuit,label,float((low+high)/2))
        assert np.max(np.abs(Operator(circuit).data-matrix))<2e-13
        x=F(7,3)*model.norm('A')*F(1,4)/model.inner_steps
        assert np.linalg.norm(matrix-exact,2)<=float(model.inner_steps*x**5/20)+2e-13


def test_selected_general_contract_includes_subaccess_before_accepting():
    model=model_a();selected=m.selected_steps(model)
    assert selected['accepted']
    bound=selected['bound']
    components=sum(F(bound[name])for name in ['splitting_upper_exact','two_boundary_upper_exact',
                   'single_angle_cast_upper_exact','partition_access_upper_exact'])
    assert F(bound['operator_upper_exact'])==components and components<=F(1,200)
    record=m.check_case(model,repetitions=selected['repetitions'])
    assert record['full_operator_error']<=float(components)+2e-11
    assert F(bound['partition_access_upper_exact'])>0
    assert not record['ledger']['model']['internally_commuting_partitions']


@pytest.mark.parametrize('n',[4,32])
def test_new_direct_reference_guard_runs_before_array_allocation(n,monkeypatch):
    model=m.Model(n,(('X'+'I'*(n-1),'1/2'),('Z'+'I'*(n-1),'1/3')),
                    (('I'*(n-1)+'X','1/5'),),access_backend='s4-partitions')
    def forbidden(*args,**kwargs):raise AssertionError('array allocation reached')
    monkeypatch.setattr(m.np,'zeros',forbidden);monkeypatch.setattr(m.np,'eye',forbidden)
    with pytest.raises(ValueError,match='guard'):
        m.independent_partition_access(model,'A',F(1,4))


@pytest.mark.parametrize('inner',[0,17,True])
def test_inner_steps_are_bounded_before_pulse_expansion(inner):
    with pytest.raises(ValueError,match='inner partition steps'):
        model_a(inner)


def test_expanded_subaccess_refuses_source_before_quantum_allocation(monkeypatch):
    model=m.Model(3,(('XXX','1/2'),('ZZZ','1/3')),(('XII','1/5'),),
                    access_backend='s4-partitions',inner_steps=16)
    def forbidden(*args,**kwargs):raise AssertionError('quantum allocation reached')
    monkeypatch.setattr(m,'QuantumCircuit',forbidden)
    with pytest.raises(ValueError,match='materialization'):
        m.evolution(model,repetitions=1024)


def test_unknown_backend_is_not_an_implicit_approximation():
    with pytest.raises(ValueError,match='access_backend'):
        m.Model(1,(('X',1),),(('Z',1),),access_backend='other')


@pytest.mark.parametrize('exact_access',[False,True])
def test_direct_partition_expanded_guard_precedes_any_dense_allocation(exact_access,monkeypatch):
    labels=[''.join(row)for row in itertools.product('IXYZ',repeat=3)if row!=('I','I','I')]
    model=m.Model(3,tuple((label,'1/100')for label in labels),(),
                  access_backend='s4-partitions',inner_steps=16)
    assert m.partition_cost(model,'A')==80720
    def forbidden(*args,**kwargs):raise AssertionError('dense allocation reached')
    monkeypatch.setattr(m.np,'zeros',forbidden);monkeypatch.setattr(m.np,'eye',forbidden)
    with pytest.raises(ValueError,match='action and visit guard'):
        m.independent_partition_access(model,'A',F(1,4),exact_access=exact_access)


@pytest.mark.parametrize('exact_access',[False,True])
def test_direct_word_sums_expanded_actions_before_dense_allocation(exact_access,monkeypatch):
    model=model_a(inner=16);cost=m.partition_cost(model,'A')
    word=[('A',m.ONE)]*(m.MAX_DENSE_ACTIONS//cost+1)
    assert len(word)<=15*m.MAX_REPETITIONS+88
    assert cost<m.MAX_DENSE_ACTIONS<len(word)*cost
    def forbidden(*args,**kwargs):raise AssertionError('dense allocation reached')
    monkeypatch.setattr(m.np,'zeros',forbidden);monkeypatch.setattr(m.np,'eye',forbidden)
    with pytest.raises(ValueError,match='action and visit guard'):
        m.independent_word(model,word,F(1,4),exact_access=exact_access)


def test_direct_reference_visit_guard_precedes_dense_allocation(monkeypatch):
    model=model_a();monkeypatch.setattr(m,'MAX_DENSE_VISITS',1)
    def forbidden(*args,**kwargs):raise AssertionError('dense allocation reached')
    monkeypatch.setattr(m.np,'zeros',forbidden);monkeypatch.setattr(m.np,'eye',forbidden)
    with pytest.raises(ValueError,match='action and visit guard'):
        m.independent_partition_access(model,'A',F(1,4))
