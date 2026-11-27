# SPDX-License-Identifier: MIT
"""Replay fixed arithmetic certificates through portable path adapters.

The five original programs are preserved verbatim. Only their input/output
path assignments are replaced in temporary scripts. No circuit or estimator
engine is used; the contract program has a bounded sixteen-dimensional NumPy
reference, while the other programs use standard-library exact rationals.
"""
from __future__ import annotations
import argparse
import copy
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys

PACKET=Path(__file__).resolve().parents[1]
ORIGINALS=PACKET/"code/certificate_originals"
ORIGINAL_NAMES={"compute_fixed_contract.py","angle_arithmetic_certificate.py","charge_source_parameters.py",
    "check_angle_correspondence.py","h2_overlap_interval_certificate.py"}
CERTIFICATE_NAMES={"fixed-contract.json","angle-arithmetic.json","angle-source-correspondence.json","h2-overlap-interval.json"}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def replace_one(text,old,new):
    if text.count(old)!=1:
        raise ValueError("A frozen certificate program no longer has its declared path assignment")
    return text.replace(old,new)


def replay(output):
    output=Path(output).resolve()
    if output.exists():
        raise ValueError("Use a fresh output directory to preserve prior certificate receipts")
    if output.is_relative_to(PACKET.resolve()):
        raise ValueError("Write replay receipts outside the frozen packet")
    source=PACKET/"inputs/energy_estimation_pauli-source.py"
    certs={p.name:p for p in (PACKET/"certificates").glob("*.json")}
    if set(certs)!=CERTIFICATE_NAMES:
        raise ValueError("The replay requires exactly the four declared certificates")
    hash_index=ORIGINALS/"ORIGINAL-SOURCE-HASHES.json"
    paths=[source,*certs.values(),*(ORIGINALS/name for name in ORIGINAL_NAMES),
        hash_index,PACKET/"code/hamiltonian_qpe_circuits.py",Path(__file__).resolve()]
    if (PACKET/"manifest.json").exists():paths.append(PACKET/"manifest.json")
    if any(path.is_symlink() for path in paths):
        raise ValueError("A frozen replay input is a symlink")
    raw={str(path.relative_to(PACKET)):path.read_bytes() for path in paths}
    before={name:hashlib.sha256(data).hexdigest() for name,data in raw.items()}
    stored={name:json.loads(raw["certificates/"+name]) for name in certs}
    source_sha=before["inputs/energy_estimation_pauli-source.py"]
    if (stored["fixed-contract.json"]["h2_input_source_sha256"]!=source_sha
        or stored["angle-arithmetic.json"]["model_source_sha256"]!=source_sha
        or stored["h2-overlap-interval.json"]["source_sha256"]!=source_sha):
        raise ValueError("The AST-only fixed input does not match all three certificates")
    if stored["angle-source-correspondence.json"]["source_sha256"]!=before["code/hamiltonian_qpe_circuits.py"]:
        raise ValueError("Actual circuit source differs from the frozen correspondence")
    originals=json.loads(raw["code/certificate_originals/ORIGINAL-SOURCE-HASHES.json"])
    if set(originals)!=ORIGINAL_NAMES:
        raise ValueError("The original-source index must contain exactly the five declared programs")
    if any(before["code/certificate_originals/"+name]!=digest for name,digest in originals.items()):
        raise ValueError("An original certificate program differs from its frozen snapshot")
    output.mkdir(parents=True)
    path_expression=lambda path:"Path("+repr(str(path))+ ")"
    path_specs={
      "compute_fixed_contract.py":[
        ('OUTPUT = ROOT / ".cache/complete-hamiltonian-qpe-output-20261118/contract-audit/receipts/fixed-contract.json"','OUTPUT = '+path_expression(output/"fixed-contract.json")),
        ('PAULI_SOURCE = ROOT / "src/openquantum/energy_estimation_pauli.py"','PAULI_SOURCE = '+path_expression(source))],
      "angle_arithmetic_certificate.py":[
        ("OUT=ROOT/'.cache/complete-hamiltonian-qpe-output-20261118/contract-audit/receipts/angle-arithmetic.json'","OUT="+path_expression(output/"angle-arithmetic.json")),
        ("SOURCE=ROOT/'src/openquantum/energy_estimation_pauli.py'","SOURCE="+path_expression(source)),
        ("REFERENCE=ROOT/'.cache/complete-hamiltonian-qpe-output-20261118/contract-audit/receipts/fixed-contract.json'","REFERENCE="+path_expression(output/"fixed-contract.json"))],
      "charge_source_parameters.py":[
        ("ROOT=Path.cwd()/'.cache/complete-hamiltonian-qpe-output-20261118/contract-audit/receipts'","ROOT="+path_expression(output))],
      "check_angle_correspondence.py":[
        ("SOURCE=STAGE/'circuit-generator/code/hamiltonian_qpe_circuits.py'","SOURCE="+path_expression(PACKET/"code/hamiltonian_qpe_circuits.py")),
        ("CERTIFICATE=STAGE/'contract-audit/receipts/angle-arithmetic.json'","CERTIFICATE="+path_expression(output/"angle-arithmetic.json")),
        ("OUTPUT=STAGE/'contract-audit/receipts/angle-source-correspondence.json'","OUTPUT="+path_expression(output/"angle-source-correspondence.json"))],
      "h2_overlap_interval_certificate.py":[
        ("SOURCE=ROOT/'src/openquantum/energy_estimation_pauli.py'","SOURCE="+path_expression(source)),
        ("OUTPUT=ROOT/'.cache/complete-hamiltonian-qpe-output-20261118/contract-audit/receipts/h2-overlap-interval.json'","OUTPUT="+path_expression(output/"h2-overlap-interval.json"))]
    }
    environment={**os.environ,"PYTHONDONTWRITEBYTECODE":"1","OPENBLAS_NUM_THREADS":"1","OMP_NUM_THREADS":"1"}
    for name,replacements in path_specs.items():
        text=raw["code/certificate_originals/"+name].decode("utf-8")
        for old,new in replacements:
            text=replace_one(text,old,new)
        script=output/("portable-"+name)
        script.write_text(text)
        completed=subprocess.run([sys.executable,str(script)],cwd=output,env=environment,capture_output=True,text=True,timeout=30)
        script.unlink()
        if completed.returncode:
            raise ValueError("Portable arithmetic stage failed: "+name+"\n"+completed.stderr[-4000:])
    checks={}
    for name in certs:
        computed=json.loads((output/name).read_bytes())
        reference=copy.deepcopy(stored[name])
        if name=="fixed-contract.json":
            elapsed=computed["runtime"].pop("elapsed_seconds")
            reference["runtime"].pop("elapsed_seconds")
            if not math.isfinite(elapsed) or elapsed<0:
                raise ValueError("Invalid bounded arithmetic elapsed-time field")
        if computed!=reference:
            raise ValueError("Regenerated certificate differs beyond its declared elapsed-time field: "+name)
        checks[name]={"all_values_equal_except_declared_elapsed_time":True,
            "byte_equal":(output/name).read_bytes()==certs[name].read_bytes(),"sha256":sha(output/name)}
    if before!={str(p.relative_to(PACKET)):sha(p) for p in paths}:
        raise ValueError("A frozen input changed during certificate replay")
    receipt={"schema":"openquantum-portable-fixed-hamiltonian-qpe-certificate-replay-v1",
        "checks":checks,"frozen_inputs_unchanged":True,"input_source_and_adapter_sha256":before,
        "largest_numpy_reference_dimension":16,"source_correspondence_stdlib_construction_only":True,
        "notebook_kernel_native_synthesis_QDK_physical_execution":False,
        "mechanized_Lean_or_full_algorithm_formalization":False}
    (output/"REPLAY-RECEIPT.json").write_text(json.dumps(receipt,indent=2,sort_keys=True)+'\n')
    return receipt


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir",type=Path,required=True)
    args=parser.parse_args()
    print(json.dumps(replay(args.output_dir),indent=2,sort_keys=True))
