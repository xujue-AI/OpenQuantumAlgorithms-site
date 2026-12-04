# SPDX-License-Identifier: MIT
"""Meaningful bounded-input and source-only generator checks."""
import json,os
from pathlib import Path
import pytest
import cpf4 as m
import generate_cpf4 as g


def model_json(tmp_path,value=None):
    path=tmp_path/'model.json'
    if value is None:
        value={'n':2,'A':[['IX','1/2'],['IZ','3/4']],'B':[['ZX','1/5']],
               'access_backend':'s4-partitions','inner_steps':2}
    path.write_text(json.dumps(value),encoding='utf8');return path


def test_exact_json_builds_literal_noncommuting_partition_model(tmp_path):
    model=g.load_model(model_json(tmp_path))
    assert model.n==2 and model.inner_steps==2 and model.uses_inner('A')
    assert not model.uses_inner('B')
    assert model.A[0]==('IX',m.F(1,2))


@pytest.mark.parametrize('raw',[
    '{"n":2,"n":2,"A":[],"B":[]}',
    '{"n":2,"A":[],"B":[],"dense_oracle":[]}',
    '{"n":2,"A":[]}',
    '{"n":true,"A":[],"B":[]}',
    '{"n":2,"A":[],"B":[],"inner_steps":true}',
    '{"n":NaN,"A":[],"B":[]}',
    '{"n":1e400,"A":[],"B":[]}',
    '{"n":2,"A":[["IX",0.5]],"B":[]}',
    '[2,[],[]]',
])
def test_model_json_refuses_ambiguous_or_nonexact_data(tmp_path,raw):
    path=tmp_path/'model.json';path.write_text(raw)
    with pytest.raises(ValueError):g.load_model(path)


def test_regular_input_is_bounded_before_json_parser(tmp_path,monkeypatch):
    path=tmp_path/'oversize.json';path.write_bytes(b' '* (g.MAX_MODEL_BYTES+1))
    def forbidden(*args,**kwargs):raise AssertionError('JSON parser reached')
    monkeypatch.setattr(g.json,'loads',forbidden)
    with pytest.raises(ValueError,match='Bounded regular'):g.load_model(path)


@pytest.mark.parametrize('link_kind',['leaf','ancestor'])
def test_model_input_refuses_symlink_leaf_or_directory(tmp_path,link_kind):
    actual=tmp_path/'actual';actual.mkdir();path=model_json(actual)
    if link_kind=='leaf':
        link=tmp_path/'leaf.json';link.symlink_to(path)
    else:
        directory=tmp_path/'linked';directory.symlink_to(actual,target_is_directory=True)
        link=directory/'model.json'
    with pytest.raises(ValueError,match='no symlinks'):g.load_model(link)


def test_model_input_refuses_directory_and_fifo_without_reading(tmp_path):
    directory=tmp_path/'directory';directory.mkdir()
    fifo=tmp_path/'fifo';os.mkfifo(fifo)
    for path in [directory,fifo]:
        with pytest.raises(ValueError,match='Bounded regular'):g.load_model(path)


def test_custom_model_requires_source_only_before_creating_output(tmp_path):
    output=tmp_path/'refused-output'
    args=g.build_parser().parse_args(['--output',str(output),'--model-json',str(model_json(tmp_path))])
    with pytest.raises(ValueError,match='requires --source-only'):g.run(args)
    assert not output.exists()


def test_custom_source_only_exports_all_gates_and_avoids_dense_simulation(tmp_path,monkeypatch):
    output=tmp_path/'source-only'
    args=g.build_parser().parse_args(['--output',str(output),'--source-only',
        '--model-json',str(model_json(tmp_path)),'--time','1/4','--steps','2'])
    def forbidden(*args,**kwargs):raise AssertionError('Dense simulation reached')
    monkeypatch.setattr(m,'check_case',forbidden)
    monkeypatch.setattr(m,'independent_parts',forbidden)
    monkeypatch.setattr(m,'independent_word',forbidden)
    result=g.run(args)
    assert result['cases']==0 and result['files']==5
    saved=json.loads((output/'source-only.json').read_text())
    assert saved['source_generated']and not saved['simulation_executed']
    assert saved['ledger']['model']['access_backend']=='s4-partitions'
    assert saved['ledger']['model']['inner_steps']==2
    qasm=(output/'complete-trial.qasm').read_text()
    assert 'OPENQASM 2.0;'in qasm and 'measure'in qasm and 'reset'in qasm
    manifest=json.loads((output/'manifest.json').read_text())
    assert set(manifest['files'])=={'free-word-certificate.json','source-only.json',
                                  'complete-trial.qasm','summary.json'}


def test_eight_new_profiles_preserve_declared_order_and_fixed_parameters():
    profiles=g.general_access_profiles()
    assert len(profiles)==8
    assert [row[0]for row in profiles]==[
        'noncommuting-A','noncommuting-A','noncommuting-B','noncommuting-B',
        'noncommuting-A-and-B','noncommuting-A-and-B','explicit-scalar-phase','explicit-scalar-phase']
    assert [row[4]for row in profiles]==['s4','cpf4']*4
    assert all(row[3]==2 and row[1].inner_steps==1 for row in profiles)
    assert all(row[2]=='1/2'for row in profiles[:6])
    assert all(row[2]=='-1/4'for row in profiles[6:])


def test_output_caps_remain_frozen():
    assert g.MAX_FILES==128 and g.MAX_BYTES==64*1024*1024
    assert g.MAX_MODEL_BYTES==64*1024


def test_readout_budget_refuses_loose_operator_target_before_trial_allocation(monkeypatch):
    model=m.Model(1,(),(('X',1),('Z',1)),access_backend='s4-partitions',inner_steps=16)
    def forbidden(*args,**kwargs):raise AssertionError('Trial allocation reached')
    monkeypatch.setattr(m,'ledger',forbidden)
    record=m.readout_contract(model,time='1/5',operator_error='1')
    assert not record['accepted']and record['reason']=='mean_error_budget_exceeded'
    assert record['selected_steps']['accepted']
    source=m.F(record['source_mean_error_upper_exact'])
    statistic=m.F(record['statistical_error_exact'])
    reserve=m.F(record['physical_and_backend_reserve_unassigned_exact'])
    assert source==2*m.F(record['operator_error_upper_exact'])
    assert source+statistic+reserve==m.F(record['total_mean_error_upper_exact'])
    assert source+statistic+reserve>m.F(record['requested_mean_error_exact'])
    assert 'complete_trials'not in record and 'total_actions'not in record


def test_readout_acceptance_uses_actual_bound_for_zero_hamiltonian():
    model=m.Model(1,(),())
    record=m.readout_contract(model,time='1/5',operator_error='1')
    assert record['accepted']and record['complete_trials']==11778
    assert m.F(record['selected_steps']['bound']['operator_upper_exact'])==0
    assert m.F(record['source_plus_statistical_mean_error_exact'])==m.F(3,100)
