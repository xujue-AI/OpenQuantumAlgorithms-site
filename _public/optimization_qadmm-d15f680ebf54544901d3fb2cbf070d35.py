"""Complete finite quantum ADMM and a separate streaming construction API.

The selected two-by-two endpoint uses the original Frobenius loaders, cubic
SPD2 inverse and coherent quartic filters.  Larger (n=4/8,m=2) sources may be
constructed and consumed by a supplied sampler; they are not silently passed
to the twelve-wire local simulator.  Every iterate is classical and reloaded.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from math import atan2, log, sqrt
from time import monotonic
from typing import Callable

import numpy as np
from qiskit import QuantumCircuit

from .qadmm_model import qadmm as base
from .qadmm_model import qadmm_access_scalable as access
from .qadmm_model import qadmm_full_filter_tensor_v4 as full
from .qadmm_model import qadmm_reference as reference
from .qadmm_model import qadmm_work_controls_scalable as controls
from .qadmm_model.recovery import (analytic_certificate, round_output,
                                   recover_output, recover_controller_output)
from .qadmm_model.compiler_cache import construction_cache
from .qadmm_model.controller_admission import controller_admission, validate_controller_config
from .qadmm_model.scalable_problem import ScalableProblem, SUPPORTED_DIMENSIONS

Config = base.Config
Problem = base.Problem
AdmissionError = base.AdmissionError


def original_config(**changes) -> Config:
    """Original nonorthogonal K8/quartic endpoint; explicit bounded variations."""
    values = {"iterations": 8, "shots": 1 << 20, "seed": 17,
              "gamma": 1, "polynomial_degree": 4}
    values.update(changes)
    cfg = Config(**values)
    validate_controller_config(cfg)
    if cfg.polynomial_degree != 4 or not cfg.psd_safe_padding:
        raise AdmissionError("The full coherent endpoint requires quartic filters and padding")
    return cfg


def conditioned_problem(t: float = 0.5, *, dimension: int = 2,
                        repeated_blocks: bool = False) -> Problem | ScalableProblem:
    """Pythagorean condition family with cond(G)=1/t² for 0<t<=1.

    t=1/2,n=2 is exactly the original 3/5,4/5 constraint intent.
    n=4/8 can embed it or repeat all blocks. Repeated constraint blocks are
    normalized by sqrt(n/2), and b grows by the same factor. C retains each
    original block. The Gram stays fixed, the optimum becomes -n/2, and the
    solution Frobenius radius grows as 2*sqrt(n/2).
    """
    if isinstance(t, bool) or not np.isfinite(t) or not 1 / 16 <= t <= 1:
        raise AdmissionError("Condition parameter t must lie in [1/16,1]")
    if type(dimension) is not int or dimension not in SUPPORTED_DIMENSIONS:
        raise AdmissionError("Construction dimensions are exactly two, four or eight")
    if type(repeated_blocks) is not bool:
        raise AdmissionError("Repeated-block switch must be boolean")
    rho, h = (1 - t * t) / (1 + t * t), 2 * t / (1 + t * t)
    blocks = dimension // 2 if repeated_blocks else 1
    normalization = sqrt(blocks)
    c = np.zeros((dimension, dimension))
    a = np.zeros((2, dimension, dimension))
    for block in range(blocks):
        j = 2 * block
        c[j:j + 2, j:j + 2] = np.array([[-1, 1], [1, -1]]) / 4
        a[0, j, j] = 1 / normalization
        a[1, j, j], a[1, j + 1, j + 1] = rho / normalization, h / normalization
    b = (normalization, normalization * (rho + h))
    problem_type = ScalableProblem if dimension == 8 else Problem
    problem = problem_type(tuple(map(tuple, c)), tuple(tuple(map(tuple, v)) for v in a), b)
    problem.arrays()
    return problem


def family_certificate(t: float = 0.5, *, dimension: int = 2, repeated_blocks: bool = False):
    """Independent analytic SDP witness for the stated block condition family.

    This certificate is never supplied to the quantum controller or sampler.
    """
    problem = conditioned_problem(t, dimension=dimension, repeated_blocks=repeated_blocks)
    c, a, b, gram = problem.arrays()
    blocks = dimension // 2 if repeated_blocks else 1
    rho, h = (1-t*t)/(1+t*t), 2*t/(1+t*t)
    y = sqrt(blocks) * np.array([-.5+rho/(2*h), -1/(2*h)])
    x = np.zeros((dimension, dimension))
    for block in range(blocks):
        j=2*block; x[j:j+2,j:j+2] = [[1,-1],[-1,1]]
    s = c - base.apply_adjoint(a,y)
    return {"x":x.tolist(),"s":s.tolist(),"y":y.tolist(),
        "primal_objective":float(np.sum(c*x)),"conventional_dual_objective":float(b@y),
        "paper_dual_minimization_objective":float(-b@y),
        "primal_residual":float(np.linalg.norm(base.apply_a(a,x)-b)),
        "dual_residual":float(np.linalg.norm(base.apply_adjoint(a,y)+s-c,'fro')),
        "minimum_eigenvalue_x":float(np.linalg.eigvalsh(x).min()),
        "minimum_eigenvalue_s":float(np.linalg.eigvalsh(s).min()),
        "complementarity_trace":float(np.sum(x*s)),"gram_condition":float(np.linalg.cond(gram)),
        "solution_radii":{"x_frobenius":float(np.linalg.norm(x,'fro')),
                          "s_frobenius":float(np.linalg.norm(s,'fro')),
                          "y_l1":float(np.linalg.norm(y,1))},
        "used_by_quantum_controller":False}


def run_full(problem: Problem | None = None, cfg: Config | None = None, *, use_compiler_cache: bool = True):
    """Run all original y/S/X updates with actual local circuit Born laws.

    Returns (controller_record, complete_literal_Qiskit_programs). Target,
    independent replay, recovery and physical acceptance remain separate.
    """
    problem = base.demo_problem() if problem is None else problem
    cfg = original_config() if cfg is None else cfg
    if type(use_compiler_cache) is not bool:
        raise AdmissionError("Compiler-cache choice must be boolean")
    with controller_admission(cfg):
        if use_compiler_cache:
            with construction_cache() as statistics:
                result, programs = full.run_controller(problem, cfg)
            result["classical_construction_cache"] = dict(statistics)
        else:
            result, programs = full.run_controller(problem, cfg)
    result["evaluation"] = reference.evaluate_output(problem, result["averaged_output"], cfg.target_error)
    result["evaluation"]["full_case_target_met"] = bool(
        result["full_prescribed_controller_completed"] and result["evaluation"]["target_met"])
    return result, programs


@dataclass(frozen=True)
class ConstructionLimits:
    max_wires: int = 24
    max_operations_per_instrument: int = 2_000_000
    max_total_operations: int = 16_000_000
    max_seconds: float = 120.0

    def validate(self):
        if (type(self.max_wires) is not int or not 1 <= self.max_wires <= 24
                or type(self.max_operations_per_instrument) is not int
                or not 1 <= self.max_operations_per_instrument <= 2_000_000
                or type(self.max_total_operations) is not int
                or not 1 <= self.max_total_operations <= 64_000_000
                or isinstance(self.max_seconds, bool) or not np.isfinite(self.max_seconds)
                or not 0 < self.max_seconds <= 900):
            raise AdmissionError("Construction-only limits exceed the finite envelope")


@dataclass(frozen=True)
class Instrument:
    identifier: str
    kind: str
    circuit: QuantumCircuit
    measured: tuple[int, ...]
    shots: int


@dataclass(frozen=True)
class SampleBatch:
    zero_count: int
    provenance: str


def instrument_slots(dimension: int, iterations: int, *, constraints: int = 2):
    """All norm and entry identifiers; exact-zero RHS may skip only y slots."""
    if (type(dimension) is not int or dimension not in SUPPORTED_DIMENSIONS
            or type(constraints) is not int or constraints != 2
            or type(iterations) is not int or not 1 <= iterations <= 16):
        raise AdmissionError("Unsupported instrument-stream dimensions")
    names = []
    for k in range(iterations):
        names.extend([f"k{k:02d}-y-norm", *(f"k{k:02d}-y-entry-{i}" for i in range(constraints))])
        for group in ("s", "x"):
            names.append(f"k{k:02d}-{group}-norm")
            names.extend(f"k{k:02d}-{group}-entry-{i}-{j}" for i in range(dimension) for j in range(dimension))
    return tuple(names)


def _prep(encoding, *, vector=None, bell=False):
    access._encoding(encoding)
    nq, width = encoding.circuit.num_qubits, len(encoding.data_qubits)
    qc = QuantumCircuit(nq + (width if bell else 0))
    if bell:
        for j, wire in enumerate(encoding.data_qubits):
            qc.h(wire); qc.cx(wire, nq + j)
    else:
        vector = np.asarray(vector, dtype=float)
        if width != 1 or vector.shape != (2,) or not np.all(np.isfinite(vector)) or np.linalg.norm(vector) == 0:
            raise AdmissionError("The inverse vector loader requires two finite nonzero entries")
        qc.ry(2 * atan2(float(vector[1]), float(vector[0])), encoding.data_qubits[0])
    qc.compose(encoding.circuit, inplace=True)
    return qc


def instrument_source(encoding, identifier: str, *, vector=None,
                      entry: tuple[int, int] | int | None = None) -> tuple[QuantumCircuit, tuple[int, ...]]:
    """Complete coherent source of a full norm or signed entry instrument."""
    matrix = vector is None
    n = 1 << len(encoding.data_qubits)
    if matrix and (n not in SUPPORTED_DIMENSIONS or encoding.metadata.get("polynomial_degree") != 4):
        raise AdmissionError("Matrix readout requires a full quartic n=2/4/8 filter")
    prep = _prep(encoding, vector=vector, bell=matrix)
    if not matrix:
        if entry is None:
            return prep, tuple(encoding.ancilla_qubits)
        if type(entry) is not int or entry not in (0, 1):
            raise AdmissionError("Inverse entry index is zero or one")
        flag = prep.num_qubits
        qc = QuantumCircuit(flag + 1)
        qc.h(flag); qc.x(flag)
        for j, q in enumerate(encoding.data_qubits):
            if entry >> j & 1: qc.cx(flag, q)
        qc.x(flag)
        access.append_controlled_circuit(qc, prep, [flag], range(prep.num_qubits))
        qc.h(flag)
        return qc, (flag,)
    work_count = max(3, len(encoding.data_qubits) + 1)
    if entry is None:
        work = tuple(range(prep.num_qubits, prep.num_qubits + work_count))
        qc = QuantumCircuit(prep.num_qubits + work_count)
        controls.append_controlled_with_clean_work_reuse(qc, prep, [], range(prep.num_qubits), work,
                                                        max_operations=2_000_000)
        qc.metadata = {"clean_work_qubits": list(work), "full_filter_norm": True}
        return qc, tuple(encoding.ancilla_qubits)
    if (type(entry) is not tuple or len(entry) != 2
            or any(type(i) is not int or not 0 <= i < n for i in entry)):
        raise AdmissionError("Matrix entry must be an in-range pair")
    i, j = entry
    flag = prep.num_qubits
    work = tuple(range(flag + 1, flag + 1 + work_count))
    qc = QuantumCircuit(flag + 1 + work_count)
    qc.h(flag); qc.x(flag)
    refs = tuple(range(encoding.circuit.num_qubits, prep.num_qubits))
    for value, wires in ((i, encoding.data_qubits), (j, refs)):
        for bit, wire in enumerate(wires):
            if value >> bit & 1: qc.cx(flag, wire)
    qc.x(flag)
    controls.append_controlled_with_clean_work_reuse(qc, prep, [flag], range(prep.num_qubits), work,
                                                    max_operations=2_000_000)
    qc.h(flag)
    qc.metadata = {"clean_work_qubits": list(work), "full_filter_matrix_entry": [i, j]}
    return qc, (flag,)


class _StreamRecorder:
    def __init__(self, cfg, n, sampler, limits, sink):
        limits.validate()
        self.cfg, self.n, self.sampler, self.limits, self.sink = cfg, n, sampler, limits, sink
        self.instrument_union_bound = (5 + 2 * n * n) * cfg.iterations
        self.started = monotonic()
        self.operations = 0
        self.profiles = []
        self.attempts = []

    def check(self):
        if monotonic() - self.started >= self.limits.max_seconds:
            raise AdmissionError("Streaming construction time limit exceeded")

    def sample(self, identifier, encoding, *, vector=None, entry=None):
        attempt={"id":identifier,"status":"construction_started","modeled_trials":0}
        self.attempts.append(attempt)
        try:
            self.check()
            source, measured = instrument_source(encoding, identifier, vector=vector, entry=entry)
            if source.num_qubits > self.limits.max_wires:
                raise AdmissionError("Construction-only wire limit exceeded")
            literal = access.lower_primitive(source, max_operations=self.limits.max_operations_per_instrument)
            complete = base.fresh_measurement(literal, measured)
            operations = complete.size()
            if operations > self.limits.max_operations_per_instrument or self.operations + operations > self.limits.max_total_operations:
                raise AdmissionError("Complete instrument/aggregate materialization limit exceeded")
            self.operations += operations
            kind = "norm_herald" if entry is None else "signed_entry"
            counts=dict(complete.count_ops())
            attempt.update(status="materialized_unsampled",qubits=complete.num_qubits,
                           primitive_operations=operations,primitive_counts=counts)
            request = Instrument(identifier, kind, complete, measured, self.cfg.shots)
            if self.sink is not None:
                self.sink(request)
            self.check()
            attempt.update(status="callback_entered",modeled_trials=None,
                           modeled_trial_bounds=[0,self.cfg.shots])
            batch = self.sampler(request)
            if (type(batch) is not SampleBatch or type(batch.zero_count) is not int
                    or not 0 <= batch.zero_count <= self.cfg.shots or not isinstance(batch.provenance, str)
                    or not batch.provenance):
                raise AdmissionError("Sampler must return a bounded count and explicit provenance")
            frequency = batch.zero_count / self.cfg.shots
            radius = sqrt((log(2 * self.instrument_union_bound) - log(self.cfg.failure_probability)) / (2 * self.cfg.shots))
            radius += self.cfg.numerical_prefix_premise
            self.profiles.append({"id": identifier, "kind": kind, "qubits": complete.num_qubits,
                "primitive_operations": operations, "primitive_counts": counts,
                "model_samples": self.cfg.shots, "zero_count": batch.zero_count,
                "zero_frequency_confidence_interval_conditional": [max(0, frequency-radius), min(1, frequency+radius)],
                "sampler_provenance": batch.provenance})
            attempt.update(status="callback_batch_recorded",modeled_trials=self.cfg.shots,
                           modeled_trial_bounds=[self.cfg.shots,self.cfg.shots])
            self.check()
            return frequency
        except Exception as error:
            attempt["failure"]={"type":type(error).__name__,"reason":str(error)}
            raise


def _reconstruct(encoding, recorder, identifier, radius, *, vector=None, rescale=1.0):
    n = 1 << len(encoding.data_qubits)
    scale = encoding.scale * rescale
    p = recorder.sample(identifier + "-norm", encoding, vector=vector)
    probability_interval=recorder.profiles[-1]["zero_frequency_confidence_interval_conditional"]
    signed_radius = sqrt(2 * log(2 * recorder.instrument_union_bound / recorder.cfg.failure_probability) / recorder.cfg.shots)
    if vector is not None:
        raw = np.array([2 * recorder.sample(f"{identifier}-entry-{i}", encoding, vector=vector, entry=i)-1 for i in range(2)])
        restored = scale * np.linalg.norm(vector) * raw
        value = base.clip_l1(restored, radius)
        error = 2 * scale * np.linalg.norm(vector) * (signed_radius + recorder.cfg.numerical_prefix_premise)
        return value, {"raw_reconstruction": restored.tolist(), "entry_error_l1_bound_conditional": float(error),
                       "norm_estimate": float(scale * np.linalg.norm(vector) * sqrt(p)),
                       "norm_confidence_interval_conditional":[float(scale*np.linalg.norm(vector)*sqrt(v)) for v in probability_interval],
                       "clipping_l1_difference":float(np.linalg.norm(value-restored,1)),
                       "scale":float(scale),"numerical_premise_formally_certified":False}
    raw = np.array([[2 * recorder.sample(f"{identifier}-entry-{i}-{j}", encoding, entry=(i,j))-1 for j in range(n)] for i in range(n)])
    restored = scale * sqrt(n) * (raw+raw.T)/2
    error = n * scale * sqrt(n) * (signed_radius + recorder.cfg.numerical_prefix_premise)
    padded = restored + error * np.eye(n)
    return base.radius_clip(padded, radius), {"raw_reconstruction": restored.tolist(),
        "preclip_padded":padded.tolist(),"scale":float(scale),"reconstruction_rescale":float(rescale),
        "padding_added": float(error), "norm_estimate": float(scale * sqrt(n*p)),
        "norm_confidence_interval_conditional":[float(scale*sqrt(n*v)) for v in probability_interval],
        "entry_error_frobenius_bound_conditional": float(error),
        "padded_preprojection_error_bound_conditional":float(error*(1+sqrt(n))),
        "entry_measurement_mode":"signed full coherent filter",
        "termwise_word_substitution":False,"classical_psd_eigendecomposition_used":False,
        "numerical_premise_formally_certified":False}


def run_feedback_controller(problem: Problem | ScalableProblem, cfg: Config, sampler: Callable[[Instrument], SampleBatch],
                            *, limits: ConstructionLimits | None = None, instrument_sink=None):
    """Full adaptive update stream for n=2/4/8,m=2 with supplied actual readout.

    The sampler sees each complete reset/preparation/filter/readout circuit.
    Its returned counts are used in the next RHS/weighted source; no classical
    solve or spectral update is substituted. Callbacks/fake tests are not
    automatically local numerical, device or theorem evidence.
    """
    validate_controller_config(cfg)
    if cfg.polynomial_degree != 4 or not cfg.psd_safe_padding or not callable(sampler):
        raise AdmissionError("Full quartic padded controller and explicit sampler required")
    c, a, b, gram = problem.arrays()
    n = len(c)
    recorder = _StreamRecorder(cfg, n, sampler, limits or ConstructionLimits(), instrument_sink)
    x, s, y = np.eye(n), np.zeros((n,n)), np.zeros(2)
    history, stop = [], None
    outer_attempts=0
    try:
        inverse = access.polynomial_filter(access.frobenius_encoding(gram), kind="inverse")
        for k in range(cfg.iterations):
            outer_attempts+=1
            recorder.check()
            u = cfg.gamma * (base.apply_a(a,x)-b) + base.apply_a(a,s-c)
            if np.all(u == 0):
                y, preclip = np.zeros(2), np.zeros(2)
                yr = {"zero_rhs_exact": True, "raw_reconstruction": [0.,0.]}
            else:
                y, yr = _reconstruct(inverse,recorder,f"k{k:02d}-y",cfg.radius_y,vector=-u)
                preclip = np.array(yr["raw_reconstruction"])
            encoded = access.signed_lcu_encoding([c,*a,x],[1,*(-preclip),-cfg.gamma])
            positive = access.polynomial_filter(encoded,kind="positive",degree=4)
            complement = access.polynomial_filter(encoded,kind="positive_complement",degree=4)
            s, sr = _reconstruct(positive,recorder,f"k{k:02d}-s",cfg.radius_s)
            x, xr = _reconstruct(complement,recorder,f"k{k:02d}-x",cfg.radius_x,rescale=1/cfg.gamma)
            history.append({"iteration":k+1,"u":u.tolist(),"y":y.tolist(),"y_preclip":preclip.tolist(),
                "s":s.tolist(),"x":x.tolist(),"y_record":yr,"s_record":sr,"x_record":xr,
                "v_scale":float(encoded.scale),"v_coefficients":[1.,*map(float,-preclip),float(-cfg.gamma)],
                "clipping_to_v_error_bound":float(np.linalg.norm(y-preclip,1)),
                "tomography_to_v_input_error_bound_conditional":float(yr.get('entry_error_l1_bound_conditional',0.)),
                "classical_iterate_entries_written":2*n*n+2,
                "dense_loader_table_entries_processed":4*n*n,
                "rhs_inner_product_multiplications":4*n*n,
                "dual_objective":float(-b@y),"dual_residual_frobenius":float(np.linalg.norm(base.apply_adjoint(a,y)+s-c,"fro"))})
        recorder.check()
    except Exception as error:
        stop = {"iteration":outer_attempts,"type":type(error).__name__,"reason":str(error)}
    averaged = None if not history else {name:np.mean([r[name] for r in history],axis=0).tolist() for name in ("x","s","y")}
    workload = {}
    for row in recorder.profiles:
        for name,count in row["primitive_counts"].items():
            workload[name] = workload.get(name,0)+int(count)*row["model_samples"]
    unknown=[row for row in recorder.attempts if row["modeled_trials"] is None]
    trials=sum(row["model_samples"] for row in recorder.profiles)
    return {"schema":"openquantum.qadmm.streaming-feedback.v1","input":asdict(problem),"parameters":asdict(cfg),
        "construction_limits":asdict(recorder.limits),"iterations":history,"completed_iterations":len(history),
        "full_prescribed_controller_completed":len(history)==cfg.iterations and stop is None,"averaged_output":averaged,"stop":stop,
        "prescribed_instrument_union_bound":recorder.instrument_union_bound,"profiles":recorder.profiles,
        "retained_literal_operations":recorder.operations,"complete_workload_primitive_counts":workload,
        "modeled_quantum_trials":trials,"attempted_instruments":recorder.attempts,
        "modeled_trial_accounting_complete":not bool(unknown),
        "modeled_quantum_trial_bounds":[trials,trials+len(unknown)*cfg.shots],
        "complete_workload_count_scope":"Recorded callback batches; lower bound when a callback failed with unknown progress",
        "controller_wall_seconds":monotonic()-recorder.started,
        "input_classical_entries_read":3*n*n+2,"gram_classical_inner_product_multiplications":4*n*n,
        "rhs_classical_inner_product_multiplications_attempted":outer_attempts*4*n*n,
        "classical_accounting_scope":"Logical table/contraction/output counts; bit, trigonometric and compiler costs remain unmeasured",
        "streamed_programs_not_retained_in_memory":True,
        "sampling_scope":"Explicit callback provenance; local numeric/device correctness requires independent evidence",
        "local_bounded_simulator_acceptance":False,"generic_paper_or_physical_formal_acceptance":False,
        "classical_spectral_updates_used":False,"termwise_word_substitution":False}
