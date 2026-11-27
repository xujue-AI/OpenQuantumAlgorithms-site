# SPDX-License-Identifier: MIT
"""Fresh bounded symplectic-CPF4 study or source-only generation."""
from __future__ import annotations
import argparse,csv,hashlib,importlib.metadata,json,os,platform,stat,sys,time
from fractions import Fraction as F
from pathlib import Path
import numpy as np
from qiskit.quantum_info import Operator
import cpf4 as m

MAX_FILES=128
MAX_BYTES=64*1024*1024
MAX_MODEL_BYTES=64*1024
VERSIONS={'qiskit':'2.6.2','numpy':'2.5.4','scipy':'1.18.1','matplotlib':'3.11.2'}


def load_model(path):
    """Bounded exact JSON input; no symlink ancestors or implicit oracles."""
    path=Path(path)
    if '..'in path.parts:raise ValueError('Literal model path without parent traversal required')
    absolute=path if path.is_absolute()else Path.cwd()/path
    directory=os.open('/',os.O_RDONLY|os.O_DIRECTORY)
    try:
        for part in absolute.parts[1:-1]:
            successor=os.open(part,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=directory)
            os.close(directory);directory=successor
        descriptor=os.open(absolute.name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=directory)
        try:
            info=os.fstat(descriptor)
            if not stat.S_ISREG(info.st_mode)or info.st_size>MAX_MODEL_BYTES:
                raise ValueError('Bounded regular model file required')
            with os.fdopen(descriptor,'rb',closefd=False)as stream:raw=stream.read(MAX_MODEL_BYTES+1)
            if len(raw)>MAX_MODEL_BYTES:raise ValueError('Model JSON size exceeds 64 KiB')
        finally:os.close(descriptor)
    except OSError as error:
        raise ValueError('Literal regular model path with no symlinks required')from error
    finally:os.close(directory)
    def pairs(values):
        result={}
        for key,value in values:
            if key in result:raise ValueError('Duplicate model JSON key')
            result[key]=value
        return result
    def reject_float(_):raise ValueError('Model numbers must be integers or exact rational strings')
    try:
        value=json.loads(raw.decode('utf8'),object_pairs_hook=pairs,
                         parse_float=reject_float,parse_constant=reject_float)
    except (UnicodeDecodeError,json.JSONDecodeError,RecursionError)as error:
        raise ValueError('Bounded UTF-8 model JSON required')from error
    required={'n','A','B'};allowed=required|{'access_backend','inner_steps'}
    if type(value)is not dict or not required<=set(value)or set(value)-allowed:
        raise ValueError('Model JSON fields must be n,A,B and optional access_backend,inner_steps')
    return m.Model(**value)


def source_model(args):
    if args.model_json is not None:
        if not args.source_only:raise ValueError('--model-json requires --source-only')
        return load_model(args.model_json)
    return m.chain(args.n,args.alpha)


def general_access_profiles():
    """Fixed controls declared before numerical outcome inspection."""
    models=[('noncommuting-A',m.Model(2,(('IX','1/2'),('IZ','3/4')),(('ZX','1/5'),),
                                      access_backend='s4-partitions')),
            ('noncommuting-B',m.Model(2,(('ZX','3/4'),),(('IX','1/5'),('IZ','3/10')),
                                      access_backend='s4-partitions')),
            ('noncommuting-A-and-B',m.Model(2,(('IX','1/2'),('IZ','3/4')),(('YI','1/5'),('ZZ','1/10')),
                                            access_backend='s4-partitions')),
            ('explicit-scalar-phase',m.Model(1,(('I','1/3'),),(('I','1/5'),),
                                             access_backend='s4-partitions'))]
    return [(name,model,'-1/4'if name=='explicit-scalar-phase'else'1/2',2,method)
            for name,model in models for method in ['s4','cpf4']]


class Writer:
    def __init__(self,root):
        self.root=root.absolute();self.files={};self.total=0
        if self.root.exists()or self.root.is_symlink():raise ValueError('Use a fresh output directory')
        if self.root.is_relative_to(Path(__file__).resolve().parent):raise ValueError('Keep generated output outside source')
        self.root.mkdir(parents=True)
    def data(self,name,raw):
        if type(raw)is str:raw=raw.encode()
        p=self.root/name
        if name in self.files or len(self.files)>=MAX_FILES or self.total+len(raw)>MAX_BYTES:
            raise ValueError('Declared output count/bytes exceeded')
        p.parent.mkdir(parents=True,exist_ok=True)
        with p.open('xb')as f:f.write(raw)
        self.files[name]={'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()};self.total+=len(raw)
    def json(self,name,value):self.data(name,json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+'\n')


def module_pins():
    here=Path(__file__).resolve().parent
    return {name:{'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
            for name in ['cpf4.py','generate_cpf4.py','test_cpf4.py','test_access.py','test_cli.py','pytest.ini']
            if (raw:=(here/name).read_bytes())is not None}


def matrix_fields(array):return {'real':np.asarray(array).real.tolist(),'imag':np.asarray(array).imag.tolist()}


def study_case(writer,index,model,time_value,repetitions,method):
    started=time.monotonic();record=m.check_case(model,time_value,repetitions,method)
    source=m.evolution(model,time_value,repetitions,method);actual=np.asarray(Operator(source).data)
    a,b=m.independent_parts(model);delta=F(time_value)/repetitions
    step=m.independent_word(model,m.suzuki_word(),delta);reference=np.linalg.matrix_power(step,repetitions)
    if method=='cpf4':
        g=m.independent_word(model,m.corrector_word(),delta);reference=g@reference@g.conj().T
    from scipy.linalg import expm
    exact=expm(-1j*float(F(time_value))*(a+b))
    if np.max(np.abs(actual-reference))>2e-11:raise AssertionError('Recorded full matrices differ')
    record.update(case_id=f'case-{index:02d}',elapsed_seconds=time.monotonic()-started,
                  matrices={'primitive_operator':matrix_fields(actual),'independent_word_operator':matrix_fields(reference),
                            'exact_evolution':matrix_fields(exact)},
                  floating_backend_roundoff_certificate=False,physical_estimate=None)
    writer.json(f'cases/case-{index:02d}.json',record)
    writer.data(f'cases/case-{index:02d}.qasm',m.dump_qasm(m.complete_trial(model,time_value,repetitions,method)))
    return record


def figures(writer,rows,primary):
    import matplotlib
    matplotlib.use('Agg');matplotlib.rcParams['svg.hashsalt']='openquantum-cpf4'
    import matplotlib.pyplot as plt
    figure,axes=plt.subplots(1,2,figsize=(10,4))
    for alpha,style in [('1','-'),('1/5','--'),('1/20',':')]:
        for method,colour in [('s4','#64748b'),('cpf4','#0e7490')]:
            chosen=[r for r in rows if r.get('profile_alpha')==alpha and r['ledger']['method']==method
                    and r['ledger']['time_exact']=='1/2'and r['ledger']['repetitions']in [1,2,4,8]]
            x=[r['ledger']['repetitions']for r in chosen]
            axes[0].loglog(x,[r['full_operator_error']for r in chosen],style+'o',color=colour,label=f'{method}; alpha={alpha}')
            axes[1].loglog([r['ledger']['actions']for r in chosen],[r['full_operator_error']for r in chosen],style+'o',color=colour)
    axes[0].set(xlabel='Repeated fourth-order steps',ylabel='Observed operator norm error')
    axes[1].set(xlabel='Complete-trial primitive actions',ylabel='Observed operator norm error')
    axes[0].legend(fontsize=7);figure.tight_layout()
    for suffix in ['svg','png']:
        import io
        buf=io.BytesIO();figure.savefig(buf,format=suffix,dpi=150,metadata={'Date':None}if suffix=='svg'else {})
        writer.data('error-work.'+suffix,buf.getvalue())
    plt.close(figure)
    circuit=m.complete_trial(m.chain(2),repetitions=1)
    drawn=circuit.draw('mpl',fold=45,style={'fontsize':7})
    for suffix in ['svg','png']:
        import io
        buf=io.BytesIO();drawn.savefig(buf,format=suffix,dpi=130,bbox_inches='tight',metadata={'Date':None}if suffix=='svg'else {})
        writer.data('small-complete-circuit.'+suffix,buf.getvalue())
    plt.close(drawn)
    writer.data('small-complete-circuit.txt',str(circuit.draw('text',fold=110)))


def run(args):
    custom_model=source_model(args)if args.source_only or args.model_json is not None else None
    if sys.version_info[:3]!=(3,12,14):raise ValueError('Use locked Python3.12.14')
    actual={name:importlib.metadata.version(name)for name in VERSIONS}
    if actual!=VERSIONS:raise ValueError('Locked dependency versions required')
    before=module_pins();writer=Writer(args.output);started=time.monotonic()
    certificate=m.exact_series_certificate();writer.json('free-word-certificate.json',certificate)
    if args.source_only:
        model=custom_model;ledger=m.ledger(model,args.time,args.steps,args.method)
        writer.json('source-only.json',{'ledger':ledger,'source_generated':True,'simulation_executed':False})
        writer.data('complete-trial.qasm',m.dump_qasm(m.complete_trial(model,args.time,args.steps,args.method)))
        count=0;rows=[]
    else:
        # Frozen before outcome inspection:24 main comparisons,8 controls,
        # two selected primary runs, two generic complex-Pauli controls and
        # one independently checked tiny circuit illustration, followed by
        # eight fixed constructed-partition/scalar-phase controls.
        profiles=[(m.chain(3,alpha),'1/2',r,method,alpha)
                  for alpha in ['1','1/5','1/20']for r in [1,2,4,8]for method in ['s4','cpf4']]
        profiles += [(m.chain(3,alpha),t,2,method,None)
                     for alpha,t in [('1/5','-1/4'),('1/5','0'),('0','1/2'),('1/5','1/4')]
                     for method in ['s4','cpf4']]
        primary={method:m.readout_contract(m.chain(3),method=method)for method in ['s4','cpf4']}
        primary_indices={'s4':len(profiles),'cpf4':len(profiles)+1}
        profiles += [(m.chain(3),'1/2',primary[method]['selected_steps']['repetitions'],method,None)for method in ['s4','cpf4']]
        generic=m.Model(3,(('YZI','1/3'),('IZY','-1/4')),
                        (('XII','1/5'),('IXI','2/7'),('IIX','-1/6')))
        profiles += [(generic,'-1/4',2,method,None)for method in ['s4','cpf4']]
        profiles += [(m.chain(2),'1/2',1,'cpf4',None)]
        access_start=len(profiles);access_profiles=general_access_profiles()
        profiles += [(model,t,r,method,None)for _,model,t,r,method in access_profiles]
        rows=[]
        for index,(model,t,r,method,alpha)in enumerate(profiles):
            record=study_case(writer,index,model,t,r,method);record['profile_alpha']=alpha;rows.append(record)
        writer.json('case-index.json',[{'id':r['case_id'],'method':r['ledger']['method'],
                                     'alpha':r['profile_alpha'],'time':r['ledger']['time_exact'],
                                     'repetitions':r['ledger']['repetitions']}for r in rows])
        writer.json('access-case-index.json',[{'profile':profile,'id':f'case-{access_start+offset:02d}',
          'model':model.as_dict(),'time_exact':t,'repetitions':r,'method':method,
          'exact_target':'exp(-i*time*(A+B)); primitive partition approximations are separately charged',
          'native_physical_formal_kernel_acceptance':False}
          for offset,(profile,model,t,r,method)in enumerate(access_profiles)])
        writer.json('primary-readout-plans.json',primary)
        # One actual seeded CPU sample population; no claim of a QPU or PRNG
        # confidence certificate. Every full bitstring is retained.
        primary_record=rows[primary_indices['cpf4']]
        assert primary_record['ledger']['method']=='cpf4'
        assert primary_record['ledger']['repetitions']==primary['cpf4']['selected_steps']['repetitions']
        p=np.array(primary_record['probabilities']);p=p/p.sum()
        rng=np.random.default_rng(731902);samples=rng.choice(8,size=primary['cpf4']['complete_trials'],p=p)
        sample_mean=float(np.mean(1-2*(samples&1)))
        writer.json('empirical-readout.json',{'source_case_id':primary_record['case_id'],'seed':731902,
          'full_bitstrings':samples.tolist(),'Z0_mean':sample_mean,'software_sampling_executed':True,
          'ideal_IID_confidence_is_external_premise':True,'PRNG_or_backend_rounding_certified':False,
          'quantum_trials_not_executed_on_hardware':True})
        catalog=[]
        for n in [2,3,4,8,16,32]:
            for method in ['s4','cpf4']:
                model=m.chain(n);ledger=m.ledger(model,repetitions=4,method=method)
                writer.data(f'scaling/n{n}-{method}-fixed.qasm',m.dump_qasm(m.complete_trial(model,repetitions=4,method=method)))
                catalog.append({'profile':'fixed-r4','n':n,'method':method,'ledger':ledger,
                                'source_generated':True,'simulation_executed':False})
                selected=m.selected_steps(model,method=method)
                if selected['accepted']:
                    ledger=m.ledger(model,repetitions=selected['repetitions'],method=method)
                    writer.data(f'scaling/n{n}-{method}-selected.qasm',m.dump_qasm(m.complete_trial(model,repetitions=selected['repetitions'],method=method)))
                    catalog.append({'profile':'operator-error1/200','n':n,'method':method,'selected':selected,
                                    'ledger':ledger,'source_generated':True,'simulation_executed':False})
                else:catalog.append({'profile':'operator-error1/200','n':n,'method':method,'selected':selected,
                                     'source_generated':False,'simulation_executed':False})
        writer.json('scaling.json',catalog)
        writer.data('scaling.csv','profile,n,method,repetitions,actions,depth,source_generated,simulation_executed\n'+
          ''.join(f"{r['profile']},{r['n']},{r['method']},{r.get('ledger',{}).get('repetitions','')},{r.get('ledger',{}).get('actions','')},{r.get('ledger',{}).get('dependency_depth','')},{r['source_generated']},False\n"for r in catalog))
        # Fixed negative controls against the actual compiled source word.
        model=m.chain(3);g=m.independent_word(model,m.corrector_word(),F(1,4));s=m.independent_word(model,m.suzuki_word(),F(1,4))
        target=g@s@s@g.conj().T
        writer.json('negative-boundary-controls.json',{'model':model.as_dict(),'time':'1/2','repetitions':2,
          'missing_boundary_norm':float(np.linalg.norm(s@s-target,2)),
          'wrong_sign_boundary_norm':float(np.linalg.norm(g.conj().T@s@s@g-target,2)),
          'boundary_cancellation_residual':float(np.max(np.abs(np.linalg.matrix_power(g@s@g.conj().T,2)-target)))})
        figures(writer,rows,primary);count=len(rows)
    after=module_pins()
    if before!=after:raise AssertionError('Source drift during producer')
    writer.json('summary.json',{'date':'2026-11-20','cases_executed':count,'source_only':args.source_only,
      'source_pins':before,'packages':actual,'Python':platform.python_version(),'machine':platform.machine(),
      'device':'CPU','numerical_type':'complex128; floating reference/SDK certificate not supplied',
      'base_repository_commit':'12d04e9c80cca7749655ce1d55eef72252e2bad5','current_new_source_is_uncommitted':True,
      'wall_seconds':time.monotonic()-started,'source_unchanged':True,'native_synthesis_physical_formal_kernel_publication':False})
    # This generated manifest authenticates scientific outputs only; public
    # packaging later creates a distinct complete source/figure closure.
    writer.data('manifest.json',json.dumps({'schema':'openquantum.cpf4.generated.v1','files':writer.files},indent=2,sort_keys=True)+'\n')
    return {'cases':count,'files':len(writer.files),'bytes':writer.total,'source_unchanged':True}


def build_parser():
    parser=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    parser.add_argument('--output',type=Path,required=True);parser.add_argument('--source-only',action='store_true')
    parser.add_argument('--n',type=int,default=3);parser.add_argument('--alpha',default='1/5')
    parser.add_argument('--time',default='1/2');parser.add_argument('--steps',type=int,default=4)
    parser.add_argument('--method',choices=['s4','cpf4'],default='cpf4')
    parser.add_argument('--model-json',type=Path,help='Exact bounded Pauli model JSON; requires --source-only')
    return parser


if __name__=='__main__':
    print(json.dumps(run(build_parser().parse_args()),sort_keys=True))
