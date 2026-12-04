# SPDX-License-Identifier: MIT
"""Exact conditional clean-input bounds for structured midpoint Dyson.

AUTHORING ONLY until a fresh complete source/runtime binding and independently
reviewed bounded invocation exist.  The derivation uses exact inputs and
factor probabilities without constructing a word table or importing the
source generator.  Sorting/preimage equivalence and invariant-clean helpers
are mathematical prerequisites, not claims established by running this file.

The continuum mesh is kept outside OAA.  An actual WHOLE-access emitted-angle
upper may be attached inside the requested error; the 1/1000 allocation is
never used as supplied evidence.  Synthesis, sampling, physical faults and
floating-reference error remain independent, unproved obligations.
"""
from __future__ import annotations

from fractions import Fraction
from math import comb, factorial

from .source_angles import SourceAngleRefusal, config_record, derive_exact, rational_record

ISOMETRY_TARGET = Fraction(1, 100)
SOURCE_ALLOCATION = Fraction(1, 1000)
MAX_WORKING_BITS = 2048


class BoundRefusal(ValueError):
    """A nonnegative exact bound or sufficient OAA premise is unsupported."""


def _bound(value, name):
    if (type(value) is not Fraction or value < 0 or
            max(abs(value.numerator).bit_length(), value.denominator.bit_length()) > MAX_WORKING_BITS):
        raise BoundRefusal(name + " must be a bounded nonnegative exact Fraction")
    return value


def _record(value):
    return rational_record(_bound(value, "bound record"))


def ideal_bounds(config, target=ISOMETRY_TARGET):
    """Conditional intended angle-unitary allowance, retaining every row.

    Uniform independent times and term labels contribute clean-block weight
    h**k prod|b|/(2*k!) for an unsorted tuple.  Stable sorting of the active prefix
    has k!/prod(m_j!) preimages for each sorted repeated-time word.  Its clean
    block is therefore S_K/2, exactly the repeated-time midpoint polynomial.
    This identity and the clean-work invariant require separate review.

    If R_K(a)<=1, full OAA input-isometry error is <=2R_K(a), including
    leakage.  Same-workspace laboratory segments telescope as unitaries, so
    mesh+2*r*R_K(a) applies from the full zero-selector/zero-work embedding.
    It makes no full-operator approximation claim for dirty helper inputs.
    """
    target = _bound(target, "isometry target")
    if not 0 < target <= 1:
        raise BoundRefusal("isometry target must be in (0,1]")
    try:
        info = derive_exact(config)
    except SourceAngleRefusal as error:
        raise BoundRefusal(str(error)) from error
    cfg = info["config"]
    zero = Fraction()
    if info["shortcut"]:
        ratio = tail = mesh_segment = mesh_whole = oaa_segment = oaa_whole = algorithm = zero
    else:
        a, K = _bound(info["a"], "lambda*tau"), cfg["degree"]
        ratio = _bound(a / (K + 2), "geometric tail ratio")
        if ratio >= 1:
            raise BoundRefusal("geometric tail requires lambda*tau < K+2")
        tail = _bound(a**(K + 1) / factorial(K + 1) / (1 - ratio), "segment Taylor tail")
        if tail > 1:
            raise BoundRefusal("full OAA linear allowance requires segment tail <=1")
        mesh_segment = _bound(info["mu"] * info["tau"]**2 / (4 * cfg["grid"]), "segment midpoint mesh")
        mesh_whole = _bound(cfg["segments"] * mesh_segment, "whole midpoint mesh")
        oaa_segment = _bound(2 * tail, "segment full OAA isometry")
        oaa_whole = _bound(cfg["segments"] * oaa_segment, "whole full OAA isometry")
        algorithm = _bound(mesh_whole + oaa_whole, "whole intended isometry")
    meets = algorithm <= target
    L = len(info["terms"])
    sorted_count = 1 if info["shortcut"] else sum(
        comb(cfg["grid"] + k - 1, k) * L**k for k in range(cfg["degree"] + 1))
    return {
        "schema": "private.structured_dyson.ideal_bounds.v1",
        "status": "conditional_ideal_bound_meets_request" if meets else "ideal_bound_exceeds_request",
        "config": config_record(cfg), "shortcut": info["shortcut"],
        "coefficient_interpretation": "declared exact rational inputs, not binary64-redefined Hamiltonian",
        "output_contract": "zero logical selector and invariant work input; all output rows and leakage retained",
        "lambda_b": _record(info["lambda"]), "commutator_mu_upper": _record(info["mu"]),
        "segment_time_tau": _record(info["tau"]), "midpoint_step_h": _record(info["h"]),
        "lambda_times_tau": _record(info["a"]), "natural_normalization": _record(info["natural_mass"]),
        "access_normalization": _record(Fraction(1) if info["shortcut"] else Fraction(2)),
        "degree_pad_probability_each": None if info["shortcut"] else _record((2 - info["natural_mass"]) / 4),
        "LCU_pad_weight_each": None if info["shortcut"] else _record((2 - info["natural_mass"]) / 2),
        "logical_selector_bits": info["logical_bits"], "trace_bits": info["trace_bits"],
        "helper_bits": info["helper_bits"], "sorted_word_count_formula": sorted_count,
        "word_table_materialized": False, "midpoint_grid_per_segment_upper": _record(mesh_segment),
        "midpoint_grid_whole_upper": _record(mesh_whole), "tail_geometric_ratio": _record(ratio),
        "segment_tail_upper": _record(tail), "segment_OAA_isometry_upper": _record(oaa_segment),
        "whole_OAA_tail_isometry_upper": _record(oaa_whole),
        "algorithm_input_isometry_upper": _record(algorithm), "unit_observable_bias_upper": _record(2 * algorithm),
        "isometry_target": _record(target), "ideal_bound_meets_request": meets,
        "tail_target": "unitary ordered local-midpoint product; continuum mesh added afterward",
        "linear_OAA_tail_domain_verified": True, "normalization_two_applied": info["shortcut"] is None,
        "factorized_unsorted_to_sorted_preimage_identity_review_required": True,
        "preimage_identity_verified_here": False, "invariant_work_zero_review_required": True,
        "invariant_work_zero_verified_here": False, "logical_selector_reflection_on_clean_work": True,
        "same_workspace_segments": True, "all_output_leakage_included": True,
        "postselection_or_renormalization": False, "arbitrary_dirty_helper_operator_accuracy_claimed": False,
        "full_native_source_join_required": True, "gate_realization_verified_here": False,
        "synthesis_verified": False, "synthesis_allowance": None,
        "physical_accuracy_verified": False, "physical_fault_allowance": None,
        "backend_error_verified": False, "sampling_confidence_claimed": False,
        "generic_efficient_or_hybrid_theorem_reproduced": False,
        "execution_authorized_by_report": False,
    }


def accuracy_bounds(config, source_whole_upper=None, target=ISOMETRY_TARGET):
    """Attach a proved actual WHOLE-access Fraction, keeping joins explicit.

    The caller must supply the successful literal-source bridge upper and its
    exact source/circuit/input pins.  Source absence stays None; the policy
    allocation is not evidence.  No synthesized/physical/readout/sampling
    allowance is silently charged to unused margin.
    """
    ideal = ideal_bounds(config, target)
    value = ideal["algorithm_input_isometry_upper"]
    algorithm = Fraction(value["numerator"], value["denominator"])
    supplied = source_whole_upper is not None
    source = _bound(source_whole_upper, "actual whole source upper") if supplied else None
    combined = _bound(algorithm + source, "algorithm plus actual source") if supplied else None
    source_met = supplied and source <= SOURCE_ALLOCATION
    meets = supplied and combined <= target
    return {
        "schema": "private.structured_dyson.algorithm_source_bounds.v1",
        "status": "conditional_on_actual_source_and_semantic_joins" if supplied else "actual_source_upper_missing",
        "config": ideal["config"], "ideal": ideal,
        "source_upper_attached": supplied, "source_whole_upper": _record(source) if supplied else None,
        "source_realization_allocation": _record(SOURCE_ALLOCATION), "source_bound_within_allocation": bool(source_met),
        "combined_input_isometry_upper": _record(combined) if supplied else None,
        "unit_observable_bias_upper": _record(2 * combined) if supplied else None,
        "isometry_target": _record(target), "combined_bound_meets_request": bool(meets),
        "conditional_algorithm_source_budget_met": bool(source_met and meets),
        "actual_source_bridge_and_native_pins_join_required": True,
        "factorized_preimage_and_work_invariant_review_join_required": True,
        "source_error_premise_verified_here": False, "source_bound_provenance_verified_here": False,
        "policy_allocation_substituted_here": False,
        "synthesis_allowance": None, "synthesis_verified": False,
        "physical_fault_allowance": None, "physical_accuracy_verified": False,
        "backend_error_verified": False, "sampling_confidence_claimed": False,
        "accuracy_certified": False, "generic_efficient_or_hybrid_theorem_reproduced": False,
        "execution_authorized_by_report": False,
    }
