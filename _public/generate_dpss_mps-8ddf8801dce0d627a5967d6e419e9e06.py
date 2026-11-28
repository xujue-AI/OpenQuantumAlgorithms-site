"""Generate a bounded, source-bound DPSS/MPS recycled-QPE study without QDK."""
from pathlib import Path
import argparse,hashlib,json,math,os,platform,sys,time,zipfile
import numpy as np
from openquantum.dpss_mps import (ClockSpec,make_clock,build_program,simulate_branches,
    contract_tensors,qasm3,source_resources,repeated_confidence_plan,sample_output)
from openquantum import dpss_mps_reference as reference

ROOT=Path(__file__).resolve().parents[1]
SOURCE_FILES=('src/openquantum/dpss_mps.py','src/openquantum/dpss_mps_reference.py',
 'scripts/generate_dpss_mps.py','scripts/verify_dpss_mps_saved.py','tests/test_dpss_mps.py','tests/test_dpss_mps_saved.py',
 'notebooks/dpss_mps_qpe.ipynb','algorithms/qft-qpe/dpss-mps.md','references/dpss-mps.bib',
 'src/openquantum/__init__.py','src/openquantum/grover.py','requirements-lock.txt','LICENSE')

def data(value):
    return (json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+'\n').encode()

def complex_rows(a):return [[[float(x.real),float(x.imag)] for x in row] for row in a]

def svg_rounds(program):
    m=program['phase_bits'];width=330+190*m;height=260
    s=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
       '<rect width="100%" height="100%" fill="white"/>',
       '<style>text{font-family:Arial,sans-serif;font-size:13px;fill:#173449}.wire{stroke:#486777;stroke-width:1.5}.box{fill:#edf5f5;stroke:#367d82}</style>',
       '<text x="20" y="24" font-size="18">Actual recycled DPSS/MPS QPE source</text>',
       '<text x="20" y="45">Compressed stages; every block expands to the linked RY/RZ/CX source.</text>']
    for y,label in [(85,'retained data'),(135,'bond memory'),(195,'measured clock')]:
        s.extend([f'<text x="15" y="{y-7}">{label}</text>',f'<line class="wire" x1="140" y1="{y}" x2="{width-15}" y2="{y}"/>'])
    for y,label in [(85,'reset; X'),(135,'reset'),(195,'reset')]:
        s.extend([f'<rect class="box" x="145" y="{y-15}" width="64" height="28" rx="4"/>',
                  f'<text x="151" y="{y+4}">{label}</text>'])
    for r,stage in enumerate(program['stages']):
        x=230+r*190;bit=m-1-r;counts=len(stage['operations'])
        s.extend([f'<rect class="box" x="{x}" y="115" width="75" height="96" rx="6"/>',
                  f'<text x="{x+7}" y="143">MPS {r}</text>',f'<text x="{x+7}" y="163">{counts} ops</text>',
                  f'<circle cx="{x+102}" cy="195" r="4" fill="#173449"/>',
                  f'<line class="wire" x1="{x+102}" y1="195" x2="{x+102}" y2="85"/>',
                  f'<rect class="box" x="{x+78}" y="68" width="55" height="32"/><text x="{x+86}" y="89">U × {1 << bit}</text>',
                  f'<text x="{x+83}" y="178">P(shift)</text>',
                  f'<rect class="box" x="{x+136}" y="179" width="28" height="30"/><text x="{x+145}" y="199">H</text>',
                  f'<text x="{x+127}" y="229">read bit {r}; {"stop" if r==m-1 else "reset"}</text>'])
    s.extend(['<text x="15" y="253">MSB signal first; estimate bits read LSB first. Memory and data are retained between rounds.</text>','</svg>'])
    return '\n'.join(s).encode()

def study_case(bits,bond,phase,preparation='eigen'):
    spec=ClockSpec(bits,1.5/(1 << bits),bond)
    target,tensors,witness=make_clock(spec)
    program=build_program(tensors,phase,preparation=preparation,offset_cycles=.17/(1 << bits))
    actual=simulate_branches(program);window=contract_tensors(tensors)
    system=np.array([0.,1.]) if preparation=='eigen' else np.ones(2)/math.sqrt(2)
    unitary=np.diag([1.,np.exp(2j*math.pi*phase)])
    shifted=window*np.exp(2j*math.pi*np.arange(spec.size)*program['offset_cycles'])
    expected=reference.full_system_branch_vectors(shifted,unitary,system)
    residual=float(np.max(abs(actual['branch_vectors']-expected)))
    dense,largest=reference.principal_dpss(spec.size,spec.half_width_cycles)
    if residual>1e-10 or np.max(abs(target-dense))>2e-10 or actual['bond_leakage']>1e-18:
        raise ValueError('independent full branch/DPSS comparison failed')
    samples=sample_output(build_program(tensors,phase,preparation=preparation),seed=17,repetitions=3)
    plan=None;refusal=None
    if preparation=='eigen':
        try:plan=repeated_confidence_plan(spec,witness,total_failure=.02)
        except ValueError as e:refusal=str(e)
    return program,{'phase_bits':bits,'bond_limit':bond,'phase_cycles':phase,
        'preparation':preparation,'half_width_cycles':spec.half_width_cycles,
        'target_coefficients':target.tolist(),'MPS_coefficients':window.tolist(),
        'tensors':[a.tolist() for a in tensors],'witness':witness,
        'all_branch_vectors':complex_rows(actual['branch_vectors']),
        'independent_branch_vectors':complex_rows(expected),'all_Born_probabilities':actual['probabilities'].tolist(),
        'full_absolute_branch_residual':residual,'bond_leakage':actual['bond_leakage'],
        'Born_norm':actual['norm'],'independent_dense_concentration_eigenvalue':largest,
        'independent_band_integral':reference.band_quadrature_confidence(window,spec.half_width_cycles),
        'conditional_single_trial_plan':plan,'confidence_plan_refusal':refusal,
        'three_fresh_saved_CPU_sample_trials':samples,'whole_three_trial_resources':source_resources(program,3),
        'three_trial_scalar_median_not_a_claimed_circular_confidence_certificate':True}

def generate(output):
    output=Path(output).resolve()
    if output.exists():raise ValueError('output must be a new directory')
    output.mkdir(parents=True)
    started=time.monotonic();cases=[]
    for bits,bond,phase,prep in [(2,4,.3,'eigen'),(3,4,0.,'eigen'),(5,4,.3,'eigen'),
                               (6,4,.3,'eigen'),(6,2,.3,'eigen'),(5,4,.37,'coherent')]:
        name=f'm{bits}-bond{bond}-{prep}-{str(phase).replace(".","p")}'
        program,case=study_case(bits,bond,phase,prep)
        directory=output/name;directory.mkdir()
        (directory/'program.json').write_bytes(data(program));(directory/'result.json').write_bytes(data(case))
        (directory/'source.qasm').write_text(qasm3(program))
        cases.append({'name':name,'phase_bits':bits,'bond_limit':bond,'preparation':prep,
                      'full_branch_residual':case['full_absolute_branch_residual'],
                      'clock_qubits':program['resources']['clock_qubits'],
                      'resources':program['resources'],'confidence_plan_refusal':case['confidence_plan_refusal']})
        if bits==2:(output/'small-circuit.svg').write_bytes(svg_rounds(program))
    large=[]
    for bits,data_qubits in [(8,1),(10,1),(12,1),(16,1),(6,4),(6,16),(6,64)]:
        spec=ClockSpec(bits,1.5/(1 << bits),4)
        _,tensors,witness=make_clock(spec);program=build_program(tensors,.3,data_qubits)
        name=f'm{bits}-data{data_qubits}';directory=output/name;directory.mkdir()
        (directory/'program.json').write_bytes(data(program));(directory/'source.qasm').write_text(qasm3(program))
        (directory/'witness.json').write_bytes(data(witness))
        large.append({'name':name,'phase_bits':bits,'data_qubits':data_qubits,
                      'resources':program['resources'],'witness':witness,
                      'classification':'generated-only; no full quantum branch simulation or physical estimate'})
    refusal=[]
    for spec in [ClockSpec(6,3/64,1),ClockSpec(8,5/256,4)]:
        _,_,w=make_clock(spec)
        try:repeated_confidence_plan(spec,w,total_failure=1e-12,
                                    synthesis_TV_allowance=0.,numeric_realization_TV_allowance=0.,physical_fault_budget=0.)
        except ValueError as e:refusal.append({'phase_bits':spec.phase_bits,'bond':spec.bond_limit,'reason':str(e)})
        else:raise ValueError('strict confidence diagnostic unexpectedly admitted')
    study={'schema':'openquantum.dpss_mps.study.v1','cases':cases,'generated_only_scaling':large,
           'retained_confidence_refusals':refusal,'all_six_complete_case_outputs_retained':True,
           'actual_fresh_CPU_categorical_trials':18,'actual_hardware_or_native_QDK_GPU_jobs':0,
           'real_Jupyter_execution':False,'formal_proof_reproduced':False,
           'confidence_scope':'continuous ideal dither/IID/input and realization promises; CPU PRNG and numerical witnesses are separate',
           'physical_scope':'complete logical source/reset/feedback/readout counts; unsynthesized rotations and physical factories/routing remain pending'}
    (output/'study.json').write_bytes(data(study))
    maximum=max(row['full_branch_residual'] for row in cases)
    (output/'summary.md').write_text(f'The bounded producer retained six complete circuit cases, seven generation-only size sources and two strict-confidence refusals. The largest absolute complex branch residual was `{maximum:.4g}`. All 18 seeded CPU trials and their raw Born tables remain saved; no hardware draw or physical estimate is claimed.\n')
    import matplotlib
    matplotlib.use('Agg')
    matplotlib.rcParams['svg.hashsalt']='openquantum-dpss-mps-v1'
    import matplotlib.pyplot as plt
    baseline=json.loads((output/'m6-bond4-eigen-0p3/result.json').read_text())
    fig,axes=plt.subplots(1,2,figsize=(10,3.2))
    axes[0].plot(baseline['target_coefficients'],label='classical DPSS')
    axes[0].plot(baseline['MPS_coefficients'],ls='--',label='MPS source target')
    axes[0].set(xlabel='clock coordinate',ylabel='amplitude');axes[0].legend(frameon=False)
    axes[1].bar(np.arange(64)/64,baseline['all_Born_probabilities'],width=.012,color='#367d82')
    axes[1].set(xlabel='phase word / 64',ylabel='checked Born probability')
    fig.tight_layout();fig.savefig(output/'clock-and-phase.svg',metadata={'Date':None});plt.close(fig)
    for relative in SOURCE_FILES:
        raw=(ROOT/relative).read_bytes();destination=output/'code'/relative;destination.parent.mkdir(parents=True,exist_ok=True);destination.write_bytes(raw)
    from importlib.metadata import version
    (output/'environment.json').write_bytes(data({'python':platform.python_version(),
        'packages':{n:version(n) for n in ['numpy','scipy','qiskit','matplotlib']},'backend':'CPU NumPy literal primitive interpreter',
        'sources_are_working_tree_hashes_not_a_commit_membership_claim':True}))
    (output/'LICENSE.txt').write_bytes((ROOT/'LICENSE').read_bytes())
    (output/'README.md').write_text('Original bounded DPSS/MPS source and saved science. Large rows are generated-only.\n'
        'The control is prepared by small explicit real Givens/parity circuits; no full-table quantum loader.\n'
        'Classical DPSS coefficient/SVD work remains O(2^m) storage/time-scale.\n'
        'Native T synthesis, physical reset/control/factories and true Jupyter execution are not established.\n'
        'Use the standalone verifier with the manifest and archive hashes published with this packet.\n')
    payloads={p.relative_to(output).as_posix():{'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
              for p in sorted(output.rglob('*')) if p.is_file()}
    if sum(x['bytes'] for x in payloads.values())>32*1024*1024:raise ValueError('retained payload cap exceeded')
    manifest={'schema':'openquantum.dpss_mps.packet.v1','payloads':payloads,
              'scope':'immutable original CPU source/record packet; no kernel/native/physical/publication acceptance'}
    (output/'manifest.json').write_bytes(data(manifest))
    with zipfile.ZipFile(output/'packet.zip','w',compression=zipfile.ZIP_DEFLATED) as archive:
        for relative in sorted(list(payloads)+['manifest.json']):
            info=zipfile.ZipInfo(relative,date_time=(2026,11,19,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED
            archive.writestr(info,(output/relative).read_bytes())
    return {'cases':len(cases),'large_sources':len(large),'confidence_refusals':len(refusal),
            'payloads':len(payloads),'seconds':time.monotonic()-started,
            'manifest_sha256':hashlib.sha256((output/'manifest.json').read_bytes()).hexdigest(),
            'archive_sha256':hashlib.sha256((output/'packet.zip').read_bytes()).hexdigest()}

def generate_only(output,phase_bits,data_qubits,bond,NW,phase):
    if type(phase_bits) is not int or not 2<=phase_bits<=20:raise ValueError('phase bits outside coefficient admission')
    spec=ClockSpec(phase_bits,NW/(1 << phase_bits),bond)
    _,tensors,witness=make_clock(spec);program=build_program(tensors,phase,data_qubits)
    output=Path(output)
    if output.exists():raise ValueError('generation-only output must be new')
    output.mkdir(parents=True)
    (output/'program.json').write_bytes(data(program));(output/'witness.json').write_bytes(data(witness))
    (output/'source.qasm').write_text(qasm3(program))
    status={'schema':'openquantum.dpss_mps.generation_only.v1','phase_bits':phase_bits,
            'data_qubits':data_qubits,'clock_qubits':program['resources']['clock_qubits'],
            'resources':program['resources'],'small_stage_operator_checks_only':True,
            'full_trial_statevector_or_sampling_executed':False,'native_physical_or_formal_acceptance':False}
    (output/'generation-status.json').write_bytes(data(status));return status

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--no-sim',action='store_true');p.add_argument('--phase-bits',type=int,default=12)
    p.add_argument('--data-qubits',type=int,default=1);p.add_argument('--bond',type=int,default=4)
    p.add_argument('--NW',type=float,default=1.5);p.add_argument('--phase',type=float,default=.3)
    a=p.parse_args()
    custom=('--phase-bits','--data-qubits','--bond','--NW','--phase')
    if not a.no_sim and any(arg.split('=')[0] in custom for arg in sys.argv[1:]):
        p.error('explicit size/window parameters require --no-sim; default mode runs the fixed complete study')
    print(json.dumps(generate_only(a.output,a.phase_bits,a.data_qubits,a.bond,a.NW,a.phase)
                     if a.no_sim else generate(a.output),sort_keys=True))
