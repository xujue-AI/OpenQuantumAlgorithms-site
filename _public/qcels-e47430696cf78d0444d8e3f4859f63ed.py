# SPDX-License-Identifier: MIT
"""Actual onsite Hamiltonian Hadamard experiments and bounded QCELS.

Original implementation.  The complex LS objective and doubled time schedule
follow Ding--Lin, arXiv:2211.11973v2.  The finite-grid/noise certificate below
is a separate sufficient bound, not a transfer of that paper's constants.
No native synthesis, QDK query, dense quantum gate, or hardware experiment.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from fractions import Fraction
import math
import time

import numpy as np
from qiskit import QuantumCircuit, transpile
from qiskit.quantum_info import DensityMatrix, Operator, Statevector
from scipy.linalg import expm
from scipy.optimize import minimize_scalar

from .phase_safe_qasm import dumps_phase_safe

PI_LOWER = Fraction(3)
PI_UPPER = Fraction(22, 7)
MAX_DATA = 32
MAX_SIM_DATA = 4
MAX_POINTS = 64
MAX_LEVELS = 12
MAX_SHOTS_PER_QUADRATURE = 1_048_576
MAX_TOTAL_PREPARATIONS = 200_000_000
MAX_TIME = 4096.0
MAX_MESH_POINTS = 20_000
MAX_TRIAL_PRIMITIVES = 20_000
MAX_SCHEDULE_PRIMITIVES = 200_000


def fraction(value):
    """Interpret binary floats exactly; rational/decimal text stays exact."""
    if isinstance(value, bool):
        raise ValueError("Boolean is not a numerical parameter")
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError("Parameter must be finite")
        return Fraction.from_float(value)
    return Fraction(value)


def _bounded_int(value, label, low, high):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f"{label} must be an integer in [{low}, {high}]")
    return value


def _finite(value, label):
    if isinstance(value, bool):
        raise ValueError(f"{label} must be a finite real number")
    try:
        value = float(value)
    except (TypeError, ValueError, OverflowError) as error:
        raise ValueError(f"{label} must be a finite real number") from error
    if not math.isfinite(value):
        raise ValueError(f"{label} must be finite")
    return value


def rational_record(value):
    value = fraction(value)
    return {"numerator": value.numerator, "denominator": value.denominator,
            "float": float(value)}


@dataclass(frozen=True)
class OnsiteHamiltonian:
    """H = bias I + sum_i(z Z_i + x X_i), prepared with literal X gates.

    Fixed local coefficients, not a supplied target eigenphase.  This commuting
    onsite family has a simple classical solution and supplies no advantage
    claim.  General interacting access requires a separate implementation.
    """
    n_data: int = 1
    z: float = 1.0
    x: float = .25
    bias: float = .125

    def __post_init__(self):
        _bounded_int(self.n_data, "n_data", 1, MAX_DATA)
        for label in ("z", "x", "bias"):
            object.__setattr__(self, label, _finite(getattr(self, label), label))
        if self.z < 1e-6 or max(abs(self.z), abs(self.x), abs(self.bias)) > 16:
            raise ValueError("Require 1e-6 <= z <= 16 and |x|, |bias| <= 16")

    @property
    def radius(self):
        return math.hypot(self.z, self.x)

    @property
    def coefficient_bound(self):
        return abs(fraction(self.bias)) + self.n_data * (
            abs(fraction(self.z)) + abs(fraction(self.x)))

    def ground_overlap_lower(self, bits=64):
        """Integer arithmetic bound on the ideal structural ground overlap."""
        _bounded_int(bits, "square-root enclosure bits", 16, 128)
        z, x = fraction(self.z), fraction(self.x)
        squared = z*z+x*x
        denominator = 1 << bits
        floor = math.isqrt(squared.numerator * denominator**2 // squared.denominator)
        upper = Fraction(floor+1, denominator)
        if not upper*upper >= squared:
            raise ArithmeticError("Internal square-root enclosure failed")
        single = (1 + z/upper)/2
        return single**self.n_data

    def record(self):
        return {"family": "bias I + sum_i(z Zi + x Xi)",
                "n_data": self.n_data, "z": self.z, "x": self.x,
                "bias": self.bias, "preparation": "X on every data wire",
                "coefficient_norm_bound": rational_record(self.coefficient_bound),
                "structural_ground_overlap_lower": rational_record(self.ground_overlap_lower()),
                "classically_easy_family": True}


@dataclass(frozen=True)
class QCELSConfig:
    points: int = 16
    shots_per_quadrature: int = 8192
    levels: int = 6
    initial_tau: float = .4
    failure_probability: Fraction = Fraction(1, 20)
    coordinate_radius: Fraction = Fraction(1, 20)
    kappa: Fraction = Fraction(6)
    mesh_amplitude_budget: Fraction = Fraction(1, 100)
    uniform_prefix_error_premise: Fraction = Fraction(1, 10_000_000_000)
    uniform_score_error_premise: Fraction = Fraction(1, 10_000_000_000)
    overlap_lower: Fraction | None = None

    def __post_init__(self):
        _bounded_int(self.points, "points", 3, MAX_POINTS)
        _bounded_int(self.shots_per_quadrature, "shots", 1, MAX_SHOTS_PER_QUADRATURE)
        _bounded_int(self.levels, "levels", 1, MAX_LEVELS)
        tau = _finite(self.initial_tau, "initial_tau")
        object.__setattr__(self, "initial_tau", tau)
        if tau <= 0 or (self.points-1)*tau*2**(self.levels-1) > MAX_TIME:
            raise ValueError("Positive times must stay within the coherent-time cap")
        if 2*self.points*self.levels*self.shots_per_quadrature > MAX_TOTAL_PREPARATIONS:
            raise ValueError("Whole preparation count exceeds the cap")
        for label in ("failure_probability", "coordinate_radius", "kappa",
                      "mesh_amplitude_budget", "uniform_prefix_error_premise",
                      "uniform_score_error_premise"):
            value = fraction(getattr(self, label))
            if max(abs(value.numerator).bit_length(), value.denominator.bit_length()) > 256:
                raise ValueError(f"{label} exceeds the 256-bit input admission bound")
            if value <= 0:
                raise ValueError(f"{label} must be positive")
            object.__setattr__(self, label, value)
        if not 0 < fraction(self.failure_probability) < 1:
            raise ValueError("Failure probability must be in (0,1)")
        if fraction(self.coordinate_radius) >= 1 or fraction(self.mesh_amplitude_budget) >= 1:
            raise ValueError("Noise and mesh radii must be below one")
        if self.overlap_lower is not None and not 0 < fraction(self.overlap_lower) <= 1:
            raise ValueError("Overlap lower bound must be in (0,1]")
        if self.overlap_lower is not None:
            bound = fraction(self.overlap_lower)
            if max(abs(bound.numerator).bit_length(), bound.denominator.bit_length()) > 256:
                raise ValueError("Overlap input exceeds the 256-bit admission bound")
            object.__setattr__(self, "overlap_lower", bound)

    def times(self, level):
        _bounded_int(level, "level", 0, self.levels-1)
        return np.arange(self.points, dtype=float) * math.ldexp(self.initial_tau, level)


def controlled_evolution(model, evolution_time):
    """Explicit controlled onsite evolution, including its scalar phase.

    Ancilla is wire 0.  For each target, Ry(-theta), controlled Rz, Ry(theta)
    cancel in the zero-control sector.  The one-control sector implements
    exp(-it(zZ+xX)).  The Hamiltonian scalar is a P(-bias*t) on the control.
    """
    evolution_time = _finite(evolution_time, "time")
    if abs(evolution_time) > MAX_TIME:
        raise ValueError("Evolution time exceeds the cap")
    circuit = QuantumCircuit(model.n_data+1, name="onsite-controlled-evolution")
    circuit.p(-model.bias*evolution_time, 0)
    theta = math.atan2(model.x, model.z)
    angle = 2*model.radius*evolution_time
    for wire in range(1, model.n_data+1):
        circuit.ry(-theta, wire)
        circuit.crz(angle, 0, wire)
        circuit.ry(theta, wire)
    return circuit


def prepared_prefix(model, evolution_time):
    circuit = QuantumCircuit(model.n_data+1, name="fresh-QCELS-prefix")
    circuit.h(0)
    for wire in range(1, model.n_data+1):
        circuit.x(wire)
    circuit.compose(controlled_evolution(model, evolution_time), inplace=True)
    return circuit


def trial_from_prefix(prefix, quadrature, *, initialize=True):
    if quadrature not in ("X", "Y"):
        raise ValueError("Quadrature must be X or Y")
    circuit = QuantumCircuit(prefix.num_qubits, 1, name=f"fresh-QCELS-{quadrature}")
    if initialize:
        for wire in range(prefix.num_qubits):
            circuit.reset(wire)
    circuit.compose(prefix, inplace=True)
    if quadrature == "Y":
        circuit.sdg(0)
    circuit.h(0)
    circuit.measure(0, 0)
    return circuit


def lower_trial(circuit):
    result = transpile(circuit, basis_gates=["h", "x", "p", "ry", "rz", "cx"],
                       optimization_level=0, qubits_initially_zero=False)
    if len(result.data) > MAX_TRIAL_PRIMITIVES:
        raise ValueError("Lowered trial exceeds its primitive cap")
    return result


def phase_preserving_qasm(circuit):
    return dumps_phase_safe(lower_trial(circuit), max_qubits=MAX_DATA+1,
                            max_operations=MAX_TRIAL_PRIMITIVES)


def independent_hamiltonian(model):
    """Bit-flip/diagonal classical matrix; never used to construct a gate."""
    if model.n_data > MAX_SIM_DATA:
        raise ValueError("Dense independent reference exceeds the simulation cap")
    size = 1 << model.n_data
    matrix = np.zeros((size, size), dtype=complex)
    for word in range(size):
        matrix[word, word] = model.bias
        for wire in range(model.n_data):
            matrix[word, word] += model.z*(1-2*((word >> wire) & 1))
            matrix[word ^ (1 << wire), word] += model.x
    return matrix


def independent_correlation(model, evolution_time):
    single = math.cos(model.radius*evolution_time) + 1j*model.z/model.radius*math.sin(
        model.radius*evolution_time)
    return np.exp(-1j*model.bias*evolution_time)*single**model.n_data


def _unitary_part_of_complete_trial(circuit):
    """Validate per-wire initialization and terminal readout, then remove them.

    A DAG lowerer may interleave independent resets; each reset must still
    precede that wire's first quantum use and occur exactly once.
    """
    seen, resets = set(), Counter()
    unitary = QuantumCircuit(circuit.num_qubits)
    for index, item in enumerate(circuit.data):
        wires = tuple(circuit.find_bit(q).index for q in item.qubits)
        if item.operation.name == "reset":
            if len(wires)!=1 or wires[0] in seen or resets[wires[0]]:
                raise ArithmeticError("Initialization is duplicated or follows quantum use")
            resets[wires[0]]+=1
        elif item.operation.name == "measure":
            if index!=len(circuit.data)-1 or wires!=(0,) or tuple(circuit.find_bit(c).index for c in item.clbits)!=(0,):
                raise ArithmeticError("Readout must be the single terminal ancilla measurement")
        else:
            if any(resets[q]!=1 for q in wires):
                raise ArithmeticError("Quantum operation precedes a wire's initialization")
            seen.update(wires)
            unitary.append(item.operation,wires)
    if any(resets[q]!=1 for q in range(circuit.num_qubits)) or not circuit.data or circuit.data[-1].operation.name!="measure":
        raise ArithmeticError("Complete trial needs every initialization and terminal ancilla readout")
    unitary.global_phase=circuit.global_phase
    return unitary


def validate_trial(model, evolution_time, *, dirty_reset=True):
    if model.n_data > MAX_SIM_DATA:
        raise ValueError("Trial simulation exceeds its separate data-wire cap")
    prefix = prepared_prefix(model, evolution_time)
    state = Statevector.from_instruction(prefix)
    amplitudes = state.data.reshape((-1, 2))
    correlation = 2*np.vdot(amplitudes[:, 0], amplitudes[:, 1])
    expected = independent_correlation(model, evolution_time)
    hamiltonian = independent_hamiltonian(model)
    exact = expm(-1j*evolution_time*hamiltonian)
    unitary = Operator(controlled_evolution(model, evolution_time)).data
    reference = np.zeros_like(unitary)
    even, odd = np.arange(0, len(reference), 2), np.arange(1, len(reference), 2)
    reference[np.ix_(even, even)] = np.eye(len(even))
    reference[np.ix_(odd, odd)] = exact
    discrepancy = float(np.linalg.norm(unitary-reference, 2))
    hadamard = np.array([[1,1],[1,-1]],complex)/math.sqrt(2)
    permutation = np.zeros_like(exact)
    for word in range(len(exact)):
        permutation[word ^ (len(exact)-1),word]=1
    preparation = np.kron(permutation,hadamard)
    pair = {}
    for quadrature in ("X", "Y"):
        circuit = trial_from_prefix(prefix, quadrature)
        measured_body = circuit.remove_final_measurements(inplace=False)
        initial = DensityMatrix.from_label("+"*prefix.num_qubits) if dirty_reset else DensityMatrix.from_label("0"*prefix.num_qubits)
        density = initial.evolve(measured_body)
        probability = float(density.probabilities([0])[0])
        if not math.isfinite(probability) or not -1e-12 <= probability <= 1+1e-12:
            raise ArithmeticError("Numerical Born probability lies outside its permitted guard")
        sampling_probability = min(1.0, max(0.0, probability))
        desired = .5*(1+(expected.real if quadrature == "X" else expected.imag))
        lowered = lower_trial(circuit)
        readout = hadamard if quadrature=="X" else hadamard@np.diag([1,-1j])
        expected_complete = np.kron(np.eye(len(exact)),readout)@reference@preparation
        lowered_complete = Operator(_unitary_part_of_complete_trial(lowered)).data
        lowered_density = initial.evolve(lowered.remove_final_measurements(inplace=False))
        pair[quadrature] = {"probability_zero": sampling_probability,
                            "raw_numerical_probability_zero": probability,
                            "probability_clipping": abs(sampling_probability-probability),
                            "independent_probability_zero": float(desired),
                            "probability_error": abs(probability-desired),
                            "lowered_density_error": float(np.linalg.norm(density.data-lowered_density.data, 2)),
                            "lowered_full_operator_error":float(np.linalg.norm(lowered_complete-expected_complete,2)),
                            "primitive_counts": dict(Counter(item.operation.name for item in lowered.data)),
                            "primitive_operations": len(lowered.data), "dependency_depth": lowered.depth()}
    eigenvalues, eigenvectors = np.linalg.eigh(hamiltonian)
    return {"time": evolution_time, "correlation": [float(correlation.real), float(correlation.imag)],
            "independent_correlation": [float(expected.real), float(expected.imag)],
            "correlation_error": float(abs(correlation-expected)),
            "controlled_full_operator_error": discrepancy,
            "ground_energy_reference": float(eigenvalues[0]),
            "ground_overlap_reference": float(abs(eigenvectors[-1, 0])**2),
            "dirty_initial_resets_executed": dirty_reset, "quadratures": pair,
            "hardware_execution": False, "formal_certificate": False}


def eliminated_amplitude(values, times, energy):
    return np.mean(np.asarray(values, complex)*np.exp(1j*float(energy)*np.asarray(times, float)))


def eliminated_loss(values, times, energy):
    values = np.asarray(values, complex)
    amplitude = eliminated_amplitude(values, times, energy)
    return float(np.mean(abs(values)**2)-abs(amplitude)**2)


def finite_grid_fit(values, times, interval, mesh_budget, score_error_premise):
    """Endpoint mesh plus bounded local improvement; retains the best mesh.

    The returned mesh loss uses |Z|<=sqrt(2)<3/2 and actual binary-float
    gaps.  Uniform numerical amplitude error remains an explicit premise.
    """
    for data in (values, times):
        if not hasattr(data, "__len__") or not 3 <= len(data) <= MAX_POINTS:
            raise ValueError("Data vector exceeds its node cap")
        if isinstance(data, np.ndarray) and data.ndim != 1:
            raise ValueError("Data must be one dimensional before conversion")
        if any(isinstance(item, (list, tuple, np.ndarray)) for item in data):
            raise ValueError("Data entries must be scalar before conversion")
    values, times = np.asarray(values, complex), np.asarray(times, float)
    if (values.ndim != 1 or values.shape != times.shape or len(values) < 3
            or not np.all(np.isfinite(values)) or not np.all(np.isfinite(times))
            or np.any(abs(times) > MAX_TIME)
            or np.any(abs(values) > math.sqrt(2)+1e-14)):
        raise ValueError("Require finite paired data and bounded quadrature means")
    low, high = map(float, interval)
    if not math.isfinite(low) or not math.isfinite(high) or not low < high:
        raise ValueError("Search interval must have finite ordered endpoints")
    lipschitz = Fraction(3, 2)*sum((abs(fraction(t)) for t in times), Fraction())/len(times)
    target = fraction(mesh_budget)
    cells = max(2, math.ceil((fraction(high)-fraction(low))*lipschitz/target))
    if cells+1 > MAX_MESH_POINTS:
        raise ValueError("Required objective mesh exceeds the cap")
    mesh = np.linspace(low, high, cells+1)
    max_gap = max(fraction(b)-fraction(a) for a, b in zip(mesh, mesh[1:]))
    mesh_loss = lipschitz*max_gap/2 + 2*fraction(score_error_premise)
    if mesh_loss > target:
        raise ArithmeticError("Actual float mesh violates its declared budget")
    started = time.perf_counter()
    amplitudes = np.empty(len(mesh), dtype=float)
    for begin in range(0, len(mesh), 1024):
        block = mesh[begin:begin+1024]
        amplitudes[begin:begin+len(block)] = abs(np.exp(1j*block[:, None]*times)@values/len(times))
    winner = int(np.argmax(amplitudes))
    energy, best = float(mesh[winner]), float(amplitudes[winner])
    evaluations = len(mesh)
    candidates = [i for i in range(1, len(mesh)-1)
                  if amplitudes[i] >= amplitudes[i-1] and amplitudes[i] >= amplitudes[i+1]
                  and (amplitudes[i] > amplitudes[i-1] or amplitudes[i] > amplitudes[i+1])]
    local = []
    for index in candidates:
        result = minimize_scalar(lambda theta: -abs(eliminated_amplitude(values, times, theta)),
                                 bounds=(mesh[index-1], mesh[index+1]), method="bounded",
                                 options={"xatol": 1e-10, "maxiter": 64})
        score = -float(result.fun)
        evaluations += int(result.nfev)
        local.append({"energy": float(result.x), "amplitude": score,
                      "success": bool(result.success), "evaluations": int(result.nfev)})
        if result.success and low <= result.x <= high and score > best:
            energy, best = float(result.x), score
    amplitude = eliminated_amplitude(values, times, energy)
    return {"energy": energy, "complex_amplitude": [float(amplitude.real), float(amplitude.imag)],
            "amplitude_score": float(abs(amplitude)), "eliminated_loss": eliminated_loss(values, times, energy),
            "search_interval": [low, high], "mesh_points": len(mesh),
            "mesh_amplitude_loss_bound": rational_record(mesh_loss),
            "uniform_score_error_premise": rational_record(score_error_premise),
            "uniform_score_premise_formally_verified": False,
            "global_optimizer_certificate": "conditional on the stated uniform numerical amplitude error premise",
            "local_candidates": local, "complex_exponential_terms": (evaluations+2)*len(times),
            "host_seconds": time.perf_counter()-started,
            "final_amplitude_and_loss_exponential_terms":2*len(times)}


def expectation_failure_bound(config):
    """Exact conservative Hoeffding bound using a positive exponential series."""
    exponent = config.shots_per_quadrature*fraction(config.coordinate_radius)**2/2
    term, lower_exp = Fraction(1), Fraction(1)
    for k in range(1, 65):
        term *= exponent/k
        lower_exp += term
    return min(Fraction(1), Fraction(4*config.points*config.levels)/lower_exp)


def stage_certificate(config, overlap, tau, interval, estimate, mesh_loss,
                      *, previous_estimate=None, previous_radius=None,
                      initial_spectral_bound=None, actual_times=None):
    """Separate elementary sufficient bound; no published constant transfer."""
    overlap, tau = fraction(overlap), fraction(tau)
    mesh_loss=fraction(mesh_loss)
    if tau<=0 or not 0<overlap<=1 or mesh_loss<0:
        raise ValueError("Certificate needs positive time/overlap and nonnegative mesh loss")
    if initial_spectral_bound is not None and fraction(initial_spectral_bound)<=0:
        raise ValueError("Initial spectral bound must be positive")
    if previous_estimate is not None and (previous_radius is None or fraction(previous_radius)<=0):
        raise ValueError("Previous radius must be positive when a previous estimate is supplied")
    kappa = fraction(config.kappa)
    radius = kappa/(config.points*tau)
    noise = Fraction(3, 2)*fraction(config.coordinate_radius)+2*fraction(config.uniform_prefix_error_premise)
    q = PI_UPPER/kappa
    low, high, center = fraction(interval[0]), fraction(interval[1]), fraction(estimate)
    if not low<high:
        raise ValueError("Certificate interval must have ordered endpoints")
    if initial_spectral_bound is None:
        grid_penalty = None
    else:
        actual_times = list(actual_times) if actual_times is not None else []
        if len(actual_times) != config.points:
            raise ValueError("Certificate requires all actual rounded time coordinates")
        if any(not 0<=fraction(t)<=MAX_TIME for t in actual_times):
            raise ValueError("Time coordinates exceed the supported nonnegative bound")
        deviation = max(abs(fraction(t)-index*tau) for index, t in enumerate(actual_times))
        grid_penalty = (max(abs(low), abs(high))+fraction(initial_spectral_bound))*deviation
    margin = (3-q)*overlap-2-2*noise-fraction(mesh_loss)-(grid_penalty or 0)
    if previous_estimate is None:
        contains = initial_spectral_bound is not None and low <= -fraction(initial_spectral_bound) and high >= fraction(initial_spectral_bound)
        unwrap = high-low+radius < 2*PI_LOWER/tau
    else:
        old, old_radius = fraction(previous_estimate), fraction(previous_radius)
        contains = min(old-low, high-old) >= old_radius
        unwrap = max(old-low, high-old)+old_radius+radius < 2*PI_LOWER/tau
    sampling = expectation_failure_bound(config)
    accepted = (PI_UPPER < kappa and kappa/config.points < PI_LOWER/3
                and q < 1 and 0 < overlap <= 1 and margin > 0 and contains and unwrap
                and sampling <= fraction(config.failure_probability)
                and grid_penalty is not None
                and low <= center <= high)
    return {"status": "conditional_model_bound" if accepted else "insufficient_bound",
            "energy_radius": rational_record(radius), "overlap_lower": rational_record(overlap),
            "complex_mean_error_allowance": rational_record(noise),
            "far_peak_factor_upper": rational_record(q), "strict_margin": rational_record(margin),
            "rounded_time_grid_far_peak_penalty": rational_record(grid_penalty) if grid_penalty is not None else None,
            "previous_interval_contains_promised_energy": bool(contains),
            "alias_exclusion_verified": bool(unwrap),
            "sampling_failure_upper": rational_record(sampling),
            "uniform_prefix_error_premise": rational_record(config.uniform_prefix_error_premise),
            "uniform_prefix_premise_formally_verified": False,
            "hardware_confidence_claimed": False, "paper_theorem_transferred": False}


def simulate_schedule(model, config, *, seed=17, certify=False):
    """Sample checked ideal trial laws; decoder never receives true energy."""
    if model.n_data > MAX_SIM_DATA:
        raise ValueError("Adaptive ideal simulation exceeds its separate cap")
    _bounded_int(seed, "seed", 0, (1 << 32)-1)
    structural = model.ground_overlap_lower()
    overlap = structural if config.overlap_lower is None else fraction(config.overlap_lower)
    if overlap > structural:
        raise ValueError("Requested overlap promise exceeds the exact structural lower bound")
    tau0 = fraction(config.initial_tau)
    if tau0 > PI_LOWER/(4*model.coefficient_bound):
        raise ValueError("Initial sampling interval may alias the supplied spectrum")
    rng = np.random.default_rng(seed)
    endpoint = float(model.coefficient_bound)
    if fraction(endpoint) < model.coefficient_bound:
        endpoint = math.nextafter(endpoint, math.inf)
    interval = [-endpoint, endpoint]
    levels, validation = [], []
    previous_estimate, previous_radius = None, None
    whole_counts, depth_sum = Counter(), 0
    for level in range(config.levels):
        tau = math.ldexp(config.initial_tau, level)
        times = config.times(level)
        values, outcomes = [], []
        for evolution_time in times:
            checked = validate_trial(model, float(evolution_time))
            validation.append(checked)
            pair = {}
            for quadrature in ("X", "Y"):
                details = checked["quadratures"][quadrature]
                zero = int(rng.binomial(config.shots_per_quadrature, details["probability_zero"]))
                mean = Fraction(2*zero-config.shots_per_quadrature, config.shots_per_quadrature)
                pair[quadrature] = {"zeros": zero, "ones": config.shots_per_quadrature-zero,
                                    "mean": rational_record(mean)}
                whole_counts.update({name: count*config.shots_per_quadrature
                                     for name, count in details["primitive_counts"].items()})
                depth_sum += config.shots_per_quadrature*details["dependency_depth"]
            values.append(complex(float(Fraction(pair["X"]["mean"]["numerator"], pair["X"]["mean"]["denominator"])),
                                  float(Fraction(pair["Y"]["mean"]["numerator"], pair["Y"]["mean"]["denominator"]))))
            outcomes.append({"time": float(evolution_time), "quadratures": pair})
        fitted = finite_grid_fit(values, times, interval, config.mesh_amplitude_budget,
                                 config.uniform_score_error_premise)
        mesh = fitted["mesh_amplitude_loss_bound"]
        certificate = stage_certificate(config, overlap, tau, interval, fitted["energy"],
                                        Fraction(mesh["numerator"], mesh["denominator"]),
                                        previous_estimate=previous_estimate, previous_radius=previous_radius,
                                        initial_spectral_bound=model.coefficient_bound, actual_times=times)
        tolerance=float(config.uniform_prefix_error_premise)
        numerical_budget_passes = all(
            row["controlled_full_operator_error"]<=tolerance and row["correlation_error"]<=tolerance
            and all(q["probability_error"]<=tolerance and q["lowered_density_error"]<=tolerance
                    and q["lowered_full_operator_error"]<=tolerance for q in row["quadratures"].values())
            for row in validation[-config.points:])
        certificate["selected_prefix_errors_pass_numerical_check"] = numerical_budget_passes
        if not numerical_budget_passes:
            certificate["status"] = "source_numerical_budget_exceeded"
        levels.append({"level": level, "tau": tau, "readouts": outcomes, "fit": fitted,
                       "certificate": certificate})
        previous_estimate = fitted["energy"]
        previous_radius = Fraction(certificate["energy_radius"]["numerator"], certificate["energy_radius"]["denominator"])
        if certify and certificate["status"] != "conditional_model_bound":
            break
        half = math.pi/(2*tau)
        interval = [fitted["energy"]-half, fitted["energy"]+half]
    successful = len(levels) == config.levels and all(
        item["certificate"]["status"] == "conditional_model_bound" for item in levels)
    trials = 2*config.points*config.shots_per_quadrature*len(levels)
    last = levels[-1]["fit"]["energy"]
    exact_reference = model.bias-model.n_data*model.radius
    total_time = 2*config.shots_per_quadrature*sum((abs(fraction(row["time"])) for item in levels
                                                   for row in item["readouts"]), Fraction())
    uniform_time = config.shots_per_quadrature*config.points*(config.points-1)*sum(
        (fraction(item["tau"]) for item in levels), Fraction())
    return {"status": "conditional_model_result" if certify and successful else
            "inconclusive_bound" if certify else "empirical_procedure_result",
            "energy": last, "seed": seed, "levels": levels,
            "independent_ground_energy": exact_reference, "observed_energy_error": abs(last-exact_reference),
            "conditional_energy_radius": levels[-1]["certificate"]["energy_radius"] if certify and successful else None,
            "validated_small_trials": validation,
            "complete_preparations": trials, "initial_resets": (model.n_data+1)*trials,
            "flag_readouts": trials, "primitive_counts_all_trials": dict(whole_counts),
            "primitive_operations_all_trials": sum(whole_counts.values()),
            "serial_dependency_depth_sum": depth_sum,
            "maximum_actual_evolution_time": max(row["time"] for item in levels for row in item["readouts"]),
            "design_N_tau_proxy": config.points*levels[-1]["tau"],
            "total_evolution_magnitude_both_quadratures": float(total_time),
            "exact_actual_evolution_magnitude": rational_record(total_time),
            "uniform_time_grid_proxy": rational_record(uniform_time),
            "classical_exponential_terms": sum(item["fit"]["complex_exponential_terms"] for item in levels),
            "sampling": "Classical PRNG samples of checked ideal circuit laws; no QPU shots or full repeated gate streams",
            "physical_estimation_executed": False, "native_synthesis_calls": 0, "native_qdk_queries": 0,
            "physical_exclusions": ["arbitrary-rotation synthesis", "encoding/reset noise and timing",
                                    "physical readout/control/idle/routing", "classical fitter hardware latency/faults",
                                    "factory allocation and retry reliability"],
            "formalization_reproduced": False, "paper_theorem_transferred": False}


def matched_plan(model, target_radius=Fraction(3,100)):
    """Bounded prior workload plan at matched scalar accuracy and confidence.

    Local coefficients are fixed as width grows, while spectral width, overlap,
    initial timestep, kappa, levels, and quadrature repetitions are recorded.
    This constructs no samples and does not claim a wider energy result.
    """
    target_radius = fraction(target_radius)
    if not 0 < target_radius < 1:
        raise ValueError("Target radius must be in (0,1)")
    bound, overlap = model.coefficient_bound, model.ground_overlap_lower()
    tau = min(.4, float(PI_LOWER/(4*bound)))
    if fraction(tau) > PI_LOWER/(4*bound):
        tau = math.nextafter(tau, -math.inf)
    refusal = []
    for coordinate_radius in (Fraction(1,20),Fraction(1,50),Fraction(1,100),Fraction(1,200)):
        for kappa in range(6,16):
            levels = 1
            while Fraction(kappa)/(16*fraction(math.ldexp(tau,levels-1))) > target_radius:
                levels += 1
                if levels > MAX_LEVELS:
                    break
            if levels > MAX_LEVELS:
                refusal.append("level cap")
                continue
            shots=256
            while shots <= MAX_SHOTS_PER_QUADRATURE:
                try:
                    config=QCELSConfig(points=16,shots_per_quadrature=shots,levels=levels,
                                       initial_tau=tau,coordinate_radius=coordinate_radius,
                                       kappa=Fraction(kappa))
                except ValueError:
                    break
                margin=((3-PI_UPPER/kappa)*overlap-2-3*coordinate_radius-
                        4*config.uniform_prefix_error_premise-config.mesh_amplitude_budget)
                if margin > 0 and expectation_failure_bound(config)<=config.failure_probability:
                    return {"status":"conditional_workload_plan", "config":config,
                            "target_energy_radius":rational_record(target_radius),
                            "promised_radius":rational_record(Fraction(kappa)/(16*fraction(math.ldexp(tau,levels-1)))),
                            "structural_overlap_lower":rational_record(overlap),
                            "prior_strict_margin":rational_record(margin),
                            "sampling_failure_upper":rational_record(expectation_failure_bound(config)),
                            "rounded_time_and_interval_certificate_requires_actual_inference":True,
                            "uniform_prefix_numerical_premise_formally_verified":False,
                            "wider_adaptive_simulation_executed":False,
                            "physical_estimation_executed":False}
                shots*=2
    return {"status":"no_admitted_conditional_plan", "config":None,
            "target_energy_radius":rational_record(target_radius),
            "structural_overlap_lower":rational_record(overlap),
            "reason":"The fixed node, mesh, time, level, repetition and overlap bounds cannot support this sufficient certificate",
            "wider_adaptive_simulation_executed":False,
            "physical_estimation_executed":False}


def generate_schedule_metrics(model, config, *, capture=None):
    """Materialize every actual lowered trial without invoking a simulator.

    ``capture`` is an optional callback (level,node,quadrature,qasm) used by
    the bounded producer.  Multiplicities are counted separately from source
    materialization.  No synthesis or physical estimator is invoked.
    """
    from hashlib import sha256
    if fraction(config.initial_tau)>PI_LOWER/(4*model.coefficient_bound):
        raise ValueError("Initial timestep exceeds the supported no-alias bound")
    rows,counts,depth,emitted=[],Counter(),0,0
    total_time=Fraction()
    for level in range(config.levels):
        for node,evolution_time in enumerate(config.times(level)):
            prefix=prepared_prefix(model,float(evolution_time))
            for quadrature in ("X","Y"):
                lowered=lower_trial(trial_from_prefix(prefix,quadrature))
                emitted+=len(lowered.data)
                if emitted>MAX_SCHEDULE_PRIMITIVES:
                    raise ValueError("Materialized schedule exceeds its source-operation cap")
                text=dumps_phase_safe(lowered,max_qubits=MAX_DATA+1,max_operations=MAX_TRIAL_PRIMITIVES)
                digest=sha256(text.encode()).hexdigest()
                current=Counter(item.operation.name for item in lowered.data)
                counts.update({key:value*config.shots_per_quadrature for key,value in current.items()})
                depth+=lowered.depth()*config.shots_per_quadrature
                total_time+=config.shots_per_quadrature*abs(fraction(float(evolution_time)))
                rows.append({"level":level,"node":node,"quadrature":quadrature,
                             "time":float(evolution_time),"qasm_sha256":digest,
                             "primitive_counts":dict(current),"primitive_operations":len(lowered.data),
                             "dependency_depth":lowered.depth(),"multiplicity":config.shots_per_quadrature})
                if capture is not None:
                    capture(level,node,quadrature,text)
    preparations=len(rows)*config.shots_per_quadrature
    return {"generated_trial_classes":rows,"materialized_source_operations":emitted,
            "complete_preparations":preparations,"initial_resets":(model.n_data+1)*preparations,
            "flag_readouts":preparations,"logical_qubits":model.n_data+1,
            "primitive_counts_all_trials":dict(counts),"primitive_operations_all_trials":sum(counts.values()),
            "serial_dependency_depth_sum":depth,"exact_actual_evolution_magnitude":rational_record(total_time),
            "maximum_actual_evolution_time":max(row["time"] for row in rows),
            "actual_trial_sources_materialized":True,"simulation_performed":False,
            "physical_estimation_executed":False,"native_synthesis_calls":0,"native_qdk_queries":0,
            "continuous_rotation_count":sum(counts.get(name,0) for name in ("p","ry","rz")),
            "physical_exclusions":["arbitrary-rotation synthesis","reset/encoding/readout physical faults and timing",
                                   "protected classical controller and fitter","factories, routing and idle exposure"]}
