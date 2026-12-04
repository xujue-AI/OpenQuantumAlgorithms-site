# SPDX-License-Identifier: MIT
"""Original compiled symplectic CPF4, arXiv 2409.08265v4 Proposition 3.

Default access is supplied as two internally commuting rational Pauli lists.
The opt-in s4-partitions backend constructs noncommuting partition access,
with its approximation and every inner pulse charged separately. Partitions
may overlap and fail to commute with each other. The corrector is
a symmetrized nested group-commutator circuit, not a dense exponential gate.
All large outputs are source-only; physical synthesis and kernels are separate.
"""
from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction as F
from functools import lru_cache
import math
from pathlib import Path
import re

import numpy as np
from qiskit import QuantumCircuit, qasm2
from qiskit.circuit.library import U1Gate
from qiskit.quantum_info import Operator, DensityMatrix
from scipy.linalg import expm

MAX_QUBITS = 32
MAX_TERMS = 64
MAX_REPETITIONS = 1024
MAX_SOURCE_ACTIONS = 500_000
MAX_DENSE_QUBITS = 3
MAX_DENSE_ACTIONS = 12_000
MAX_DENSE_VISITS = 4_000_000
MAX_INNER_STEPS = 16
PRIMITIVES = frozenset({'h', 's', 'sdg', 'cx', 'rz', 'rx', 'u1', 'reset', 'measure'})


def integer(value, name, low, high):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f'{name} must be an integer in [{low},{high}]')
    return value


def rational(value, name, magnitude=4):
    if type(value) is F:
        q = value
    elif type(value) in (str, int):
        if type(value) is str and (len(value)>160 or not re.fullmatch(r'[+-]?(?:\d+/\d+|\d+(?:\.\d*)?|\.\d+)',value)):
            raise ValueError(f'{name}: bounded decimal or fraction text required')
        q = F(value)
    else:
        raise ValueError(f'{name}: exact rational input required')
    if abs(q)>magnitude or max(q.numerator.bit_length(),q.denominator.bit_length())>256:
        raise ValueError(f'{name}: rational bound exceeded')
    return q


@dataclass(frozen=True)
class Cubic:
    """Exact Q[s]/(s^3-4); s is the positive cube root of four."""
    coeff: tuple[F,F,F]

    @staticmethod
    def of(value):
        return value if type(value) is Cubic else Cubic((F(value),F(0),F(0)))

    def __add__(self, other):
        other=Cubic.of(other)
        return Cubic(tuple(a+b for a,b in zip(self.coeff,other.coeff)))

    __radd__=__add__

    def __neg__(self):return Cubic(tuple(-a for a in self.coeff))
    def __sub__(self,other):return self+-Cubic.of(other)
    def __rsub__(self,other):return Cubic.of(other)+-self

    def __mul__(self, other):
        other=Cubic.of(other);v=[F(0)]*5
        for i,a in enumerate(self.coeff):
            for j,b in enumerate(other.coeff):v[i+j]+=a*b
        v[1]+=4*v[4];v[0]+=4*v[3]
        return Cubic(tuple(v[:3]))

    __rmul__=__mul__

    def __truediv__(self, other):
        if type(other) is Cubic:raise ValueError('Only exact rational divisors supplied')
        return Cubic(tuple(a/F(other) for a in self.coeff))

    def __pow__(self, power):
        integer(power,'algebraic power',0,12);result=Cubic.of(1)
        for _ in range(power):result=result*self
        return result

    def as_dict(self):return {'basis':'1,s,s^2; s^3=4','coefficients':list(map(str,self.coeff))}


ZERO=Cubic.of(0)
ONE=Cubic.of(1)
P=Cubic((F(16,60),F(4,60),F(1,60)))
Q=1-4*P
C=(F(7,5760)*(4*P**5+Q**5)
   +F(1,72)*P*(1-2*P)*(1-3*P)*(1-4*P)*(1-5*P))


@lru_cache(maxsize=1)
def root_interval():
    low,high=F(3,2),F(8,5)
    for _ in range(120):
        middle=(low+high)/2
        if middle**3<4:low=middle
        else:high=middle
    assert low**3<4<high**3
    return low,high


@lru_cache(maxsize=128)
def interval(value):
    value=Cubic.of(value);low,high=root_interval()
    out_low=out_high=value.coeff[0]
    for k,a in enumerate(value.coeff[1:],1):
        ends=(a*low**k,a*high**k)
        out_low+=min(ends);out_high+=max(ends)
    return out_low,out_high


def floating(value):
    low,high=interval(value)
    return float((low+high)/2)


def inverse_word(word):return [(name,-value)for name,value in reversed(word)]


def commutator_word(left,right):
    return left+right+inverse_word(left)+inverse_word(right)


def corrector_word():
    a=[('A',ONE)];b=[('B',C/2)]
    nested=commutator_word(a,commutator_word(a,commutator_word(a,b)))
    flipped=[(name,-value)for name,value in nested]
    return nested+flipped


def strang_word(scale=ONE):return [('A',scale/2),('B',scale),('A',scale/2)]


def suzuki_word():
    return strang_word(P)+strang_word(P)+strang_word(Q)+strang_word(P)+strang_word(P)


def multiply_series(left,right,degree):
    out={}
    for a,av in left.items():
        for b,bv in right.items():
            if len(a)+len(b)<=degree:
                key=a+b;out[key]=out.get(key,ZERO)+av*bv
    return {key:value for key,value in out.items()if value!=ZERO}


def word_series(word,degree):
    result={'':ONE}
    for name,scale in word:
        factor={name*k:scale**k/math.factorial(k)for k in range(degree+1)}
        result=multiply_series(result,factor,degree)
    return result


@lru_cache(maxsize=1)
def exact_series_certificate():
    """Exact free-word checks, not a Lean/Rocq or floating-backend proof."""
    s=word_series(suzuki_word(),5)
    for degree in range(5):
        for bits in range(2**degree):
            word=''.join('B'if bits>>k&1 else'A'for k in range(degree))
            assert s.get(word,ZERO)==Cubic.of(F(1,math.factorial(degree)))
    # S4 agrees through degree four, so its fifth-order discrepancy is its
    # leading logarithmic discrepancy. This independent coefficient matches
    # Proposition3's c, and the other one-B positions match ad_A^4 B.
    one_b={word:s.get(word,ZERO)-Cubic.of(F(1,120))
           for word in ['AAAAB','AAABA','AABAA','ABAAA','BAAAA']}
    for j,word in enumerate(one_b):assert one_b[word]==C*((-1)**j*math.comb(4,j))
    g=word_series(corrector_word(),5)
    intended={'':ONE,'AAAB':C,'AABA':-3*C,'ABAA':3*C,'BAAA':-C}
    assert g=={k:v for k,v in intended.items()if v!=ZERO}
    c_low,c_high=interval(C);p_low,p_high=interval(P)
    assert F(2,5)<p_low<p_high<F(5,12)
    assert -F(1,1000)<c_low<c_high<F(1,1000)
    return {'suzuki_agrees_through_degree':4,'corrector_agrees_through_degree':5,
            'one_B_degree5_cancelled_by_C4':True,'c_exact':C.as_dict(),
            'p_exact':P.as_dict(),'c_interval':list(map(str,(c_low,c_high))),
            'root_interval':list(map(str,root_interval())),
            'formal_proof':False,'scope':'Exact rational quotient/free-word certificate for these supplied words.'}


def commute(left,right):
    return sum(a!='I'and b!='I'and a!=b for a,b in zip(left,right))%2==0


@dataclass(frozen=True)
class Model:
    n: int
    A: tuple
    B: tuple
    access_backend: str = 'commuting'
    inner_steps: int = 1

    def __post_init__(self):
        integer(self.n,'data qubits',1,MAX_QUBITS)
        if self.access_backend not in ['commuting','s4-partitions']:
            raise ValueError('access_backend must be commuting or s4-partitions')
        integer(self.inner_steps,'inner partition steps',1,MAX_INNER_STEPS)
        for name in ['A','B']:
            supplied=getattr(self,name)
            if not isinstance(supplied,(list,tuple))or not len(supplied)<=MAX_TERMS:
                raise ValueError('Bounded partition table required')
            terms=[];seen=set()
            for row in supplied:
                if not isinstance(row,(list,tuple))or len(row)!=2:raise ValueError('label/coefficient pair required')
                label,value=row
                if type(label)is not str or len(label)!=self.n or set(label)-set('IXYZ'):
                    raise ValueError('literal full-width Pauli label required')
                if label in seen:raise ValueError('Duplicate Pauli entries are not implicit aggregation')
                if set(label)=={'I'} and self.access_backend=='commuting':
                    raise ValueError('Scalar identity access needs explicit opt-in literal phase-pair backend')
                seen.add(label);terms.append((label,rational(value,name)))
            if self.access_backend=='commuting' and any(not commute(a[0],b[0])for i,a in enumerate(terms)for b in terms[i+1:]):
                raise ValueError('Each supplied partition must commute internally; cross-partition overlap is allowed')
            object.__setattr__(self,name,tuple(terms))

    def norm(self,name):return sum((abs(v)for _,v in getattr(self,name)),F(0))
    def partition_commuting(self,name):
        terms=getattr(self,name)
        return all(commute(a[0],b[0])for i,a in enumerate(terms)for b in terms[i+1:])
    def uses_inner(self,name):return self.access_backend=='s4-partitions' and not self.partition_commuting(name)
    def as_dict(self):
        return {'n':self.n,'A':[[p,str(v)]for p,v in self.A],'B':[[p,str(v)]for p,v in self.B],
                'partition_norm_upper_exact':[str(self.norm('A')),str(self.norm('B'))],
                'label_order':'Qiskit: rightmost letter is wire zero',
                'internally_commuting_partitions':all(self.partition_commuting(name)for name in ['A','B']),
                'access_backend':self.access_backend,'inner_steps':self.inner_steps,
                'constructed_partition_modes':{name:'symmetric-s4'if self.uses_inner(name)else'exact-commuting-Paulis'
                                                for name in ['A','B']},
                'identity_phases':'U1(-theta) then RZ(theta) on wire0; pair equals exp(-i theta/2) I',
                'cross_partition_anticommuting_support':any(va and vb and not commute(a,b)
                                                            for a,va in self.A for b,vb in self.B)}


def chain(n,alpha='1/5'):
    integer(n,'chain width',2,MAX_QUBITS);alpha=rational(alpha,'alpha',1)
    aa=[];bb=[]
    for q in range(n-1):
        p=['I']*n;p[n-1-q]=p[n-2-q]='Z';aa.append((''.join(p),F(1)))
    for q in range(n):
        p=['I']*n;p[n-1-q]='X';bb.append((''.join(p),alpha))
    return Model(n,tuple(aa),tuple(bb))


def pauli_cost(label):
    active=[p for p in label if p!='I']
    if not active:return 2
    if active==['X']:return 1
    return sum(2 if p=='X'else 4 if p=='Y'else 0 for p in active)+2*(len(active)-1)+1


def partition_cost(model,name):
    terms=getattr(model,name)
    if not model.uses_inner(name):return sum(pauli_cost(p)for p,_ in terms)
    second=2*sum(pauli_cost(p)for p,_ in terms[:-1])+pauli_cost(terms[-1][0])
    return 5*model.inner_steps*second


def partition_rotations(model,name,outer_scale):
    """Actual chronological Pauli rotations for one requested partition call."""
    terms=getattr(model,name)
    if not model.uses_inner(name):return [(label,value,outer_scale)for label,value in terms]
    # Mathematical S2 is first-to-last half steps, one full last step, then
    # the inverse ordering of half steps; S4 is its five-stage recursion.
    def second(scale):
        return ([(label,value,scale/2)for label,value in terms[:-1]]
                +[(terms[-1][0],terms[-1][1],scale)]
                +[(label,value,scale/2)for label,value in reversed(terms[:-1])])
    unit=second(outer_scale*P/model.inner_steps)+second(outer_scale*P/model.inner_steps)
    unit+=second(outer_scale*Q/model.inner_steps)
    unit+=second(outer_scale*P/model.inner_steps)+second(outer_scale*P/model.inner_steps)
    return list(reversed(unit*model.inner_steps))


def predicted_actions(model,repetitions,method='cpf4',complete=True):
    integer(repetitions,'repetitions',1,MAX_REPETITIONS)
    if method not in ['s4','cpf4']:raise ValueError('method must be s4 or cpf4')
    costs={name:partition_cost(model,name)for name in ['A','B']}
    total=repetitions*(10*costs['A']+5*costs['B'])
    if method=='cpf4':total+=56*costs['A']+32*costs['B']
    return total+(3*model.n+(model.n+1)//2 if complete else 0)


def admit(model,time,repetitions,method='cpf4',dense=False):
    if type(model)is not Model:raise ValueError('Model required')
    duration=rational(time,'time',2)
    actions=predicted_actions(model,repetitions,method)
    if actions>MAX_SOURCE_ACTIONS:raise ValueError('Full source materialization cap exceeded before construction')
    if dense and (model.n>MAX_DENSE_QUBITS or actions>MAX_DENSE_ACTIONS or actions*4**model.n>MAX_DENSE_VISITS):
        raise ValueError('Separate dense/reference admission exceeded before allocating arrays')
    return duration,actions


def append_pauli(circuit,label,angle):
    active=[q for q,p in enumerate(reversed(label))if p!='I']
    if not active:
        # Correlated source angles retain the scalar phase in QASM2 without
        # an implicit global_phase property. Native synthesis is still open.
        circuit.append(U1Gate(-angle),[0]);circuit.rz(angle,0);return
    target=active[-1]
    if len(active)==1 and label[-1-target]=='X':
        circuit.rx(angle,target);return
    for q in active:
        p=label[-1-q]
        if p=='Y':circuit.sdg(q)
        if p in 'XY':circuit.h(q)
    for q in active[:-1]:circuit.cx(q,target)
    circuit.rz(angle,target)
    for q in reversed(active[:-1]):circuit.cx(q,target)
    for q in reversed(active):
        p=label[-1-q]
        if p in 'XY':circuit.h(q)
        if p=='Y':circuit.s(q)


def angle_interval(scale,coefficient,delta):
    lo,hi=interval(scale);factor=2*coefficient*delta
    return min(factor*lo,factor*hi),max(factor*lo,factor*hi)


def evolution(model,time='1/2',repetitions=4,method='cpf4'):
    duration,_=admit(model,time,repetitions,method);delta=duration/repetitions
    word=suzuki_word()*repetitions
    if method=='cpf4':word=corrector_word()+word+inverse_word(corrector_word())
    circuit=QuantumCircuit(model.n,name=method)
    # A mathematical word is a left-to-right matrix product. Chronological
    # circuit application runs its factors from right to left.
    for partition,scale in reversed(word):
        for label,value,inner_scale in partition_rotations(model,partition,scale):
            low,high=angle_interval(inner_scale,value,delta)
            append_pauli(circuit,label,float((low+high)/2))
    if len(circuit.data)!=predicted_actions(model,repetitions,method,complete=False):raise AssertionError('source cost mismatch')
    return circuit


def preparation(model):
    circuit=QuantumCircuit(model.n);circuit.h(range(model.n))
    circuit.s(range(0,model.n,2));return circuit


def complete_trial(model,time='1/2',repetitions=4,method='cpf4'):
    admit(model,time,repetitions,method)
    circuit=QuantumCircuit(model.n,model.n,name=method+'_complete')
    circuit.reset(range(model.n));circuit.compose(preparation(model),inplace=True)
    circuit.compose(evolution(model,time,repetitions,method),inplace=True)
    circuit.measure(range(model.n),range(model.n));return circuit


def cast_components(model,time,repetitions,method='cpf4'):
    duration,_=admit(model,time,repetitions,method);delta=duration/repetitions
    def one_word(word):
        error=F(0)
        for name,scale in word:
            for label,value,inner_scale in partition_rotations(model,name,scale):
                low,high=angle_interval(inner_scale,value,delta);emitted=F.from_float(float((low+high)/2))
                # An identity pair shares one exactly negated binary64
                # angle; its scalar derivative is1/2. This is casting only,
                # not independent U1/RZ synthesis-error accounting.
                error+=max(abs(emitted-low),abs(emitted-high))/2
        return error
    # Repeated angles are identical. This sums every occurrence without
    # rematerializing r copies during classical step selection.
    splitting=one_word(suzuki_word());corrector=one_word(corrector_word())if method=='cpf4'else F(0)
    return {'one_splitting_step':splitting,'one_corrector_boundary':corrector,
            'total':repetitions*splitting+2*corrector}


def cast_bound(model,time,repetitions,method='cpf4'):
    return cast_components(model,time,repetitions,method)['total']


def partition_access_bound(model,time,repetitions,method='cpf4'):
    """Replace every constructed partition call by its exact exponential."""
    duration,_=admit(model,time,repetitions,method);delta=abs(duration)/repetitions
    def one_word(word):
        total=F(0);maximum=F(0)
        for name,scale in word:
            if model.uses_inner(name):
                gamma=max(map(abs,interval(scale)))
                x=F(7,3)*model.norm(name)*gamma*delta/model.inner_steps
                maximum=max(maximum,x)
                total+=model.inner_steps*x**5/20
        return total,maximum
    splitting,xs=one_word(suzuki_word())
    corrector,xg=one_word(corrector_word())if method=='cpf4'else(F(0),F(0))
    return {'eligible':max(xs,xg)<=1,'one_splitting_step':splitting,
            'one_corrector_boundary':corrector,'total':repetitions*splitting+2*corrector,
            'maximum_inner_step_x':max(xs,xg)}


def finite_bound(model,time,repetitions,method='cpf4'):
    """Conservative universal operator-norm bound; no small-alpha promise used."""
    duration,_=admit(model,time,repetitions,method);delta=abs(duration)/repetitions
    a,b=model.norm('A'),model.norm('B');l=F(7,3)*(a+b)
    g=28*a+F(8,1000)*b;c_norm=F(8,1000)*a**3*b
    xs,xg=l*delta,g*delta
    access=partition_access_bound(model,duration,repetitions,method)
    eligible=xs<=1 and (method=='s4'or xg<=1)and access['eligible']
    splitting=repetitions*xs**5/20
    boundary=F(0)if method=='s4'else 2*c_norm*delta**4+xg**6/120
    corrector_approx=F(0)if method=='s4'else xg**6/240+F(3,2)*(c_norm*delta**4)**2
    casts=cast_components(model,duration,repetitions,method);conversion=casts['total']
    return {'eligible':eligible,'splitting_upper_exact':str(splitting),
            'two_boundary_upper_exact':str(boundary),'corrector_approximation_upper_exact':str(corrector_approx),
            'single_angle_cast_upper_exact':str(conversion),'operator_upper_exact':str(splitting+boundary+conversion+access['total'])if eligible else None,
            'partition_access_upper_exact':str(access['total']),
            'partition_access_eligible':access['eligible'],
            'one_boundary_partition_access_upper_exact':str(access['one_corrector_boundary']),
            'one_boundary_cast_upper_exact':str(casts['one_corrector_boundary']),
            'exact_access_corrector_approximation_scope':'Ideal algebraic44-factor word; constructed partition access and angle casts are additional',
            'emitted_one_boundary_corrector_upper_exact':str(corrector_approx+access['one_corrector_boundary']+casts['one_corrector_boundary'])if eligible else None,
            'proof_domain_exact':{'xs':str(xs),'xg':str(xg),'exp_at_most_three_for_x_le_one':True},
            'premises':['supplied commuting partitions or explicitly constructed S4 access with charged approximation','named Clifford gates ideal',
                        'all emitted rotation occurrences interpreted as exact binary64 angles',
                        'cube-root rational isolation and exact free-word certificate'],
            'excluded':['floating simulator/reference arithmetic certification','native rotation synthesis',
                        'physical faults/routing/factories/controller latency','real-device sampling law']}


def selected_steps(model,time='1/2',operator_error='1/200',method='cpf4'):
    target=rational(operator_error,'operator target',1)
    if target<=0:raise ValueError('positive error target required')
    if method not in ['s4','cpf4']:raise ValueError('method must be s4 or cpf4')
    exact_series_certificate()
    duration=rational(time,'time',2);a,b=model.norm('A'),model.norm('B')
    domain=F(7,3)*(a+b)
    if method=='cpf4':domain=max(domain,28*a+F(8,1000)*b)
    start=max(1,math.ceil(abs(duration)*domain))
    for repetitions in range(start,MAX_REPETITIONS+1):
        try:record=finite_bound(model,time,repetitions,method)
        except ValueError:return {'accepted':False,'reason':'source_materialization_cap','tested_repetitions':repetitions}
        if record['eligible']and F(record['operator_upper_exact'])<=target:
            return {'accepted':True,'method':method,'repetitions':repetitions,'requested_operator_error_exact':str(target),'bound':record}
    return {'accepted':False,'reason':'repetition_cap','tested_repetitions':MAX_REPETITIONS}


def ledger(model,time='1/2',repetitions=4,method='cpf4'):
    duration,expected=admit(model,time,repetitions,method);trial=complete_trial(model,duration,repetitions,method)
    counts=dict(trial.count_ops());assert set(counts)<=PRIMITIVES and len(trial.data)==expected
    return {'model':model.as_dict(),'method':method,'time_exact':str(duration),'repetitions':repetitions,
            'delta_exact':str(duration/repetitions),'actions':len(trial.data),'primitive_counts':counts,
            'dependency_depth':trial.depth(),'global_phase':float(trial.global_phase),
            'corrector_partition_calls_per_boundary':44 if method=='cpf4'else 0,
            'splitting_partition_calls_per_step':15,'finite_bound':finite_bound(model,duration,repetitions,method),
            'partition_primitive_costs':{name:partition_cost(model,name)for name in ['A','B']},
            'explicit_identity_phase_pairs':counts.get('u1',0),
            'arbitrary_rotation_occurrences':sum(counts.get(name,0)for name in ['rx','rz','u1']),
            'included':['all reset/H/S input preparation','both literal corrector words and inverse',
                        'all Suzuki partition evolutions','all data readout bits'],
            'native_synthesis':None,'physical_estimate':None,'formal_proof':None}


def independent_pauli(label):
    n=len(label)
    if n>MAX_DENSE_QUBITS:raise ValueError('Tiny reference guard before dense allocation')
    size=2**n;matrix=np.zeros((size,size),complex)
    for basis in range(size):
        target=basis;phase=1+0j
        for q,p in enumerate(reversed(label)):
            bit=(basis>>q)&1
            if p=='X':target^=1<<q
            elif p=='Y':target^=1<<q;phase*=1j if bit==0 else-1j
            elif p=='Z':phase*=1 if bit==0 else-1
        matrix[target,basis]=phase
    return matrix


def independent_parts(model):
    if model.n>MAX_DENSE_QUBITS:raise ValueError('Tiny reference guard before matrix allocation')
    result=[]
    for name in ['A','B']:
        value=np.zeros((2**model.n,2**model.n),complex)
        for label,coefficient in getattr(model,name):value+=float(coefficient)*independent_pauli(label)
        result.append(value)
    return result


def admit_reference_actions(model,actions):
    if type(model)is not Model or model.n>MAX_DENSE_QUBITS:
        raise ValueError('Tiny access/reference guard before allocation')
    if actions>MAX_DENSE_ACTIONS or actions*4**model.n>MAX_DENSE_VISITS:
        raise ValueError('Expanded access/reference action and visit guard before allocation')


def independent_partition_access(model,name,duration,exact_access=False):
    if name not in ['A','B']:raise ValueError('Reference partition must be A or B')
    admit_reference_actions(model,0)
    admit_reference_actions(model,partition_cost(model,name))
    terms=getattr(model,name);size=2**model.n
    if exact_access or not model.uses_inner(name):
        part=np.zeros((size,size),complex)
        for label,value in terms:part+=float(value)*independent_pauli(label)
        return expm(-1j*float(duration)*part)
    # Reference matrix construction independently forms multi-term Strang
    # and composes its five stages, without calling quantum pulse builders.
    parts=[float(value)*independent_pauli(label)for label,value in terms]
    def second(t):
        result=np.eye(size,dtype=complex)
        for matrix in parts[:-1]:result=result@expm(-1j*t*matrix/2)
        result=result@expm(-1j*t*parts[-1])
        for matrix in reversed(parts[:-1]):result=result@expm(-1j*t*matrix/2)
        return result
    dt=float(duration)/model.inner_steps
    sp=second(floating(P)*dt);sq=second(floating(Q)*dt)
    step=sp@sp@sq@sp@sp
    return np.linalg.matrix_power(step,model.inner_steps)


def independent_word(model,word,delta,exact_access=False):
    admit_reference_actions(model,0)
    if not isinstance(word,(list,tuple))or len(word)>15*MAX_REPETITIONS+88:
        raise ValueError('Tiny word/matrix preallocation guard')
    costs={name:partition_cost(model,name)for name in ['A','B']};actions=0
    for row in word:
        if not isinstance(row,(list,tuple))or len(row)!=2 or row[0]not in costs:
            raise ValueError('Literal partition/scale pair required before reference allocation')
        actions+=costs[row[0]]
        admit_reference_actions(model,actions)
    result=np.eye(2**model.n,dtype=complex)
    for name,scale in word:
        result=result@independent_partition_access(model,name,float(delta)*floating(scale),exact_access)
    return result


def check_case(model,time='1/2',repetitions=4,method='cpf4'):
    duration,_=admit(model,time,repetitions,method,dense=True);delta=duration/repetitions
    certificate=exact_series_certificate();circuit=evolution(model,duration,repetitions,method)
    actual=np.asarray(Operator(circuit).data);step=independent_word(model,suzuki_word(),delta)
    expected=np.linalg.matrix_power(step,repetitions)
    a,b=independent_parts(model);exact=expm(-1j*float(duration)*(a+b))
    corrector_discrepancy=0.0;corrector_access_discrepancy=0.0;total_corrector_discrepancy=0.0
    if method=='cpf4':
        g=independent_word(model,corrector_word(),delta);expected=g@expected@g.conj().T
        nested=a@(a@(a@b-b@a)-(a@b-b@a)@a)-(a@(a@b-b@a)-(a@b-b@a)@a)@a
        corrector=expm(floating(C)*float(delta)**4*nested)
        exact_g=independent_word(model,corrector_word(),delta,exact_access=True)
        corrector_discrepancy=float(np.linalg.norm(exact_g-corrector,2))
        corrector_access_discrepancy=float(np.linalg.norm(g-exact_g,2))
        total_corrector_discrepancy=float(np.linalg.norm(g-corrector,2))
    residual=float(np.max(np.abs(actual-expected)));error=float(np.linalg.norm(actual-exact,2))
    if residual>2e-11:raise AssertionError('Full complex-column word/circuit check failed')
    psi=np.ones(2**model.n,dtype=complex)/math.sqrt(2**model.n)
    for basis in range(len(psi)):psi[basis]*=1j**sum((basis>>q)&1 for q in range(0,model.n,2))
    state=actual@psi;reference=exact@psi
    measured=complete_trial(model,duration,repetitions,method)
    unmeasured=measured.remove_final_measurements(inplace=False)
    mixed=np.eye(2**model.n)/2**model.n
    delivered=np.asarray(DensityMatrix(mixed).evolve(unmeasured).data)
    prep_reset=float(np.max(np.abs(delivered-np.outer(state,state.conj()))))
    if prep_reset>2e-11:raise AssertionError('Full reset/preparation/output density check failed')
    z=np.array([1 if basis&1==0 else-1 for basis in range(len(psi))])
    mean=float(np.dot(z,np.abs(state)**2));exact_mean=float(np.dot(z,np.abs(reference)**2))
    bound=finite_bound(model,duration,repetitions,method)
    if bound['eligible']and error>float(F(bound['operator_upper_exact']))+2e-11:
        raise AssertionError('Observed error exceeds applicable ideal-source bound')
    return {'ledger':ledger(model,duration,repetitions,method),'circuit_word_residual':residual,
            'independent_partition_commutator_norm':float(np.linalg.norm(a@b-b@a,2)),
            'full_operator_error':error,'corrector_to_exact_C4_error':corrector_discrepancy,
            'corrector_partition_access_error':corrector_access_discrepancy,
            'constructed_corrector_to_exact_C4_error':total_corrector_discrepancy,
            'reset_preparation_output_residual':prep_reset,'Z0':mean,'exact_Z0':exact_mean,
            'absolute_Z0_bias':abs(mean-exact_mean),'probabilities':list(map(float,np.abs(state)**2)),
            'simulation_executed':True,'exact_series_certificate':certificate,
            'state_real':state.real.tolist(),'state_imag':state.imag.tolist()}


def readout_contract(model,time='1/2',operator_error='1/200',method='cpf4'):
    selected=selected_steps(model,time,operator_error,method)
    if not selected['accepted']:return selected
    epsilon=F(3,100);mean_target=F(1,20);reserve=F(1,100)
    bound=F(selected['bound']['operator_upper_exact'])
    if 2*bound+epsilon+reserve>mean_target:
        return {'accepted':False,'reason':'mean_error_budget_exceeded','method':method,
                'selected_steps':selected,'operator_error_upper_exact':str(bound),
                'source_mean_error_upper_exact':str(2*bound),
                'statistical_error_exact':str(epsilon),
                'source_plus_statistical_mean_error_exact':str(2*bound+epsilon),
                'physical_and_backend_reserve_unassigned_exact':str(reserve),
                'total_mean_error_upper_exact':str(2*bound+epsilon+reserve),
                'requested_mean_error_exact':str(mean_target)}
    log_upper=F(53,10)
    witness=sum((log_upper**k/F(math.factorial(k))for k in range(41)),F(0))
    assert witness>200
    shots=math.ceil(2*log_upper/epsilon**2)
    base=ledger(model,time,selected['repetitions'],method)
    return {'accepted':True,'method':method,'selected_steps':selected,'complete_trials':shots,
            'statistical_error_exact':str(epsilon),'ideal_IID_failure_exact':'1/100',
            'log_upper_exact':str(log_upper),'positive_Taylor_exp_log_lower_exact':str(witness),
            'source_plus_statistical_mean_error_exact':str(2*bound+epsilon),
            'requested_mean_error_exact':'1/20','physical_and_backend_reserve_unassigned_exact':'1/100',
            'total_actions':shots*base['actions'],'provisioned_data_wires':model.n,
            'total_reset_bits':shots*model.n,'total_readout_bits':shots*model.n,
            'hardware_or_real_QPU_samples':False,'source_bound_premises':selected['bound']['premises'],
            'native_synthesis_or_physical_estimate':None}


def dump_qasm(circuit):
    if float(circuit.global_phase)!=0:raise ValueError('Nonzero scalar phase requires a distinct phase-safe export')
    return qasm2.dumps(circuit)
