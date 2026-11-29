#!/usr/bin/env python3
"""Generate a bounded original Regev sampler, actual checks and cost records."""
from __future__ import annotations

import argparse
from collections import Counter
from fractions import Fraction
import hashlib
from html import escape
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
os.environ.setdefault("MPLCONFIGDIR",str(ROOT/".cache/regev-matplotlib"))
Path(os.environ["MPLCONFIGDIR"]).mkdir(parents=True,exist_ok=True)

import matplotlib
matplotlib.use("Agg")
matplotlib.rcParams["svg.hashsalt"]="openquantum-regev"
import numpy as np
import qiskit
from qiskit import qasm3

from openquantum.regev_factoring import (
    RegevConfig,build_gaussian_register,build_quantum_sample,
    check_quantum_sample,lower_fixed_clifford_t,primitive_source,
    primitive_circuit,resource_ledger,run_factoring,
)


def parameters(config):
    return {"modulus":config.modulus,"prime_roots":list(config.prime_roots),
            "raw_squared_primes":[b*b for b in config.prime_roots],
            "reduced_bases":list(config.reduced_bases),"dimension":config.dimension,
            "coordinate_bits":config.coordinate_bits,"grid":config.grid,
            "gaussian_radius":[config.gaussian_radius.numerator,config.gaussian_radius.denominator],
            "short_vector_bound":[config.short_vector_bound.numerator,config.short_vector_bound.denominator],
            "required_samples_per_batch":config.sample_count}


def write_json(path,values):
    path.write_text(json.dumps(values,indent=2,sort_keys=True)+"\n")


def provenance():
    names=["src/openquantum/regev_factoring.py","scripts/generate_regev_factoring.py",
           "src/openquantum/shor.py","src/openquantum/shor_ripple.py","requirements-lock.txt"]
    pins={name:{"bytes":(ROOT/name).stat().st_size,"sha256":hashlib.sha256((ROOT/name).read_bytes()).hexdigest()} for name in names}
    head=None;tracked=False
    try:
        head=subprocess.run(["git","rev-parse","HEAD"],cwd=ROOT,capture_output=True,text=True,check=True).stdout.strip()
        tracked=subprocess.run(["git","ls-files","--error-unmatch",*names[:2]],cwd=ROOT,capture_output=True).returncode==0
        same=subprocess.run(["git","diff","--quiet","HEAD","--",*names],cwd=ROOT,capture_output=True).returncode==0
    except (OSError,subprocess.CalledProcessError):
        same=False
    return {"source_commit":head if tracked and same else None,"base_commit":head,
            "new_sources_committed":tracked and same,"source_files":pins,
            "environment":{"python":platform.python_version(),"qiskit":qiskit.__version__,
                           "numpy":np.__version__,"matplotlib":matplotlib.__version__,
                           "system":platform.system(),"machine":platform.machine()},
            "device":"CPU sparse primitive simulation; no GPU or native resource estimate"}


def overview(config,path):
    d=config.dimension
    height=130+62*(d+2)
    svg=[f'<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="{height}" viewBox="0 0 1120 {height}">',
         '<rect width="1120" height="100%" fill="#f8fbff" rx="14"/>',
         '<g font-family="Arial,sans-serif" fill="#152b42">',
         '<text x="24" y="30" font-size="19" font-weight="bold">Original Regev Gaussian / modular product / Fourier sampler</text>',
         f'<text x="24" y="54" font-size="12">N={config.modulus}; d={d}; D={config.grid}; R={escape(str(config.gaussian_radius))}; boxes group actual gates, complete streams are downloadable.</text>']
    labels=[f'x{j} [{config.coordinate_bits} wires]' for j in range(d)]+[f'residue [{config.integer_bits} wires]',f'arithmetic work [{2*config.integer_bits+4} wires]']
    for i,label in enumerate(labels):
        y=98+62*i
        svg.extend([f'<text x="24" y="{y+5}" font-size="12">{escape(label)}</text>',f'<line x1="180" y1="{y}" x2="1090" y2="{y}" stroke="#62778d"/>',
                    f'<rect x="185" y="{y-18}" width="60" height="36" rx="5" fill="#e5effb" stroke="#8da8c5"/>',
                    f'<text x="195" y="{y+4}" font-size="11">reset 0</text>',
                    f'<rect x="965" y="{y-18}" width="104" height="36" rx="5" fill="#e8f4ef" stroke="#8ca99d"/>',
                    f'<text x="974" y="{y+4}" font-size="11">all Z readouts</text>'])
        if i<d:
            svg.extend([f'<rect x="278" y="{y-22}" width="142" height="44" rx="6" fill="#e9eefb" stroke="#8ba0c5"/>',
                        f'<text x="288" y="{y-4}" font-size="11">Gaussian RY tree</text><text x="288" y="{y+12}" font-size="10">{config.grid-1} prefix nodes</text>',
                        f'<rect x="772" y="{y-22}" width="139" height="44" rx="6" fill="#f1ecfa" stroke="#a095b8"/>',
                        f'<text x="785" y="{y+4}" font-size="11">positive QFT({config.coordinate_bits})</text>'])
        elif i==d:
            svg.extend([f'<rect x="279" y="{y-19}" width="64" height="38" rx="5" fill="#e9eefb" stroke="#8ba0c5"/>',
                        f'<text x="293" y="{y+4}" font-size="11">X: |1⟩</text>'])
    top=75;boxheight=62*(d+2)-10
    svg.extend([f'<rect x="456" y="{top}" width="267" height="{boxheight}" rx="8" fill="#fff1db" stroke="#b7a487"/>',
                f'<text x="477" y="{top+35}" font-size="13" font-weight="bold">Actual modular multipliers</text>',
                f'<text x="477" y="{top+58}" font-size="12">residue ← ∏ aᵢ^xᵢ mod {config.modulus}</text>',
                f'<text x="477" y="{top+81}" font-size="11">a = {escape(str(config.reduced_bases))}</text>',
                f'<text x="477" y="{top+106}" font-size="11">compute / controlled swap / uncompute</text>',
                f'<text x="477" y="{top+129}" font-size="11">work returns to zero</text>',
                f'<text x="24" y="{height-21}" font-size="11">Every fresh sample is measured. d+4 samples feed exact LLL, Gram–Schmidt prefix projection, modular checks and a gcd certificate.</text>',
                '</g></svg>'])
    path.write_text("\n".join(svg)+"\n")


def estimate_physical(config,max_batches,output):
    """Optional explicit full-source compilation, separate from default checks.

    Root must admit a bounded fresh job.  No large state is constructed;
    actual routing/synthesis caps and catalog feasibility failures are kept.
    """
    from openquantum.scalable_instrument_resources import compile_instrument,estimate_counted_instrument
    from openquantum.scalable_instrument_model import FrozenFactoryCatalog
    from openquantum.instrument_resources import InstrumentProfile
    pins={
      "assets/generated/instrument-resources/thermal-Z/report.json":"d78d8d06e5c85812a02604e1fabfb951a0121613a8b656bda314c4e4e9563b75",
      "assets/generated/instrument-resources/lindblad-Z/report.json":"80188830b9bca6c96ac58dcd7406f9bc00370205b455338bb445a35e6207817f",
    }
    attempted=time.perf_counter()
    samples=max_batches*config.sample_count
    source=primitive_circuit(build_quantum_sample(config,measured=True,reset=True))
    record={"status":"unavailable","actual_source_operations":len(source.data),
            "actual_quantum_wires":source.num_qubits,"provisioned_samples":samples,
            "per_trial_operator_allowance":.005/samples,"native_qdk_factory_queries":0,
            "large_state_simulation_performed":False,"physical_estimate_available":False,
            "catalog_pins":pins}
    try:
        compiled=compile_instrument(source,.005/samples)
        record["actual_compilation"]=compiled.report
        catalog=FrozenFactoryCatalog.from_reports({ROOT/name:pin for name,pin in pins.items()})
        # Conservative fixed maximum for the client's comparisons/dispatch,
        # not a claim that arbitrary-precision LLL takes one hardware cycle.
        dispatch=max_batches*(config.sample_count+(config.dimension+config.sample_count+3)*20_000)
        physical=estimate_counted_instrument(compiled,samples,catalog=catalog,
            profile=InstrumentProfile(),physical_failure_budget=.0025,
            factory_availability_budget=.0025,postprocessing_decisions=dispatch)
        record.update({"status":"conditional_model_computed","physical_estimate_available":True,
                       "model":physical,"postprocessing_dispatch_bound":dispatch})
        record["additional_exclusion"]="Measured classical LLL/offline compilation CPU wall time is separate from controller dispatch and quantum physical runtime."
    except (ValueError,RuntimeError) as error:
        record["failure"]=str(error)
    record["wall_seconds"]=time.perf_counter()-attempted
    record["scalable_model_sources"]={name:{"bytes":(ROOT/name).stat().st_size,"sha256":hashlib.sha256((ROOT/name).read_bytes()).hexdigest()}
       for name in ("src/openquantum/scalable_instrument_resources.py","src/openquantum/scalable_instrument_model.py","src/openquantum/instrument_resources.py")}
    write_json(output/"physical-resources.json",record)
    return record


def generate(output:Path,seed:int,max_batches:int,estimate:bool=False):
    if isinstance(seed,bool) or not isinstance(seed,int) or not 0<=seed<(1<<32):
        raise ValueError("Seed must be an unsigned32-bit integer")
    if isinstance(max_batches,bool) or not isinstance(max_batches,int) or not 1<=max_batches<=64:
        raise ValueError("Batch count must be an integer from1to64")
    owned={"full-trial.qasm","clifford-rotation-trial.qasm","source-primitives.ndjson",
           "overview.svg","gaussian-circuit.svg","scaling.json","scaling.csv",
           "results.json","resources.json","regev_factoring.py","generate_regev_factoring.py",
           "LICENSE.txt","requirements-lock.txt","README.md","manifest.json","physical-resources.json"}
    if output.exists():
        for member in output.iterdir():
            if member.name not in owned or member.is_symlink() or not member.is_file():
                raise ValueError("Refuse unknown or linked files in the public output directory")
    output.mkdir(parents=True,exist_ok=True)
    config=RegevConfig()
    started=time.perf_counter()
    checked=check_quantum_sample(config)
    checked_seconds=time.perf_counter()-started
    started=time.perf_counter()
    factoring=run_factoring(config,seed=seed,max_batches=max_batches)
    factoring_seconds=time.perf_counter()-started
    started=time.perf_counter()
    ledger=resource_ledger(config,max_batches=max_batches)
    source=build_quantum_sample(config,measured=True,reset=True)
    lowered=lower_fixed_clifford_t(source)
    (output/"full-trial.qasm").write_text(qasm3.dumps(source))
    (output/"clifford-rotation-trial.qasm").write_text(qasm3.dumps(lowered))
    with (output/"source-primitives.ndjson").open("w") as stream:
        for index,(name,wires,angles) in enumerate(primitive_source(source)):
            stream.write(json.dumps({"index":index,"gate":name,"qubits":list(wires),"angles":list(angles)})+"\n")
    overview(config,output/"overview.svg")
    figure=build_gaussian_register(config.coordinate_bits,config.gaussian_radius).draw("mpl",fold=30)
    figure.savefig(output/"gaussian-circuit.svg",bbox_inches="tight",metadata={"Date":None})
    import matplotlib.pyplot as plt
    plt.close(figure)
    generation_seconds=time.perf_counter()-started
    scaling=[]
    cases=[RegevConfig(modulus=15,prime_roots=(2,7)),config,
           RegevConfig(modulus=77,prime_roots=(2,3)),
           RegevConfig(modulus=143,prime_roots=(2,3,5),coordinate_bits=4,gaussian_radius=Fraction(3)),
           RegevConfig(modulus=899,prime_roots=(2,3,5),coordinate_bits=4,gaussian_radius=Fraction(3)),
           RegevConfig(modulus=3599,prime_roots=(2,3,5,7),coordinate_bits=4,gaussian_radius=Fraction(4))]
    for case in cases:
        before=time.perf_counter()
        row={**parameters(case),"integer_bits":case.integer_bits,"simulation_executed":case==config}
        try:
            cost=resource_ledger(case,max_batches=max_batches)
            row.update({"generation_status":"materialized","quantum_wires":cost["quantum_wires"],
                        "source_operations":cost["source_operations"],
                        "fixed_clifford_rotation_operations":cost["fixed_clifford_rotation_operations"],
                        "fixed_t_count_per_sample":cost["fixed_t_count_per_sample"],
                        "arbitrary_rotations_per_sample":sum(cost["fixed_clifford_rotation_counts"].get(k,0) for k in ("p","ry","rz")),
                        "provisioned_quantum_samples":cost["provisioned_quantum_samples"]})
        except ValueError as error:
            row.update({"generation_status":"refused_by_explicit_bound","failure":str(error)})
        row["classical_generation_wall_seconds"]=time.perf_counter()-before
        scaling.append(row)
    write_json(output/"scaling.json",scaling)
    columns=["modulus","integer_bits","dimension","coordinate_bits","quantum_wires","source_operations","fixed_clifford_rotation_operations","fixed_t_count_per_sample","arbitrary_rotations_per_sample","provisioned_quantum_samples","generation_status","simulation_executed"]
    import csv
    with (output/"scaling.csv").open("w",newline="") as stream:
        writer=csv.DictWriter(stream,fieldnames=columns,extrasaction="ignore")
        writer.writeheader();writer.writerows(scaling)
    record={"case":parameters(config),"quantum_sample":checked,"factoring":factoring,
            "resource_ledger":ledger,"provenance":provenance(),
            "classical_performance":{"quantum_validation_wall_seconds":checked_seconds,
                "fresh_validation_plus_sampling_recovery_wall_seconds":factoring_seconds,
                "source_export_wall_seconds":generation_seconds},
            "physical_resource_estimation_executed":False,
            "scope":"actual finite Gaussian/ripple/QFT circuit and exact LLL certificate; unoptimized arithmetic and conditional theorem promises"}
    write_json(output/"results.json",record)
    write_json(output/"resources.json",ledger)
    if estimate:
        physical=estimate_physical(config,max_batches,output)
        record["optional_physical_attempt"]=physical["status"]
        record["physical_compilation_attempted"]=True
        record["physical_resource_estimation_executed"]=physical["physical_estimate_available"]
        write_json(output/"results.json",record)
    for name in ("regev_factoring.py",):
        shutil.copyfile(ROOT/"src/openquantum"/name,output/name)
    shutil.copyfile(Path(__file__),output/"generate_regev_factoring.py")
    shutil.copyfile(ROOT/"LICENSE",output/"LICENSE.txt")
    shutil.copyfile(ROOT/"requirements-lock.txt",output/"requirements-lock.txt")
    (output/"README.md").write_text("""# Bounded original Regev sampler and recovery

Use the main public code package and its locked Python3.12 environment, then
run `python scripts/generate_regev_factoring.py --output-dir FRESH_DIRECTORY`.
The actual quantum source uses this project's MIT ripple arithmetic; Qiskit
is Apache-2.0, NumPy BSD-3-Clause, and Matplotlib PSF-compatible.

`full-trial.qasm` contains all Gaussian loading, modular arithmetic,
workspace initialization, positive Fourier transforms and terminal readouts.
`clifford-rotation-trial.qasm` also expands fixed Toffolis/SWAPs/controlled
phases; its continuous P/RY/RZ angles remain unsynthesized.

The primary algorithm reference is Oded Regev, *An Efficient Quantum
Factoring Algorithm*, JACM2025, DOI10.1145/3708471, arXiv2308.06572v3.
The implemented slower modular-power oracle must not inherit the paper's
faster repeated-square/product-tree cost. LLL and modular certificates run;
the conjecture and the full noisy-recovery theorem regime are not proved.

Larger scaling rows materialize source gates only; they have no dense quantum
simulation or factor-success observation. Bound refusals are retained in
scaling.json. The default run claims no surface-code physical result, actual
hardware shots or full formal verification. An explicitly admitted --estimate
job saves a separate physical-resources.json with exact compilation/model
scope or a retained cap failure; the default generator does not implicitly
revalidate that optional record. All provisioned failed batches and full
sample resets/readouts remain in the resource ledger.
""")
    files={str(path.relative_to(output)):{"bytes":path.stat().st_size,"sha256":hashlib.sha256(path.read_bytes()).hexdigest()} for path in sorted(output.rglob("*")) if path.is_file() and path!=output/"manifest.json"}
    write_json(output/"manifest.json",{"schema":"openquantum.regev.generated.v1","files":files,
              "source":record["provenance"],"factor_certificate":factoring.get("factor"),
              "physical_resources_executed":record["physical_resource_estimation_executed"]})
    print(json.dumps({"output":str(output),"factor":factoring["factor"],"cofactor":factoring["cofactor"],
                      "actual_samples":factoring["quantum_samples_used"],"max_probability_error":checked["max_probability_error"],
                      "source_operations":ledger["source_operations"],"generated_scaling_rows":len(scaling)}))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir",type=Path,default=ROOT/"assets/generated/shor/regev")
    parser.add_argument("--seed",type=int,default=7)
    parser.add_argument("--max-batches",type=int,default=8)
    parser.add_argument("--estimate",action="store_true",help="Explicit optional full-source synthesis/model job; use root-reviewed runtime/memory caps.")
    args=parser.parse_args()
    generate(args.output_dir,args.seed,args.max_batches,args.estimate)


if __name__=="__main__":main()
