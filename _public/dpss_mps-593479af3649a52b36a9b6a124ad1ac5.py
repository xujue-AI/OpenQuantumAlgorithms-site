"""Bounded DPSS clocks, real right-canonical MPS circuits and recycled QPE.

Source generation uses only 1/2/3-qubit classical unitary synthesis. Exported
programs contain literal RY/RZ/CX primitives, reset, feedback and measurement;
controlled powers are repeat loops of the supplied base circuit, never a
known-phase power shortcut. Dense DPSS/SVD work is classical and separately
bounded. Physical Clifford+T synthesis is not performed here.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
import copy
import hashlib
import json
import math
from typing import Any
import numpy as np
from scipy.linalg import matmul_toeplitz
from scipy.signal.windows import dpss

MAX_COEFFICIENT_BITS = 20
MAX_SOURCE_DATA = 64
MAX_SOURCE_OPERATIONS = 200_000
MAX_LOGICAL_CALLS = 1 << 24
MAX_SIMULATION_BITS = 8
MAX_SIMULATION_DATA = 4
MAX_SIMULATOR_GATE_APPLICATIONS = 1_000_000
MAX_SAMPLING_AGGREGATE_APPLICATIONS = 2_000_000
MAX_REPETITIONS = 501
OPERATOR_TOLERANCE = 1e-10


def _integer(value, name, lower, upper):
    if type(value) is not int or not lower <= value <= upper:
        raise ValueError(f'{name} must be an integer in [{lower},{upper}]')


def _finite(value, name):
    if type(value) not in (int, float) or not math.isfinite(value):
        raise ValueError(f'{name} must be a finite ordinary real number')
    return float(value)


@dataclass(frozen=True)
class ClockSpec:
    phase_bits: int
    half_width_cycles: float
    bond_limit: int = 4

    def __post_init__(self):
        _integer(self.phase_bits, 'phase_bits', 2, MAX_COEFFICIENT_BITS)
        _integer(self.bond_limit, 'bond_limit', 1, 4)
        w = _finite(self.half_width_cycles, 'half_width_cycles')
        if not 0 < w < .5:
            raise ValueError('confidence half width must be in (0,1/2) cycles')

    @property
    def size(self):
        return 1 << self.phase_bits


def concentration_column(size, half_width_cycles):
    _integer(size, 'size', 4, 1 << MAX_COEFFICIENT_BITS)
    w = _finite(half_width_cycles, 'half_width_cycles')
    if not 0 < w < .5:
        raise ValueError('confidence half width outside circular Nyquist domain')
    return 2 * w * np.sinc(2 * w * np.arange(size, dtype=float))


def concentration_probability(window, half_width_cycles):
    window = np.asarray(window, dtype=float)
    if window.ndim != 1 or not np.isfinite(window).all():
        raise ValueError('finite real clock coefficients required')
    if abs(float(window @ window) - 1) > OPERATOR_TOLERANCE:
        raise ValueError('window must already be normalized')
    column = concentration_column(len(window), half_width_cycles)
    value = float(window @ matmul_toeplitz((column, column), window))
    if not -OPERATOR_TOLERANCE <= value <= 1 + OPERATOR_TOLERANCE:
        raise ValueError('concentration left the probability domain')
    return value  # retain numerical residuals, do not clip


def _checked_tensors(tensors):
    if not isinstance(tensors, (tuple, list)) or not 2 <= len(tensors) <= MAX_COEFFICIENT_BITS:
        raise ValueError('bounded tensor sequence required')
    previous = 1
    for a in tensors:
        if not isinstance(a, np.ndarray) or a.ndim != 3 or a.dtype.kind != 'f':
            raise ValueError('real floating rank-three tensor required')
        if a.shape[0] != previous or a.shape[1] != 2 or not 1 <= a.shape[2] <= 4:
            raise ValueError('tensor chain or bond dimension is invalid')
        if not np.isfinite(a).all():
            raise ValueError('nonfinite tensor entry')
        flat = a.reshape(a.shape[0], -1)
        residual = np.linalg.norm(flat @ flat.T - np.eye(a.shape[0]), ord=2)
        if residual > OPERATOR_TOLERANCE:
            raise ValueError('incoming tensor rows must be orthonormal')
        previous = a.shape[2]
    if previous != 1:
        raise ValueError('outgoing final bond must be scalar')


def contract_tensors(tensors):
    _checked_tensors(tensors)
    amplitudes = np.ones((1, 1))
    for a in tensors:
        amplitudes = np.tensordot(amplitudes, a, axes=(1, 0)).reshape(-1, a.shape[2])
    return amplitudes[:, 0]


def right_mps(window, bond_limit=4):
    """Backward truncated SVD, preserving MSB-first physical coordinates."""
    window = np.asarray(window, dtype=float)
    if window.ndim != 1 or len(window) < 4 or len(window) & (len(window)-1):
        raise ValueError('power-of-two real clock coefficients required')
    m = len(window).bit_length() - 1
    _integer(m, 'phase_bits', 2, MAX_COEFFICIENT_BITS)
    _integer(bond_limit, 'bond_limit', 1, 4)
    if not np.isfinite(window).all() or abs(float(window @ window)-1) > OPERATOR_TOLERANCE:
        raise ValueError('finite already-normalized target required')
    tensors = [None] * m
    carry = window.reshape(-1, 2)
    right = 1
    discarded = []
    for site in range(m-1, 0, -1):
        u, singular, vh = np.linalg.svd(carry, full_matrices=False)
        rank = min(bond_limit, len(singular))
        discarded.append(float(np.dot(singular[rank:], singular[rank:])))
        tensors[site] = vh[:rank].reshape(rank, 2, right).copy()
        carry = (u[:, :rank] * singular[:rank]).reshape(1 << (site-1), 2*rank)
        right = rank
    retained_norm = float(np.linalg.norm(carry))
    if not 0 < retained_norm <= 1 + OPERATOR_TOLERANCE:
        raise ValueError('truncation retained norm invalid')
    tensors[0] = carry.reshape(1, 2, right) / retained_norm
    _checked_tensors(tensors)
    reconstructed = contract_tensors(tensors)
    fidelity = float(np.dot(window, reconstructed)**2)
    error_squared = float(np.dot(window-reconstructed, window-reconstructed))
    discarded_squared = math.fsum(discarded)
    # Mathematical TT-SVD/normalization bound, conditional on the numeric SVD.
    truncation_tv = math.sqrt(discarded_squared) + abs(1-retained_norm)
    if math.sqrt(error_squared) > truncation_tv + 2e-10:
        raise ValueError('truncated-SVD witness violates its stated norm bound')
    return tensors, {
        'discarded_squared_by_backward_cut': discarded,
        'discarded_squared_sum': discarded_squared,
        'retained_norm_before_normalization': retained_norm,
        'fidelity_to_supplied_binary64_target': fidelity,
        'norm_error_to_supplied_target': math.sqrt(error_squared),
        'conditional_output_TV_bound': truncation_tv,
        'scope': 'Truncated-SVD/normalization bound conditional on arithmetic; not an interval certificate for SciPy DPSS or floating synthesis.',
    }


def make_clock(spec: ClockSpec):
    if not isinstance(spec, ClockSpec):
        raise ValueError('ClockSpec required')
    values, ratios = dpss(spec.size, spec.size*spec.half_width_cycles,
                         Kmax=1, sym=True, norm=2, return_ratios=True)
    target = values[0].copy()
    if target.sum() < 0:
        target *= -1
    tensors, witness = right_mps(target, spec.bond_limit)
    realized = contract_tensors(tensors)
    witness.update({
        'clock_spec':{'phase_bits':spec.phase_bits,'half_width_cycles_hex':float(spec.half_width_cycles).hex(),
                      'bond_limit':spec.bond_limit},
        'target_coefficients_sha256':hashlib.sha256(target.astype('<f8').tobytes()).hexdigest(),
        'MPS_tensor_source_sha256':hashlib.sha256(b''.join(
            json.dumps(list(a.shape)).encode()+a.astype('<f8').tobytes() for a in tensors)).hexdigest(),
        'ideal_DPSScandidate_confidence': float(ratios[0]),
        'realized_MPS_concentration': concentration_probability(realized, spec.half_width_cycles),
        'conditional_confidence_lower': float(ratios[0])-witness['conditional_output_TV_bound'],
        'target_construction': 'SciPy symmetric norm-2 principal DPSS; numerical eigvector/concentration assumptions remain explicit',
        'classical_target_coefficients': spec.size,
        'classical_input_size_is_exponential_in_phase_bits': True,
        'quantum_preparation_uses_fixed_bond_isometries_not_a_full_table_loader': True,
    })
    return target, tensors, witness


def _complete_real_isometry(columns):
    rows, count = columns.shape
    if rows not in (2,4,8) or count > rows:
        raise ValueError('small isometry dimension required')
    if np.linalg.norm(columns.T @ columns-np.eye(count), ord=2) > OPERATOR_TOLERANCE:
        raise ValueError('input columns are not orthonormal')
    basis = [columns[:, i].copy() for i in range(count)]
    for i in range(rows):
        v = np.eye(rows)[:, i].copy()
        for _ in range(2):
            for q in basis:
                v -= q * np.dot(q, v)
        norm = float(np.linalg.norm(v))
        if norm > 1e-9:
            basis.append(v/norm)
        if len(basis) == rows:
            break
    if len(basis) != rows:
        raise ValueError('orthogonal completion failed')
    full = np.column_stack(basis)
    if np.linalg.norm(full.T @ full-np.eye(rows), ord=2) > OPERATOR_TOLERANCE:
        raise ValueError('orthogonal completion residual too large')
    if not np.array_equal(full[:, :count], columns):
        raise ValueError('completion changed the promised columns')
    return full


def _primitive(gate, wires=(), angle=None):
    result = {'gate': gate, 'wires': list(wires)}
    if angle is not None:
        a = _finite(angle, 'angle')
        result['angle_hex'] = a.hex()
    return result


def _unitary_from_primitives(operations, qubits):
    matrix = np.eye(1 << qubits, dtype=complex)
    for column in range(len(matrix)):
        for op in operations:
            matrix[:, column] = apply_primitive(matrix[:, column], op, qubits)
    return matrix


def _uniform_controlled_ry(target, controls, pattern, angle):
    """A single addressed RY, expanded with a closed Walsh/Gray cycle."""
    if not controls:return [_primitive('ry',[target],angle)]
    size=1 << len(controls)
    gray=[j ^ (j >> 1) for j in range(size)]
    operations=[]
    for i,g in enumerate(gray):
        beta=angle/size * (-1 if (pattern & g).bit_count()%2 else 1)
        if beta*size not in (angle,-angle):raise ValueError('controlled-angle transport lost information')
        operations.append(_primitive('ry',[target],beta))
        change=g ^ gray[(i+1)%size]
        control=controls[(change & -change).bit_length()-1]
        operations.append(_primitive('cx',[control,target]))
    return operations


def _real_givens_source(unitary, qubits):
    """Stable small real-orthogonal QR using only adjacent Gray-basis pairs.

    Adjacent rows in the Gray permutation differ in one bit. Their Givens
    rotations therefore need addressed RY gates but no opaque multi-qubit
    rotation or extra scratch. Final signs use explicit parity RZ phases.
    """
    size=1 << qubits;gray=[j ^ (j >> 1) for j in range(size)]
    work=unitary.copy();rotations=[]
    for column_position in range(size):
        column=gray[column_position]
        for row_position in range(size-1,column_position,-1):
            first,second=gray[row_position-1],gray[row_position]
            a,b=float(work[first,column]),float(work[second,column])
            if b==0:continue
            theta=-2*math.atan2(b,a)
            c,s=math.cos(theta/2),math.sin(theta/2)
            x,y=work[first].copy(),work[second].copy()
            work[first]=c*x-s*y;work[second]=s*x+c*y
            rotations.append((first,second,theta))
    diagonal=np.where(np.diag(work)>=0,1.,-1.)
    if np.linalg.norm(work-np.diag(diagonal),ord=2)>OPERATOR_TOLERANCE:
        raise ValueError('real Givens diagonalization residual too large')
    phases=np.where(diagonal<0,math.pi,0.)
    coefficients=[math.fsum(float(phases[j])*(-1 if (j & mask).bit_count()%2 else 1)
                            for j in range(size))/size for mask in range(size)]
    operations=[]
    if coefficients[0]!=0:operations.append(_primitive('gphase',angle=coefficients[0]))
    for mask in range(1,size):
        if coefficients[mask]==0:continue
        bits=[b for b in range(qubits) if mask & (1 << b)]
        target=bits[0]
        for control in bits[1:]:operations.append(_primitive('cx',[control,target]))
        operations.append(_primitive('rz',[target],-2*coefficients[mask]))
        for control in reversed(bits[1:]):operations.append(_primitive('cx',[control,target]))
    for first,second,theta in reversed(rotations):
        target=(first ^ second).bit_length()-1
        controls=[b for b in range(qubits) if b!=target]
        pattern=sum(((first >> b)&1) << j for j,b in enumerate(controls))
        inverse_angle=-theta if not first & (1 << target) else theta
        operations.extend(_uniform_controlled_ry(target,controls,pattern,inverse_angle))
    return operations


def compile_mps_stages(tensors):
    _checked_tensors(tensors)
    maximum = max(max(a.shape[0], a.shape[2]) for a in tensors)
    memory_bits = max(0, (maximum-1).bit_length())
    memory_dimension = 1 << memory_bits
    stage_bits = memory_bits + 1
    stages = []
    for index, a in enumerate(tensors):
        left, _, right = a.shape
        columns = np.zeros((2*memory_dimension, left))
        for incoming in range(left):
            for bit in (0,1):
                columns[bit*memory_dimension:bit*memory_dimension+right,incoming] = a[incoming,bit]
        unitary = _complete_real_isometry(columns)
        operations = _real_givens_source(unitary,stage_bits)
        actual = _unitary_from_primitives(operations, stage_bits)
        residual = float(np.linalg.norm(actual-unitary, ord=2))
        if residual > OPERATOR_TOLERANCE:
            raise ValueError('absolute stage operator mismatch; global phases cannot be fitted away')
        stages.append({'index':index, 'incoming_bond':left, 'outgoing_bond':right,
                       'operations':operations, 'absolute_operator_residual':residual,
                       'isometry_columns':columns.tolist(), 'unitary_completion':unitary.tolist()})
    return memory_bits, stages


def _cp(control, target, theta):
    half = theta/2
    if 2*half != theta:
        raise ValueError('half-angle transport lost binary information')
    return [_primitive('gphase', angle=theta/4),
            _primitive('rz',[control],half), _primitive('rz',[target],half),
            _primitive('cx',[control,target]), _primitive('rz',[target],-half),
            _primitive('cx',[control,target])]


def build_program(tensors, phase_cycles=.3, data_qubits=1, offset_cycles=0.,
                  preparation='eigen'):
    """Return a compact but literal loop program on at most three clocks."""
    _checked_tensors(tensors)
    _integer(data_qubits,'data_qubits',1,MAX_SOURCE_DATA)
    phase = _finite(phase_cycles,'phase_cycles')
    if not 0 <= phase < 1:
        raise ValueError('phase cycles must be in [0,1)')
    m = len(tensors); size=1 << m
    offset = _finite(offset_cycles,'offset_cycles')
    if not -.5/size <= offset <= .5/size:
        raise ValueError('dither offset is outside one Fourier cell')
    if preparation not in ('eigen','coherent'):
        raise ValueError('actual product eigenstate or coherent product preparation required')
    if size-1 > MAX_LOGICAL_CALLS:
        raise ValueError('base-call expansion is outside source admission')
    memory_bits, stages = compile_mps_stages(tensors)
    physical = data_qubits+memory_bits
    qubits = physical+1
    instructions = []
    for q in range(physical):
        instructions.append(_primitive('reset',[q]))
    for q in range(data_qubits):
        instructions.append(_primitive('x' if preparation=='eigen' else 'h',[q]))
    base = sum((_cp(physical,q,2*math.pi*phase/data_qubits) for q in range(data_qubits)),[])
    for r, stage in enumerate(stages):
        bit = m-1-r
        instructions.append(_primitive('reset',[physical]))
        for op in stage['operations']:
            mapped=copy.deepcopy(op)
            mapped['wires']=[data_qubits+q for q in op['wires']]
            mapped['stage']=r
            instructions.append(mapped)
        instructions.append({'gate':'repeat','count':1 << bit,'body':copy.deepcopy(base),
                             'controlled_base_calls':1 << bit,'clock_bit':bit})
        dither=2*math.pi*(1 << bit)*offset
        for item in [_primitive('gphase',angle=dither/2),_primitive('rz',[physical],dither)]:
            item.update(role='dither',clock_bit=bit)
            instructions.append(item)
        if r:
            instructions.append({'gate':'feedback','wires':[physical],'completed_bits':r,
                                 'coefficient_hex':(-2*math.pi/(1 << (r+1))).hex()})
        instructions.append(_primitive('h',[physical]))
        instructions.append({'gate':'measure','wires':[physical],'bit':r})
    compact_records=sum(1+len(op['body']) if op['gate']=='repeat' else 1 for op in instructions)
    if compact_records > MAX_SOURCE_OPERATIONS:
        raise ValueError('compact primitive source exceeds its operation cap')
    result={'schema':'openquantum.dpss_mps.literal_recycled_program.v1','phase_bits':m,
            'data_qubits':data_qubits,'memory_qubits':memory_bits,'qubits':qubits,
            'phase_cycles':phase,'offset_cycles':offset,'preparation':preparation,
            'system_is_retained_across_clock_rounds':True,'instructions':instructions,
            'stage_operator_residual_sum':math.fsum(s['absolute_operator_residual'] for s in stages),
            'stages':stages,'tensor_shapes':[list(a.shape) for a in tensors]}
    result['resources']=source_resources(result)
    return result


def source_resources(program, repetitions=1):
    validate_program(program)
    _integer(repetitions,'repetitions',1,MAX_REPETITIONS)
    counts=Counter(); compact=sum(1+len(op['body']) if op['gate']=='repeat' else 1
                                 for op in program['instructions']); calls=0
    for op in program['instructions']:
        if op['gate']=='repeat':
            calls+=op['count']
            counts.update({name:count*op['count'] for name,count in Counter(x['gate'] for x in op['body']).items()})
        elif op['gate']=='feedback':
            counts.update({'rz':1,'gphase':1,'classical_feedback_evaluation':1})
        else:counts[op['gate']]+=1
    expected_calls=(1 << program['phase_bits'])-1
    if calls!=expected_calls or counts['measure']!=program['phase_bits']:
        raise ValueError('whole repeated base access/readout accounting mismatch')
    return {'qubits':program['qubits'],'clock_qubits':program['memory_qubits']+1,
            'system_qubits':program['data_qubits'],'compact_source_operations':compact,
            'per_trial':dict(sorted(counts.items())),
            'per_output':{n:c*repetitions for n,c in sorted(counts.items())},
            'controlled_base_calls_per_trial':calls,'controlled_base_calls_per_output':calls*repetitions,
            'repetitions':repetitions,'classical_output_bits':program['phase_bits']*repetitions,
            'arbitrary_rotation_occurrences_per_output':repetitions*(counts['ry']+counts['rz']),
            'scalar_phase_markers_are_not_T_counts':True,
            'T_count_code_distance_factory_routing_physical_runtime':'pending actual synthesis and frozen complete reset-aware physical mapping',
            'all_initial_resets_and_retained_target_rounds_counted':True}


def apply_primitive(state, op, qubits):
    gate=op['gate']; wires=op['wires']; angle=float.fromhex(op['angle_hex']) if 'angle_hex' in op else None
    if gate=='gphase':return state*np.exp(1j*angle)
    out=state.copy()
    if gate=='cx':
        control,target=wires
        for j in range(len(state)):
            if j & (1 << control) and not j & (1 << target):
                k=j | (1 << target);out[j],out[k]=state[k],state[j]
        return out
    if gate=='rz':matrix=np.diag([np.exp(-.5j*angle),np.exp(.5j*angle)])
    elif gate=='ry':matrix=np.array([[math.cos(angle/2),-math.sin(angle/2)],[math.sin(angle/2),math.cos(angle/2)]])
    elif gate=='x':matrix=np.array([[0,1],[1,0]])
    elif gate=='h':matrix=np.array([[1,1],[1,-1]])/math.sqrt(2)
    else:raise ValueError('nonunitary/opaque operation sent to primitive unitary engine')
    target=wires[0]
    for j in range(len(state)):
        if not j & (1 << target):
            k=j | (1 << target)
            out[j]=matrix[0,0]*state[j]+matrix[0,1]*state[k]
            out[k]=matrix[1,0]*state[j]+matrix[1,1]*state[k]
    return out


def validate_program(program):
    if not isinstance(program,dict) or program.get('schema')!='openquantum.dpss_mps.literal_recycled_program.v1':
        raise ValueError('registered literal recycled program required')
    m=program.get('phase_bits');data=program.get('data_qubits');memory=program.get('memory_qubits')
    _integer(m,'phase_bits',2,MAX_COEFFICIENT_BITS)
    _integer(data,'data_qubits',1,MAX_SOURCE_DATA);_integer(memory,'memory_qubits',0,2)
    physical=data+memory;q=physical+1
    if program.get('qubits')!=q or type(program.get('qubits')) is not int:
        raise ValueError('quantum layout mismatch')
    if program.get('system_is_retained_across_clock_rounds') is not True:
        raise ValueError('system-retention contract required')
    ops=program.get('instructions')
    if not isinstance(ops,list) or not 1<=len(ops)<=MAX_SOURCE_OPERATIONS:
        raise ValueError('bounded source instructions required')
    if len(ops)<physical:raise ValueError('initial reset prefix omitted')
    for i in range(physical):
        if ops[i]!=_primitive('reset',[i]):raise ValueError('all initial data/memory resets required')
    unitary={'gphase':0,'rz':1,'ry':1,'x':1,'h':1,'cx':2}
    compact=0;measurements=0;repeats=0;feedbacks=0;repeat_rounds=set()
    def primitive(op,allowed):
        if not isinstance(op,dict) or op.get('gate') not in allowed:raise ValueError('unsupported source instruction')
        wires=op.get('wires')
        expected=unitary.get(op['gate'],1)
        if not isinstance(wires,list) or len(wires)!=expected or len(set(wires))!=len(wires):
            raise ValueError('source wire arity differs')
        if any(type(w) is not int or not 0<=w<q for w in wires):raise ValueError('source wire index outside layout')
        if op['gate'] in ('gphase','rz','ry'):
            try:angle=float.fromhex(op['angle_hex'])
            except (ValueError,KeyError,TypeError):raise ValueError('canonical binary angle required') from None
            if not math.isfinite(angle) or angle.hex()!=op['angle_hex']:raise ValueError('nonfinite/noncanonical angle')
    for index,op in enumerate(ops):
        if not isinstance(op,dict):raise ValueError('source record must be an object')
        if measurements>=m:raise ValueError('instruction follows the complete clock readout')
        gate=op.get('gate');compact+=1
        if gate=='repeat':
            if measurements in repeat_rounds:raise ValueError('duplicate controlled-power block in one clock round')
            repeat_rounds.add(measurements)
            body=op.get('body')
            if not isinstance(body,list) or not 1<=len(body)<=6*MAX_SOURCE_DATA:raise ValueError('bounded base-gate body required')
            expected=1 << (m-1-measurements) if measurements<m else 0
            if type(op.get('count')) is not int or op['count']!=expected or op.get('controlled_base_calls')!=expected:
                raise ValueError('literal powers/repetition count mismatch')
            if op.get('clock_bit')!=m-1-measurements:raise ValueError('clock powers out of order')
            repeats+=1;compact+=len(body)
            for item in body:primitive(item,unitary)
        elif gate=='feedback':
            primitive(op,{'feedback'})
            if op['wires']!=[physical] or op.get('completed_bits')!=measurements or measurements==0:
                raise ValueError('feedback does not use the completed low bits')
            coefficient=float.fromhex(op.get('coefficient_hex','nan'))
            if coefficient!= -2*math.pi/(1 << (measurements+1)):
                raise ValueError('semiclassical feedback coefficient differs')
            feedbacks+=1
        elif gate=='measure':
            primitive(op,{'measure'})
            if measurements not in repeat_rounds:raise ValueError('clock round omits its controlled-power source')
            if op['wires']!=[physical] or op.get('bit')!=measurements:raise ValueError('measurement bit order differs')
            measurements+=1
        elif gate=='reset':
            primitive(op,{'reset'})
            if index>=physical and op['wires']!=[physical]:raise ValueError('data or memory reset during retained-target protocol')
        else:primitive(op,unitary)
        if compact>MAX_SOURCE_OPERATIONS:raise ValueError('total compact source exceeds its cap')
    if measurements!=m or repeats!=m or feedbacks!=m-1 or repeat_rounds!=set(range(m)):
        raise ValueError('incomplete recycled clock/feedback/readout source')
    return True


def simulation_work(program):
    """Complete all-branch work admission before any state allocation."""
    validate_program(program)
    m=program['phase_bits'];data=program['data_qubits'];q=program['qubits']
    if m>MAX_SIMULATION_BITS or data>MAX_SIMULATION_DATA or q>7:
        raise ValueError('larger source is generation-only, not a statevector claim')
    work=0; active=1
    for op in program['instructions']:
        if op['gate']=='repeat':work+=active*op['count']*len(op['body'])
        else:work+=active*(2 if op['gate']=='feedback' else 1)
        if op['gate']=='measure':active*=2
    if work>MAX_SIMULATOR_GATE_APPLICATIONS:
        raise ValueError('complete branch simulator work cap exceeded before state allocation')
    return work


def simulate_branches(program):
    """Execute every bounded measurement branch without normalizing/selecting it."""
    work=simulation_work(program)
    m=program['phase_bits'];data=program['data_qubits'];q=program['qubits']
    initial=np.zeros(1 << q,dtype=complex);initial[0]=1
    branches={0:initial}
    physical=q-1
    applications=0
    for op in program['instructions']:
        gate=op['gate']
        if gate=='measure':
            updated={}
            for word,state in branches.items():
                for z in (0,1):
                    projected=state.copy()
                    projected[np.array([bool(j & (1 << physical))!=bool(z) for j in range(len(state))])]=0
                    updated[word+(z << op['bit'])]=projected
            branches=updated
        elif gate=='reset':
            target=op['wires'][0]
            for word,state in list(branches.items()):
                zero=np.array([not bool(j & (1 << target)) for j in range(len(state))])
                p0=float(np.sum(abs(state[zero])**2));p1=float(np.sum(abs(state[~zero])**2))
                if p0>1e-20 and p1>1e-20:
                    raise ValueError('reset of an unknown coherent bit is not a pure branch operation')
                if p1>p0:branches[word]=apply_primitive(state,_primitive('x',[target]),q)
        elif gate=='repeat':
            for word,state in list(branches.items()):
                for _ in range(op['count']):
                    for item in op['body']:state=apply_primitive(state,item,q);applications+=1
                branches[word]=state
        elif gate=='feedback':
            for word,state in list(branches.items()):
                theta=float.fromhex(op['coefficient_hex'])*word
                state=apply_primitive(state,_primitive('gphase',angle=theta/2),q)
                branches[word]=apply_primitive(state,_primitive('rz',[physical],theta),q)
                applications+=2
        else:
            for word,state in list(branches.items()):branches[word]=apply_primitive(state,op,q);applications+=1
    output=np.zeros((1 << m,1 << data),dtype=complex)
    bond_leakage=0.
    for word,state in branches.items():
        # The final physical bit is its measured LSB-storage word bit; undo only
        # this known measurement value when reading the retained system ket.
        z=(word >> (m-1)) & 1
        if z:state=apply_primitive(state,_primitive('x',[physical]),q)
        output[word]=state[:1 << data]
        bond_leakage+=float(np.sum(abs(state[1 << data:])**2))
    probabilities=np.sum(abs(output)**2,axis=1)
    return {'branch_vectors':output,'probabilities':probabilities,
            'norm':float(probabilities.sum()),'bond_leakage':bond_leakage,
            'actual_primitive_applications_across_all_classical_branches':applications,
            'admitted_branch_work':work}


def decode_word(word, phase_bits, offset_cycles):
    _integer(phase_bits,'phase_bits',2,MAX_COEFFICIENT_BITS)
    _integer(word,'word',0,(1 << phase_bits)-1)
    offset=_finite(offset_cycles,'offset_cycles')
    if abs(offset)>.5/(1 << phase_bits):raise ValueError('offset outside one cell')
    return (word/(1 << phase_bits)-offset)%1


def instantiate_offset(template, offset_cycles):
    validate_program(template)
    m=template['phase_bits'];offset=_finite(offset_cycles,'offset_cycles')
    if abs(offset)>.5/(1 << m):raise ValueError('dither outside one cell')
    result=copy.deepcopy(template);result['offset_cycles']=offset
    for item in result['instructions']:
        if item.get('role')=='dither':
            theta=2*math.pi*(1 << item['clock_bit'])*offset
            item['angle_hex']=(theta/2 if item['gate']=='gphase' else theta).hex()
    return result


def repeated_confidence_plan(spec, witness, *, total_failure=.02,
                             synthesis_TV_allowance=1e-5,
                             numeric_realization_TV_allowance=1e-8,
                             physical_fault_budget=.001,
                             repetitions=1, scalar_phase_promise=False):
    """Conditional single-shot or odd scalar-median budget; no native claim.

    The realization and physical quantities are supplied promises. Only the
    truncation witness is computed here. The interval confidence uses a fresh
    ideal continuous uniform dither at every trial; a binary PRNG is separate.
    """
    from fractions import Fraction
    if not isinstance(spec,ClockSpec) or not isinstance(witness,dict):
        raise ValueError('a constructor-bound ClockSpec/witness pair is required')
    identity={'phase_bits':spec.phase_bits,'half_width_cycles_hex':float(spec.half_width_cycles).hex(),
              'bond_limit':spec.bond_limit}
    if witness.get('clock_spec')!=identity:
        raise ValueError('confidence witness belongs to a different clock/width/bond')
    # Recompute the bounded numerical DPSS/SVD witness. A hash or caller-supplied
    # confidence scalar alone cannot establish the spectral/approximation claim.
    _,_,verified=make_clock(spec)
    bound_fields=('target_coefficients_sha256','MPS_tensor_source_sha256',
                  'ideal_DPSScandidate_confidence','conditional_output_TV_bound',
                  'conditional_confidence_lower','discarded_squared_sum',
                  'retained_norm_before_normalization')
    if any(witness.get(k)!=verified[k] for k in bound_fields):
        raise ValueError('confidence witness differs from its recomputed constructor')
    _integer(repetitions,'repetitions',1,MAX_REPETITIONS)
    if repetitions%2==0:raise ValueError('odd median repetition count required')
    if repetitions>1 and scalar_phase_promise is not True:
        raise ValueError('scalar median requires phase in [W,1-W]; no implicit circular median')
    budgets=[_finite(x,n) for x,n in [(total_failure,'total_failure'),
            (synthesis_TV_allowance,'synthesis_TV_allowance'),
            (numeric_realization_TV_allowance,'numeric_realization_TV_allowance'),
            (physical_fault_budget,'physical_fault_budget')]]
    if not 0<budgets[0]<1 or any(not 0<=x<1 for x in budgets[1:]):raise ValueError('invalid failure/TV budgets')
    raw_q=1-verified['conditional_confidence_lower']+budgets[1]+budgets[2]
    if not 0<raw_q<1:raise ValueError('no useful per-trial confidence under this truncation/realization contract')
    q=Fraction.from_float(math.nextafter(raw_q,math.inf));R=repetitions
    median=sum((Fraction(math.comb(R,k))*q**k*(1-q)**(R-k) for k in range((R+1)//2,R+1)),Fraction())
    total=median+Fraction.from_float(budgets[3])
    if total>Fraction.from_float(budgets[0]):raise ValueError('requested total failure does not fit this window/bond/repetition budget')
    exact=lambda value:{'numerator_hex':hex(value.numerator),'denominator_hex':hex(value.denominator)}
    return {'schema':'openquantum.dpss_mps.conditional_confidence.v2','repetitions':R,
            'half_width_cycles':spec.half_width_cycles,'per_trial_bad_upper':float(q),
            'median_bad_upper_fraction':exact(median),
            'total_bad_upper_fraction':exact(total),
            'total_failure_requested':budgets[0],
            'synthesis_TV_allowance_per_trial':budgets[1],
            'numeric_realization_TV_allowance_per_trial':budgets[2],
            'physical_fault_budget_per_output':budgets[3],
            'scalar_phase_promise_required':R>1,
            'clock_spec':identity,'witness_target_sha256':verified['target_coefficients_sha256'],
            'confidence_preprocessing_recomputed':True,'additional_DPSS_SVD_constructor_calls':1,
            'input_state_contract':'prepared eigenstate; a desired component of a spectral mixture requires a separate overlap/output contract',
            'conditional_on_exact_continuous_dither_IID_and_declared_error_promises':True,
            'native_or_hardware_or_PRNG_certificate':False}


def sample_output(template, *, seed=17, repetitions=1):
    """Fresh offsets and full raw Born laws; categorical normalization is logged."""
    _integer(seed,'seed',0,(1 << 32)-1)
    _integer(repetitions,'repetitions',1,MAX_REPETITIONS)
    if repetitions%2==0:raise ValueError('odd scalar median requires an odd repetition count')
    aggregate=simulation_work(template)*repetitions
    if aggregate>MAX_SAMPLING_AGGREGATE_APPLICATIONS:
        raise ValueError('aggregate fresh-trial branch work cap exceeded before sampling')
    m=template['phase_bits'];rng=np.random.default_rng(seed);rows=[]
    for index in range(repetitions):
        offset=float(rng.uniform(-.5/(1 << m),.5/(1 << m)))
        program=instantiate_offset(template,offset)
        result=simulate_branches(program);p=result['probabilities']
        if not np.isfinite(p).all() or np.any(p<0) or abs(result['norm']-1)>OPERATOR_TOLERANCE:
            raise ValueError('unacceptable raw simulated Born table')
        normalized=p/result['norm']
        word=int(rng.choice(len(p),p=normalized))
        estimate=decode_word(word,m,offset)
        rows.append({'trial':index,'offset_cycles_hex':offset.hex(),'word':word,
                     'readout_bits_lsb_first':[(word >> r)&1 for r in range(m)],
                     'estimate_cycles':estimate,'raw_Born_norm':result['norm'],
                     'categorical_CPU_normalization_mass_change':abs(1-result['norm']),
                     'all_raw_Born_probabilities':p.tolist(),'bond_leakage':result['bond_leakage']})
    estimates=sorted(row['estimate_cycles'] for row in rows)
    return {'seed':seed,'rows':rows,'scalar_median':estimates[len(estimates)//2],
            'admitted_aggregate_branch_work':aggregate,
            'scalar_median_confidence_requires_separate_phase_promise':repetitions>1,
            'fresh_preparations':repetitions,
            'raw_tables_retained_and_normalization_disclosed':True,
            'PRNG_and_floating_sampler_are_not_hardware_confidence_certificates':True}


def qasm3(program):
    validate_program(program)
    q=program['qubits'];m=program['phase_bits'];physical=q-1
    lines=['OPENQASM 3.0;','include "stdgates.inc";',f'qubit[{q}] q;',f'bit[{m}] result;',f'uint[{m}] y = 0;']
    def emit(op,indent=''):
        gate=op['gate'];w=op['wires']
        if gate=='gphase':return [indent+f'gphase({float.fromhex(op["angle_hex"]):.17g});']
        if gate in ('ry','rz'):return [indent+f'{gate}({float.fromhex(op["angle_hex"]):.17g}) q[{w[0]}];']
        if gate=='cx':return [indent+f'cx q[{w[0]}], q[{w[1]}];']
        if gate in ('x','h','reset'):return [indent+f'{gate} q[{w[0]}];']
        raise ValueError('cannot export an opaque primitive')
    for op in program['instructions']:
        if op['gate']=='repeat':
            lines.append(f'for int repetition in [0:{op["count"]-1}] {{')
            for item in op['body']:lines.extend(emit(item,'  '))
            lines.append('}')
        elif op['gate']=='feedback':
            coefficient=float.fromhex(op['coefficient_hex'])
            lines.extend(['{',f'  float[64] feedback = {coefficient:.17g} * float[64](y);',
                          '  gphase(feedback / 2);',f'  rz(feedback) q[{physical}];','}'])
        elif op['gate']=='measure':
            r=op['bit'];lines.extend([f'result[{r}] = measure q[{physical}];',
                                     f'if (result[{r}]) {{ y += {1 << r}; }}'])
        else:lines.extend(emit(op))
    return '\n'.join(lines)+'\n'

