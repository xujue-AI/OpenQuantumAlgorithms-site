# SPDX-License-Identifier: MIT
"""A finite QMEGS logical confidence contract and certified grid recovery.

The source is an explicit two-wire P/RY/RZ/CX Hadamard instrument for the
existing H=Z+X/4+I/8, |+Y> fixture. The IID folded-Gaussian and exact Born
model is a mathematical premise. The seeded CPU demonstration is empirical;
it does not certify a library PRNG, hardware, or the archival QMEGS theorem.
No SDK, kernel, native synthesis, provider, GPU, or remote process is used.
"""
from __future__ import annotations

from decimal import Context, Decimal, ROUND_CEILING, ROUND_FLOOR, ROUND_HALF_EVEN
from fractions import Fraction as F
import hashlib
import json
import math
from pathlib import Path

N = 2048
T = F(8)
SIGMA = F(3)
Q = F(1, 10)
ALPHA = F(6)
K = 2
ENERGY_RADIUS = F(3, 10)
STAT_ERROR = F(1, 5)
SOURCE_MEAN_ERROR = F(1, 10**12)
RECOVERY_ERROR = F(1, 10**34)
TRIG_ERROR = F(1, 10**40)
DECIMAL_ROUND_GUARD = F(1, 10**40)
MAX_GRID = 231
MAX_TERMS = N * MAX_GRID
MAX_TIME = F(24)
PRECISION = 50
FLOOR = Context(prec=PRECISION, rounding=ROUND_FLOOR)
CEIL = Context(prec=PRECISION, rounding=ROUND_CEILING)
NEAR = Context(prec=PRECISION, rounding=ROUND_HALF_EVEN)
THETA = math.atan2(.25, 1.)
OMEGA = math.hypot(1., .25)
HALF_PI = math.pi / 2


def rational(value):
    return F.from_float(value) if isinstance(value, float) else F(value)


def record(value):
    value = rational(value)
    return {"numerator": value.numerator, "denominator": value.denominator}


def exp_lower(x, terms=64):
    """Exact finite positive Taylor lower bound on exp(x), x>=0."""
    x = rational(x)
    if not 0 <= x <= 16 or not 1 <= terms <= 128:
        raise ValueError("bounded exponential proof inputs required")
    term = total = F(1)
    for k in range(1, terms + 1):
        term *= x / k
        total += term
    return total


def atan_interval(x, terms=120):
    x = rational(x)
    if not 0 < x <= F(1, 4) or not 4 <= terms <= 128:
        raise ValueError("bounded alternating atan inputs required")
    total = F()
    for k in range(terms):
        total += (-1 if k % 2 else 1) * x**(2*k+1) / (2*k+1)
    next_term = x**(2*terms+1) / (2*terms+1)
    return (total, total + next_term) if terms % 2 == 0 else (total - next_term, total)


def pi_interval():
    a, b = atan_interval(F(1, 5)), atan_interval(F(1, 239))
    return 16*a[0]-4*b[1], 16*a[1]-4*b[0]


PI = pi_interval()


def sqrt_interval(value, bits=128):
    value = rational(value)
    scale = 1 << bits
    low = math.isqrt(value.numerator * scale**2 // value.denominator)
    lower, upper = F(low, scale), F(low + 1, scale)
    if not lower**2 <= value <= upper**2:
        raise ArithmeticError("integer square-root enclosure failed")
    return lower, upper


def max_interval_distance(value, interval):
    value = rational(value)
    return max(abs(value - endpoint) for endpoint in interval)


def source_angle_certificate():
    """Uniform ideal-denotation error of the actual numeric primitive source.

    Each half-RZ parameter is fl(OMEGA*t). |OMEGA*t|<32, so a conservative
    binary64 rounding allowance 2^-47 covers it (and the bias product),
    including subnormal admission. RY pair errors sum to the theta error;
    two half-RZ errors sum to the half-angle error. P errors use Lipschitz 1.
    """
    beta = atan_interval(F(1, 4))
    omega = sqrt_interval(F(17, 16))
    theta_error = max_interval_distance(THETA, beta)
    omega_error = max_interval_distance(OMEGA, omega)
    pi_error = max_interval_distance(HALF_PI, (PI[0]/2, PI[1]/2))
    product_round = F(1, 2**47)
    half_angle_error = MAX_TIME * omega_error + product_round
    full_unitary_error = theta_error + half_angle_error + 2*pi_error + product_round
    # Each bounded quadrature expectation shifts by <=2*operator error;
    # the complex conditional mean shifts by <= their L1 sum.
    mean_error = 4 * full_unitary_error
    # Accepted ideal Gaussian g is rounded once to binary64 t before source
    # emission. |g|<=24 gives |t-g|<=2^-47; ||H||<2 and |grid E|<2 give
    # |C(t)e^(iEt)-C(g)e^(iEg)|<=4|t-g|. Tail classification is before this
    # rounding in this explicitly named contract, unlike a certified claim
    # about an arbitrary library's floating Gaussian/cutoff implementation.
    time_rounding_bias = 4*product_round
    complete_source_bias = mean_error + time_rounding_bias
    if not 24*rational(OMEGA) < 32 or complete_source_bias >= SOURCE_MEAN_ERROR:
        raise ArithmeticError("emitted constants do not meet the source bound")
    return {
        "theta_float": THETA, "omega_float": OMEGA, "half_pi_float": HALF_PI,
        "theta_error_upper": record(theta_error), "omega_error_upper": record(omega_error),
        "half_pi_error_upper": record(pi_error), "binary_product_error_upper": record(product_round),
        "uniform_complete_operator_error_upper": record(full_unitary_error),
        "uniform_complex_conditional_mean_error_upper": record(mean_error),
        "accepted_time_rounding_profile_bias_upper": record(time_rounding_bias),
        "complete_source_profile_bias_upper": record(complete_source_bias),
        "allocated_source_mean_error": record(SOURCE_MEAN_ERROR),
        "scope": "Exact real denotation of emitted numeric P/RY/RZ/CX/H/reset/readout primitives; ideal resets and Born outcomes. No physical-angle, compiler, or simulator arithmetic certificate.",
    }


def actual_grid():
    # Same scalar arithmetic/order as the canonical physical n1 grid.
    lam = float(F(11, 24))
    if rational(lam) < F(11, 24):
        lam = math.nextafter(lam, math.inf)
    start = -math.pi * lam
    step = .1 / 8.
    count = math.floor(2*math.pi*lam*8/.1) + 1
    return tuple(start + j*step for j in range(count))


def finite_contract(grid=None):
    grid = actual_grid() if grid is None else tuple(grid)
    if len(grid) != MAX_GRID or any(not math.isfinite(x) or abs(x)>=2 for x in grid):
        raise ValueError("exact fixed n1 mesh required")
    g = tuple(map(rational, grid))
    if any(a >= b for a, b in zip(g, g[1:])):
        raise ValueError("strictly increasing mesh required")
    gap = max(b-a for a, b in zip(g, g[1:]))
    root = sqrt_interval(F(17, 16))
    modes = ((F(1,8)-root[1], F(1,8)-root[0]), (F(1,8)+root[0], F(1,8)+root[1]))
    nearest = F(1,125)
    if not gap/2 <= nearest or not g[0] < modes[0][0] < modes[1][1] < g[-1]:
        raise ArithmeticError("finite mesh does not cover both promised modes")
    # Mills bound: r_sigma <= exp(-9/2)/3 because sqrt(2/pi)<=1.
    # All inequalities below are checked by exact finite rational series.
    if not PI[0] > 2 or exp_lower(F(9,2), 16) <= F(250,3):
        raise ArithmeticError("tail-mass proof failed")
    tail_mass = F(1,250)
    kernel_bias = 2*tail_mass
    if exp_lower(T*T*ENERGY_RADIUS**2/2, 16) <= 16:
        raise ArithmeticError("outside-neighborhood Gaussian bound failed")
    near_peak_lower = F(1,2)*(1-T*T*nearest**2/2)-kernel_bias
    outside_upper = F(1,16)+kernel_bias
    total_error = STAT_ERROR + SOURCE_MEAN_ERROR + RECOVERY_ERROR
    margin = near_peak_lower-outside_upper-2*total_error
    failure_upper = 4*len(g)/exp_lower(N*STAT_ERROR**2/8,64)
    block = ALPHA/T
    if not margin > 0 or not failure_upper < F(1,20):
        raise ArithmeticError("finite localization/confidence inequality failed")
    if not block > 2*ENERGY_RADIUS or not 2*root[0] > block+2*ENERGY_RADIUS:
        raise ArithmeticError("distinct-mode greedy exclusion inequality failed")
    if not Q < ALPHA/3 or (ALPHA/Q).denominator != 1:
        raise ArithmeticError("declared mesh/block promises failed")
    return {
        "algorithm": "QMEGS Algorithms 1–2, separate sufficient finite logical contract",
        "fixture": {"n":1,"z":"1","x":"1/4","bias":"1/8","preparation":"H then S on data; two fresh quadratures per nonzero time"},
        "spectral_promises": {"dominant_modes":2,"p_min":"1/2","p_tail":"0","gap_lower":"2","reference_used_by_decoder":False},
        "parameters": {"N":N,"T_physical":"8","sigma":"3","q":"1/10","alpha":"6","K":2,"block_radius":"3/4","grid_points":len(g)},
        "accuracy": {"physical_energy_radius":"3/10","simultaneous_two_mode_bijection":True,"statistical_score_error":record(STAT_ERROR),"source_score_bias":record(SOURCE_MEAN_ERROR),"certified_recovery_error":record(RECOVERY_ERROR)},
        "proof_bounds": {"maximum_actual_grid_gap":record(gap),"nearest_grid_radius":record(nearest),"Gaussian_tail_mass_upper":record(tail_mass),"tail_to_zero_profile_bias_upper":record(kernel_bias),"nearest_peak_lower":record(near_peak_lower),"outside_both_energy_neighborhoods_upper":record(outside_upper),"strict_localization_margin":record(margin),"simultaneous_failure_upper":record(failure_upper)},
        "logical_workload_ceiling": {"nonzero_pairs":N,"complete_preparations":2*N,"resets":4*N,"ancilla_readouts":2*N,"literal_primitives":29*N,"maximum_physical_evolution_magnitude":24,"both_quadrature_total_evolution_magnitude":48*N,"classical_complex_exponential_terms":len(g)*N,"peak_quantum_wires":2,"arbitrary_rotation_synthesis_performed":False,"physical_estimate_performed":False},
        "model_premises": ["Independent ideal Gaussian g of standard deviation 8; classify |g|>24 as zero before rounding, otherwise round the accepted time once to nearest binary64. This mathematical Gaussian model is not a certification of a software PRNG or its cutoff order.","Fresh independent exact Born X/Y outcomes of the emitted numeric ideal primitives at every nonzero time; zero entries exactly 1.","The fixed model/preparation and admitted numeric constants pass source_angle_certificate; certified_recovery consumes complete data with exact dyadic grid and open rational blocks."],
        "not_transferred": ["finite PRNG or Gaussian/Bernoulli software law certification","hardware/readout/reset faults or physical rotation realization","the archival paper's hidden asymptotic constants","canonical NumPy score/float-block arithmetic certificate","fixed-accuracy/success physical size scaling","formal Lean/Rocq correspondence"],
    }


def primitive_trial(time, quadrature):
    if quadrature not in ("X","Y") or isinstance(time,bool) or not math.isfinite(time) or not abs(time) <= 24:
        raise ValueError("bounded signed time and X/Y required")
    if time == 0:
        return None  # The Algorithm 1 zero atom invokes no quantum circuit.
    half_angle = OMEGA*time
    operations = []
    def add(name,wires,parameters=(),clbits=()):
        operations.append({"name":name,"qubits":list(wires),"parameters":list(parameters),"clbits":list(clbits)})
    add("reset",(0,));add("reset",(1,));add("h",(0,));add("h",(1,))
    add("p",(1,),(HALF_PI,));add("p",(0,),(-.125*time,));add("ry",(1,),(-THETA,))
    add("rz",(1,),(half_angle,));add("cx",(0,1));add("rz",(1,),(-half_angle,));add("cx",(0,1));add("ry",(1,),(THETA,))
    if quadrature == "Y":add("p",(0,),(-HALF_PI,))
    add("h",(0,));add("measure",(0,),clbits=(0,))
    return {"qubits":2,"clbits":1,"global_phase":0.0,"operations":operations}


def qasm(ir):
    if ir is None:return "// Known zero atom: no quantum circuit.\n"
    lines=["OPENQASM 3.0;",'include "stdgates.inc";',"qubit[2] q;","bit[1] c;"]
    for op in ir["operations"]:
        name=op["name"];wires=",".join(f"q[{q}]" for q in op["qubits"])
        if name=="measure":lines.append("c[0] = measure q[0];")
        else:lines.append(f"{name}"+("("+repr(op["parameters"][0])+")" if op["parameters"] else "")+" "+wires+";")
    return "\n".join(lines)+"\n"


def _dfrac(value, context):
    value=rational(value)
    return context.divide(Decimal(value.numerator),Decimal(value.denominator))


def _interval(value):
    return _dfrac(value,FLOOR),_dfrac(value,CEIL)


def _add(a,b):return FLOOR.add(a[0],b[0]),CEIL.add(a[1],b[1])
def _neg(a):return a[1].copy_negate(),a[0].copy_negate()
def _mul(a,b):
    lower=[FLOOR.multiply(x,y) for x in a for y in b]
    upper=[CEIL.multiply(x,y) for x in a for y in b]
    return min(lower),max(upper)
def _div(a,k):return FLOOR.divide(a[0],Decimal(k)),CEIL.divide(a[1],Decimal(k))


def certified_sincos(angle):
    """Directed Decimal Taylor enclosure after exact rational range reduction."""
    angle=rational(angle)
    if abs(angle)>64:raise ValueError("trigonometric input exceeds 64")
    pi_mid=(PI[0]+PI[1])/2
    quotient=angle/(2*pi_mid)
    turn=(quotient+F(1,2)).numerator//(quotient+F(1,2)).denominator
    reduced=angle-2*turn*pi_mid
    reduction_error=abs(turn)*(PI[1]-PI[0])
    if abs(reduced)>F(22,7):raise ArithmeticError("range reduction enclosure failed")
    x=_interval(reduced);square=_mul(x,x)
    sine_term=sine=x;cosine_term=cosine=_interval(F(1))
    for k in range(1,65):
        sine_term=_div(_neg(_mul(sine_term,square)),(2*k)*(2*k+1));sine=_add(sine,sine_term)
        cosine_term=_div(_neg(_mul(cosine_term,square)),(2*k-1)*(2*k));cosine=_add(cosine,cosine_term)
    remainder=F(22,7)**130/math.factorial(130)+reduction_error
    rem=_dfrac(remainder,CEIL)
    sine=(FLOOR.subtract(sine[0],rem),CEIL.add(sine[1],rem))
    cosine=(FLOOR.subtract(cosine[0],rem),CEIL.add(cosine[1],rem))
    answer=[]
    for pair in (cosine,sine):
        center=NEAR.divide(NEAR.add(*pair),Decimal(2))
        error=max(abs(F(center)-F(endpoint)) for endpoint in pair)
        if error>TRIG_ERROR:raise ArithmeticError("trig interval exceeds proved admission")
        answer.append(center)
    return tuple(answer)


def _cmul(a,b):
    return (NEAR.subtract(NEAR.multiply(a[0],b[0]),NEAR.multiply(a[1],b[1])),
            NEAR.add(NEAR.multiply(a[0],b[1]),NEAR.multiply(a[1],b[0])))


def certified_recovery(times, values, grid=None):
    """Complete bounded score calculation and exact open-block greedy recovery.

    No reference energy, overlap, or spectrum is an input. A recurrence is
    corrected by direct certified exponentials at each nonuniform grid gap;
    the small actual dyadic mesh's gap values are cached for each time.
    Uniform arithmetic error uses |intermediates|<10000, 50 Decimal digits,
    certified initial/increment trig errors and at most 231 recurrences.
    """
    grid=actual_grid() if grid is None else tuple(grid)
    if len(grid)!=MAX_GRID or any(not math.isfinite(x) or abs(x)>=2 for x in grid) or any(a>=b for a,b in zip(grid,grid[1:])):
        raise ValueError("bounded ordered dyadic grid required")
    if len(times)!=N or len(values)!=N:raise ValueError("exact declared N required")
    if any(isinstance(t,bool) or not math.isfinite(t) or abs(t)>24 for t in times):raise ValueError("bounded real signed times required")
    values=tuple(complex(v) for v in values)
    for t,v in zip(times,values):
        if (t==0 and v!=1) or (t!=0 and (v.real not in (-1,1) or v.imag not in (-1,1))):
            raise ValueError("complete X/Y sign records or exact zero identity required")
    gaps=tuple(rational(b)-rational(a) for a,b in zip(grid,grid[1:]))
    sums=[(Decimal(0),Decimal(0)) for _ in grid]
    for t,v in zip(times,values):
        if t==0:
            sums=[(NEAR.add(re,Decimal(1)),im) for re,im in sums]
            continue
        tr=rational(t)
        phase=certified_sincos(rational(grid[0])*tr)
        increments={gap:certified_sincos(gap*tr) for gap in set(gaps)}
        for j in range(len(grid)):
            if j:phase=_cmul(phase,increments[gaps[j-1]])
            item=_cmul(phase,(Decimal(int(v.real)),Decimal(int(v.imag))))
            sums[j]=(NEAR.add(sums[j][0],item[0]),NEAR.add(sums[j][1],item[1]))
            if max(abs(x) for x in (*phase,*item,*sums[j]))>=10000:
                raise ArithmeticError("Decimal rounding-range premise failed")
    # e0<=2u; increment<=2u; each complex product round<=u.
    u=TRIG_ERROR
    phase_error=(2*u+len(grid)*3*u)*(1+2*u)**len(grid)
    complete_error=2*phase_error+3*DECIMAL_ROUND_GUARD
    reported_error=F(1,10**36)
    if not complete_error<reported_error<RECOVERY_ERROR:raise ArithmeticError("score arithmetic proof failed")
    scores=[];means=[]
    for re,im in sums:
        re=NEAR.divide(re,Decimal(N));im=NEAR.divide(im,Decimal(N))
        score=NEAR.sqrt(NEAR.add(NEAR.multiply(re,re),NEAR.multiply(im,im)))
        means.append([str(re),str(im)]);scores.append(F(score))
    g=tuple(map(rational,grid));blocked=[False]*len(grid);selected=[]
    for order in range(K):
        surviving=[j for j,b in enumerate(blocked) if not b]
        if not surviving:break
        index=max(surviving,key=lambda j:(scores[j],-j))
        energy=g[index];radius=ALPHA/T
        blocked=[b or energy-radius<x<energy+radius for x,b in zip(g,blocked)]
        selected.append({"order":order,"grid_index":index,"energy":record(energy),"energy_float":float(energy),"score_center":record(scores[index]),"score_absolute_error_upper":record(RECOVERY_ERROR),"block_lower":record(energy-radius),"block_upper":record(energy+radius)})
    return {"status":"completed_certified_arithmetic_greedy_search" if len(selected)==K else "inconclusive_exhausted_mesh","grid":[record(x) for x in g],"complex_means_decimal":means,"score_centers":[record(x) for x in scores],"selected":selected,"blocked_mask":blocked,"complete_terms":N*len(grid),"uniform_exact_Fourier_score_error_upper":record(RECOVERY_ERROR),"derived_arithmetic_error_upper":record(reported_error),"source_theorem_or_hardware_claimed":False,"reference_used_by_decoder":False,"statistical_good_event_observed_or_certified_from_transcript":False}


def proof_hash():
    return hashlib.sha256(Path(__file__).read_bytes()).hexdigest()


if __name__=="__main__":
    print(json.dumps({"finite_contract":finite_contract(),"source_angles":source_angle_certificate(),"source_sha256":proof_hash()},indent=2))
