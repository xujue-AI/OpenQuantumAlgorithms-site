#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Replay the frozen normalized stochastic-QSP packet without new synthesis.

The original manifest and physical report have independent fixed pins. Sources
are reconstructed from their exact stored phases; actual retained words,
phases, signatures, local error guards and full four-wire operators are checked.
A new companion restores scalar phases to ten QASM downloads. Original native,
source and result files are never changed. No fitting, gridsynth or QDK search
is permitted by this reader.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
from dataclasses import asdict
from fractions import Fraction
import hashlib
import io
import json
import math
from pathlib import Path
import re
import stat
import sys
import types
import zipfile

import numpy as np
from qiskit import QuantumCircuit,qasm3
from qiskit.quantum_info import Operator

ROOT=Path(__file__).resolve().parents[1]
HERE=Path(__file__).resolve().parent
DEFAULT_PACKET=ROOT/"assets/generated/simulation/stochastic-qsp-normalized"
DEFAULT_COMPANION=ROOT/"assets/generated/simulation/stochastic-qsp-normalized-phase-safe"
MANIFEST_PIN="8d8c785c87a3403922794df719a2fddc8f7c8a3f1753264f6649cc9d797250aa"
# Independent anchor: a mutable manifest cannot certify a rewritten report.
PHYSICAL_PIN="4ce40373b8fd9b4b3cb1fb44f680c1cd0869917461dc9d1da8951b49cb728dea"
PHASE_PLAN_PIN="5fdf825c04ecadca5ca858144fe5c1252e4d0726d9eab617486d7d297929efa3"
SCIENCE=("lcu.py","qsp.py","qsp_certificate.py","qsp_phase_generation.py",
         "stochastic_qsp.py","stochastic_qsp_normalized.py")
RESOURCES=("instrument_resources.py","scalable_instrument_resources.py","scalable_instrument_model.py",
           "scalable_instrument_replay.py","scalable_instrument_reconstruction.py",
           "scalable_instrument_workloads.py","phase_safe_qasm.py")
NEW_HELPER_PINS={
    "scalable_instrument_replay.py":"947274996179d94595339afaf261030c346ba999b284d408068d026ed7e2a163",
    "scalable_instrument_reconstruction.py":"26e3527e4c46bb39c3c2e05e37bc0e6d88dece7dd3e422416269f00a27fa5100",
    "phase_safe_qasm.py":"2c82a55b1053bfac9ca89c03724b3a1f9cebe04d4d540e6c6d8d0e72fb37343a",
}
CATALOG_PINS={
    "catalog-damping-Z.json":"7b6a81da033ef2015132e346752ce0a94c7fba29628730b11547156a81cda6f4",
    "catalog-lindblad-Z.json":"80188830b9bca6c96ac58dcd7406f9bc00370205b455338bb445a35e6207817f",
    "catalog-thermal-Z.json":"d78d8d06e5c85812a02604e1fabfb951a0121613a8b656bda314c4e4e9563b75",
    "catalog-thermal-X.json":"2447b61a6c36a393d02683242a544e68105c0a9ac43cda7ca7270374678fbae5",
}
CORRECTED_NAMES=tuple(f"n1-stochastic-{i}-compiled-complete-trial.qasm" for i in range(9))+("n1-deterministic-9-compiled-complete-trial.qasm",)
RUNTIME_NAMES={"__pycache__",".pytest_cache",".ipynb_checkpoints",".DS_Store"}
DATA=("phase-plans.json","ensemble.json","logical-scaling.json","requirements-lock.txt","LICENSE.txt")
MAX_MEMBER_BYTES=16*1024*1024
MAX_TOTAL_BYTES=64*1024*1024
MAX_FILES=160


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def _json(raw):
    def pairs(items):
        result={}
        for key,value in items:
            if key in result:
                raise ValueError("duplicate saved JSON key")
            result[key]=value
        return result
    def bad(_):
        raise ValueError("nonfinite saved JSON constant")
    return json.loads(raw,object_pairs_hook=pairs,parse_constant=bad)


def read_member(directory,name):
    if not isinstance(name,str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,180}",name):
        raise ValueError("saved member must be a flat safe filename")
    directory=Path(directory)
    if directory.is_symlink() or not directory.is_dir():
        raise ValueError("saved input directory must be regular")
    path=directory/name
    before=path.lstat()
    if not stat.S_ISREG(before.st_mode) or before.st_size>MAX_MEMBER_BYTES:
        raise ValueError("saved member must be a bounded nonsymlink regular file")
    raw=path.read_bytes()
    after=path.lstat()
    if ((before.st_dev,before.st_ino,before.st_size,before.st_mtime_ns)
            !=(after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns)
            or len(raw)!=before.st_size):
        raise ValueError("saved member changed during read")
    return raw


def read_original_inputs(directory):
    """Authenticate full original folder or the companion's frozen subset."""
    directory=Path(directory)
    subset=(directory/"original-manifest.json").is_file()
    raw=read_member(directory,"original-manifest.json" if subset else "manifest.json")
    if digest(raw)!=MANIFEST_PIN:
        raise ValueError("independently pinned original manifest changed")
    manifest=_json(raw)
    if (manifest.get("schema")!="openquantum.stochastic_qsp.normalized_packet.v1"
            or len(manifest.get("files",{}))!=97):
        raise ValueError("frozen original packet scope changed")
    names=SCIENCE+DATA+("physical-resources.json",)
    blobs={"manifest.json":raw}
    if not subset:
        names=tuple(manifest["files"])
    used=0
    for name in names:
        alias="original-physical-resources.json" if subset and name=="physical-resources.json" else name
        data=read_member(directory,alias)
        record=manifest["files"][name]
        if digest(data)!=record["sha256"] or len(data)!=record["bytes"]:
            raise ValueError("original saved member changed: "+name)
        used+=len(data)
        if used>MAX_TOTAL_BYTES:
            raise ValueError("original saved packet exceeds byte bound")
        blobs[name]=data
    if digest(blobs["physical-resources.json"])!=PHYSICAL_PIN or digest(blobs["phase-plans.json"])!=PHASE_PLAN_PIN:
        raise ValueError("independently pinned physical report or phase plan changed")
    physical=_json(blobs["physical-resources.json"])
    if (physical.get("schema")!="openquantum.stochastic_qsp.normalized_physical.v1"
            or len(physical.get("actual_source_compilation_checks",[]))!=10
            or [r["physical_status"] for r in physical["records"]]!=["restricted_catalog_infeasible"]*2):
        raise ValueError("original normalized physical scope changed")
    return blobs,manifest,physical


def _load_modules(blobs,names,namespace,*,source_directory=None):
    """Execute only already authenticated saved source bytes, avoiding TOCTOU imports."""
    package=types.ModuleType(namespace)
    package.__path__=[]
    sys.modules[namespace]=package
    modules={}
    for name in names:
        qualified=namespace+"."+Path(name).stem
        module=types.ModuleType(qualified)
        module.__package__=namespace
        module.__file__=(str((Path(source_directory)/name).absolute()) if source_directory is not None
                         else "<authenticated-snapshot>/"+name)
        sys.modules[qualified]=module
        exec(compile(blobs[name],module.__file__,"exec"),module.__dict__)
        setattr(package,Path(name).stem,module)
        modules[Path(name).stem]=module
    return modules


def build_sources(blobs,*,science=None):
    modules=(science if science is not None else
             _load_modules(blobs,SCIENCE,"openquantum_normalized_science_saved"))
    sq,sn=modules["stochastic_qsp"],modules["stochastic_qsp_normalized"]
    saved=_json(blobs["phase-plans.json"])
    def polynomial(record):
        return sq.PhasePolynomial(tuple(Fraction(c) for c in record["coefficients"]),
                                  tuple(record["phases"]),record["fit_record"],record["interval_record"])
    phases=[polynomial(p) for p in saved["stochastic"]]
    baseline_phase=polynomial(saved["deterministic"])
    plan=sq.polynomial_ensemble(sq.geometric_coefficients(28),10)
    if (len(phases)!=9 or [p.coefficients for p in phases]!=[m.coefficients for m in plan.members]
            or baseline_phase.coefficients!=sq.geometric_coefficients(20)
            or plan.as_record()!=_json(blobs["ensemble.json"])):
        raise ValueError("stored phases do not have the frozen target/member identity")
    cores=[sq.build_filter(sq.signal_family(1),p) for p in phases]
    baseline=sq.build_filter(sq.signal_family(1),baseline_phase)
    sources=[sn.build_trial(c,input_mode="plus_i") for c in cores]+[sn.build_trial(baseline,input_mode="plus_i")]
    ledgers=[sn.trial_ledger(c,t) for c,t in zip(cores,sources[:-1])]
    baseline_ledger=sn.trial_ledger(baseline,sources[-1])
    contract=sn.workload_contract(plan,ledgers,baseline_ledger)
    return modules,sources,contract


def resource_sources(directory,physical):
    directory=Path(directory)
    root_source=ROOT/"src/openquantum"
    current=all((root_source/name).is_file() for name in RESOURCES)
    blobs={name:read_member(root_source if current else directory,name) for name in RESOURCES}
    for name,pin in physical["resource_source_hashes"].items():
        if digest(blobs[name])!=pin:
            raise ValueError("frozen physical equations/compiler source changed: "+name)
    for name,pin in NEW_HELPER_PINS.items():
        if digest(blobs[name])!=pin:
            raise ValueError("independently audited saved replay/phase helper changed: "+name)
    modules=_load_modules(blobs,RESOURCES,"openquantum_normalized_resources_saved",
                          source_directory=root_source if current else directory)
    return modules,blobs


@contextmanager
def no_new_synthesis(science,resources):
    """Fail immediately if an implementation accidentally calls a native/fitting path."""
    import qiskit.synthesis.discrete_basis.ross_selinger as rs
    changes=[]
    def refused(*args,**kwargs):
        raise AssertionError("saved reader must not fit, synthesize or run a native estimator")
    targets=[(rs,"gridsynth_unitary"),(resources["scalable_instrument_resources"],"gridsynth_unitary"),
             (resources["scalable_instrument_resources"],"compile_instrument"),
             (science["qsp_phase_generation"],"fit_real_qsp_phases"),
             (science["stochastic_qsp"],"fit_polynomial"),(science["stochastic_qsp"],"fit_ensemble")]
    for module,name in targets:
        changes.append((module,name,getattr(module,name)))
        setattr(module,name,refused)
    try:
        yield
    finally:
        for module,name,original in reversed(changes):
            setattr(module,name,original)


def unitary_prefix(source):
    if (source.num_qubits!=4 or source.num_clbits!=4
            or [i.operation.name for i in source.data[:4]]!=["reset"]*4
            or sum(i.operation.name=="reset" for i in source.data)!=4
            or [i.operation.name for i in source.data[-4:]]!=["measure"]*4):
        raise ValueError("saved small validation requires the full four-wire reset/readout source")
    core=QuantumCircuit(4)
    core.global_phase=source.global_phase
    for instruction in source.data:
        if instruction.operation.name in {"reset","measure","barrier"}:
            continue
        core.append(instruction.operation,[source.find_bit(q).index for q in instruction.qubits])
    return core


def _saved_array(record):
    return np.asarray(record["real"])+1j*np.asarray(record["imag"])


def check_phase_text(corrected,legacy,phase):
    """Literal-body equality plus the exact required zero-wire scalar statement."""
    if phase==0:
        if corrected!=legacy:
            raise ValueError("zero-phase QASM body changed")
    else:
        declaration,rest=legacy.split("\n",1)
        expected=declaration+"\ngphase("+repr(float(phase))+");\n"+rest
        if corrected!=expected:
            raise ValueError("phase-safe QASM scalar or literal chronology changed")
    return True


def load_catalog(directory,resources):
    reader=resources["scalable_instrument_resources"]
    paths,blobs={},{}
    for relative,pin in reader.RETAINED_FACTORY_REPORTS.items():
        name="catalog-"+Path(relative).parent.name+".json"
        path=ROOT/relative if (ROOT/relative).is_file() else Path(directory)/name
        raw=path.read_bytes()
        if len(raw)>MAX_MEMBER_BYTES or digest(raw)!=pin:
            raise ValueError("retained native factory report changed")
        paths[path]=pin;blobs[name]=raw
    catalog=resources["scalable_instrument_model"].FrozenFactoryCatalog.from_reports(paths)
    return catalog,blobs


def replay_all(blobs,manifest,physical,science,sources,contract,resources,catalog):
    reconstruction=resources["scalable_instrument_reconstruction"]
    phase_export=resources["phase_safe_qasm"].dumps_phase_safe
    instruments,corrected,records=[],{},[]
    for index,(source,saved) in enumerate(zip(sources,physical["actual_source_compilation_checks"])):
        mode="stochastic" if index<9 else "deterministic"
        report=saved["actual_compilation"]
        if source.global_phase!=0 or saved["mode"]!=mode or source.metadata["degree"]!=saved["source_polynomial_degree"]:
            raise ValueError("source phase, branch or degree changed")
        original_source_name=f"n1-degree{source.metadata['degree']}-"+("complete-trial.qasm" if index<9 else "deterministic-complete-trial.qasm")
        if digest(qasm3.dumps(source).encode())!=manifest["files"][original_source_name]["sha256"]:
            raise ValueError("regenerated primitive source differs from its frozen source QASM")
        actual=reconstruction.replay_compilation_report(source,report)
        if actual.event_counts!=saved["compiled_event_counts"]:
            raise ValueError("retained complete compiled event counts changed")
        source_matrix=Operator(unitary_prefix(source)).data
        compiled_matrix=Operator(unitary_prefix(actual.circuit)).data
        error=float(np.linalg.norm(compiled_matrix-source_matrix,2))
        if (error>contract[mode]["synthesis_operator_allowance"]
                or not math.isclose(error,saved["full_unitary_operator_error"],rel_tol=1e-7,abs_tol=2e-12)):
            raise ValueError("saved phase-preserving full-unitary check changed")
        for matrix,key in ((source_matrix,"source_full_density_matrices"),(compiled_matrix,"compiled_full_density_matrices")):
            state=matrix[:,0]
            density=np.outer(state,state.conj())
            np.testing.assert_allclose(density,_saved_array(physical[key][index]),atol=2e-11,rtol=0)
        legacy_name=f"n1-{mode}-{index}-compiled-complete-trial.qasm"
        legacy=qasm3.dumps(actual.circuit)
        if digest(legacy.encode())!=manifest["files"][legacy_name]["sha256"]:
            raise ValueError("retained compiled QASM literal chronology changed")
        safe=phase_export(actual.circuit,max_qubits=128,max_operations=2_000_000,max_clbits=4096)
        check_phase_text(safe,legacy,actual.circuit.global_phase)
        corrected[legacy_name]=safe.encode()
        records.append({"mode":mode,"degree":source.metadata["degree"],"original_qasm_file":legacy_name,
                        "original_qasm_sha256":manifest["files"][legacy_name]["sha256"],
                        "corrected_qasm_sha256":digest(safe.encode()),"retained_global_phase":float(actual.circuit.global_phase),
                        "scalar_adds_counted_events":False,"full_unitary_operator_error":error,
                        "full_unitary_global_phase_alignment":False,"source_signature":report["source_signature_sha256"],
                        "compiled_signature":report["compiled_signature_sha256"],"event_counts":actual.event_counts,
                        "replay_receipt":actual.saved_replay_receipt})
        instruments.append(actual)
    sq,sn=science["stochastic_qsp"],science["stochastic_qsp_normalized"]
    settings=sn.AcceptedBudgets()
    profile=resources["instrument_resources"].InstrumentProfile(**physical["profile"])
    if asdict(profile)!=physical["profile"] or [contract[m] for m in ("stochastic","deterministic")]!=[r["normalized_workload"] for r in physical["records"]]:
        raise ValueError("recomputed exact normalized budgets or physical profile changed")
    overflow=Fraction(contract["selector_rejection_probability_exact"])**contract["selector_maximum_redraws"]
    selector=resources["scalable_instrument_workloads"].SelectorPremise(
        description="iid ideal uniform bits; exact integer rejection sampling over511; at most32 redraw tests and4 binary-search predicates; overflow separately reserved. A random seed is not hardware calibration.",
        controller_decisions_per_attempt=contract["selector_predicates_upper_per_attempt"],failure_probability_per_attempt=overflow)
    outcomes=[]
    for mode in ("stochastic","deterministic"):
        cap=contract[mode]["complete_attempts_cap"]
        kwargs={"catalog":catalog,"profile":profile,"physical_failure_budget":float(settings.physical_failure),
                "factory_availability_budget":float(settings.factory_failure),
                "postprocessing_decisions":contract["accepted_postprocessing_predicates_upper_per_attempt"]*cap,
                "include_all_feasible_points":True}
        try:
            if mode=="stochastic":
                resources["scalable_instrument_workloads"].estimate_ensemble(
                    list(zip(instruments[:-1],contract["selector_integer_weights"])),cap,selector_premise=selector,**kwargs)
            else:
                resources["scalable_instrument_resources"].estimate_counted_instrument(instruments[-1],cap,**kwargs)
        except RuntimeError as error:
            original=next(r for r in physical["records"] if r["output_mode"]==mode)
            if str(error)!=original["physical_model"]["reason"]:
                raise ValueError("saved restricted-catalog refusal changed") from error
            outcomes.append({"mode":mode,"status":"restricted_catalog_infeasible_reproduced","reason":str(error),
                             "complete_attempts_cap":cap,"normalized_workload":contract[mode]})
        else:
            raise ValueError("replayed catalog unexpectedly has a feasible normalized machine")
    return corrected,{"schema":"openquantum.stochastic_qsp.normalized_saved_verification.v1",
                      "original_manifest_sha256":MANIFEST_PIN,"independent_original_physical_sha256":PHYSICAL_PIN,
                      "independent_phase_plan_sha256":PHASE_PLAN_PIN,"compiled_cases":records,"physical_outcomes":outcomes,
                      "physical_profile":physical["profile"],"all_full_unitary_phases_retained":True,
                      "actual_source_fit_calls":0,"native_grid_synthesis_calls":0,"native_qdk_calls":0,
                      "large_state_simulation_performed":False,"small_full_unitary_wires":4,
                      "formal_or_hardware_certificate":False}


def emit_companion(directory,blobs,resources,catalog,corrected,receipt,*,review_file=None):
    directory=Path(directory).absolute()
    if directory.exists() or not directory.parent.is_dir() or any(p.is_symlink() for p in (directory,)+tuple(directory.parents)):
        raise ValueError("companion must use a fresh nonsymlink directory with an existing parent")
    directory.mkdir()
    payload={name:blobs[name] for name in SCIENCE+DATA}
    payload.update(resources);payload.update(catalog);payload.update(corrected)
    payload["original-manifest.json"]=blobs["manifest.json"]
    payload["original-physical-resources.json"]=blobs["physical-resources.json"]
    payload[Path(__file__).name]=Path(__file__).read_bytes()
    payload["verification.json"]=(json.dumps(receipt,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    review_record=None
    if review_file is not None:
        review_path=Path(review_file)
        raw=read_member(review_path.parent,review_path.name)
        review_record=_json(raw)
        if (review_record.get("schema")!="openquantum.stochastic_qsp.normalized_saved_review.v1"
                or review_record.get("verdict")!="passed_read_only_review"
                or review_record.get("formal_certificate") is not False
                or review_record.get("reviewed_verifier_sha256")!=digest(payload[Path(__file__).name])):
            raise ValueError("independent review does not cover the exact saved verifier")
        payload["independent-review.json"]=raw
    payload["README.md"]=("# Normalized stochastic-QSP phase-safe saved companion\n\n"
        "This separate packet restores ten compiled OpenQASM3 scalar phases with built-in zero-wire gphase. "
        "It uses the original native gate words and leaves the original source/results packet unchanged.\n\n"
        "The original manifest and physical report are independently pinned by this reader. Stored phases "
        "reconstruct the ten complete sources without fitting; retained words and phases replay without "
        "Ross-Selinger or QDK calls. Full four-wire operators are checked without phase alignment. Exact "
        "normalized accepted-output budgets and both restricted-catalog infeasibility results are reproduced.\n\n"
        "From this flat download, with the attached locked Python3.12 environment:\n\n"
        "    python verify_simulation_stochastic_qsp_normalized_saved.py --source-packet . --companion .\n\n"
        "The companion includes the frozen one-wire source/data subset and original manifest, exact native "
        "factory reports, original MIT resource sources, saved replay/phase-safe helpers and verifier. "
        "All ten corrected QASMs retain resets and all readouts. A scalar has no extra counted resource event. "
        "No new fitting/synthesis/factory calibration, large simulation, hardware run or proof is claimed. "
        "The full original packet remains historical source evidence; its compiled QASMs omitted global phases.\n").encode()
    if len(payload)>MAX_FILES or sum(map(len,payload.values()))>MAX_TOTAL_BYTES:
        raise ValueError("phase companion exceeds its explicit output bound")
    manifest={"schema":"openquantum.stochastic_qsp.normalized_phase_companion.v1",
              "original_manifest_sha256":MANIFEST_PIN,"independent_original_physical_sha256":PHYSICAL_PIN,
              "phase_plan_sha256":PHASE_PLAN_PIN,
              "old_source_pins":{name:digest(blobs[name]) for name in SCIENCE+DATA},
              "new_verifier_pins":{name:digest(payload[name]) for name in RESOURCES+(Path(__file__).name,)},
              "files":{name:{"bytes":len(raw),"sha256":digest(raw)} for name,raw in sorted(payload.items())},
              "archive_file":"phase-safe-download.zip","native_calls":0,"source_phase_fits":0}
    if review_record is not None:
        manifest["independent_review"]={"file":"independent-review.json",
                                        "sha256":digest(payload["independent-review.json"]),
                                        "reviewed_verifier_sha256":review_record["reviewed_verifier_sha256"],
                                        "verdict":review_record["verdict"]}
    payload["manifest.json"]=(json.dumps(manifest,sort_keys=True,indent=2)+"\n").encode()
    for name,raw in payload.items():
        with (directory/name).open("xb") as handle:
            handle.write(raw)
    with zipfile.ZipFile(directory/"phase-safe-download.zip","x",zipfile.ZIP_DEFLATED) as archive:
        for name,raw in sorted(payload.items()):
            info=zipfile.ZipInfo(name,date_time=(1980,1,1,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED
            archive.writestr(info,raw)
    return {"manifest_sha256":digest(payload["manifest.json"]),"files":len(payload)+1,
            "bytes":sum(p.stat().st_size for p in directory.iterdir()),"corrected_compiled_qasms":len(corrected)}


def receipt_matches(actual,expected,*,field=None):
    """Keep identities/counts/phases exact; tolerate only recomputed error norms.

    Compatible numerical libraries may round SVD/matrix residuals differently.
    The replay separately enforces the saved guard and synthesis allowances;
    this comparison uses the same residual tolerance, never phase alignment.
    """
    if field in {"full_unitary_operator_error","guarded_replayed_operator_error_upper_estimate",
                 "guarded_numerical_operator_error_upper_estimate"}:
        return (type(actual) in (int,float) and type(expected) in (int,float)
                and math.isfinite(actual) and math.isfinite(expected) and min(actual,expected)>=0
                and math.isclose(actual,expected,rel_tol=1e-7,abs_tol=2e-12))
    if isinstance(expected,dict):
        return (isinstance(actual,dict) and set(actual)==set(expected)
                and all(receipt_matches(actual[k],expected[k],field=k) for k in expected))
    if isinstance(expected,list):
        return (isinstance(actual,list) and len(actual)==len(expected)
                and all(receipt_matches(a,e) for a,e in zip(actual,expected)))
    return type(actual) is type(expected) and actual==expected


def verify_companion(directory,corrected,*,expected_manifest_sha256=None,expected_receipt=None):
    directory=Path(directory)
    raw=read_member(directory,"manifest.json")
    if expected_manifest_sha256 is not None and digest(raw)!=expected_manifest_sha256:
        raise ValueError("independently supplied companion manifest changed")
    manifest=_json(raw)
    if (manifest.get("schema")!="openquantum.stochastic_qsp.normalized_phase_companion.v1"
            or manifest.get("original_manifest_sha256")!=MANIFEST_PIN
            or manifest.get("independent_original_physical_sha256")!=PHYSICAL_PIN):
        raise ValueError("phase companion original evidence anchors changed")
    original=read_member(directory,"original-manifest.json")
    physical_raw=read_member(directory,"original-physical-resources.json")
    if digest(original)!=MANIFEST_PIN or digest(physical_raw)!=PHYSICAL_PIN:
        raise ValueError("phase companion original evidence bytes changed")
    original_manifest=_json(original)
    physical=_json(physical_raw)
    old_pins={name:original_manifest["files"][name]["sha256"] for name in SCIENCE+DATA}
    new_pins={**physical["resource_source_hashes"],**NEW_HELPER_PINS,
              Path(__file__).name:digest(Path(__file__).read_bytes())}
    if manifest.get("old_source_pins")!=old_pins or manifest.get("new_verifier_pins")!=new_pins:
        raise ValueError("phase companion source/helper/verifier provenance pins changed")
    required=set(SCIENCE+DATA+RESOURCES+CORRECTED_NAMES)|set(CATALOG_PINS)|{
        "original-manifest.json","original-physical-resources.json",Path(__file__).name,"verification.json","README.md"}
    if "independent_review" in manifest:
        required.add("independent-review.json")
    if set(manifest.get("files",{}))!=required:
        raise ValueError("phase companion mandatory source/data/QASM closure changed")
    for name,pin in {**old_pins,**new_pins,**CATALOG_PINS}.items():
        if manifest["files"][name].get("sha256")!=pin:
            raise ValueError("phase companion inventory does not bind its independent source/helper/catalog pins")
    verification=_json(read_member(directory,"verification.json"))
    if (verification.get("schema")!="openquantum.stochastic_qsp.normalized_saved_verification.v1"
            or verification.get("original_manifest_sha256")!=MANIFEST_PIN
            or verification.get("independent_original_physical_sha256")!=PHYSICAL_PIN
            or len(verification.get("compiled_cases",[]))!=10
            or any(verification.get(k)!=0 for k in ("actual_source_fit_calls","native_grid_synthesis_calls","native_qdk_calls"))
            or verification.get("formal_or_hardware_certificate") is not False):
        raise ValueError("phase companion verification scope changed")
    if expected_receipt is not None and not receipt_matches(verification,expected_receipt):
        raise ValueError("phase companion verification differs from independent replay")
    if "independent_review" in manifest:
        review_meta=manifest["independent_review"]
        review_raw=read_member(directory,"independent-review.json")
        review=_json(review_raw)
        if (review_meta.get("file")!="independent-review.json" or review_meta.get("sha256")!=digest(review_raw)
                or review_meta.get("reviewed_verifier_sha256")!=new_pins[Path(__file__).name]
                or review_meta.get("verdict")!="passed_read_only_review"
                or review.get("schema")!="openquantum.stochastic_qsp.normalized_saved_review.v1"
                or review.get("verdict")!=review_meta.get("verdict")
                or review.get("reviewed_verifier_sha256")!=new_pins[Path(__file__).name]
                or review.get("formal_certificate") is not False):
            raise ValueError("independent review digest or exact verifier coverage changed")
    expected=set(manifest["files"])|{"manifest.json","phase-safe-download.zip"}
    actual_names={p.name for p in directory.iterdir() if p.name not in RUNTIME_NAMES
                  and p.suffix not in {".pyc",".pyo"}}
    if len(expected)>MAX_FILES or actual_names!=expected:
        raise ValueError("phase companion has missing or unexpected members")
    used=0
    for name,row in manifest["files"].items():
        data=read_member(directory,name);used+=len(data)
        if used>MAX_TOTAL_BYTES or digest(data)!=row["sha256"] or len(data)!=row["bytes"]:
            raise ValueError("phase companion payload hash changed")
        if name in corrected and data!=corrected[name]:
            raise ValueError("phase companion QASM differs from the retained-word/phase replay")
    if not set(corrected)<=set(manifest["files"]):
        raise ValueError("phase companion omitted a corrected compiled QASM")
    if read_member(directory,Path(__file__).name)!=Path(__file__).read_bytes():
        raise ValueError("executing saved verifier differs from its companion copy")
    archive_raw=read_member(directory,"phase-safe-download.zip")
    with zipfile.ZipFile(io.BytesIO(archive_raw)) as archive:
        entries=archive.infolist()
        names=[entry.filename for entry in entries]
        if (len(entries)>MAX_FILES or len(set(names))!=len(names)
                or set(names)!=set(manifest["files"])|{"manifest.json"}):
            raise ValueError("phase companion archive members changed")
        if (any(entry.is_dir() or entry.flag_bits&1 or entry.file_size>MAX_MEMBER_BYTES
                or entry.compress_size>MAX_MEMBER_BYTES for entry in entries)
                or sum(entry.file_size for entry in entries)>MAX_TOTAL_BYTES):
            raise ValueError("phase companion archive exceeds its bounded entry/byte domain")
        for entry in entries:
            with archive.open(entry) as handle:
                data=handle.read(MAX_MEMBER_BYTES+1)
            if len(data)!=entry.file_size or data!=read_member(directory,entry.filename):
                raise ValueError("phase companion archive payload differs")
    return {"phase_companion_manifest_sha256":digest(raw),"phase_corrected_qasms_checked":len(corrected)}


def verify(source_packet,*,companion=None,emit=None,expected_companion_sha256=None,independent_review=None):
    # Authenticate the optional companion and all independently pinned helper
    # bytes before any source/helper snapshot is executed.
    if companion is not None:
        verify_companion(companion,{},expected_manifest_sha256=expected_companion_sha256)
    blobs,manifest,physical=read_original_inputs(source_packet)
    science=_load_modules(blobs,SCIENCE,"openquantum_normalized_science_saved")
    resources,resource_blobs=resource_sources(source_packet,physical)
    catalog,catalog_blobs=load_catalog(source_packet,resources)
    with no_new_synthesis(science,resources):
        science,sources,contract=build_sources(blobs,science=science)
        corrected,receipt=replay_all(blobs,manifest,physical,science,sources,contract,resources,catalog)
    output={"status":"passed_saved_normalized_source_word_phase_and_physical_replay",
            "compiled_cases":10,"native_grid_synthesis_calls":0,"native_qdk_calls":0,"phase_fit_calls":0,
            "physical_statuses":[r["status"] for r in receipt["physical_outcomes"]],
            "original_manifest_sha256":MANIFEST_PIN,"independent_original_physical_sha256":PHYSICAL_PIN}
    if emit is not None:
        output["emitted_companion"]=emit_companion(emit,blobs,resource_blobs,catalog_blobs,corrected,receipt,
                                                  review_file=independent_review)
        output.update(verify_companion(emit,corrected,expected_receipt=receipt))
    elif companion is not None:
        output.update(verify_companion(companion,corrected,expected_manifest_sha256=expected_companion_sha256,
                                      expected_receipt=receipt))
    return output


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-packet",type=Path,default=DEFAULT_PACKET)
    parser.add_argument("--companion",type=Path)
    parser.add_argument("--emit-companion",type=Path)
    parser.add_argument("--expected-companion-sha256")
    parser.add_argument("--independent-review",type=Path)
    args=parser.parse_args()
    if args.companion is not None and args.emit_companion is not None:
        parser.error("choose companion verification or fresh companion emission")
    print(json.dumps(verify(args.source_packet,companion=args.companion,emit=args.emit_companion,
                            expected_companion_sha256=args.expected_companion_sha256,
                            independent_review=args.independent_review),sort_keys=True))


if __name__=="__main__":
    main()
