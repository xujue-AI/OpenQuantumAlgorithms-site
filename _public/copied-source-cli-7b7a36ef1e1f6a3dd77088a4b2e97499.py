"""One exact original n3-s6-r8/R2952 procedural-fidelity plan; external inputs."""
from __future__ import annotations
import argparse, gzip, hashlib, importlib.metadata, json, sys
from fractions import Fraction
from pathlib import Path

R=2952
ID='suzuki-original-n3-s6-r8-R2952-procedure-20261126'
CAP=157286
EXPANDED_CAP=64*1024*1024
FINAL_RESERVE=32768
PINS={
 'assets/generated/simulation/suzuki/manifest.json':'56b52ffa3729df2e4ba2ad6a5df67e61654df54b7654e97bbabe84f6199a0b8e',
 'assets/generated/simulation/suzuki/n3-s6-r8/record.json':'d03f38ec66a1f718f933dc2bc45ac6d625d10d46aaed2e1d1b91ec1749b89269',
 'assets/generated/simulation/suzuki/n3-s6-r8/measured-trial.qasm':'39cc02a1b950978a423c9e79fa4c09b871dc954d87139bd14c92ce07112ad13f',
 'src/openquantum/conditional_surface_resources.py':'f286f19333aec7085b6bc60c09b1b23aabc913586e68bf4f6be2a731961b3198',
 'src/openquantum/conditional_surface_workloads.py':'f68e02de03faedc3f9fcc5dcc1dbae01e5747370f6a18668d298531d6eb8aa30',
 'src/openquantum/__init__.py':'af9ea652a9f24962c7808f9155735420b5444f530a0431951b87922ffd9f9663',
 'src/openquantum/grover.py':'cd637cd2373c79bc2ad97566f83d70c2953034ff7ded2a37805818e7d942bf21',
 'requirements-lock.txt':'6a74e5959e5b64c95e820aad7032b4240747cb92541878ea72c9cc55b86a3088',
 'downloads/baseline-instrument-v5/manifest.json':'655a9c72dd76768a23c996dfa3827af46ccb76f6d58816c3c5a14b77e37c1239',
 'downloads/baseline-instrument-v5/code/conditional_model.py':'c05cdebb60390dc5d404e4af2057257b4b5f583f25feafd608fc1b5bc872a6fc',
 'downloads/baseline-instrument-v5/code/model/frozen-physics.json':'6ab9a350af29ece3ad5ca15fd1752f5fe25604c51e3b47d0a2d7230ca59b9988',
 'downloads/baseline-instrument-v5/code/src/openquantum/instrument_resources.py':'fb8893b8db2ebfe142168e893c630cf5c00aa51d1772fc2cf0b9e9024ce0d863',
 'downloads/baseline-instrument-v5/code/assets/generated/instrument-resources/damping-Z/report.json':'7b6a81da033ef2015132e346752ce0a94c7fba29628730b11547156a81cda6f4',
 'downloads/baseline-instrument-v5/code/assets/generated/instrument-resources/lindblad-Z/report.json':'80188830b9bca6c96ac58dcd7406f9bc00370205b455338bb445a35e6207817f',
 'downloads/baseline-instrument-v5/code/assets/generated/instrument-resources/thermal-X/report.json':'2447b61a6c36a393d02683242a544e68105c0a9ac43cda7ca7270374678fbae5',
 'downloads/baseline-instrument-v5/code/assets/generated/instrument-resources/thermal-Z/report.json':'d78d8d06e5c85812a02604e1fabfb951a0121613a8b656bda314c4e4e9563b75'}

def enc(x): return (json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()
def pin(p):
 b=Path(p).read_bytes(); return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def new_inventory(root,data):
 paths={p for base in (data,root/'.cache/suzuki-original-2952-20261126') if base.exists() for p in base.rglob('*') if p.is_file()}
 for p in (root/'scripts/suzuki_original_2952.py',Path(__file__),root/'fragments/resources/20261126/suzuki-original-2952-procedure.md',root/'fragments/resources/20261126/suzuki-original-2952-map.json'):
  if p.is_file():paths.add(p.resolve())
 return {str(p.resolve()):p.stat().st_size for p in paths}
def bounded_write(p,b,root,data):
 p=Path(p);before=new_inventory(root,data)
 projected=sum(before.values())-before.get(str(p.resolve()),0)+len(b)
 if projected>CAP-FINAL_RESERVE:raise ValueError('Inclusive byte cap would consume the32KiB final map/STOP/receipt reserve')
 p.write_bytes(b)
def save(p,x,root,data):
 b=enc(x)
 if len(b)>EXPANDED_CAP:raise ValueError('Selected expanded JSON exceeds64MiB')
 bounded_write(p,gzip.compress(b,mtime=0),root,data)
def load(p):
 p=Path(p)
 if str(p).endswith('.gz'):
  with gzip.open(p,'rb') as stream:b=stream.read(EXPANDED_CAP+1)
 else:
  with p.open('rb') as stream:b=stream.read(EXPANDED_CAP+1)
 if len(b)>EXPANDED_CAP:raise ValueError('Selected expanded JSON exceeds64MiB')
 return json.loads(b)
def checked_pins(root):
 for name,digest in PINS.items():
  if pin(root/name)['sha256']!=digest: raise ValueError('Pinned external dependency mismatch: '+name)
 versions={name:importlib.metadata.version(name) for name in ('qiskit','numpy','scipy','matplotlib','qdk')}
 if sys.version_info[:3]!=(3,12,14) or versions!={'qiskit':'2.6.2','numpy':'2.5.4','scipy':'1.18.1','matplotlib':'3.11.2','qdk':'1.34.0'}:
  raise ValueError('Pinned Python3.12.14/requirements-lock environment required')
 return versions
def checked(root):
 checked_pins(root)
 sys.path.insert(0,str(root/'src'))
 from openquantum import conditional_surface_resources as core
 from openquantum.conditional_surface_workloads import price_workload
 return core,price_workload

def preflight(root,data,out=None,build=False):
 root=root.resolve();data=data.absolute()
 for path in (data,out) if out is not None else (data,):
  cursor=path.absolute()
  while cursor!=cursor.parent:
   if cursor.is_symlink():raise ValueError('No redirected output paths')
   cursor=cursor.parent
 data=data.resolve(strict=False)
 if out is not None:out=out.resolve(strict=False)
 protected=[root/name for name in ('src','scripts','tests','algorithms','references','downloads','fragments','.git','.cache')]
 for path in (data,out) if out is not None else (data,):
  path=path.resolve(strict=False)
  if any(path==base or base in path.parents for base in protected):raise ValueError('Protected old/source output path')
  generated=root/'assets/generated'
  allowed=generated/'suzuki-original-2952-20261126'
  if (path==generated or generated in path.parents) and path!=allowed and allowed not in path.parents:
   raise ValueError('This onecase may not write another old artifact tree')
 if build:
  if data.exists() or not data.parent.is_dir():raise ValueError('Fresh dedicated data directory with existing parent required')
 else:
  if not data.is_dir():raise ValueError('Existing exact current checkpoint directory required')
 if out is not None and (out.exists() or out.parent!=data or not out.parent.is_dir()):
  raise ValueError('Fresh copied-replay receipt must be inside the exact data directory')
 return data
def journal(root,data,phase,stage):
 bounded_write(data/(phase+'-stage.json'),enc({'phase':phase,'stage':stage,'id':ID,'R':R,
  'checkpoint_decoded':True,'model_invocation_intent':True,
  'observed_model_return':stage in ('model_returned','model_completed'),
  'current_priced_record_saved':phase=='current' and stage=='model_completed',
  'copied_replay_receipt_saved':phase=='copied' and stage=='model_completed',
  'bound_current_priced_record_exists':phase=='copied' and stage=='model_completed'}),root,data)

def request(root):
 core,_=checked(root)
 old=load(root/'assets/generated/simulation/suzuki/n3-s6-r8/record.json')
 manifest=load(root/'assets/generated/simulation/suzuki/manifest.json')
 for name in ('record.json','measured-trial.qasm'):
  if pin(root/'assets/generated/simulation/suzuki/n3-s6-r8'/name)!=manifest['files']['n3-s6-r8/'+name]:
   raise ValueError('Original manifest/source binding mismatch')
 ledger=old['logical_ledger']; proposal=ledger['planned_sampling_contract']
 h=ledger['hamiltonian']
 if (old['case_id'],h['qubits'],h['coupling_exact'],h['x_field_exact'],h['z_field_exact'],ledger['time_exact'],ledger['order'],ledger['repetitions'],ledger['initial_basis'])!=('n3-s6-r8',3,'1','7/10','0','1',6,8,0):
  raise ValueError('Only the exact original source is allowed')
 if (proposal['required_trials_hoeffding'],proposal['epsilon_stat'],proposal['eta_stat'])!=(R,.05,.05):
  raise ValueError('Original proposal budget changed')
 source=core.read_primitive_qasm(root/'assets/generated/simulation/suzuki/n3-s6-r8/measured-trial.qasm')
 counts=dict(source['source_event_counts']); counts['reset']=counts.pop('initial_reset')
 if counts!=ledger['complete_measured_primitive_counts']:raise ValueError('Exact original source counts differ')
 eta=Fraction(1,2000*R)
 services={'controller_bootstrap':65536,'input_root_160bit_source_build_allocate_export':32000000,
  'original_program_load_hash_decode':4*67375+128*3006,
  'complete_cached_rotation_word_compiler':1400*65536,
  'readout_store_scan_signed_accumulate':R*(64*3+64*13),
  'exact_denominator2952_fraction_and_output_delivery':65536}
 scope='Complete original proposed R2952 fresh-known-zero/full3-bitstring Born instrument of the exact archived binary64 n3-s6-r8 source, with g(b)=sum_i(1-2q0_i)/2952. Not H-dynamics accuracy or executed confidence.'
 assumptions=['Uniform whole-trial unitary norm error<=1/5904000; this conditional synthesis premise is not a verified word/error certificate.',
  'Complete input/root/source-build, cached-loader/compiler and readout/fraction-mean services finish within the charged word-service clocks and 16MiB workspace, each at whole-instrument TV<=1/2000. Deadlines/allocator/compiler correctness are included.',
  'The frozen whole-program physical/factory failure-event coupling bounds arbitrary output changes by1/400+1/400. No per-shot marginal or independent-error cancellation is inferred.',
  'Reference rotations are the archived binary64 operands. Mathematical-root representation bounds and old numerical tests are provenance, not new source fidelity losses or H-error certificates.']
 budget={'metric':'implemented_procedure_fidelity','scope':scope,'absolute_error_target':'1/100','total_failure_target':'1/100','combined_error_and_failure_target':'1/100',
  'error_allocations':{'synthesis_output':'1/2000','input_source_service':'1/2000','loader_compiler_service':'1/2000','readout_mean_service':'1/2000'},
  'failure_allocations':{'physical':'1/400','factory_availability':'1/400'},'assumptions':assumptions,
  'whole_law_mapping':{'synthesis':'R2952 times the uniform whole-trial norm bound1/5904000, TV multiplier1; total1/2000 by instrument hybrid telescoping.',
   'services':'Three complete instrument/service TV premises1/2000 each, including full setup/compilation/mean, not marginal errors.',
   'hardware':'Whole-program arbitrary-output-change failure coupling1/400+1/400 under frozen profile/factory premises.',
   'combined_bound_exact':'7/1000','no_averaging_or_independence_cancellation':True}}
 original={'epsilon_stat':.05,'eta_stat':.05,'original_proposal':proposal,'measurement_execution':old['measurement_execution'],
  'stored_validation':{'observable_bias':old['validation']['observable_bias'],'formal_certificate':False},
  'H_accuracy_and_full_confidence_established':False,'original_proposal_unexecuted':True}
 return {'id':ID,'family':'suzuki','n':3,'status':'fixed_budget_execution_diagnostic','diagnostic_only':True,
  'original_target_met':False,'original_target_status':'Original R2952 independent-readout proposal remains unexecuted; H/synthesis/physical allocations and full confidence unproved.',
  'accuracy':original,'original_accuracy':original,'task':{'case_id':'n3-s6-r8','hamiltonian':h,'time_exact':'1','order':6,'repetitions':8,'initial_basis':0,'R':R},
  'procedure_contract':{'scope':scope,'reference_boundary':'Original archived measured program repeated with all original reset/preparation/gates/readout, not a replan or all36 cases.',
   'proposal_selector':'/logical_ledger/planned_sampling_contract','source_selector':'/logical_ledger',
   'all_old_status_and_quota_preserved':True,'old_r258_R12144_not_substitute':True,
   'g_definition':'Exact rational empirical numerator sum_i(1-2q0_i) divided by2952; not generally dyadic and not a retained CPU expectation.',
   'negative_Strang_substeps_per_trial':64,'root_bisection_bits_provenance':160,
   'literal_binary64_source_reference':True,'fidelity_scope_authoritative_over_generic_core_text':True},
  'source_classes':[{'source':source,'complete_attempts':R,'postprocessing_decisions':0,
    'synthesis_operator_allowance_exact':str(eta),'accuracy':{'assumptions':assumptions},
    'metric_mapping':{'output_metric':'Complete R2952 bitstring/empirical-mean TV','multiplier_exact':'1','composition_multiplier_exact':str(R),
      'output_allowance_exact':'1/2000','budget_domain':'error','category':'synthesis_output',
      'proof_or_conditional_premise':'Unitary trace-distance and complete-instrument hybrid telescoping. One exact source repeated2952times; uniform whole-trial error1/5904000 is assumed, never divided byR again or treated as a per-rotation bound.'}}],
  'complete_attempts':R,'postprocessing_decisions':sum(services.values()),'execution_diagnostic_budget':budget,
  'classical_work':{'charged_word_service_slots':services,'total':sum(services.values()),
   'clock_premise':'Each complete listed bounded word/byte/root/allocator/compiler/decoder service fits its charged frozen controller reaction slots. Not measured CPU opcodes/timing or an actual compilation certificate.',
   'compiler_premise':'Compile one cached exact source program with all1400 signed RX/RZ requests,65536 charged word slots each, within the complete uniform norm allowance and 1/2/4 mean-fit T-demand hypotheses; no synthesis is executed.',
   'storage':{'source_program_bytes':67375,'complete_service_workspace_bytes':16*1024*1024,'full_readout_bits':3*R,'signed_accumulator_bits':13,'denominator_bits':12,
    'scope':'Complete declared allocator/root/compiler/cache/input/readout service reservation; conditional fit, not Python RSS or physical classical area.'}},
  'source_counts_per_trial':counts,'source_counts_all_R':{k:v*R for k,v in counts.items()},
  'source_or_science_producer_calls':0,'new_physical_measurements_samples_states_channels_or_native_synthesis':0,
  'external_pinned_dependencies':{k:{'path':k,**pin(root/k)} for k in PINS}}

def build(root,out):
 out=preflight(root,out,build=True)
 out.mkdir(parents=True)
 _,price=checked(root)
 raw=request(root);save(out/'request.json.gz',raw,root,out)
 decoded=load(out/'request.json.gz')
 journal(root,out,'current','source_counted_checkpoint_decoded_invocation_intent')
 priced=price(decoded,source_root=root)
 journal(root,out,'current','model_returned')
 save(out/'record.json.gz',priced,root,out)
 bounded_write(out/'copied-source-cli.py',Path(__file__).read_bytes(),root,out)
 journal(root,out,'current','model_completed')
 return {'raw':pin(out/'request.json.gz'),'priced':pin(out/'record.json.gz'),'copied_cli':pin(out/'copied-source-cli.py')}

def replay(root,data,out):
 if out is None:raise ValueError('Replay requires an explicit fresh receipt path')
 data=preflight(root,data,out=out)
 out=out.resolve(strict=False)
 _,price=checked(root)
 raw=request(root);current=load(data/'request.json.gz')
 if enc(raw)!=enc(current):raise ValueError('Copied source/count/input/status differs')
 save(data/'copied-request.json.gz',raw,root,data)
 decoded=load(data/'copied-request.json.gz')
 journal(root,data,'copied','source_counted_checkpoint_decoded_invocation_intent')
 priced=price(decoded,source_root=root);prior=load(data/'record.json.gz')
 journal(root,data,'copied','model_returned')
 if enc(priced)!=enc(prior):raise ValueError('Full copied priced record differs')
 save(out,{'status':'passed','id':ID,'R':R,'same_raw_source_counts_inputs_and_proposal':True,
   'same_full_physical_and_budget_arithmetic':True,'source_signature':raw['source_classes'][0]['source']['source_signature'],
   'raw_semantics_sha256':hashlib.sha256(enc(raw)).hexdigest(),'full_priced_semantics_sha256':hashlib.sha256(enc(priced)).hexdigest(),
   'current_raw':pin(data/'request.json.gz'),'current_priced':pin(data/'record.json.gz'),'copied_raw':pin(data/'copied-request.json.gz'),
   'external_assets_deduplicated':True,'copied_cli':pin(Path(__file__)),'no_source_producer_science_or_native_calls':True},root,data)
 journal(root,data,'copied','model_completed')
 return pin(out)

def verify(root,data):
 preflight(root,data);checked_pins(root)
 raw=load(data/'request.json.gz');row=load(data/'record.json.gz');copy=load(data/'copied-replay.json.gz')
 assert raw['task']==row['task'] and row['task']['R']==R
 assert row['complete_attempts']==R and len(row['source_classes'])==1
 assert row['source_counts_all_R']=={'cx':4723200,'rx':1771200,'rz':2361600,'reset':8856,'measure':8856}
 assert row['source_classes'][0]['metric_mapping']['composition_multiplier_exact']==str(R)
 assert row['execution_diagnostic_budget_check']['combined_execution_bound_exact']=='7/1000'
 assert row['original_accuracy']['original_proposal_unexecuted'] and row['original_statistical_confidence_accepted'] is False
 assert copy['status']=='passed' and copy['same_full_physical_and_budget_arithmetic']
 assert copy['current_raw']==pin(data/'request.json.gz') and copy['current_priced']==pin(data/'record.json.gz')
 assert copy['copied_raw']==pin(data/'copied-request.json.gz') and copy['copied_cli']==pin(data/'copied-source-cli.py')
 assert pin(data/'copied-source-cli.py')==pin(Path(__file__))
 assert copy['raw_semantics_sha256']==hashlib.sha256(enc(raw)).hexdigest()
 assert copy['full_priced_semantics_sha256']==hashlib.sha256(enc(row)).hexdigest()
 assert load(data/'copied-request.json.gz')==raw
 for phase in ('current','copied'):
  progress=load(data/(phase+'-stage.json'))
  assert progress['phase']==phase and progress['id']==ID and progress['R']==R and progress['stage']=='model_completed'
  assert progress['checkpoint_decoded'] and progress['model_invocation_intent'] and progress['observed_model_return']
  assert progress['current_priced_record_saved']==(phase=='current')
  assert progress['copied_replay_receipt_saved']==progress['bound_current_priced_record_exists']==(phase=='copied')
 assert sum(new_inventory(root,data).values())<=CAP
 assert len(row['physical_scenarios'])==6
 for scenario in row['physical_scenarios']:
  assert scenario['estimate']['complete_attempts']==R and scenario['estimate']['source_class_count']==1
  for point in scenario['estimate']['all_feasible_points']+scenario['estimate']['refused_candidates']:
   assert point['class_ledgers'][0]['complete_attempts']==R
   assert point['global_postprocessing_decisions']==row['postprocessing_decisions']
 return {'status':'passed','saved_checks_only':True,'no_project_imports_or_model_calls':True,'R':R,'scenarios':6,'copies_equal':True,'new_inclusive_bytes':sum(new_inventory(root,data).values()),'cap_bytes':CAP}

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('mode',choices=('build','replay','verify'));p.add_argument('--root',type=Path,required=True);p.add_argument('--data',type=Path,required=True);p.add_argument('--out',type=Path)
 a=p.parse_args()
 if a.mode=='replay' and a.out is None:p.error('replay requires --out before any source/model operation')
 result=build(a.root,a.data) if a.mode=='build' else replay(a.root,a.data,a.out) if a.mode=='replay' else verify(a.root,a.data)
 print(json.dumps(result,sort_keys=True),flush=True)
