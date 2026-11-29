#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Fresh bounded Gaussian/Taylor2-OAA Gibbs preparation and independent checks.

Actual 11/8-wire leaves and one tiny complete OAA source are checked by the
adjacent test suite. The 24-wire endpoint is evaluated by its all-outcome
channel identity, not a full 24-wire density simulation. No dense gate is used.
"""
from __future__ import annotations

import argparse
from collections import Counter
import datetime
from fractions import Fraction
import hashlib
import importlib.metadata
import json
import math
import os
from pathlib import Path
import platform
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
SOURCE_FILES = (
 'src/openquantum/simulation/gaussian_gibbs_sampler.py',
 'src/openquantum/simulation/gaussian_gibbs_sampler_model.py',
 'src/openquantum/simulation/gaussian_gibbs_sampler_checks.py',
 'src/openquantum/simulation/gaussian_gibbs_sampler_interval.py',
 'src/openquantum/simulation/gaussian_gibbs_sampler_reference.py',
 'src/openquantum/simulation/detailed_balance_access.py',
 'src/openquantum/simulation/detailed_balance_channel.py',
 'src/openquantum/simulation/general_filtered_jump.py',
 'src/openquantum/simulation/unconditional_filtered_jump.py',
 'src/openquantum/simulation/amplification.py',
 'src/openquantum/simulation/thermal_phase_export.py',
 'src/openquantum/simulation/preparation_resource_contracts.py',
 'scripts/generate_gaussian_gibbs_sampler.py',
)
TERMS = ((1., 'Z'), (.25, 'X'))
PROPOSALS = ('X',)
OPTIONS = dict(beta=1., clock_bits=6, product_steps=1,
               time_nodes=2, radius=1., conjugation_steps=1)
MAX_FILE_BYTES, MAX_TOTAL_BYTES = 16*1024**2, 64*1024**2
_written = 0


def pin(path):
    raw=path.read_bytes();return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}


def encode(value):
    import numpy as np
    if isinstance(value,np.ndarray):
        return {'real':value.real.tolist(),'imag':value.imag.tolist()} if value.dtype.kind=='c' else value.tolist()
    if isinstance(value,np.generic):return value.item()
    raise TypeError(type(value).__name__)


def write(path,data):
    global _written
    raw=data if isinstance(data,bytes) else data.encode()
    if len(raw)>MAX_FILE_BYTES or _written+len(raw)>MAX_TOTAL_BYTES:raise ValueError('bounded file/packet bytes exceeded')
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('xb') as stream:stream.write(raw)
    _written+=len(raw)


def write_json(path,value):
    write(path,json.dumps(value,default=encode,indent=2,sort_keys=True,allow_nan=False)+'\n')


def expanded_counts(circuit):
    """Count literal primitive/reset/readout occurrences including every loop."""
    counts=Counter()
    for item in circuit.data:
        name=item.operation.name
        if name=='for_loop':
            iterations=list(item.operation.params[0])
            if len(iterations)>131072 or iterations!=list(range(len(iterations))):raise ValueError('only bounded declared contiguous round loops supported')
            body=item.operation.blocks[0]
            for gate,number in expanded_counts(body).items():counts[gate]+=len(iterations)*number
        elif name in {'h','x','y','z','s','sdg','t','tdg','p','ry','rz','cx','reset','measure'}:
            counts[name]+=1
        else:raise ValueError('unexpected source operation '+name)
    return counts


def generic_compression(c_kraus,probabilities,reference):
    """All-outcome OAA identity, dimension independent, checked against n1 control."""
    import numpy as np
    dim=c_kraus.shape[1];identity=np.eye(dim);p=probabilities
    ec=reference.channel_matrix(c_kraus)
    ea=(p[0]+sum(p[3:]))*np.eye(dim*dim)+p[1]*ec+p[2]*(ec@ec)
    b=c_kraus[0]
    a0=(p[0]+p[3]-p[4]+sum(p[5:]))*identity-1j*p[1]*b-p[2]*(b@b)
    q=identity-4*a0.conj().T@a0
    ad=lambda x:np.kron(x.conj(),x)
    return ea@ad(q)+ad(a0)@(ad(q+2*identity)-ad(q))


def general_check(source,reference,checks):
    """Separate interacting two-spin finite-source diagnostic, not its accuracy theorem."""
    import numpy as np
    from scipy.linalg import expm
    terms=((1.,'ZI'),(.25,'XI'),(1.,'IZ'),(.25,'IX'),(.2,'ZZ'))
    proposals=('XI','IX')
    options=dict(beta=1.,clock_bits=3,product_steps=4,time_nodes=1,radius=.25,conjugation_steps=1)
    delta=1/16
    leaf=source.hermitian_correction(terms,proposals,**options)
    weak=source.weak_dilation(terms,proposals,beta=1.,clock_bits=3,product_steps=4,delta=delta)
    ck=reference.primitive_kraus(leaf,n_system=2);wk=reference.primitive_kraus(weak,n_system=2)
    data=reference.finite_gaussian_data(terms,proposals,beta=1.,clock_bits=3,product_steps=4,evolution='product_formula')
    expected=np.zeros((4,4),complex)
    step=options['radius']/options['time_nodes']
    for time_node in ((step/2),):
        v=np.eye(4,dtype=complex)
        for coefficient,label in terms:v=expm(-1j*coefficient*time_node*reference.pauli(label))@v
        weight=step/math.sinh(2*math.pi*time_node)
        expected+=weight*(v.conj().T@data['d']@v-v@data['d']@v.conj().T)
    scale=source.kernel_plan(terms,proposals,**options)['correction_scale']
    _,prep=source.taylor2_access(terms,proposals,delta=delta/2,**options)
    correction=generic_compression(ck,checks.degree_probabilities(prep),reference)
    round_channel=correction@reference.channel_matrix(wk)@correction
    prepared,body,_=source.build_preparation(terms,proposals,rounds=128,initial='plus',delta=delta,**options)
    root=np.ones((4,4),complex)/4
    state=root.copy()
    for _ in range(128):state=reference.apply_channel(round_channel,state)
    gibbs=expm(-data['h']);gibbs/=np.trace(gibbs)
    continuum=reference.continuum_data(terms,proposals,beta=1.)
    records={'C_selected_block_max_error':float(np.max(np.abs(ck[0]-expected/scale))),
             'weak_all_Kraus_max_error':float(np.max(np.abs(wk-reference.weak_kraus(data,delta)))),
             'C_completeness_max_error':float(np.max(np.abs(np.einsum('eai,eaj->ij',ck.conj(),ck)-np.eye(4)))),
             'round_trace_error':float(abs(np.trace(state)-1)),
             'continuum_Gibbs_stationarity_norm':continuum['gibbs_stationarity_residual']}
    if records['C_selected_block_max_error']>3e-10 or records['weak_all_Kraus_max_error']>3e-10:raise AssertionError('general Pauli component/reference mismatch')
    return {'parameters':{'terms':terms,'proposals':proposals,'rounds':128,'delta':delta,**options},
            'checks':records,'source_wires':prepared.num_qubits,'source_counts':dict(expanded_counts(prepared)),
            'C_leaf_wires':leaf.num_qubits,'C_outcomes':len(ck),'weak_leaf_wires':weak.num_qubits,'weak_outcomes':len(wk),
            'actual_C_Kraus':ck,'actual_weak_Kraus':wk,'actual_round_channel':round_channel,'final_state':state,
            'true_Gibbs':gibbs,'Gibbs_half_trace_distance':float(np.linalg.norm(state-gibbs,'nuc')/2),
            'finite_mesh_exact_KMS':False,'uniform_Gibbs_accuracy_certificate':False,
            'all_outcome_compression_used':True,'full_large_density_or_operator_simulated':False,
            'status':'executed_two_spin_source_components_and_finite_channel_composition'}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir',type=Path,required=True)
    parser.add_argument('--skip-two-spin',action='store_true')
    args=parser.parse_args()
    if args.output_dir.exists():raise ValueError('fresh absent output directory required')
    for name in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','VECLIB_MAXIMUM_THREADS'):
        os.environ.setdefault(name,'1')
    os.environ.setdefault('QISKIT_PARALLEL','FALSE');os.environ.setdefault('QISKIT_NUM_PROCS','1')
    sys.path.insert(0,str(ROOT/'src'))
    from openquantum.simulation import gaussian_gibbs_sampler as source
    from openquantum.simulation import gaussian_gibbs_sampler_model as model
    from openquantum.simulation import gaussian_gibbs_sampler_checks as checks
    from openquantum.simulation import gaussian_gibbs_sampler_interval as interval
    from openquantum.simulation import gaussian_gibbs_sampler_reference as independent
    from openquantum.simulation.thermal_phase_export import dumps_with_phase_report
    from openquantum.simulation.preparation_resource_contracts import observable_projection
    import numpy as np
    from qiskit import qasm3
    start,cpu=time.monotonic(),time.process_time()
    before={name:pin(ROOT/name) for name in SOURCE_FILES}
    args.output_dir.mkdir(parents=True)
    checked=checks.check_components()
    if max(checked['checks'].values())>3e-10:raise AssertionError('primary component checks failed')
    base=interval.base_model(64);value=interval.delta_model(base,Fraction(1,16))
    selector=interval.select_rounds(value['q'],value['residual'],value['OAA_round_diamond'],target=Fraction(1,40))
    if not selector['admitted'] or selector['rounds']!=125:raise AssertionError('fresh fixed-model bound/round selector mismatch')
    retained,one,parts=source.build_preparation(TERMS,PROPOSALS,rounds=125,initial='plus',measure=False,delta=1/16,**OPTIONS)
    measured,_,_=source.build_preparation(TERMS,PROPOSALS,rounds=125,initial='plus',measure=True,delta=1/16,**OPTIONS)
    state=np.ones((2,2),complex)/2
    continuum=independent.continuum_data(TERMS,PROPOSALS,beta=1.)
    target=continuum['gibbs'];channel=checked['actual_round_from_all_components'];curve=[]
    eigenvalues,frame=np.linalg.eigh(target)
    quarter=frame@np.diag(eigenvalues**.25)@frame.conj().T
    inverse_quarter=frame@np.diag(eigenvalues**(-.25))@frame.conj().T
    kms=np.kron(inverse_quarter.T,inverse_quarter)@continuum['generator']@np.kron(quarter.T,quarter)
    kms_residual=float(np.linalg.norm(kms-kms.conj().T,2))
    for round_no in range(126):
        curve.append({'round':round_no,'Gibbs_half_trace_distance':model.trace_distance(state,target),
                      'trace_real':float(np.trace(state).real),'trace_imag':float(np.trace(state).imag)})
        if round_no<125:state=model.apply(channel,state)
    counts=expanded_counts(retained);mcounts=expanded_counts(measured)
    if sum(counts.values())!=3004775 or counts['reset']!=12399 or len(one.data)!=24038:raise AssertionError('restored primary source counts changed')
    interval_record=interval.record_model(base,value);interval_record['selected_state_contract']=selector
    upper=Fraction(selector['total_trace_distance_bound']['upper_integer'],interval.SCALE)
    sampling_projection=observable_projection(dict(mcounts),source_wires=retained.num_qubits,coordinates=1,modes=1,
        total_error='.1',algorithm_bias=2*upper,synthesis_bias='.01',sampling_failure='.04',hardware_failure='.01',
        requested_failure='.05',counts_role='fixed_source_counts',
        source_certificate={'scope':'directed ideal mathematical reference; emitted binary64/SDK/physical errors separate','bound':selector})
    samples=sampling_projection['complete_preparations_total']
    for name,circuit in [('weak-dilation',parts['weak']),('half-correction',parts['half']),('round',one),('retained-preparation',retained),('measured-preparation',measured)]:
        text,report=dumps_with_phase_report(circuit)
        write(args.output_dir/'circuits'/(name+'.phase-aware.qasm3'),text)
        write_json(args.output_dir/'circuits'/(name+'.phase-report.json'),report)
    write_json(args.output_dir/'interval-reference.json',interval_record)
    primary={'parameters':{'terms':TERMS,'proposals':PROPOSALS,'delta':1/16,'rounds':125,'initial':'plus',**OPTIONS},
             'quantum_source_wires':retained.num_qubits,'round_operations':len(one.data),'source_counts':dict(counts),
             'retained_preparation_operations':sum(counts.values()),'measured_preparation_operations':sum(mcounts.values()),
             'readout_source_counts':dict(mcounts),'C_work':checked['C_work'],'weak_work':checked['weak_work'],
             'actual_C_Kraus':checked['actual_C_kraus'],'actual_weak_Kraus':checked['actual_weak_kraus'],
             'actual_round_channel':channel,'actual_compressed_correction':checked['actual_compressed_correction'],
             'degree_probabilities':checked['degree_probabilities'],'component_checks':checked['checks'],
             'final_state':state,'true_Gibbs':target,'convergence':curve,'Gibbs_half_trace_distance':curve[-1]['Gibbs_half_trace_distance'],
             'requested_state_error':.05,'allocated_ideal_reference_error':.025,'fresh_interval_bound':selector,
             'continuum_Gibbs_stationarity_norm':continuum['gibbs_stationarity_residual'],
             'continuum_KMS_Hermiticity_residual':kms_residual,
             'sampling_projection':sampling_projection,
             'no_output_postselection':True,'all_OAA_and_weak_auxiliary_outcomes_retained_in_channel_identity':True,
             'full_24_wire_density_or_operator_simulated':False,'binary64_backend_error_certified':False,
             'rotations_synthesized':False,'physical_resources_computed':False,'assumptions':[
                 'exact ideal source real-angle semantics and directed mathematical model are separate from emitted binary64/SDK checks',
                 'actual all-outcome channel identity is justified by independent-C-workspace source structure; tiny complete OAA regression is in tests',
                 'finite mesh/kernel/digital step accuracy is specific to this H,beta,M,delta,round count; no arbitrary-H mixing promise',
                 'larger Pauli inputs use product-formula source generation within explicit caps; new mixing/error selection required']}
    general=None if args.skip_two_spin else general_check(source,independent,checks)
    head=subprocess.run(['git','rev-parse','HEAD'],cwd=ROOT,capture_output=True,text=True,check=True).stdout.strip()
    after={name:pin(ROOT/name) for name in SOURCE_FILES}
    if before!=after:raise AssertionError('source changed during producer')
    report={'schema':'openquantum.gaussian_gibbs.fresh_sampler.v1','date':'2026-11-23','primary':primary,
            'two_spin':general,'source_pins':before,'git_base_at_execution':head,
            'recovered_source_new_package_import_adaptation':True,'historical_acceptance_transferred':False,
            'environment':{'python':platform.python_version(),'device':'CPU','threads_requested':1,
                'packages':{name:importlib.metadata.version(name) for name in ('qiskit','numpy','scipy')},'seed_transpiler':7},
            'observed_wall_seconds':time.monotonic()-start,'observed_cpu_seconds':time.process_time()-cpu,
            'fresh_actual_quantum_primitive_columns_executed':True,'source_loop_and_all_outcome_composition_checked':True,
            'no_native_QDK_GPU_remote_kernel_or_publication':True,'physical_accuracy_not_claimed':True}
    write_json(args.output_dir/'results.json',report)
    write_json(args.output_dir/'resources.json',{'primary':primary['source_counts'],'primary_sampling_projection':primary['sampling_projection'],
        'two_spin':None if general is None else general['source_counts'],'space_time_scope':'counts of every primitive/preparation/reset/readout and round; physical scheduling/synthesis/factories/classical timing unpriced',
        'classical_preprocessing':'GaussianO(M^2), kernelO(N), bounded n1/n2 matrix references are separate validation work; no spectrum/dense matrix is a source gate',
        'scalable_generator':'gaussian_gibbs_sampler.build_preparation: explicit Pauli H/proposals, Gaussian mesh, product-formula access for n>1, time-LCU correction, Taylor2/OAA, reset/round loop; bounded intersections apply'})
    write(args.output_dir/'README.md','# Fresh bounded Gaussian Gibbs sampler\n\nThe one-spin source implements genuine Gaussian filtered jumps, time-LCU coherent correction, Taylor2 plus one OAA and environmental reset. All outcomes are included, with no correction herald or retry. The endpoint is H=Z+X/4, A=X, beta1, M64, delta1/16 and125 rounds. All24 wires and every round are counted; only11/8-wire leaves are numerically evolved, with complete reduced-channel composition. The directed mathematical reference and actual binary64 diagnostics have separate scopes. The two-spin interacting Pauli endpoint is a bounded finite-source/channel diagnostic, not a universal accuracy theorem. Phase-aware QASM preserves global phases; standalone half-correction controlled reuse must retain its declared phase. No native synthesis, physical pricing, shots or deployment are claimed.\n')
    write(args.output_dir/'LICENSE.txt',(ROOT/'LICENSE').read_bytes())
    files={path.relative_to(args.output_dir).as_posix():pin(path) for path in sorted(args.output_dir.rglob('*')) if path.is_file()}
    write_json(args.output_dir/'manifest.json',{'schema':'openquantum.gaussian_gibbs.fresh_packet.v1','files':files,'payload_bytes':sum(p['bytes'] for p in files.values()),'file_count':len(files),'date':'2026-11-23','native_physical_acceptance':False})
    print(json.dumps({'status':'fresh_bounded_Gaussian_Gibbs_sampler_complete','output':str(args.output_dir),'primary_distance':primary['Gibbs_half_trace_distance'],'primary_interval_bound_upper':float(upper),'primary_source_operations':sum(counts.values()),'sampling_N':samples,'two_spin_distance':None if general is None else general['Gibbs_half_trace_distance'],'files':len(files),'source_unchanged':True}),flush=True)


if __name__=='__main__':main()
