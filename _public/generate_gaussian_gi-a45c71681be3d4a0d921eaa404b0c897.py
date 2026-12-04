#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Predeclared higher-resolution interacting two-spin Gaussian Gibbs example."""
from __future__ import annotations
import argparse
from pathlib import Path
from collections import Counter
import hashlib,json,math,os,platform,sys,time
ROOT=Path(__file__).resolve().parents[1]
TERMS=((1.,'ZI'),(.25,'XI'),(1.,'IZ'),(.25,'IX'),(.2,'ZZ'))
PROPOSALS=('XI','IX')
OPTIONS=dict(beta=1.,clock_bits=4,product_steps=4,time_nodes=2,radius=1.,conjugation_steps=4)
DELTA=1/16
ROUND_GRID=(128,256,512)
MAX_GATE_STATE_VISITS=160_000_000


def columns(circuit,n_system=2):
    import numpy as np
    from qiskit.quantum_info import Statevector
    if circuit.num_qubits>11 or circuit.num_clbits or n_system!=2 or len(circuit.data)>100000:
        raise ValueError('predeclared n2 coherent leaf domain exceeded')
    if set(circuit.count_ops())-{'h','x','y','z','s','sdg','t','tdg','p','ry','rz','cx'}:raise ValueError('leaf contains opaque operations')
    dim=1<<n_system;visits=dim*(1<<circuit.num_qubits)*len(circuit.data)
    if visits>MAX_GATE_STATE_VISITS:raise ValueError('160M leaf gate-state visit cap exceeded')
    out=np.empty((1<<(circuit.num_qubits-n_system),dim,dim),complex)
    for i in range(dim):
        state=np.zeros(1<<circuit.num_qubits,complex);state[i]=1
        out[:,:,i]=Statevector(state).evolve(circuit).data.reshape((-1,dim))
    return out,{'qubits':circuit.num_qubits,'input_columns':dim,'primitives':len(circuit.data),'gate_state_visits_reserved':visits,'outcomes':len(out)}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args()
    if a.output_dir.exists():raise ValueError('absent output required')
    for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','VECLIB_MAXIMUM_THREADS'):os.environ.setdefault(k,'1')
    os.environ.setdefault('QISKIT_PARALLEL','FALSE');os.environ.setdefault('QISKIT_NUM_PROCS','1')
    sys.path.insert(0,str(ROOT/'src'));sys.path.insert(0,str(ROOT/'scripts'))
    from openquantum.simulation import gaussian_gibbs_sampler as g,gaussian_gibbs_sampler_reference as r,gaussian_gibbs_sampler_checks as checks
    from openquantum.simulation.thermal_phase_export import dumps_with_phase_report
    from generate_gaussian_gibbs_sampler import expanded_counts,generic_compression,encode
    import numpy as np
    from scipy.linalg import expm
    started=time.monotonic();cpu=time.process_time()
    names=['scripts/generate_gaussian_gibbs_general_endpoint.py','scripts/generate_gaussian_gibbs_sampler.py']+['src/openquantum/simulation/'+x+'.py' for x in ('gaussian_gibbs_sampler','gaussian_gibbs_sampler_reference','gaussian_gibbs_sampler_checks')]
    source_pins={name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in names}
    c=g.hermitian_correction(TERMS,PROPOSALS,**OPTIONS)
    weak=g.weak_dilation(TERMS,PROPOSALS,beta=1.,clock_bits=4,product_steps=4,delta=DELTA)
    ck,cwork=columns(c);wk,wwork=columns(weak)
    data=r.finite_gaussian_data(TERMS,PROPOSALS,beta=1.,clock_bits=4,product_steps=4,evolution='product_formula')
    plan=g.kernel_plan(TERMS,PROPOSALS,**OPTIONS);expected=np.zeros((4,4),complex)
    for t,weight in zip(plan['times'],plan['weights']):
        v=np.eye(4,dtype=complex)
        for _ in range(OPTIONS['conjugation_steps']):
            for coeff,label in TERMS:v=expm(-1j*coeff*t/OPTIONS['conjugation_steps']*r.pauli(label))@v
        expected+=weight*(v.conj().T@data['d']@v-v@data['d']@v.conj().T)
    _,prep=g.taylor2_access(TERMS,PROPOSALS,delta=DELTA/2,**OPTIONS)
    correction=generic_compression(ck,checks.degree_probabilities(prep),r)
    whole=correction@r.channel_matrix(wk)@correction
    actual=np.ones((4,4),complex)/4
    h=expm(-data['h']);target=h/np.trace(h)
    half=expm(-1j*DELTA*expected/2);ad=lambda v:np.kron(v.conj(),v)
    ref=ad(half)@r.channel_matrix(r.weak_kraus(data,DELTA))@ad(half)
    reference=actual.copy();curve=[]
    for index in range(513):
        if index in ROUND_GRID:
            curve.append({'rounds':index,'Gibbs_half_trace_distance':float(np.linalg.norm(actual-target,'nuc')/2),
                'independent_reference_Gibbs_distance':float(np.linalg.norm(reference-target,'nuc')/2),
                'source_reference_state_distance':float(np.linalg.norm(actual-reference,'nuc')/2),
                'trace_real':float(np.trace(actual).real),'trace_imag':float(np.trace(actual).imag),
                'minimum_eigenvalue':float(np.linalg.eigvalsh((actual+actual.conj().T)/2).min())})
        if index<512:actual=r.apply_channel(whole,actual);reference=r.apply_channel(ref,reference)
    source,one,_=g.build_preparation(TERMS,PROPOSALS,rounds=512,initial='plus',delta=DELTA,**OPTIONS)
    count=dict(expanded_counts(source))
    errors={'C_selected_max_error':float(np.max(np.abs(ck[0]-expected/plan['correction_scale']))),
        'weak_all_Kraus_max_error':float(np.max(np.abs(wk-r.weak_kraus(data,DELTA)))),
        'C_completeness_max_error':float(np.max(np.abs(np.einsum('eai,eaj->ij',ck.conj(),ck)-np.eye(4)))),
        'weak_completeness_max_error':float(np.max(np.abs(np.einsum('eai,eaj->ij',wk.conj(),wk)-np.eye(4))))}
    if max(errors.values())>3e-10:raise AssertionError('higher resolution component/reference checks failed')
    continuum=r.continuum_data(TERMS,PROPOSALS,beta=1.)
    report={'schema':'openquantum.gaussian_gibbs.interacting_n2_fresh.v1','date':'2026-11-23','parameters':{'terms':TERMS,'proposals':PROPOSALS,'delta':DELTA,'predeclared_round_grid':ROUND_GRID,**OPTIONS},
        'source_pins':source_pins,'component_checks':errors,'C_leaf_work':cwork,'weak_leaf_work':wwork,
        'actual_C_Kraus':ck,'actual_weak_Kraus':wk,'actual_round':whole,'reference_exact_CN_round':ref,
        'convergence':curve,'final_state':actual,'true_Gibbs':target,'source_wires':source.num_qubits,'round_source_operations':len(one.data),
        'expanded_retained_source_operations':sum(count.values()),'source_counts':count,'source_rounds':512,
        'C_time_LCU_PF_error_to_Eq19':float(np.linalg.norm(expected-data['correction'],2)),
        'continuum_Gibbs_stationarity_residual':continuum['gibbs_stationarity_residual'],
        'finite_accuracy_request':.05,'numerical_diagnostic_fits_request':curve[-1]['Gibbs_half_trace_distance']<=.05,
        'formal_or_uniform_accuracy_certificate':False,'source_loop_and_all_outcome_composition_evaluated':True,
        'full_23_wire_density_or_operator_allocated':False,'coarse_previous_result_preserved':True,
        'native_synthesis_hardware_or_publication':False,'backend_rounding_certified':False,
        'observed_wall_seconds':time.monotonic()-started,'observed_cpu_seconds':time.process_time()-cpu,'device':'CPU','threads_requested':1}
    assert all(hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==digest for name,digest in source_pins.items())
    a.output_dir.mkdir(parents=True)
    for name,circuit in [('retained-preparation',source),('round',one),('C-leaf',c),('weak-leaf',weak)]:
        qasm,phase=dumps_with_phase_report(circuit)
        (a.output_dir/(name+'.phase-aware.qasm3')).write_text(qasm)
        (a.output_dir/(name+'.phase-report.json')).write_text(json.dumps(phase,indent=2)+'\n')
    (a.output_dir/'results.json').write_text(json.dumps(report,default=encode,allow_nan=False,indent=2)+'\n')
    files={x.name:{'bytes':x.stat().st_size,'sha256':hashlib.sha256(x.read_bytes()).hexdigest()} for x in a.output_dir.iterdir() if x.is_file()}
    (a.output_dir/'manifest.json').write_text(json.dumps({'schema':'openquantum.gaussian_gibbs.n2_manifest.v1','files':files,'payload_bytes':sum(x['bytes'] for x in files.values()),'full_density_executed':False},indent=2)+'\n')
    print(json.dumps({'status':'fresh_n2_components_and_source_composition_complete','checks':errors,'convergence':curve,'source_wires':source.num_qubits,'source_operations':sum(count.values()),'source_unchanged':True}),flush=True)


if __name__=='__main__':main()
