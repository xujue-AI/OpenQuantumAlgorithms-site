# SPDX-License-Identifier: MIT
"""Selected-pulse source for the original diagonal Ising chain.

Only source generation runs here. The finite output check is a separate
bounded program. A supplied schedule describes one conditional preparation;
the fresh-choice averaged population is a different output. RZ is unsynthesized.
"""
from __future__ import annotations

from bisect import bisect_right
from dataclasses import dataclass
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import random

METHOD_ID = "same-h-chain-gaussian3-m34-v1"
PROTOCOL_SHA = "a9dd15b864af838dcb40da2d19c682bfa28529808175c3449e218ef8bab4b54c"
MAX_N = 64
MAX_K = 65536
STEPS = 384
GRID = 2**53
MAX_FLAT = 600000
MAX_EXPANDED = 20000000000
MAX_BYTES = 8*1024*1024
MAX_INPUT = 128*1024


def integer(x, low, high, name):
    if type(x) is not int or not low <= x <= high:
        raise ValueError(f"{name} outside [{low},{high}]")
    return x


def _legendre(x):
    a, b = 1.0, x
    for k in range(1,17):
        a,b = b, ((2*k+1)*x*b-k*a)/(k+1)
    return b,17*(x*b-a)/(x*x-1)


def make_protocol():
    """Materialize fixed binary64 words; do not estimate output quality."""
    roots=[]
    for k in range(1,18):
        x=math.cos(math.pi*(k-.25)/17.5)
        for _ in range(32):
            p, dp = _legendre(x)
            nxt=x-p/dp
            if nxt == x:
                break
            x=nxt
        if abs(_legendre(x)[0])>1e-13:
            raise ValueError("GL17 root construction failed")
        roots.append(x)
    roots.sort()
    nodes=[]; weights=[]
    for panel in range(2):
        for x in roots:
            _,dp=_legendre(x)
            nodes.append(panel+(1+x)/2)
            weights.append(.5/((1-x*x)*dp*dp))
    cdf=[]; total=0.0
    for w in weights[:-1]:
        total+=w
        q=Fraction.from_float(total)*GRID
        cdf.append(-((-q.numerator)//q.denominator))
    cdf.append(GRID)
    previous=0
    cells=[]
    for boundary in cdf:
        cells.append(boundary-previous);previous=boundary
    bath=[]
    for omega in nodes:
        p=Fraction.from_float(1/(1+math.exp(omega)))*GRID
        bath.append(-((-p.numerator)//p.denominator))
    angles=[.01*math.exp(-(((j+.5)/16-12)**2)/18) for j in range(STEPS)]
    protocol={"method_id":METHOD_ID,"n_max":MAX_N,"K_max":MAX_K,
              "steps":STEPS,"dt":"1/16","duration":24,"sigma":3,
              "coupling":"2/25","beta":1,"grid":GRID,
              "nodes":nodes,"weights_binary64":weights,"frequency_cdf":cdf,
              "frequency_cells":cells,"bath_one_counts":bath,
              "pulse_angles":angles,
              "semantics":"finite53 fresh uniform choices; random.Random seed records a conditional schedule, no PRNG independence proof"}
    check_protocol(protocol)
    return protocol


def check_protocol(p):
    if type(p) is not dict or p.get("method_id")!=METHOD_ID:
        raise ValueError("wrong selected-chain protocol")
    for key,value in (("steps",STEPS),("grid",GRID),("duration",24),("sigma",3),("beta",1)):
        if p.get(key)!=value or type(p[key]) is not int:
            raise ValueError("fixed protocol changed")
    for key,value in (("n_max",MAX_N),("K_max",MAX_K),("dt","1/16"),("coupling","2/25"),
                      ("semantics","finite53 fresh uniform choices; random.Random seed records a conditional schedule, no PRNG independence proof")):
        if p.get(key)!=value or type(p[key]) is not type(value):
            raise ValueError("fixed protocol metadata changed")
    for key,size in (("nodes",34),("weights_binary64",34),("frequency_cdf",34),
                     ("frequency_cells",34),("bath_one_counts",34),("pulse_angles",STEPS)):
        if type(p.get(key)) is not list or len(p[key])!=size:
            raise ValueError("fixed protocol array shape changed")
    for x in p["nodes"]:
        if type(x) is not float or not math.isfinite(x) or not 0<x<2:
            raise ValueError("frequency outside fixed domain")
    if p["nodes"]!=sorted(p["nodes"]) or len(set(p["nodes"]))!=34:
        raise ValueError("frequency ordering changed")
    for x in p["weights_binary64"]:
        if type(x) is not float or not math.isfinite(x) or not 0<x<1:
            raise ValueError("quadrature weight outside fixed domain")
    previous=0
    for boundary,cell,bit in zip(p["frequency_cdf"],p["frequency_cells"],p["bath_one_counts"]):
        integer(boundary,previous+1,GRID,"frequency boundary")
        integer(cell,1,GRID,"frequency cell")
        if cell!=boundary-previous: raise ValueError("frequency cells mismatch")
        previous=boundary
        integer(bit,0,GRID,"bath probability cell")
    if previous!=GRID: raise ValueError("frequency law not normalized")
    for x in p["pulse_angles"]:
        if type(x) is not float or not math.isfinite(x) or not 0<x<=.01:
            raise ValueError("pulse angle outside frozen domain")
    # Authenticate every reusable entry point, including in-memory protocols.
    # Shape/domain guards above bound serialization before this exact pin.
    if set(p)!={"method_id","n_max","K_max","steps","dt","duration","sigma","coupling","beta","grid",
                 "nodes","weights_binary64","frequency_cdf","frequency_cells","bath_one_counts","pulse_angles","semantics"}:
        raise ValueError("protocol keys changed")
    raw=(json.dumps(p,indent=2)+'\n').encode()
    if len(raw)>MAX_INPUT or hashlib.sha256(raw).hexdigest()!=PROTOCOL_SHA:
        raise ValueError("frozen source-word protocol changed")
    return p


def read_protocol(path):
    path=Path(path)
    if path.is_symlink() or path.stat().st_size>MAX_INPUT:
        raise ValueError("protocol file outside bounded input contract")
    return check_protocol(json.loads(path.read_bytes()))


@dataclass(frozen=True)
class Case:
    n:int
    K:int
    mode:str
    seed:int

    def __post_init__(self):
        integer(self.n,1,MAX_N,"n");integer(self.K,1,MAX_K,"K")
        integer(self.seed,1,2**64-1,"seed")
        if type(self.mode) is not str or self.mode not in ("ground","thermal"):
            raise ValueError("mode outside fixed contract")
        if source_counts(self)["expanded_upper"]>MAX_EXPANDED:
            raise ValueError("expanded work cap exceeded")


def source_counts(case,repetitions=1,bath_x=None):
    if type(case) is not Case:raise ValueError("Case required")
    integer(case.n,1,MAX_N,"n");integer(case.K,1,MAX_K,"K")
    if case.mode not in ("ground","thermal"): raise ValueError("wrong mode")
    integer(repetitions,1,1000000,"repetitions")
    if bath_x is not None: integer(bath_x,0,case.K,"bath_x")
    if case.mode=="ground" and bath_x not in (0,None): raise ValueError("ground bath cannot be one")
    fixed=(8*case.n+3)*case.K*STEPS+2*case.n+case.K+1
    hi=fixed+(case.K if case.mode=="thermal" else 0)
    if hi>MAX_EXPANDED: raise ValueError("expanded work cap exceeded")
    rng={"site":case.K,"frequency_bits53":case.K,
         "bath_bits53":case.K if case.mode=="thermal" else 0}
    return {"n":case.n,"K":case.K,"L":STEPS,"mode":case.mode,
            "qubits":case.n+1,"output_bits":case.n,
            "expanded_fixed":fixed,"expanded_upper":hi,
            "expanded_exact":None if bath_x is None else fixed+bath_x,
            "primitive_counts_fixed":{"rz":(4*case.n+1)*case.K*STEPS,
             "cx":(4*case.n-2)*case.K*STEPS,"h":4*case.K*STEPS,
             "reset":case.n+case.K+1,"measure":case.n},
            "fresh_choice_calls_per_preparation":rng,
            "repetitions":repetitions,"repeated_instruction_range":[fixed*repetitions,hi*repetitions],
            "repeated_rng_calls":{k:v*repetitions for k,v in rng.items()},
            "controller":"site rejection words, classical gate dispatch/table lookup/comparison work unmeasured; pulse and law tables built once",
            "physical":"RZ synthesis, routing, reset/readout/control timing and noise, code distance, factories, physical space/time uncomputed",
            "accuracy":"counting only, does not establish output quality or sampling confidence"}


def make_schedule(case,p):
    check_protocol(p)
    if type(case) is not Case: raise ValueError("Case required")
    rng=random.Random(case.seed)
    sites=[]; frequencies=[]; bits=[]
    for _ in range(case.K):
        sites.append(rng.randrange(case.n))
        frequencies.append(bisect_right(p["frequency_cdf"],rng.getrandbits(53)))
        bits.append(int(rng.getrandbits(53)<p["bath_one_counts"][frequencies[-1]]) if case.mode=="thermal" else 0)
    return {"method_id":METHOD_ID,"n":case.n,"K":case.K,"mode":case.mode,
            "seed":case.seed,"rng":"random.Random(MT19937)","choice_order":"site/frequency/bath_bit",
            "sites":sites,"frequency_indices":frequencies,"bath_bits":bits,
            "choice_calls":source_counts(case)["fresh_choice_calls_per_preparation"]}


def check_schedule(case,s):
    if type(case) is not Case or type(s) is not dict:
        raise ValueError("bounded case/schedule required")
    if set(s)!={"method_id","n","K","mode","seed","rng","choice_order","sites","frequency_indices","bath_bits","choice_calls"}:
        raise ValueError("schedule keys changed")
    for key,value in (("method_id",METHOD_ID),("n",case.n),("K",case.K),("mode",case.mode),("seed",case.seed)):
        if s.get(key)!=value or type(s[key]) is not type(value):
            raise ValueError("schedule case join mismatch")
    for key,high in (("sites",case.n-1),("frequency_indices",33),("bath_bits",1)):
        if type(s.get(key)) is not list or len(s[key])!=case.K:
            raise ValueError("schedule shape outside fixed bounds")
        for x in s[key]: integer(x,0,high,key)
    if case.mode=="ground" and any(s["bath_bits"]): raise ValueError("wrong ground schedule")
    if s["rng"]!="random.Random(MT19937)" or s["choice_order"]!="site/frequency/bath_bit":
        raise ValueError("schedule controller provenance mismatch")
    expected=source_counts(case)["fresh_choice_calls_per_preparation"]
    if type(s["choice_calls"]) is not dict or set(s["choice_calls"])!=set(expected):
        raise ValueError("schedule choice accounting mismatch")
    for key,value in expected.items():
        if type(s["choice_calls"][key]) is not int or s["choice_calls"][key]!=value:
            raise ValueError("schedule choice accounting mismatch")
    return s


def round_operations(n,site,index,p):
    """Yield primitive tuples (name, wires, angle) in mathematical wire order."""
    integer(n,1,MAX_N,"n");integer(site,0,n-1,"site");integer(index,0,33,"frequency")
    check_protocol(p)
    half=[]
    for j in range(n): half.append(("rz",(j,),(1+(j%3)/8)/32))
    for j in range(n-1):
        half.extend((("cx",(j,j+1),None),("rz",(j+1,),1/128),("cx",(j,j+1),None)))
    half.append(("rz",(n,),-p["nodes"][index]/32))
    for angle in p["pulse_angles"]:
        yield from half
        yield ("h",(site,),None);yield ("h",(n,),None);yield ("cx",(site,n),None)
        yield ("rz",(n,),angle);yield ("cx",(site,n),None)
        yield ("h",(site,),None);yield ("h",(n,),None)
        yield from reversed(half)


def _line(operation):
    name,wires,angle=operation
    if name=="rz": return f"rz({angle:.17g}) q[{wires[0]}];"
    if name=="cx": return f"cx q[{wires[0]}],q[{wires[1]}];"
    return f"{name} q[{wires[0]}];"


def round_qasm(n,site,index,p):
    operations=round_operations(n,site,index,p)
    return 'OPENQASM 2.0;\ninclude "qelib1.inc";\n'+f'qreg q[{n+1}];\n'+''.join(_line(op)+'\n' for op in operations)


def flat_qasm(case,s,p):
    check_protocol(p);check_schedule(case,s)
    if source_counts(case)["expanded_upper"]>MAX_FLAT:
        raise ValueError("600k flat source cap; select explicit bounded QASM3 loop")
    lines=['OPENQASM 2.0;','include "qelib1.inc";',f'qreg q[{case.n+1}];',f'creg c[{case.n}];']
    lines.extend(f'reset q[{j}];' for j in range(case.n+1))
    for a,r,b in zip(s["sites"],s["frequency_indices"],s["bath_bits"]):
        if b:lines.append(f'x q[{case.n}];')
        lines.extend(_line(op) for op in round_operations(case.n,a,r,p))
        lines.append(f'reset q[{case.n}];')
    lines.extend(f'measure q[{j}] -> c[{j}];' for j in range(case.n))
    text='\n'.join(lines)+'\n'
    if len(text.encode())>MAX_BYTES: raise ValueError("source byte cap")
    return text


def loop_qasm(case,s,p):
    """Actual H/CX/RZ loops with bounded literal arrays, no opaque unitary gate."""
    check_protocol(p);check_schedule(case,s)
    lines=['OPENQASM 3.0;','include "stdgates.inc";',f'qubit[{case.n+1}] q;',f'bit[{case.n}] c;']
    for kind,name,data in (("uint[6]","sites",s["sites"]),("uint[6]","frequencies",s["frequency_indices"]),("uint[1]","bath_bits",s["bath_bits"])):
        lines.append(f'array[{kind},{case.K}] {name} = '+'{'+','.join(map(str,data))+'};')
    for name,data in (("omega",p["nodes"]),("pulse",p["pulse_angles"])):
        lines.append(f'array[float[64],{len(data)}] {name} = '+'{'+','.join(format(x,'.17g') for x in data)+'};')
    lines.extend(f'reset q[{j}];' for j in range(case.n+1))
    lines.append(f'for int k in [0:{case.K-1}] {{')
    lines.append(f'  if (bath_bits[k] == 1) {{ x q[{case.n}]; }}')
    lines.append('  for int ell in [0:383] {')
    half=[]
    for j in range(case.n):half.append(f'rz({(1+(j%3)/8)/32:.17g}) q[{j}];')
    for j in range(case.n-1):half.extend((f'cx q[{j}],q[{j+1}];',f'rz(0.0078125) q[{j+1}];',f'cx q[{j}],q[{j+1}];'))
    half.append(f'rz(-omega[frequencies[k]]/32) q[{case.n}];')
    lines.extend('    '+line for line in half)
    lines.extend(('    h q[sites[k]];',f'    h q[{case.n}];',f'    cx q[sites[k]],q[{case.n}];',f'    rz(pulse[ell]) q[{case.n}];',f'    cx q[sites[k]],q[{case.n}];','    h q[sites[k]];',f'    h q[{case.n}];'))
    lines.extend('    '+line for line in reversed(half))
    lines.extend(('  }',f'  reset q[{case.n}];','}'))
    lines.extend(f'c[{j}] = measure q[{j}];' for j in range(case.n))
    text='\n'.join(lines)+'\n'
    if len(text.encode())>MAX_BYTES: raise ValueError("loop source byte cap")
    return text


def write_source(path,case,s,p,flat=False):
    path=Path(path)
    if path.exists(): raise ValueError("source output must be new")
    text=flat_qasm(case,s,p) if flat else loop_qasm(case,s,p)
    with path.open('x') as stream:stream.write(text)
    raw=path.read_bytes()
    return {"file":path.name,"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),
            "format":"QASM2-flat" if flat else "QASM3-primitive-loop",
            "source_counts":source_counts(case,bath_x=sum(s["bath_bits"])),
            "quality":"unvalidated source; separate finite check required"}
