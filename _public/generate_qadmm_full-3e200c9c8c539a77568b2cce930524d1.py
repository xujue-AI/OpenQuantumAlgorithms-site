#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Fresh bounded QADMM execution or complete construction, with frozen sources.

Full mode retains the original condition-four K8/quartic/N=2^20/seed17
contract. Generation mode emits full norm and signed-entry instruments at
an admitted dimension without a simulator or a substituted classical output.
"""
from __future__ import annotations

import argparse
from dataclasses import asdict
from datetime import datetime
import hashlib
import json
import math
import os
from pathlib import Path
import resource
import signal
import sys
import time
import zipfile


ROOT = Path(__file__).resolve().parents[1]
ENVIRONMENT = {name: "1" for name in (
    "OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
    "VECLIB_MAXIMUM_THREADS", "NUMEXPR_NUM_THREADS", "RAYON_NUM_THREADS",
    "QISKIT_NUM_PROCS", "PYTHONDONTWRITEBYTECODE")}
ENVIRONMENT["QISKIT_PARALLEL"] = "FALSE"
MAX_RSS_BYTES = 4 << 30
MAX_FILE_BYTES = 64 << 20
MAX_SOURCE_BYTES = 1 << 20


class BoundaryAbort(BaseException):
    """Wrapper cap, deliberately not swallowed by the source controller."""


def encoded(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"),
                       allow_nan=False) + "\n").encode("utf-8")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def checked_seconds(value, maximum=1800):
    value = float(value)
    if not math.isfinite(value) or not 0 < value <= maximum:
        raise argparse.ArgumentTypeError(f"Seconds must lie in (0,{maximum}]")
    return value


def freeze_sources(output, repository=ROOT):
    """Copy and pin the complete import closure before running any producer."""
    source_root = repository / "src" / "openquantum"
    paths = [source_root / "__init__.py", source_root / "grover.py",
             source_root / "optimization_qadmm.py",
             *sorted((source_root / "qadmm_model").rglob("*.py")),
             source_root / "qadmm_model" / "LICENSE.txt",
             source_root / "qadmm_model" / "SOURCE-ORIGIN.json"]
    payload = {}
    identity = {}
    for path in paths:
        if path.is_symlink() or not path.is_file():
            raise RuntimeError(f"Source must be an ordinary file: {path}")
        before = path.stat()
        data = path.read_bytes()
        after = path.stat()
        if (before.st_ino, before.st_size, before.st_mtime_ns) != (
                after.st_ino, after.st_size, after.st_mtime_ns):
            raise RuntimeError(f"Source changed while being frozen: {path}")
        if len(data) > 262144:
            raise RuntimeError(f"Individual source byte cap exceeded: {path}")
        name = path.relative_to(source_root).as_posix()
        payload[name] = data
        identity[name] = {"bytes": len(data), "sha256": digest(data)}
    driver = Path(__file__).read_bytes()
    payload["driver/generate_qadmm_full.py"] = driver
    identity["driver/generate_qadmm_full.py"] = {
        "bytes": len(driver), "sha256": digest(driver)}
    if sum(map(len, payload.values())) > MAX_SOURCE_BYTES:
        raise RuntimeError("Aggregate source byte cap exceeded")
    frozen = output / "source-snapshot" / "openquantum"
    for name, data in payload.items():
        path = frozen / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        path.chmod(0o444)
    snapshot = {"schema": "openquantum.qadmm.source-snapshot.v1",
                "created_before_producer_import": True,
                "source_bytes": sum(map(len, payload.values())),
                "files": identity}
    (output / "SOURCE-SNAPSHOT.json").write_bytes(encoded(snapshot))
    return frozen.parent, payload, snapshot


def frozen_sources_match(snapshot_root, sources):
    return all((snapshot_root / "openquantum" / name).read_bytes() == data
               for name, data in sources.items())


def write_packet(output, payload, roles):
    """Deterministic archive of actual source, input, result and instruments."""
    manifest = {"schema": "openquantum.qadmm.packet.v4", "files": {
        name: {"bytes": len(data), "sha256": digest(data), "role": roles[name]}
        for name, data in sorted(payload.items())}}
    manifest_data = encoded(manifest)
    (output / "manifest.json").write_bytes(manifest_data)
    archive = output / "packet.zip"
    with zipfile.ZipFile(archive, "x", compression=zipfile.ZIP_DEFLATED,
                         compresslevel=9) as handle:
        for name, data in sorted(payload.items()):
            item = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            item.create_system = 3
            item.external_attr = 0o100644 << 16
            item.compress_type = zipfile.ZIP_DEFLATED
            handle.writestr(item, data)
    raw = archive.read_bytes()
    return {"manifest_sha256": digest(manifest_data),
            "archive_sha256": digest(raw), "archive_bytes": len(raw),
            "expanded_bytes": sum(map(len, payload.values()))}


def literal_program(circuit, name, schema="openquantum.qadmm.literal-program.v1"):
    return {"schema": schema, "name": name, "qubits": circuit.num_qubits,
            "clbits": circuit.num_clbits,
            "global_phase_hex": float(circuit.global_phase).hex(),
            "operations": [{"name": item.operation.name,
                "qubits": [circuit.find_bit(wire).index for wire in item.qubits],
                "clbits": [circuit.find_bit(wire).index for wire in item.clbits],
                "parameters_hex": [float(v).hex() for v in item.operation.params]}
                for item in circuit.data]}


def depth(circuit):
    levels = [0] * circuit.num_qubits
    for item in circuit.data:
        wires = [circuit.find_bit(wire).index for wire in item.qubits]
        if wires:
            level = 1 + max(levels[wire] for wire in wires)
            for wire in wires:
                levels[wire] = level
    return max(levels, default=0)


def run_full_capture(output, source_payload, options, observe):
    import numpy
    import qiskit
    from openquantum.optimization_qadmm import original_config, run_full
    from openquantum.qadmm_model import qadmm as base
    from openquantum.qadmm_model import qadmm_record_format as codec
    from openquantum.qadmm_model import qadmm_reference as reference

    cfg = original_config(max_wall_seconds=options.wall_seconds)
    problem = base.demo_problem()
    study = {"schema": "openquantum.qadmm.fresh-full-study.v1",
        "parameters": asdict(cfg), "original_input": asdict(problem),
        "source_version": "frozen public API, original quantum modules, scoped constructor memo",
        "mode": "same_original_K8_input_degree4_N_seed",
        "controller_wall_cap_seconds": options.wall_seconds,
        "wrapper_wall_cap_seconds": options.wall_seconds + 120,
        "independent_replay_and_optimization_target_are_separate": True}
    (output / "study-plan.json").write_bytes(encoded(study))
    (output / "bootstrap-inputs.json").write_bytes(encoded(asdict(problem)))
    observe(phase="full_controller")
    controller, programs = run_full(problem, cfg, use_compiler_cache=True)
    (output / "CONTROLLER-RETURNED.json").write_bytes(encoded(controller))
    evaluation = controller.pop("evaluation")
    case = {"id": "case-01", "parameters": asdict(cfg),
            "controller_result": controller, "evaluation": evaluation,
            "program_map": {}}
    payload = {"sources/" + name: data for name, data in source_payload.items()}
    roles = {name: "source" for name in payload}
    payload["bootstrap-inputs.json"] = encoded(asdict(problem))
    roles["bootstrap-inputs.json"] = "bootstrap"
    payload["study-plan.json"] = encoded(study)
    roles["study-plan.json"] = "study"
    observe(phase="complete_literal_serialization")
    for name, circuit in programs.items():
        literal = literal_program(circuit, name)
        data = codec.deterministic_gzip(encoded(codec.encode_program(literal)))
        member = "programs/case-01/" + name + ".json.gz"
        payload[member] = data
        roles[member] = "program"
        case["program_map"][name] = member
    observe(phase="separate_classical_comparator")
    case["separate_classical_comparator"] = reference.classical_comparator(
        problem, iterations=8, gamma=1, degree=4)
    result = {"schema": "openquantum.qadmm.study-results.v4",
        "execution_mode": "fresh_full_model_with_validated_constructor_reuse",
        "predeclared_case_index": 1, "cases": [case],
        "source_pins": {name: digest(data) for name, data in source_payload.items()},
        "study_plan_sha256": digest(payload["study-plan.json"]),
        "environment": {"python": sys.version.split()[0], "numpy": numpy.__version__,
            "qiskit": qiskit.__version__, "seed": 17, "device": "CPU model"},
        "new_native_synthesis_calls": 0, "new_factory_queries": 0,
        "actual_device_shots": 0,
        "full_study_executed": bool(controller["full_prescribed_controller_completed"])}
    payload["results.json"] = encoded(result)
    roles["results.json"] = "results"
    (output / "results-prepackage.json").write_bytes(payload["results.json"])
    observe(phase="packet_creation")
    packet = write_packet(output, payload, roles)
    return {"packet": packet, "completed_iterations": controller["completed_iterations"],
        "full_prescribed_controller_completed": controller["full_prescribed_controller_completed"],
        "full_case_target_met": evaluation["full_case_target_met"],
        "evaluation": evaluation, "retained_literal_operations": controller["retained_literal_operations"],
        "modeled_quantum_trials": controller["modeled_quantum_trials"],
        "classical_construction_cache": controller["classical_construction_cache"],
        "independent_saved_replay_completed": False}


def generate_instruments(output, source_payload, options, observe):
    import gzip
    import numpy as np
    from openquantum import optimization_qadmm as q

    if options.dimension not in q.SUPPORTED_DIMENSIONS:
        raise q.AdmissionError("Dimension is outside the current construction admission")
    problem = q.conditioned_problem(0.5, dimension=options.dimension, repeated_blocks=True)
    c, a, b, gram = problem.arrays()
    x = np.eye(options.dimension)
    # The declared first ideal preclip multiplier follows u=(A(I)-b)+A(-C).
    # It is independent of the SDP solution and is never a measured trajectory.
    u = q.base.apply_a(a, x) - b + q.base.apply_a(a, -c)
    y = -np.linalg.solve(gram, u)
    encoded_v = q.access.signed_lcu_encoding([c, *a, x], [1, *(-y), -1])
    positive = q.access.polynomial_filter(encoded_v, kind="positive", degree=4)
    complement = q.access.polynomial_filter(encoded_v, kind="positive_complement", degree=4)
    i, j = options.dimension - 1, options.dimension - 2
    result = {"schema": "openquantum.qadmm.complete-construction.v1",
        "input": {"problem": asdict(problem), "dimension": options.dimension,
            "constraints": 2, "t": 0.5, "repeated_blocks": True,
            "x": x.tolist(), "declared_preclip_y": y.tolist(),
            "gram_condition": float(np.linalg.cond(gram)), "v_scale": float(encoded_v.scale)},
        "source_pins": {name: digest(data) for name, data in source_payload.items()},
        "components": [], "modeled_quantum_trials": 0, "actual_device_shots": 0,
        "trajectory_simulated": False, "numerical_or_formal_acceptance": False}
    total = 0
    for name, encoding, entry in (("positive-norm", positive, None),
                                  (f"complement-entry-{i}-{j}", complement, (i, j))):
        observe(phase="construct_" + name)
        began = time.monotonic()
        source, measured = q.instrument_source(encoding, name, entry=entry)
        if source.num_qubits > options.max_wires:
            raise q.AdmissionError("Declared construction wire cap exceeded")
        literal = q.access.lower_primitive(source, max_operations=options.max_operations)
        circuit = q.base.fresh_measurement(literal, measured)
        if circuit.size() > options.max_operations:
            raise q.AdmissionError("Declared complete instrument event cap exceeded")
        total += circuit.size()
        if total > 2 * options.max_operations:
            raise q.AdmissionError("Declared aggregate construction event cap exceeded")
        program = literal_program(circuit, name, "openquantum.qadmm.complete-construction-program.v1")
        raw = encoded(program)
        data = gzip.compress(raw, compresslevel=9, mtime=0)
        path = output / (name + ".json.gz")
        path.write_bytes(data)
        row = {"name": name, "qubits": circuit.num_qubits,
            "measured_qubits": list(measured), "complete_operations": circuit.size(),
            "coherent_operations": literal.size(), "dag_depth": depth(circuit),
            "primitive_counts": dict(circuit.count_ops()),
            "clean_work_qubits": (source.metadata or {}).get("clean_work_qubits", []),
            "complete_generation_seconds": time.monotonic() - began,
            "record": {"filename": path.name, "bytes": len(data), "sha256": digest(data),
                       "expanded_bytes": len(raw), "expanded_sha256": digest(raw)},
            "model_trials": 0, "device_shots": 0}
        result["components"].append(row)
        (output / "RESULT.json").write_bytes(encoded(result))
    result["complete_operations"] = total
    result["status"] = "COMPLETE_CONSTRUCTION"
    (output / "RESULT.json").write_bytes(encoded(result))
    return result


def arguments(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path, help="New output directory; existing paths are refused")
    parser.add_argument("--mode", choices=("full", "generate"), default="full")
    parser.add_argument("--wall-seconds", type=checked_seconds, default=1800.0)
    parser.add_argument("--dimension", type=int, choices=(2, 4, 8), default=4,
                        help="Construction only; full controller remains the original n=2")
    parser.add_argument("--max-wires", type=int, default=24)
    parser.add_argument("--max-operations", type=int, default=2_000_000)
    options = parser.parse_args(argv)
    if options.mode == "generate" and options.wall_seconds > 900:
        parser.error("Generation wall cap is at most 900 seconds; pass --wall-seconds")
    if not 1 <= options.max_wires <= 24 or not 1 <= options.max_operations <= 2_000_000:
        parser.error("Construction bounds exceed the finite source envelope")
    return options


def main(argv=None):
    options = arguments(argv)
    output = options.output.expanduser().resolve()
    if output.exists():
        raise SystemExit("Existing output is preserved; choose a new directory")
    output.mkdir(parents=True)
    os.environ.update(ENVIRONMENT)
    sys.dont_write_bytecode = True
    started = time.monotonic()
    wrapper_cap = options.wall_seconds + 120
    cpu_cap = math.ceil(wrapper_cap + 30)
    resource.setrlimit(resource.RLIMIT_CPU, (cpu_cap, cpu_cap + 5))
    resource.setrlimit(resource.RLIMIT_FSIZE, (MAX_FILE_BYTES, MAX_FILE_BYTES))
    phase = "freeze_sources"
    busy = False

    def observe(enforce=True, *, phase=None):
        nonlocal busy
        if phase is not None:
            phases[0] = phase
        if busy:
            return None
        busy = True
        try:
            usage = resource.getrusage(resource.RUSAGE_SELF)
            row = {"elapsed_seconds": time.monotonic() - started,
                "user_cpu_seconds": usage.ru_utime, "system_cpu_seconds": usage.ru_stime,
                "cpu_seconds": usage.ru_utime + usage.ru_stime,
                "peak_rss_bytes": int(usage.ru_maxrss if sys.platform == "darwin" else usage.ru_maxrss * 1024),
                "phase": phases[0], "pid": os.getpid()}
            with (output / "resources.jsonl").open("a") as stream:
                stream.write(json.dumps(row) + "\n")
            if enforce and (row["elapsed_seconds"] > wrapper_cap or row["peak_rss_bytes"] > MAX_RSS_BYTES):
                raise BoundaryAbort("Observed wrapper wall/RSS cap exceeded")
            return row
        finally:
            busy = False

    phases = [phase]
    failure = None
    result = None
    snapshot_root = None
    source_payload = None
    original_handler = signal.getsignal(signal.SIGALRM)
    signal.signal(signal.SIGALRM, lambda number, frame: observe())
    signal.setitimer(signal.ITIMER_REAL, 1, 1)
    try:
        snapshot_root, source_payload, snapshot = freeze_sources(output)
        sys.path.insert(0, str(snapshot_root))
        observe(phase="producer_imports")
        if options.mode == "full":
            result = run_full_capture(output, source_payload, options, observe)
        else:
            result = generate_instruments(output, source_payload, options, observe)
    except BaseException as error:
        failure = {"type": type(error).__name__, "message": str(error), "phase": phases[0]}
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, original_handler)
        resources = observe(False, phase="returned" if failure is None else "failed")
        try:
            intact = bool(snapshot_root and source_payload and frozen_sources_match(snapshot_root, source_payload))
        except (OSError, ValueError):
            intact = False
        if source_payload and not intact and failure is None:
            failure = {"type": "SourceIntegrityError", "message": "Frozen source bytes changed during execution",
                       "phase": "final_source_check"}
        receipt = {"schema": "openquantum.qadmm.fresh-run-receipt.v1",
            "date": datetime.now().astimezone().isoformat(), "mode": options.mode,
            "failure": failure, "result": result, "resources": resources,
            "limits": {"controller_or_construction_wall_seconds": options.wall_seconds,
                "wrapper_wall_seconds": wrapper_cap, "cpu_soft_hard_seconds": [cpu_cap, cpu_cap + 5],
                "observed_peak_rss_bytes": MAX_RSS_BYTES, "single_file_bytes": MAX_FILE_BYTES},
            "environment": ENVIRONMENT, "frozen_source_bytes_unchanged": intact,
            "hard_RSS_certificate": False, "quantum_cost_reduction_claimed": False,
            "same_original_K8_input_degree4_N_seed": options.mode == "full",
            "full_controller_and_replay_acceptance_separate": True,
            "actual_device_shots": 0, "native_synthesis_calls": 0, "native_factory_queries": 0}
        (output / "RUN-RECEIPT.json").write_bytes(encoded(receipt))
    print(json.dumps({"failure": failure, "result": result, "resources": resources}, allow_nan=False))
    if failure:
        return 1
    if options.mode == "full" and not result["full_prescribed_controller_completed"]:
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
