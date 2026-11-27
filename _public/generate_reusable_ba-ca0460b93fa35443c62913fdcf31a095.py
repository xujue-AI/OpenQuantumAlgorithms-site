# SPDX-License-Identifier: MIT
"""Run fresh bounded original one-spin and same-H reusable-bath procedures.

The original17-node/T16 pulse and selected34-node/T24 chain are distinct.
Scalable source loops are emitted through64 spins; density checks are n<=2.
"""
from __future__ import annotations
import argparse
from fractions import Fraction
import hashlib
import json
import math
import os
from pathlib import Path
import resource
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from openquantum.simulation import reusable_bath_same_h_source as source
from openquantum.simulation import preparation_resource_contracts as resources


def write_json(path,value):
    raw=(json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+'\n').encode()
    if len(raw)>16*1024**2:raise ValueError('bounded output file cap exceeded')
    path.write_bytes(raw)


def pin(path):
    raw=path.read_bytes();return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}


def complete_resource_contract(n,K,bias,original=False):
    if original:
        counts={'rz':5*K*256,'h':4*K*256,'cx':2*K*256,'reset':K+2,'measure':1,'x':K}
    else:
        counts=source.source_counts(source.Case(n,K,'thermal',20261123))['primitive_counts_fixed'];counts['x']=K
    result=resources.observable_projection(counts,source_wires=n+1,coordinates=n,modes=2,
        algorithm_bias=str(bias),synthesis_bias='0.01',sampling_error='0.02',sampling_failure='0.04',
        hardware_failure='0.01',requested_failure='0.05',counts_role='worst_case_per_preparation')
    result['thermal_x_is_fresh_draw_worst_case']=True
    result['ground_x_count_is_zero']=True
    result['ideal_hamiltonian_duration_per_preparation']=(16 if original else 24)*K
    result['hamiltonian_duration_is_not_physical_runtime']=True
    result['physical_clock_reset_noise_and_synthesis_witnesses']='conditional and uncomputed'
    return result


def state_records(certificate,validation,original=None,literal=None):
    import numpy as np
    def decode(a):
        return np.array([[complex(z['real'],z['imag']) for z in row] for row in a],complex)
    records=[]
    if original is None:
        for row in validation['complete_outputs']:
            cid=row['case_id'];r=next(x for x in certificate['reports'] if x['n']==row['n'] and x['mode']==row['mode'])
            target=validation['targets'][cid]['state'];rho=decode(row['averaged']['raw_state']);tau=decode(target)
            fixed=decode(row['conditional']['raw_state'])
            records.append({'case_id':cid,'n':row['n'],'mode':row['mode'],'K':row['K'],
                'averaged_rho_raw':row['averaged']['raw_state'],'target_rho':target,
                'fixed_schedule_rho_raw':row['conditional']['raw_state'],
                'averaged_raw_half_trace_norm_difference':float(np.linalg.norm(rho-tau,'nuc')/2),
                'fixed_schedule_raw_half_trace_norm_difference':float(np.linalg.norm(fixed-tau,'nuc')/2),
                'rigorous_ideal_state_half_trace_distance_upper':r['combined_target_TV_upper'],
                'initial_zero_state_half_trace_distance_upper':r['direct_initial_target_TV_upper'],
                'state_scope':'unconditioned fresh-choice average; not the state conditioned on an exported RNG schedule',
                'raw_trace':row['averaged']['raw_trace'],'raw_state_renormalized':False,
                'state_bound_is_diagonal_TV':'initial zero plus diagonal H/fullXX/bath-diagonal/reset preserves system diagonality',
                'backend_or_physical_error_certified':False})
    else:
        for mode,r in original['modes'].items():
            z=r['Z_after192'];targetz=r['Gibbs_or_ground_Z']
            def mid(x):return (float(Fraction(int(x['lower_numerator']),int(x['denominator'])))+float(Fraction(int(x['upper_numerator']),int(x['denominator']))))/2
            mz,mt=mid(z),mid(targetz)
            rho=np.diag([(1+mz)/2,(1-mz)/2]);tau=np.diag([(1+mt)/2,(1-mt)/2])
            fixed=next(x for x in literal['cases'] if x['mode']==mode)
            diagonal=[complex(*x) for x in fixed['readout_weights_raw']];fr=np.diag(diagonal)
            records.append({'case_id':'original-'+mode,'n':1,'mode':mode,'K':192,
                'averaged_rho_interval_midpoint_display':rho.real.tolist(),'target_rho_display':tau.real.tolist(),
                'averaged_Z_outward_interval':z,'target_Z_outward_interval':targetz,
                'averaged_state_half_trace_distance_numeric_display':float(np.linalg.norm(rho-tau,'nuc')/2),
                'rigorous_ideal_state_half_trace_distance_upper':r['reduced_state_half_trace_upper'],
                'fixed_schedule_rho_raw':[[{'real':x.real,'imag':x.imag} for x in row] for row in fr],
                'fixed_schedule_raw_half_trace_norm_difference':float(np.linalg.norm(fr-tau,'nuc')/2),
                'fixed_schedule_raw_trace':fixed['raw_trace'],
                'state_scope':'unconditioned finite53 source average derived from outward parity recurrence; midpoint only a display, not FP renormalization',
                'raw_state_renormalized':False,'backend_or_physical_error_certified':False})
    return records


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--max-seconds',type=int,default=240)
    args=parser.parse_args(argv)
    if not 30<=args.max_seconds<=600:raise ValueError('bounded global deadline30..600seconds required')
    out=args.output.resolve()
    if out.exists():raise ValueError('fresh absent output directory required')
    out.mkdir(parents=True);(out/'_runs').mkdir();same=out/'same-h';same.mkdir();one=out/'one-spin';one.mkdir()
    started=time.monotonic();records=[]
    env=dict(os.environ);env['PYTHONPATH']=str(ROOT/'src');env['PYTHONDONTWRITEBYTECODE']='1'
    for k in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','VECLIB_MAXIMUM_THREADS','NUMEXPR_NUM_THREADS']:env[k]='1'
    def child(name,path,options,isolated=False,module=False):
        left=args.max_seconds-(time.monotonic()-started)
        if left<=0:raise TimeoutError('global deadline exceeded')
        cmd=[sys.executable]+(['-I','-S'] if isolated else[])+['-B']+(['-m',path] if module else[str(path)])+list(map(str,options))
        d=out/'_runs'/name;d.mkdir()
        def limits():
            resource.setrlimit(resource.RLIMIT_CPU,(min(210,math.ceil(left)),min(210,math.ceil(left))))
            resource.setrlimit(resource.RLIMIT_FSIZE,(64*1024**2,64*1024**2));resource.setrlimit(resource.RLIMIT_CORE,(0,0))
        t=time.monotonic();usage=resource.getrusage(resource.RUSAGE_CHILDREN)
        with (d/'stdout.txt').open('wb') as stdout,(d/'stderr.txt').open('wb') as stderr:
            proc=subprocess.run(cmd,cwd=ROOT,env=env,stdout=stdout,stderr=stderr,timeout=min(left,210),preexec_fn=limits)
        after=resource.getrusage(resource.RUSAGE_CHILDREN)
        r={'name':name,'exit_code':proc.returncode,'wall_seconds':time.monotonic()-t,
           'cpu_seconds':after.ru_utime+after.ru_stime-usage.ru_utime-usage.ru_stime,
           'stdout':pin(d/'stdout.txt'),'stderr':pin(d/'stderr.txt'),'new_execution':True}
        write_json(d/'receipt.json',r);records.append(r)
        if proc.returncode:raise RuntimeError(name+' failed; retained receipt in _runs')
    p=source.make_protocol();(same/'protocol.json').write_text(json.dumps(p,indent=2)+'\n');(same/'gaps').mkdir()
    helper=ROOT/'src/openquantum/simulation/reusable_bath_interval.py'
    for gap in ['1','3/4','5/4','7/8','11/8']:
        child('gap-'+gap.replace('/','-'),ROOT/'src/openquantum/simulation/reusable_bath_same_h_interval.py',
              ['--protocol',same/'protocol.json','--helper',helper,'--gap',gap,'--output',same/'gaps'/('gap-'+gap.replace('/','-')+'.json')],isolated=True)
    child('select','openquantum.simulation.reusable_bath_same_h_select',
          ['--helper',helper,'--gap-dir',same/'gaps','--output',same/'certificate.json'],module=True)
    certificate=json.loads((same/'certificate.json').read_bytes())
    if not certificate['all_four_ideal_diagonal_Z_contracts_pass']:raise RuntimeError('retained finite-source target failure')
    (same/'compact').mkdir();(same/'sources').mkdir();compact=[];exports=[];selections={};schedules={}
    for n in (1,2):
        for a in range(n):
            for index in range(34):
                path=same/'compact'/f'n{n}-site{a}-freq{index:02d}.qasm';path.write_text(source.round_qasm(n,a,index,p))
                compact.append({'file':str(path.relative_to(same)),**pin(path),'primitives':(8*n+3)*384})
    for n in (1,2,4,8,16,32,64):
        for mode in ('ground','thermal'):
            K=64 if n==1 else 256;case=source.Case(n,K,mode,2026112000+10*n+(mode=='thermal'))
            schedule=source.make_schedule(case,p);cid=f'n{n}-{mode}'+('' if n<=2 else'-source-only')
            path=same/'sources'/f'{cid}.qasm3';row=source.write_source(path,case,schedule,p)
            row['file']=str(path.relative_to(same));row['case_id']=cid;row['generation_only']=n>2;exports.append(row);schedules[cid]=schedule
            if n<=2:selections[cid]=K
    write_json(same/'selections.json',selections);write_json(same/'schedules.json',schedules)
    write_json(same/'exports.json',{'compact_sources':compact,'exports':exports,'actual_primitive_loops':True,'large_flat_sources_materialized':False})
    child('same-h-sdk',ROOT/'src/openquantum/simulation/reusable_bath_same_h_reference.py',
          ['--protocol',same/'protocol.json','--compact-dir',same/'compact','--source-dir',same/'sources',
           '--selections',same/'selections.json','--output',same/'validation.json','--max-seconds',min(180,args.max_seconds)])
    child('original-interval',helper,['--protocol',ROOT/'assets/generated/simulation/reusable-bath/source/reusable_bath_protocol.json','--output',one/'certificate.json'],isolated=True)
    child('original-literal',ROOT/'src/openquantum/simulation/reusable_bath_one_spin_checks.py',
          ['--execute','--bundle',ROOT/'assets/generated/simulation/reusable-bath','--output-file',one/'literal_validation.json'],isolated=True)
    contracts=[]
    for n in (1,2):
        bias=max(Fraction(r['worst_diagonal_input_site_Z_bound']) for r in certificate['reports'] if r['n']==n)
        contracts.append(complete_resource_contract(n,64 if n==1 else 256,bias))
    original=json.loads((one/'certificate.json').read_bytes());bias=max(Fraction(r['source_Z_bias_upper']) for r in original['modes'].values())
    write_json(one/'resource_contract.json',complete_resource_contract(1,192,bias,True));write_json(same/'resource_contracts.json',contracts)
    write_json(same/'summary.json',{'method':'original same-H diagonal-chain forward full-XX bath procedure',
        'date':time.strftime('%Y-%m-%d'),'n1_K':64,'n2_K':256,'duration':24,'sigma':3,'L':384,'M':34,
        'M34_is_two_GL17_panels':True,'source_choice_law':'independent finite53 uniform draws, conditional thermal bit',
        'bounded_round_gates_reset_composition_and_interval_Z_check_executed':True,
        'raw_data_renormalized':False,'population_sampling_executed':False,'physical_values':None,
        'resource_contracts':contracts,'state_endpoints':state_records(certificate,json.loads((same/'validation.json').read_bytes())),'larger_sizes':'genuine primitive-loop source generation only'})
    write_json(one/'summary.json',{'method':'original one-spin full-XX forward bath procedure','date':time.strftime('%Y-%m-%d'),
        'K':192,'L':256,'M':17,'duration':16,'sigma':2,'source_Z_bias_upper':str(bias),
        'bounded_literal_source_reset_readout_and_interval_check_executed':True,
        'population_sampling_executed':False,'physical_values':None,'state_endpoints':state_records(None,None,original,json.loads((one/'literal_validation.json').read_bytes())),'resource_contract':complete_resource_contract(1,192,bias,True)})
    payload={}
    for path in sorted(out.rglob('*')):
        if path.is_file() and '_runs' not in path.parts:payload[str(path.relative_to(out))]=pin(path)
    write_json(out/'manifest.json',{'schema':'openquantum.bath.procedures.fresh.v1','files':payload,
        'date':time.strftime('%Y-%m-%d'),'source_parent_snapshot':'a05046d9aad64ea8d6bc96449ec257e0a7311402',
        'executions':records,'new_bounded_executions':True,'old_numerical_acceptance_transferred':False,
        'physical_or_native_qdk_or_publication':False})
    print(json.dumps({'status':'fresh_bounded_original_bath_procedures_passed','files':len(payload),'output':str(out),'seconds':time.monotonic()-started}))


if __name__=='__main__':main()
