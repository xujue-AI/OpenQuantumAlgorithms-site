# SPDX-License-Identifier: MIT
"""One source-bound finite spectral-CDF contract and certified batch decoder.

Pure standard library. The exact-denotation logical theorem assumes ideal
independent fair bits and fresh Born trials. Historical PCG records are replay
evidence, not a certified IID generator, hardware or sampler theorem. No SDK,
kernel, native/provider/GPU/remote process is imported or launched.
"""
from __future__ import annotations

from collections import Counter
from decimal import Decimal
from fractions import Fraction as F
import gzip
import hashlib
import json
import math
from pathlib import Path
import re
import struct
import time

import qmegs_finite as fm

MANIFEST_SHA = '7a2b7f2cba0879fe9169dadcd8478c9088663410ed400a1ee3124052ffba63a3'
DELTA, ETA, EPSILON, TAU = F(1,8), F(1,2), F(1,64), F(4,11)
NS, NB, M, L, Q = 8683, 73, 633859, 5, 31
MAX_SECONDS = 45
MAX_INPUT_BYTES = 64 * 1024 * 1024
Q_SCALE = 1 << 112

def rational(value):
    if isinstance(value, bool): raise ValueError('Boolean is not a scalar')
    return F.from_float(value) if isinstance(value, float) else F(value)

def unpack(value):
    return F(int(value['numerator_hex'],16),int(value['denominator_hex'],16))

def record(value):
    value=rational(value)
    return {'numerator_hex':hex(value.numerator),'denominator_hex':hex(value.denominator),
            'float':float(value)}

def ceil(value):
    value=rational(value);return -(-value.numerator//value.denominator)

def scaled_lower(value):
    value=rational(value)*Q_SCALE;return value.numerator//value.denominator

def scaled_upper(value):return ceil(rational(value)*Q_SCALE)

class Inputs:
    def __init__(self, root):
        self.root=Path(root).resolve();self.started=time.monotonic();self.read_bytes=0;self.pins={}
        raw=(self.root/'manifest.json').read_bytes()
        if hashlib.sha256(raw).hexdigest()!=MANIFEST_SHA:raise ValueError('Trusted original CDF manifest differs')
        self.files=json.loads(raw)['files']
    def raw(self,name):
        if time.monotonic()-self.started>MAX_SECONDS:raise TimeoutError('bounded finite CDF computation deadline')
        if '..' in Path(name).parts or Path(name).is_absolute():raise ValueError('unsafe source member')
        path=self.root/name
        if path.is_symlink() or not path.is_file():raise ValueError('ordinary pinned source member required')
        raw=path.read_bytes();pin=self.files[name]
        self.read_bytes+=len(raw)
        if self.read_bytes>MAX_INPUT_BYTES or len(raw)!=pin['bytes'] or hashlib.sha256(raw).hexdigest()!=pin['sha256']:
            raise ValueError('source member identity/input budget differs: '+name)
        self.pins[name]=dict(pin);return raw
    def document(self,name):
        raw=self.raw(name)
        if name.endswith('.gz'):
            raw=gzip.decompress(raw)
            if len(raw)>4*1024*1024:raise ValueError('bounded decompressed metadata required')
        return json.loads(raw)

def reconstruct_kernel(saved):
    degree=saved['degree'];a=unpack(saved['a']);h=int(saved['h_hex'],16)
    if (degree,a,h,unpack(saved['delta']),unpack(saved['epsilon_A']))!=(122,F(1,576),1152,DELTA,EPSILON):
        raise ValueError('exact original finite kernel required')
    previous={0:1};current={-1:a.numerator+a.denominator,0:2*a.numerator,1:a.numerator+a.denominator}
    v=dict(current)
    for k in range(1,degree):
        following={}
        for j,value in current.items():
            for shift,coefficient in v.items():following[j+shift]=following.get(j+shift,0)+2*coefficient*value
        for j,value in previous.items():following[j]=following.get(j,0)-h*h*value
        previous,current=current,following
    coefficients=tuple(current.get(j,0) for j in range(-degree,degree+1))
    if coefficients!=tuple(int(x,16) for x in saved['scaled_coefficients_hex']):raise ValueError('integer Laurent recurrence differs')
    power=h**degree;q0=F(coefficients[degree],power)
    if EPSILON*q0<2:raise ValueError('finite signed-tail normalization failed')
    return degree,coefficients,power,q0

def coefficient_contract(saved, kernel):
    degree,coefficients,power,q0=kernel
    D=1+3*EPSILON/2;c0=(1+EPSILON)/(2+3*EPSILON)
    r={j:F(coefficients[j+degree],coefficients[degree]*j)/D for j in range(-degree,degree+1)
       if j and j%2 and coefficients[j+degree]}
    if c0!=unpack(saved['c0']) or r!={int(j):unpack(v) for j,v in saved['odd_r'].items()}:
        raise ValueError('actual signed coefficients differ')
    low,high,hat=map(unpack,(saved['pi_lower'],saved['pi_upper'],saved['pi_hat']))
    if not low<=fm.PI[0]<=fm.PI[1]<=high or hat!=(low+high)/2:raise ValueError('independent Machin pi enclosure join failed')
    magnitudes={0:c0,**{j:abs(value)/hat for j,value in r.items()}}
    norm=sum(magnitudes.values());masses={row['mode']:int(row['mass_hex'],16) for row in saved['masses']}
    total=int(saved['total_mass_hex'],16)
    if norm!=unpack(saved['norm']) or sum(masses.values())!=total or any(F(masses[j],total)!=magnitudes[j]/norm for j in magnitudes):
        raise ValueError('represented law/norm differs from its exact table')
    bias=sum(abs(x) for x in r.values())*(high-low)/low**2
    if bias!=unpack(saved['coefficient_l1_bias_bound']):raise ValueError('actual coefficient realization error differs')
    return {'r':r,'c0':c0,'norm':norm,'masses':masses,'total':total,'coefficient_error':bias,
            'q0':q0,'tail_mass':1/q0,'filter_error':2*EPSILON}

def _parameter_interval(value):
    if isinstance(value,tuple) and value[0]=='pi':
        endpoints=[value[1]*p for p in fm.PI];return min(endpoints),max(endpoints)
    value=rational(value);return value,value

def _target_parameter(kind,j):
    if kind=='scalar':return -F(j,22),-F(j,22)
    if kind=='beta':return fm.atan_interval(F(1,4))
    if kind=='alpha':
        endpoints=[F(4*j,11)*p for p in fm.sqrt_interval(F(17,16))];return min(endpoints),max(endpoints)
    if kind=='quadrature':return -fm.PI[1]/2,-fm.PI[0]/2
    raise ValueError(kind)

def _distance(left,right):return max(abs(a-b) for a in left for b in right)

def parse_qasm(text):
    output=[]
    for line in text.splitlines():
        line=line.strip()
        if not line or line.startswith(('OPENQASM','include','bit[','qubit[')):continue
        if line=='c[0] = measure q[0];':output.append(('measure',(0,),(0,),()));continue
        match=re.fullmatch(r'(reset|h|x|cx|p|ry|rz)(?:\(([^()]*)\))? (q\[\d+\](?:, q\[\d+\])?);',line)
        if not match:raise ValueError('unbound primitive QASM chronology: '+line)
        name,parameter,wires=match.groups();qubits=tuple(int(x) for x in re.findall(r'q\[(\d+)\]',wires))
        if parameter is None:parameters=()
        elif parameter=='-pi/2':parameters=(('pi',F(-1,2)),)
        else:parameters=(F(parameter),)
        output.append((name,qubits,(),parameters))
    return output

def source_bound(operations,j,quadrature):
    expected=[('reset',(0,)),('h',(0,)),('p',(0,)),('reset',(1,)),('x',(1,)),('ry',(1,)),
              ('rz',(1,)),('cx',(0,1)),('rz',(1,)),('cx',(0,1))]
    if quadrature=='Y':expected.append(('p',(0,)))
    expected.extend([('h',(0,)),('ry',(1,)),('measure',(0,))])
    if [(n,q) for n,q,c,p in operations]!=expected:raise ValueError('full source word differs')
    error=F()
    for index,(name,qubits,clbits,parameters) in enumerate(operations):
        if name=='measure':
            if clbits!=(0,) or parameters:raise ValueError('readout mapping differs')
        elif clbits:raise ValueError('unexpected classical use')
        if name in ('p','ry','rz'):
            if len(parameters)!=1:raise ValueError('one actual source parameter required')
            if index==2:target=_target_parameter('scalar',j)
            elif name=='p':target=_target_parameter('quadrature',j)
            elif name=='ry':
                target=_target_parameter('beta',j)
                if index==5:target=(-target[1],-target[0])
            else:
                target=_target_parameter('alpha',j)
                if index==8:target=(-target[1],-target[0])
            error+=(1 if name=='p' else F(1,2))*_distance(_parameter_interval(parameters[0]),target)
        elif parameters:raise ValueError('nonparametric source gate has parameters')
    return error

def all_source_bounds(inputs, coefficients):
    output=[];maximum=F()
    for j in sorted(coefficients['masses']):
        for quadrature in ('X','Y'):
            stem=f'demo/circuits/mode-{j:+04d}-{quadrature}'
            ir=inputs.document(stem+'.json')
            if ir['qubits']!=2 or ir['clbits']!=1 or rational(ir['global_phase'])!=0:raise ValueError('source width/global phase differs')
            operations=[(row['name'],tuple(row['qubits']),tuple(row['clbits']),tuple(row['parameters'])) for row in ir['operations']]
            json_bound=source_bound(operations,j,quadrature)
            qasm_bound=source_bound(parse_qasm(inputs.raw(stem+'.qasm').decode()),j,quadrature)
            maximum=max(maximum,json_bound,qasm_bound)
            output.append({'mode':j,'quadrature':quadrature,'IEEE_json_operator_error_upper':record(json_bound),
                           'decimal_symbolic_QASM_operator_error_upper':record(qasm_bound)})
    return maximum,output

def evolve_primitives(operations,initial):
    """Independent bounded four-amplitude diagnostic; no SDK/deserialization."""
    state=list(map(complex,initial))
    if len(state)!=4:raise ValueError('two-wire diagnostic only')
    for name,wires,clbits,parameters in operations:
        if name=='measure':continue
        if name=='reset':
            if any(abs(v)>1e-15 and (index>>wires[0])&1 for index,v in enumerate(state)):
                raise ValueError('pure diagnostic cannot erase occupied reset outcomes')
            continue
        if name=='cx':
            if wires!=(0,1):raise ValueError('literal controlled data wire required')
            out=[0j]*4
            for index,value in enumerate(state):out[index^2 if index&1 else index]=value
            state=out;continue
        wire=wires[0];bit=1<<wire
        angle=float(parameters[0]) if parameters else None
        if name in ('p','rz'):
            for index,value in enumerate(state):
                phase=angle if name=='p' and index&bit else (0 if name=='p' else angle/2*(1 if index&bit else -1))
                state[index]=value*complex(math.cos(phase),math.sin(phase))
            continue
        out=list(state)
        for first in range(4):
            if first&bit:continue
            second=first|bit;a,b=state[first],state[second]
            if name=='h':out[first],out[second]=(a+b)/math.sqrt(2),(a-b)/math.sqrt(2)
            elif name=='x':out[first],out[second]=b,a
            elif name=='ry':
                cosine,sine=math.cos(angle/2),math.sin(angle/2)
                out[first],out[second]=cosine*a-sine*b,sine*a+cosine*b
            else:raise ValueError('diagnostic primitive outside declared source')
        state=out
    return state

def independent_source_diagnostic(ir,j,quadrature):
    operations=[(r['name'],tuple(r['qubits']),tuple(r['clbits']),tuple(r['parameters'])) for r in ir['operations']]
    state=evolve_primitives(operations,[1,0,0,0])
    observed=sum((1 if not index&1 else -1)*abs(value)**2 for index,value in enumerate(state))
    t=float(F(4*j,11));radius=math.sqrt(17)/4
    correlation=complex(math.cos(-t/8),math.sin(-t/8))*complex(math.cos(radius*t),math.sin(radius*t)/radius)
    expected=correlation.real if quadrature=='X' else correlation.imag
    body=[operations[2],*operations[5:10],operations[-2]]
    full_error=0.
    scalar=complex(math.cos(-t/8),math.sin(-t/8));cs,sn=math.cos(radius*t),math.sin(radius*t)
    for column in range(4):
        input_vector=[complex(index==column) for index in range(4)]
        actual=evolve_primitives(body,input_vector);target=list(input_vector)
        if column&1:
            target=[0j]*4
            if column==1:target[1],target[3]=scalar*complex(cs,-sn/radius),scalar*complex(0,-sn/(4*radius))
            else:target[3],target[1]=scalar*complex(cs,sn/radius),scalar*complex(0,-sn/(4*radius))
        full_error=max(full_error,max(abs(a-b) for a,b in zip(actual,target)))
    if abs(observed-expected)>3e-12 or full_error>3e-12:raise ArithmeticError('independent full complex source/Born diagnostic failed')
    return {'full_controlled_operator_entry_residual':full_error,'quadrature_mean_residual':abs(observed-expected),
            'phase_fit_or_reduced_projection_used':False,'numeric_diagnostic_is_not_the_error_certificate':True}

def fair_bit_block():
    """Concrete optional ideal fair-bit input; shared wire reset after every bit."""
    lines=['OPENQASM 3.0;','include "stdgates.inc";','qubit[1] q;','bit[128] c;']
    for index in range(128):lines.extend(['reset q[0];','h q[0];',f'c[{index}] = measure q[0];'])
    lines.append('reset q[0];')
    return '\n'.join(lines)+'\n'

def tree_nodes():
    current=[((F(-1,3),F()),(F(1,3),F()))];nodes=[]
    for depth in range(L):
        following=[]
        for lower,upper in current:
            midpoint=((lower[0]+upper[0])/2,(lower[1]+upper[1])/2)
            nodes.append({'depth':depth,'point':midpoint})
            following.extend([(lower,(midpoint[0],midpoint[1]+F(2,3))),
                              ((midpoint[0],midpoint[1]-F(2,3)),upper)])
        current=following
    if len(nodes)!=Q:raise ArithmeticError('complete predetermined query tree differs')
    return nodes

def point_interval(point):
    a,b=point;ends=[a*p+b*DELTA for p in fm.PI];return min(ends),max(ends)

def phasor_bounds(j,point):
    a,b=j*point[0],j*point[1]*DELTA
    mid=(fm.PI[0]+fm.PI[1])/2
    turns=round((a*mid+b)/(2*mid))
    reduced=(a-2*turns)*mid+b
    variation=abs(a-2*turns)*(fm.PI[1]-fm.PI[0])/2
    cosine,sine=fm.certified_sincos(reduced)
    error=fm.TRIG_ERROR+variation
    return ((scaled_lower(F(cosine)-error),scaled_upper(F(cosine)+error)),
            (scaled_lower(F(sine)-error),scaled_upper(F(sine)+error)))

def phasor_table(coefficients):
    table={};maximum_error=F()
    for node in tree_nodes():
        point=node['point'];values={}
        for j in coefficients['masses']:
            cosine,sine=phasor_bounds(j,point);values[j]=(cosine,sine)
            maximum_error=max(maximum_error,F(cosine[1]-cosine[0],Q_SCALE),F(sine[1]-sine[0],Q_SCALE))
        table[point]=values
    return table,2*coefficients['norm']*maximum_error

def decode_source_prefix(high,low):
    if any(type(x) is not int or not 0<=x<(1<<64) for x in (high,low)):
        raise ValueError('two exact serialized uint64 prefix words required')
    return (high<<64)|low

def histograms(inputs,coefficients,index):
    blocks=index['blocks'];metadata=index['core_dataset_metadata']
    if (metadata['status'],metadata['batch_samples'],metadata['batches'],metadata['requested_pairs'])!=('complete',NS,NB,M):
        raise ValueError('complete original prescribed partition required')
    if len(blocks)!=NB or index['partial_last_batch_retained'] or index['unencoded_final_draws']:
        raise ValueError('complete fixed batches required')
    modes=sorted(coefficients['masses']);ends=[];running=0
    for j in modes:running+=coefficients['masses'][j];ends.append(running)
    slots={j:k for k,j in enumerate(modes)};batches=[];total_rows=0
    for batch,block in enumerate(blocks):
        if block['records']!=NS or block['start_pair_index']!=batch*NS or block['record_bytes']!=39:
            raise ValueError('original source record partition differs')
        shuffled=gzip.decompress(inputs.raw(block['file']))
        if len(shuffled)!=NS*39 or hashlib.sha256(shuffled).hexdigest()!=block['shuffled_sha256']:
            raise ValueError('source draw block differs')
        raw=bytearray(len(shuffled))
        for column in range(39):raw[column::39]=shuffled[column*NS:(column+1)*NS]
        if hashlib.sha256(raw).hexdigest()!=block['raw_sha256']:raise ValueError('unshuffled source record identity differs')
        histogram={j:[0,0,0] for j in modes}
        for j,x,y,used,comparisons,prefix_high,prefix_low,ux,uy in struct.iter_unpack('<hbbBHQQQQ',raw):
            if j not in slots or x not in (-1,1) or y not in (-1,1) or used not in (64,128):
                raise ValueError('actual signed source draw outside finite contract')
            prefix=decode_source_prefix(prefix_high,prefix_low);power=1<<used;slot=slots[j]
            if prefix>=power or not ((ends[slot-1] if slot else 0)*power<=coefficients['total']*prefix
                                    and coefficients['total']*(prefix+1)<=ends[slot]*power):
                raise ValueError('recorded capped sampler cell is not unambiguously the recorded mode')
            histogram[j][0]+=1;histogram[j][1]+=x;histogram[j][2]+=y
        batches.append(histogram);total_rows+=NS
    if total_rows!=M:raise ValueError('all prescribed source draws must be retained')
    return batches

def _times(coefficient,pair):
    a,b=coefficient*pair[0],coefficient*pair[1];return min(a,b),max(a,b)

def evaluate_batches(coefficients,batches,values):
    intervals=[]
    for batch in batches:
        low=high=batch[0][1]*Q_SCALE
        for j,(count,x,y) in batch.items():
            if not j:continue
            sign=1 if coefficients['r'][j]>0 else -1
            co,si=values[j];a,b=_times(sign*y,co);c,d=_times(sign*x,si)
            low+=a+c;high+=b+d
        intervals.append((coefficients['norm']*low/(NS*Q_SCALE),coefficients['norm']*high/(NS*Q_SCALE)))
    return intervals

def decode(coefficients,batches,table):
    lower=(F(-1,3),F());upper=(F(1,3),F());transcript=[]
    for step in range(L):
        point=((lower[0]+upper[0])/2,(lower[1]+upper[1])/2)
        means=evaluate_batches(coefficients,batches,table[point]);threshold=3*ETA/4
        votes=[lo>threshold for lo,hi in means]
        decision=0 if 2*sum(votes)>NB else 1
        if decision==0:upper=(point[0],point[1]+F(2,3))
        else:lower=(point[0],point[1]-F(2,3))
        transcript.append({'step':step,'query':[record(x) for x in point],'decision':decision,
                           'definitely_high_batches':sum(votes),'interval_straddling_threshold':sum(lo<=threshold<hi for lo,hi in means),
                           'batch_mean_enclosures':[[record(lo),record(hi)] for lo,hi in means]})
    width=(upper[0]-lower[0],upper[1]-lower[1]);width_bounds=point_interval(width)
    if width_bounds[1]>2*DELTA:raise ArithmeticError('finite exact-width stop not admitted')
    answer=((lower[0]+upper[0])/2,(lower[1]+upper[1])/2);phase=point_interval(answer)
    energy=(phase[0]/TAU,phase[1]/TAU);binary=float((energy[0]+energy[1])/2)
    binary_error=max(abs(F.from_float(binary)-e) for e in energy)
    if binary_error*TAU>DELTA-width_bounds[1]/2:raise ArithmeticError('printed binary output consumes stop margin')
    return {'status':'finite_interval_batch_majority_result','profile':'finite_source_full_tree_interval',
            'phase_answer':[record(x) for x in answer],'phase_enclosure':[record(x) for x in phase],
            'energy_enclosure':[record(x) for x in energy],'energy_float':binary,'binary_output_rounding_error_upper':record(binary_error),
            'final_width_upper':record(width_bounds[1]),'queries':transcript,
            'reference_energy_used_by_decoder':False,'old_float_profile_status_unchanged':True}

def contract(coefficients,maximum_source_error,evaluation_error):
    source_bias=4*coefficients['norm']*maximum_source_error
    error=coefficients['filter_error']+coefficients['coefficient_error']+source_bias+evaluation_error
    if not error<ETA/8 or F(NS)<512*coefficients['norm']**2/ETA**2:
        raise ArithmeticError('actual nonstatistical margin/prescribed batch count fails')
    statistical=F(Q,1<<(NB//8));abort=F(M*(len(coefficients['masses'])-1),1<<128)
    if statistical>F(15,160) or abort>F(1,160) or statistical+abort>=F(1,10):
        raise ArithmeticError('unconditional finite failure allocation fails')
    return {'algorithm':'finite interval implementation of clarified Lin–Tong full-tree batch-majority CDF',
            'fixture':{'H':'I/8+Z+X/4','preparation':'literal X after both source resets','tau':'4/11','delta':'1/8','eta':'1/2','epsilon_A':'1/64','kernel_degree':122},
            'partition':{'samples_per_batch':NS,'batches':NB,'data_pairs':M,'fresh_quadrature_trials':2*M,'queries_maximum':L,'predetermined_tree_nodes':Q},
            'deterministic_errors':{'raw_signed_tail_mass_upper':record(coefficients['tail_mass']),
              'affine_filter_error_upper':record(coefficients['filter_error']),'actual_coefficient_L1_error_upper':record(coefficients['coefficient_error']),
              'full_primitive_complex_signal_weighted_error_upper':record(source_bias),'interval_classical_evaluation_error_upper':record(evaluation_error),
              'total_nonstatistical_error_upper':record(error),'strict_total_margin_limit':record(ETA/8)},
            'failure':{'full_tree_statistical_upper':record(statistical),'unconditional_sampler_abort_upper':record(abort),
                       'unconditional_logical_wrong_or_abort_upper':record(statistical+abort),'requested_failure':'1/10',
                       'condition_on_sampler_completion_uses_IID':False},
            'output':'Returned affine-pi midpoint satisfies C(x-delta)<eta and C(x+delta)>eta/2 on the proved good event; physical energy error<=11/32.',
            'logical_model_premises':['Independent ideal fair bits for the exact represented-coefficient dyadic sampler; no redraw of an ambiguous128-bit cell.',
                'Two fresh independent ideal Born outcomes of the bound numeric/decimal primitive X/Y instruments for every selected mode, including zero.',
                'Exact real denotation of P/RY/RZ/CX/H primitives and ideal resets/readout; every prescribed sample is charged.'],
            'not_transferred':['PCG/finite library IID distribution certification','old floating phasor/fsum profile numerical certificate','native synthesis/importer or physical faults','held kernel/native/provider/remote launches','fixed physical-energy size scaling or universal theorem','formal Lean/Rocq correspondence'],
            'source_and_classical_error_values_are_computed_not_guessed':True,
            'optional_fair_bit_realization':{'source':'128 reset/H/readout bits plus one cleanup reset; each ideal branch has probability2^-128.',
                'one_block_per_pair':True,'per_block_H':128,'per_block_resets':129,'per_block_readouts':128,
                'extra_source_primitives_if_used':385*M,'extra_classical_output_bits_if_all_retained':128*M,
                'peak_quantum_wires_with_reuse':2,'full_repeated_bit_schedule_materialized':False,
                'actual_device_or_CPU_quantum_bit_execution_performed':False,
                'historical_PCG_stream_replaced_or_certified':False}}

def independent_answer_check(answer):
    root=fm.sqrt_interval(F(17,16));ground=(F(1,8)-root[1],F(1,8)-root[0])
    overlap=(1+1/root[1])/2
    phase=tuple(unpack(x) for x in answer['phase_enclosure'])
    if not phase[0]+DELTA>=TAU*ground[1] or not phase[1]-DELTA<TAU*ground[0] or overlap<ETA:
        raise ArithmeticError('independent full blurred output criterion failed')
    binary=rational(answer['energy_float'])
    if max(abs(binary-x) for x in ground)>DELTA/TAU:raise ArithmeticError('independent delivered energy radius failed')
    return {'true_ground_energy_enclosure':[record(x) for x in ground],'true_ground_overlap_lower':record(overlap),
            'C_answer_minus_delta':'0','C_answer_plus_delta_lower':record(overlap),'full_original_blurred_criterion_passed':True,
            'delivered_binary_energy_error_upper':record(max(abs(binary-x) for x in ground)),
            'computed_after_decoder_only':True,'confidence_good_event_inferred_from_one_transcript':False}

def run(root):
    inputs=Inputs(root);kernel=reconstruct_kernel(inputs.document('kernel.json.gz'))
    coefficients=coefficient_contract(inputs.document('coefficients.json.gz'),kernel)
    maximum,classes=all_source_bounds(inputs,coefficients)
    diagnostics=[independent_source_diagnostic(inputs.document(f'demo/circuits/mode-{j:+04d}-{quadrature}.json'),j,quadrature)
                 for j in sorted(coefficients['masses']) for quadrature in ('X','Y')]
    table,evaluation_error=phasor_table(coefficients)
    finite_contract=contract(coefficients,maximum,evaluation_error)
    batches=histograms(inputs,coefficients,inputs.document('conditional/dataset-index.json'))
    answer=decode(coefficients,batches,table);check=independent_answer_check(answer)
    return {'contract':finite_contract,'source_class_errors':classes,'answer':answer,'independent_check':check,
            'independent_source_checks':{'classes':len(diagnostics),'complete_controlled_columns':4*len(diagnostics),
                'maximum_full_complex_operator_entry_residual':max(x['full_controlled_operator_entry_residual'] for x in diagnostics),
                'maximum_quadrature_mean_residual':max(x['quadrature_mean_residual'] for x in diagnostics),
                'numerical_tolerance_is_not_confidence_certificate':True},
            'input_manifest_sha256':MANIFEST_SHA,'input_files':inputs.pins,'seconds':time.monotonic()-inputs.started,
            'source_module_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'math_dependency_sha256':hashlib.sha256(Path(fm.__file__).read_bytes()).hexdigest(),
            'historical_dataset_only_replayed':True,'new_quantum_shots_or_kernels':False,'publication_or_physical_acceptance':False}
