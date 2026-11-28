#!/usr/bin/env python3
"""A T-only accounting diagnostic for the sealed complete ADMM workload.

No new synthesis words, factory search, circuit replay or populations are run.
The lower bounds concern the existing serialized model's accounting score and
clock, not actual hardware fault probabilities or all possible implementations.
"""
from __future__ import annotations
import argparse
from dataclasses import asdict
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import sys

RESOURCE="assets/generated/optimization/qadmm-full-20261123/RESOURCE-ANALYSIS.json"
RECOVERY="assets/generated/optimization/qadmm-full-20261123/RECOVERED-OUTPUT.json"


def identity(root,name):
    path=root/name
    if path.is_symlink() or not path.is_file(): raise ValueError("Missing regular source input")
    raw=path.read_bytes()
    return {"file":name,"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}


def exact_count(resource,name):
    bounds=resource[name]
    if len(bounds)!=2 or type(bounds[0]) is not int or bounds[0]!=bounds[1] or bounds[0]<0:
        raise ValueError("Complete exact workload count required")
    return bounds[0]


def generate(root):
    sys.path.insert(0,str(root/"src"))
    from openquantum.instrument_resources import InstrumentProfile, _costs, _factory_retry_cap
    from openquantum.scalable_instrument_resources import load_retained_factory_catalog
    resource=json.loads((root/RESOURCE).read_text())
    recovery=json.loads((root/RECOVERY).read_text())
    if resource["completed_iterations"]!=8 or resource["sampled_profiles"]!=104 or not resource["workload_accounting_complete"]:
        raise ValueError("Complete eight-iteration/104-instrument source required")
    total_t=exact_count(resource,"native_t_and_tdg_workload_bounds")
    rotations=exact_count(resource,"unsynthesized_rotation_workload_bounds")
    profile=InstrumentProfile(); catalog=load_retained_factory_catalog(root)
    availability=Fraction(1,1000)
    cap=_factory_retry_cap(total_t,profile.factory_pipeline_failure_bound,float(availability))
    controller_rate=Fraction(str(profile.controller_failure_per_decision))
    width=resource["maximum_instrument_wires"]
    copies=resource["parallel_copy_schedule"]["copies_per_instrument_batch"]
    rows=[]
    for factory in catalog.for_profile(profile):
        optimistic=_costs(profile,factory.distance,"t_q0",factory.pipeline_time_ns,1)
        provisioned=_costs(profile,factory.distance,"t_q0",factory.pipeline_time_ns,cap)
        score=total_t*provisioned["decisions"]*controller_rate
        serial_ns=total_t*provisioned["time_ns"]
        rows.append({"data_code_distance":factory.distance,"factory":factory.public_record(),
            "minimum_first_attempt_controller_decisions_per_T":optimistic["decisions"],
            "capped_pipeline_controller_decisions_per_T":provisioned["decisions"],
            "T_only_minimum_controller_union_score_exact":str(total_t*optimistic["decisions"]*controller_rate),
            "T_only_provisioned_controller_union_score_exact":str(score),
            "T_only_provisioned_controller_union_score":float(score),
            "T_only_serial_model_time_ns":serial_ns,
            "T_only_32_copy_model_time_lower_ns":-(-serial_ns//copies),
            "fixed_max_width_32_copy_physical_qubit_provision":copies*((4*width-1)*(2*factory.distance**2-1)+factory.physical_qubits),
            "factory_output_quality_union_score_T_only":total_t*factory.output_error,
            "whole_workload_factory_retry_cap":cap,
            "admissible_under_whole_0_01_accounting_allowance":score<=Fraction(1,100)})
    if len(rows)!=5: raise ValueError("Expected five authenticated retained factory candidates")
    minimum=min(Fraction(row["T_only_minimum_controller_union_score_exact"]) for row in rows)
    if minimum<=Fraction(1,100): raise ValueError("Expected quantified controller-score rejection")
    return {"schema":"openquantum.qadmm.surface_code_T_only_diagnostic.v1",
        "status":"no_admissible_point_in_existing_serialized_accounting_scenario",
        "input_pins":[identity(root,RESOURCE),identity(root,RECOVERY)],
        "model_source_pins":[identity(root,x) for x in ("src/openquantum/instrument_resources.py","src/openquantum/scalable_instrument_resources.py","src/openquantum/scalable_instrument_model.py")],
        "profile":asdict(profile),"factory_catalogue_pins":catalog.provenance(),
        "complete_iterations":8,"complete_instruments":104,
        "complete_source_events":exact_count(resource,"complete_event_workload_bounds"),
        "existing_T_Tdg_occurrences":total_t,"continuous_rotations_omitted_from_lower_bound":rotations,
        "serial_source_dependency_layers":exact_count(resource,"serial_repeated_dependency_depth_bounds"),
        "source_32_copy_schedule":resource["parallel_copy_schedule"],
        "whole_hardware_accounting_allowance":.01,"fault_suballowance":.009,"factory_availability_suballowance":.001,
        "first_attempt_controller_union_score_lower_exact":str(minimum),
        "first_attempt_controller_union_score_lower":float(minimum),
        "minimum_first_attempt_decisions_per_T":min(row["minimum_first_attempt_controller_decisions_per_T"] for row in rows),
        "whole_workload_factory_retry_cap":cap,
        "factory_availability_union_bound_exact":str(total_t*Fraction(str(profile.factory_pipeline_failure_bound))**cap),
        "candidates":rows,"recorded_recovered_gap":recovery["primal_dual_gap_numeric"],
        "recorded_recovered_gap_exact":recovery["primal_dual_gap_exact"],
        "gap_at_most_half_claimed":False,"source_raw_target_flags_overwritten":False,
        "new_native_words_or_factory_calibrations":False,"new_circuit_or_population_jobs":False,
        "scope":["Each retained T/Tdg is treated as the cheapest T on the nearest injection port; no cancellation or replacement of the retained primitive stream is assumed.",
            "Continuous rotations, all other gates, resets, readouts, inverse-frame overhead and their synthesis are omitted. They cannot decrease this retained-stream accounting lower bound.",
            "The controller lower bound concerns the declared additive accounting score; it is not a lower bound on an actual hardware error probability.",
            "Even one successful first factory attempt gives an accounting score above0.01; code distance and32-copy parallelism do not reduce the number of these controller decisions.",
            "Candidate clocks are optimistic T-only lower bounds within the existing fully serialized per-copy macro model. The fixed32-copy qubit provision is a scenario choice, not a proved minimal layout.",
            "This rejects the chosen controller/routing/accounting scenario, not ADMM, tighter native compilation, other controllers or other fault-tolerant schemes.",
            "The .01 allowance is illustrative hardware accounting only, independent of optimization accuracy. The recorded exactly recovered gap remains0.506898262176, above0.5."]}


def verify(root,path):
    record=json.loads(path.read_text())
    for pin in record["input_pins"]+record["model_source_pins"]:
        if identity(root,pin["file"])!=pin: raise ValueError("Source input hash changed")
    total=record["existing_T_Tdg_occurrences"]
    source=json.loads((root/RESOURCE).read_text())
    recovery=json.loads((root/RECOVERY).read_text())
    if total!=exact_count(source,"native_t_and_tdg_workload_bounds") or record["continuous_rotations_omitted_from_lower_bound"]!=exact_count(source,"unsynthesized_rotation_workload_bounds"):
        raise ValueError("Full retained workload count changed")
    if record["recorded_recovered_gap_exact"]!=recovery["primal_dual_gap_exact"]:
        raise ValueError("Exact recovered gap changed")
    minimum=total*record["minimum_first_attempt_decisions_per_T"]*Fraction(str(record["profile"]["controller_failure_per_decision"]))
    if minimum!=Fraction(record["first_attempt_controller_union_score_lower_exact"]) or minimum<=Fraction(1,100):
        raise ValueError("Controller accounting inequality changed")
    if record["gap_at_most_half_claimed"] or record["recorded_recovered_gap"]<=.5:
        raise ValueError("Recovered objective gap role changed")
    return {"verified":True,"complete_instruments":record["complete_instruments"],"retained_factory_candidates":len(record["candidates"]),
        "controller_score_lower":float(minimum),"scientific_jobs_executed":False}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root",type=Path,default=Path(__file__).resolve().parents[2])
    parser.add_argument("--output",type=Path)
    parser.add_argument("--verify",type=Path)
    args=parser.parse_args(); root=args.source_root.resolve()
    if bool(args.output)==bool(args.verify): parser.error("Choose output or verify")
    if args.verify: print(json.dumps(verify(root,args.verify)))
    else:
        record=generate(root); args.output.parent.mkdir(parents=True,exist_ok=True)
        args.output.write_text(json.dumps(record,indent=2)+"\n")
        print(json.dumps({"status":record["status"],"controller_score_lower":record["first_attempt_controller_union_score_lower"],"candidates":len(record["candidates"])}))
