# SPDX-License-Identifier: MIT
"""Exact inputs and factor-register metadata for structured midpoint Dyson.

The source generator uses a degree register and independent clock/term slots;
it does not construct a classical table of Dyson words.  This module contains
no circuit materializer, simulator, scientific-library import or numerical
execution entry.  Source, ideal-bound and tiny-array eligibility are separate
contracts, and none of them authorizes an execution or certifies realization.
"""
from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from math import comb, factorial

MAX_DATA = 12
MAX_GRID = 16
MAX_DEGREE = 2
MAX_SEGMENTS = 64
MAX_TERMS = 23
MAX_LOGICAL_SELECTORS = 24
MAX_HELPERS = 24
MAX_SOURCE_WIRES = 64
MAX_NATIVE_PRIMITIVES = 200_000
MAX_INPUT_BITS = 128
MAX_WORKING_BITS = 2048

# These are new, prospective profile ceilings, not inherited run admissions.
MAX_NUMERICAL_DATA = 2
MAX_NUMERICAL_WIRES = 12
MAX_CLEAN_ARRAY_ENTRIES = 16_384
MAX_FULL_OPERATOR_WIRES = 6
MAX_FULL_OPERATOR_ENTRIES = 4096
MAX_FACTOR_LABELS = 32
PROOF_ARITHMETIC_BITS = 256


class SourceRefusal(ValueError):
    """An exact input, factor-register model or shape contract is unsupported."""


def _integer(value, name, low, high):
    if type(value) is not int or not low <= value <= high:
        raise SourceRefusal(f"{name} must be an integer in [{low},{high}]")
    return value


def _rational(value, name):
    if type(value) is int:
        value = Fraction(value)
    elif type(value) is not Fraction:
        raise SourceRefusal(f"{name} must be an exact integer or Fraction")
    if (abs(value) > 8 or max(abs(value.numerator).bit_length(),
                             value.denominator.bit_length()) > MAX_INPUT_BITS):
        raise SourceRefusal(f"{name} exceeds the exact input bound")
    return value


def _working(value):
    if (type(value) is not Fraction or
            max(abs(value.numerator).bit_length(), value.denominator.bit_length())
            > MAX_WORKING_BITS):
        raise SourceRefusal("exact working rational exceeds its bit bound")
    return value


def rational_record(value):
    if type(value) is not Fraction:
        raise SourceRefusal("rational record requires an exact Fraction")
    return {"numerator": value.numerator, "denominator": value.denominator}


@dataclass(frozen=True)
class Config:
    n_data: int = 1
    omega: Fraction = Fraction(2)
    g: Fraction = Fraction(1, 5)
    edge: Fraction = Fraction()
    t: Fraction = Fraction(1, 16)
    segments: int = 1
    grid: int = 2
    degree: int = 2

    def __post_init__(self):
        _integer(self.n_data, "n_data", 1, MAX_DATA)
        _integer(self.segments, "segments", 1, MAX_SEGMENTS)
        _integer(self.grid, "grid", 1, MAX_GRID)
        _integer(self.degree, "degree", 0, MAX_DEGREE)
        if self.grid & (self.grid - 1):
            raise SourceRefusal("grid must be a power of two for H-only clocks")
        for name in ("omega", "g", "edge", "t"):
            object.__setattr__(self, name, _rational(getattr(self, name), name))
        if self.t < 0:
            raise SourceRefusal("total time must be nonnegative")

    @property
    def tau(self):
        return _working(self.t / self.segments)

    @property
    def h(self):
        return _working(self.tau / self.grid)

    def record(self):
        return config_record(self)


def _config(config):
    if type(config) is not Config:
        raise SourceRefusal("source input must be the canonical Config")
    return config


def config_record(config):
    _config(config)
    return {"n_data": config.n_data, "segments": config.segments,
            "grid": config.grid, "degree": config.degree,
            **{name: rational_record(getattr(config, name))
               for name in ("omega", "g", "edge", "t")}}


@dataclass(frozen=True)
class Term:
    coefficient: Fraction
    wires: tuple[int, ...]

    @property
    def positions(self):
        """Alias for independent references that use Pauli support positions."""
        return self.wires

    def record(self):
        return {"coefficient": rational_record(self.coefficient),
                "wires": list(self.wires), "pauli": "X" * len(self.wires)}


def terms(config):
    """Stable finite X/XX term table; no arbitrary Pauli-list access is implied."""
    _config(config)
    result = []
    if config.g:
        result.extend(Term(config.g, (wire,)) for wire in range(config.n_data))
    if config.edge:
        result.extend(Term(config.edge, (wire, wire + 1))
                      for wire in range(config.n_data - 1))
    if len(result) > MAX_TERMS:
        raise SourceRefusal("residual term table exceeds its source cap")
    return tuple(result)


def shortcut(config):
    """An identity or pure-fast branch allocates no selectors or helpers."""
    _config(config)
    if not config.t:
        return "identity"
    if not terms(config):
        return "pure_fast" if config.omega else "identity"
    return None


def lambda_b(config):
    return _working(sum((abs(term.coefficient) for term in terms(config)),
                        Fraction()))


def commutator_mu(config):
    _config(config)
    return _working(2 * abs(config.omega) *
                    (config.n_data * abs(config.g) +
                     2 * (config.n_data - 1) * abs(config.edge)))


def normalization(config):
    """Natural truncated mass s_K; the nonshortcut access is padded to two."""
    _config(config)
    if shortcut(config):
        return Fraction(1)
    a = _working(lambda_b(config) * config.tau)
    return _working(sum((a**k / factorial(k)
                         for k in range(config.degree + 1)), Fraction()))


def degree_bits(config):
    _config(config)
    return 0 if shortcut(config) else (config.degree + 2).bit_length()


def clock_bits(config):
    _config(config)
    return 0 if shortcut(config) else config.grid.bit_length() - 1


def term_bits(config):
    _config(config)
    return 0 if shortcut(config) else (len(terms(config)) - 1).bit_length()


def degree_labels(config):
    """Physical degrees followed by distinct plus/minus identity pad labels."""
    _config(config)
    if shortcut(config):
        return ({"label": 0, "role": "shortcut", "degree": None,
                 "phase_quarters": 0},)
    result = [{"label": k, "role": "physical_degree", "degree": k,
               "phase_quarters": (-k) % 4}
              for k in range(config.degree + 1)]
    result.extend((
        {"label": config.degree + 1, "role": "padding_plus", "degree": None,
         "phase_quarters": 0},
        {"label": config.degree + 2, "role": "padding_minus", "degree": None,
         "phase_quarters": 2}))
    result.extend({"label": label, "role": "unused", "degree": None,
                   "phase_quarters": 0}
                  for label in range(config.degree + 3, 1 << degree_bits(config)))
    return tuple(result)


def degree_probabilities(config):
    """a^k/(2 k!) and (2-s_K)/4 pads, including zero unused degree labels."""
    _config(config)
    if shortcut(config):
        return (Fraction(1),)
    a = _working(lambda_b(config) * config.tau)
    mass = normalization(config)
    if not 1 <= mass <= 2:
        raise SourceRefusal("normalization-two padding requires 1<=s_K<=2")
    values = [_working(a**k / (2 * factorial(k)))
              for k in range(config.degree + 1)]
    pad = _working((Fraction(2) - mass) / 4)
    values.extend((pad, pad))
    values.extend(Fraction() for _ in range((1 << degree_bits(config)) - len(values)))
    if any(value < 0 for value in values) or sum(values, Fraction()) != 1:
        raise SourceRefusal("degree factor probability mismatch")
    return tuple(values)


def term_probabilities(config):
    """One unconditional per-slot term distribution |b_l|/lambda."""
    _config(config)
    if shortcut(config):
        return (Fraction(1),)
    residual = terms(config)
    norm = lambda_b(config)
    values = [_working(abs(term.coefficient) / norm) for term in residual]
    values.extend(Fraction() for _ in range((1 << term_bits(config)) - len(values)))
    if any(value < 0 for value in values) or sum(values, Fraction()) != 1:
        raise SourceRefusal("term factor probability mismatch")
    return tuple(values)


def clock_probabilities(config):
    """One independent uniform clock factor; source loading uses H gates."""
    _config(config)
    if shortcut(config):
        return (Fraction(1),)
    return (Fraction(1, config.grid),) * config.grid


def active_degrees(config, slot):
    """Exact membership is essential: neither pad nor spare code is active."""
    _config(config)
    _integer(slot, "slot", 0, config.degree - 1)
    return tuple(range(slot + 1, config.degree + 1))


def comparator_schedule(config):
    """Stable adjacent bubble schedule; each visit gets one retained trace bit.

    A pair (left,right) is enabled only for physical degrees k>=right+1.
    The strict clock comparison leaves equal timestamps in their input order.
    Grid-one clocks need no sort, including the repeated-time collision case.
    """
    _config(config)
    if shortcut(config) or not clock_bits(config):
        return ()
    return tuple((left, left + 1)
                 for end in range(config.degree - 1, 0, -1)
                 for left in range(end))


def midpoint(config, index):
    _config(config)
    _integer(index, "midpoint index", 0, config.grid - 1)
    return _working(config.tau * Fraction(2 * index + 1, 2 * config.grid))


def _dimensions(config):
    _config(config)
    if shortcut(config):
        return {"degree_bits": 0, "clock_bits": 0, "term_bits": 0,
                "logical_selector_bits": 0, "trace_bits": 0, "helper_bits": 0}
    d, q, ell = degree_bits(config), clock_bits(config), term_bits(config)
    logical = d + config.degree * (q + ell)
    trace = len(comparator_schedule(config))
    # Exact q=1 GT uses one comparison flag and no equality/prefix scratch.
    # q>=2 needs active+comparison flags, q equality bits, q-1 prefix bits,
    # and one MCX scratch.  Visits reuse this pool; traces are separate.
    comparator_pool = 2 * q + 2 if trace and q >= 2 else 2
    # Reflection is H(last) MCX(m-1 controls) H(last): m-3 clean work.
    # Degree and term predicates exclude the external control; that control
    # must remain on the final data/phase/rotation operation.
    helpers = max(2, logical - 3, d - 1, ell + 1, comparator_pool)
    return {"degree_bits": d, "clock_bits": q, "term_bits": ell,
            "logical_selector_bits": logical, "trace_bits": trace,
            "helper_bits": helpers}


def admit(config):
    """Exact model/source-shape admission; native count and jobs stay separate."""
    _config(config)
    dims = _dimensions(config)
    mass = normalization(config)
    if not shortcut(config) and not 1 <= mass <= 2:
        raise SourceRefusal("normalization-two padding requires 1<=s_K<=2")
    if (dims["logical_selector_bits"] > MAX_LOGICAL_SELECTORS or
            dims["helper_bits"] > MAX_HELPERS or
            config.n_data + dims["logical_selector_bits"] + dims["trace_bits"] +
            dims["helper_bits"] + 1 > MAX_SOURCE_WIRES):
        raise SourceRefusal("structured source wire admission exceeded")
    if (1 << dims["degree_bits"] > MAX_FACTOR_LABELS or
            1 << dims["term_bits"] > MAX_FACTOR_LABELS):
        raise SourceRefusal("factor loader label admission exceeded")
    return {**dims, "natural_normalization": mass,
            "access_normalization": Fraction(1) if shortcut(config) else Fraction(2),
            "shortcut": shortcut(config), "model_admission_passed": True,
            "native_primitive_count_checked": False,
            "native_primitive_cap": MAX_NATIVE_PRIMITIVES,
            "execution_authorized": False}


@dataclass(frozen=True)
class Layout:
    data: tuple[int, ...]
    degree: tuple[int, ...]
    clocks: tuple[tuple[int, ...], ...]
    term_registers: tuple[tuple[int, ...], ...]
    selectors: tuple[int, ...]
    traces: tuple[int, ...]
    helpers: tuple[int, ...]
    control: int | None
    n_qubits: int

    @property
    def invariant_work(self):
        return self.traces + self.helpers

    @property
    def logical_selectors(self):
        return self.selectors

    @property
    def data_wires(self):
        return self.data

    @property
    def degree_wires(self):
        return self.degree

    @property
    def clock_registers(self):
        return self.clocks

    @property
    def trace_wires(self):
        return self.traces

    @property
    def helper_wires(self):
        return self.helpers

    @property
    def control_wire(self):
        return self.control

    @property
    def active_flag(self):
        return self.helpers[0] if self.helpers else None

    @property
    def comparison_flag(self):
        return self.helpers[1] if self.helpers else None

    @property
    def phase_flag(self):
        return self.comparison_flag

    def record(self):
        return {"data": list(self.data), "degree": list(self.degree),
                "clock_registers": [list(group) for group in self.clocks],
                "term_registers": [list(group) for group in self.term_registers],
                "logical_selectors": list(self.selectors),
                "trace_wires": list(self.traces), "helper_wires": list(self.helpers),
                "invariant_work": list(self.invariant_work), "control": self.control,
                "n_qubits": self.n_qubits,
                "index_order": "data low; degree; slot clocks; slot terms; traces; helpers; outer control highest",
                "register_bit_order": "low-to-high bit within each register",
                "zero_logical_and_work_input_required": True,
                "logical_zero_required_only_at_overall_initial_input": True,
                "logical_reset_between_segments_required": False,
                "work_zero_between_access_calls_required": True,
                "arbitrary_dirty_helper_accuracy_claimed": False}


def layout(config, *, controlled=False):
    dims = admit(config)
    if type(controlled) is not bool:
        raise SourceRefusal("controlled flag must be boolean")
    cursor = config.n_data

    def take(width):
        nonlocal cursor
        group = tuple(range(cursor, cursor + width))
        cursor += width
        return group

    data = tuple(range(config.n_data))
    degree = take(dims["degree_bits"])
    slots = 0 if dims["shortcut"] else config.degree
    clocks = tuple(take(dims["clock_bits"]) for _ in range(slots))
    term_registers = tuple(take(dims["term_bits"]) for _ in range(slots))
    selectors = degree + tuple(wire for group in clocks for wire in group) + \
        tuple(wire for group in term_registers for wire in group)
    traces = take(dims["trace_bits"])
    helpers = take(dims["helper_bits"])
    control = cursor if controlled else None
    cursor += int(controlled)
    all_wires = data + selectors + traces + helpers + (() if control is None else (control,))
    if all_wires != tuple(range(cursor)) or len(set(all_wires)) != cursor:
        raise SourceRefusal("structured register roles are not a disjoint complete wire map")
    return Layout(data, degree, clocks, term_registers, selectors, traces,
                  helpers, control, cursor)


def numerical_shape(config, *, controlled=False, full_operator=False):
    """Prospective shape eligibility only; no array is constructed here."""
    _config(config)
    if type(full_operator) is not bool:
        raise SourceRefusal("full_operator flag must be boolean")
    wires = layout(config, controlled=controlled).n_qubits
    rows = 1 << wires
    columns = rows if full_operator else 1 << (config.n_data + int(controlled))
    entry_cap = MAX_FULL_OPERATOR_ENTRIES if full_operator else MAX_CLEAN_ARRAY_ENTRIES
    wire_cap = MAX_FULL_OPERATOR_WIRES if full_operator else MAX_NUMERICAL_WIRES
    eligible = (config.n_data <= MAX_NUMERICAL_DATA and wires <= wire_cap and
                rows * columns <= entry_cap)
    return {"rows": rows, "columns": columns, "entries": rows * columns,
            "entry_cap": entry_cap, "wire_cap": wire_cap,
            "data_cap": MAX_NUMERICAL_DATA, "full_operator": full_operator,
            "shape_eligible": eligible, "execution_authorized": False,
            "exact_current_source_runtime_and_profile_review_required": True,
            "phase_alignment_or_postselection": False,
            "all_output_rows_retained": True}


def clean_input_columns(config, *, controlled=False):
    shape = numerical_shape(config, controlled=controlled)
    if not shape["shape_eligible"]:
        raise SourceRefusal("clean input columns exceed the prospective tiny-array shape")
    placed = layout(config, controlled=controlled)
    return tuple(data + (0 if placed.control is None or not control else 1 << placed.control)
                 for control in range(1 + int(controlled))
                 for data in range(1 << config.n_data))


def sorted_word_count(config):
    """Comparison count formula only; no sorted word table is materialized."""
    _config(config)
    if shortcut(config):
        return 1
    size = len(terms(config))
    return sum(comb(config.grid + k - 1, k) * size**k
               for k in range(config.degree + 1))


def unordered_tuple_count(config):
    """Occupied time/term tuples by degree; inactive slot factors sum to one."""
    _config(config)
    if shortcut(config):
        return 1
    size = config.grid * len(terms(config))
    return sum(size**k for k in range(config.degree + 1))


def ideal_bound(config, target=Fraction(1, 100)):
    """Conditional exact-model allowance; no source-angle/physical certificate."""
    admitted = admit(config)
    target = _rational(target, "target")
    if not 0 < target < 1:
        raise SourceRefusal("isometry target must lie strictly between zero and one")
    a = _working(lambda_b(config) * config.tau)
    ratio = _working(a / (config.degree + 2))
    mesh = Fraction() if admitted["shortcut"] else _working(
        commutator_mu(config) * config.t**2 / (4 * config.grid * config.segments))
    tail = Fraction() if admitted["shortcut"] else None
    if not admitted["shortcut"] and ratio < 1:
        tail = _working(a**(config.degree + 1) /
                        (factorial(config.degree + 1) * (1 - ratio)))
    applicable = tail is not None and tail <= 1
    whole_tail = _working(2 * config.segments * tail) if applicable else None
    total = _working(mesh + whole_tail) if applicable else None
    return {"schema": "private.structured_dyson.ideal_bound.v1",
            "config": config_record(config), "isometry_target": rational_record(target),
            "lambda_b": rational_record(lambda_b(config)),
            "commutator_mu_upper": rational_record(commutator_mu(config)),
            "lambda_times_tau": rational_record(a),
            "tail_geometric_ratio": rational_record(ratio),
            "tail_bound_applicable": applicable,
            "segment_tail_upper": None if tail is None else rational_record(tail),
            "midpoint_grid_whole_upper": rational_record(mesh),
            "whole_OAA_tail_isometry_upper": None if whole_tail is None else rational_record(whole_tail),
            "algorithm_input_isometry_upper": None if total is None else rational_record(total),
            "ideal_bound_meets_request": total is not None and total <= target,
            "status": "conditional_ideal_bound" if applicable else "tail_domain_or_OAA_regime_refused",
            "same_polynomial_requires_stable_prefix_sort_and_exact_clean_work_return": True,
            "reflection_predicate": "zero logical selector; invariant-clean work subspace",
            "zero_logical_and_work_input_required": True,
            "logical_zero_required_only_at_overall_initial_input": True,
            "logical_reset_between_segments_required": False,
            "arbitrary_data_and_reference_allowed": True,
            "all_output_leakage_included": True,
            "dirty_helper_full_operator_bound_claimed": False,
            "source_error_upper_attached": False, "source_angle_bridge_verified": False,
            "floating_backend_error_verified": False, "synthesis_verified": False,
            "physical_accuracy_verified": False, "accuracy_certified": False,
            "general_low_space_distinct_index_dyson_completed": False}


def inventory(config):
    """Factor-register contract and prospective limits, never a Dyson word list."""
    admitted = admit(config)
    return {"schema": "private.structured_dyson.factor_inventory.v1",
            "config": config_record(config), "tau": rational_record(config.tau),
            "h": rational_record(config.h), "terms": [term.record() for term in terms(config)],
            "degree_labels": list(degree_labels(config)),
            "degree_probabilities": [rational_record(value) for value in degree_probabilities(config)],
            "term_probabilities": [rational_record(value) for value in term_probabilities(config)],
            "clock_factor": {"grid": config.grid, "allocated_bits": admitted["clock_bits"],
                             "loading": "H on each allocated clock bit",
                             "probability_each": rational_record(Fraction(1, config.grid)),
                             "used": not bool(admitted["shortcut"]) and config.degree > 0},
            "unconditional_time_and_term_slots": 0 if admitted["shortcut"] else config.degree,
            "unused_term_label_action": "identity Pauli factor; physical degree phase remains",
            "unused_degree_label_action": "identity complete SELECT",
            "normalization_two_padding": not bool(admitted["shortcut"]),
            "natural_normalization": rational_record(admitted["natural_normalization"]),
            "access_normalization": rational_record(admitted["access_normalization"]),
            "shortcut": admitted["shortcut"],
            "comparator_schedule": [{"left": left, "right": right,
                                     "active_physical_degrees": list(range(right + 1, config.degree + 1))}
                                    for left, right in comparator_schedule(config)],
            "sort_comparison": "strict unsigned greater-than; equal clocks remain stable",
            "sort_records_uncomputed_after_selected_data_operations": True,
            "sorted_word_count_comparison_only": sorted_word_count(config),
            "unordered_tuple_count_comparison_only": unordered_tuple_count(config),
            "word_table_materialized": False,
            "preimage_contract": "k!/product_j m_j! unsorted clock preimages for each fixed sorted word",
            "inactive_and_padding_slot_factors_sum_to_one": True,
            "standalone_layout": layout(config).record(),
            "controlled_layout": layout(config, controlled=True).record(),
            "logical_only_reflection_requires_invariant_clean_work": True,
            "native_primitive_count_checked": False,
            "limits": {"source_data": MAX_DATA, "grid": MAX_GRID, "degree": MAX_DEGREE,
                       "segments": MAX_SEGMENTS, "terms": MAX_TERMS,
                       "logical_selectors": MAX_LOGICAL_SELECTORS,
                       "helpers": MAX_HELPERS, "total_source_wires": MAX_SOURCE_WIRES,
                       "native_primitives_per_access": MAX_NATIVE_PRIMITIVES,
                       "factor_labels": MAX_FACTOR_LABELS,
                       "prospective_proof_arithmetic_bits": PROOF_ARITHMETIC_BITS,
                       "numerical_data": MAX_NUMERICAL_DATA,
                       "numerical_wires": MAX_NUMERICAL_WIRES,
                       "clean_array_entries": MAX_CLEAN_ARRAY_ENTRIES,
                       "full_operator_wires": MAX_FULL_OPERATOR_WIRES,
                       "full_operator_entries": MAX_FULL_OPERATOR_ENTRIES},
            "same_workspace_segments": True, "postselection": False,
            "logical_zero_required_only_at_overall_initial_input": True,
            "logical_reset_between_segments_required": False,
            "general_low_space_distinct_index_dyson_completed": False,
            "source_validation_performed": False, "source_angle_bridge_verified": False,
            "synthesis_verified": False, "physical_resources_computed": False,
            "execution_authorized": False,
            "spent_or_held_earlier_admissions_may_be_transferred": False}


def primary_configs():
    """Fixed new-source proposals; not executed examples or admissions."""
    return {"one-k1-m2": Config(degree=1, t=Fraction(1, 8), segments=2),
            "one-sort-k2-m2": Config(),
            "one-collision-k2-m1": Config(grid=1),
            "small-full-k1-m1": Config(grid=1, degree=1),
            "two-edge-k1-m1": Config(n_data=2, omega=Fraction(2),
                                      g=Fraction(1, 10), edge=Fraction(1, 20),
                                      t=Fraction(1, 16), segments=1,
                                      grid=1, degree=1)}


def source_scaling_named_configs():
    """Finite generation-only axes: slot clocks and term/system sizes.

    The clock axis varies M at n=1,K=2.  The system axis varies n and K at
    M=2.  All rows hold omega=2,g=1/5,edge=0,T=1/16,r=1.  These are source
    proposals only; numerical arrays are not requested by these profiles.
    """
    rows = {f"n{n}-k1-m2": Config(n_data=n, degree=1)
            for n in (2, 4, 8, 12)}
    rows.update({f"clock-n1-k2-m{grid}": Config(grid=grid)
                 for grid in (1, 2, 4, 8, 16)})
    rows.update({f"n{n}-k2-m2": Config(n_data=n, degree=2)
                 for n in (2, 4, 8, 12)})
    return rows


def source_scaling_configs():
    """Source generation only; these rows receive no larger numerical claim."""
    return tuple(source_scaling_named_configs().values())
