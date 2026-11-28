"""Independent bounded CDF algebra, sampler, circuit and controller checks."""
from copy import deepcopy
from dataclasses import replace
from decimal import Decimal
from fractions import Fraction as F
import json
import math
import sys
from types import SimpleNamespace

import numpy as np
import pytest
from qiskit.quantum_info import DensityMatrix, Operator, Statevector
from scipy.integrate import quad
from scipy.linalg import expm
from scipy.special import eval_chebyt

from openquantum import spectral_cdf as c


@pytest.fixture(scope="module")
def algebra():
    cfg = c.CDFConfig(); kernel = c.choose_filter_degree(cfg)
    return cfg, kernel, c.represent_coefficients(kernel)


@pytest.fixture(scope="module")
def demo():
    return c.simulate_cdf(seed=17)


@pytest.mark.parametrize("degree", [1,2,3,4])
@pytest.mark.parametrize("a", [F(1,576), F(1,144), F(1,36)])
def test_direct_chebyshev_coefficient_expansion(degree, a):
    # Independently expanded T1,T2,T3,T4 of a+b*cos(x).
    b = 1+a
    expected = {
        1: [a,b/2],
        2: [2*a+3*a*a,2*a*b,b*b/2],
        3: [3*a+12*a*a+10*a**3,F(3,2)*a*b*(5*a+2),3*a*b*b,b**3/2],
        4: [4*a+30*a*a+60*a**3+35*a**4,4*a*b*(7*a*a+6*a+1),
            2*a*b*b*(7*a+2),4*a*b**3,b**4/2],
    }[degree]
    p = c.laurent_polynomial(a,degree)
    actual = [F(p["scaled_coefficients"][degree+j],p["power_h"]) for j in range(degree+1)]
    assert actual == expected
    assert p["scaled_coefficients"] == tuple(reversed(p["scaled_coefficients"]))
    assert sum(F(v,p["power_h"])*(-1)**abs(j) for j,v in zip(range(-degree,degree+1),p["scaled_coefficients"])) == (-1)**degree


def test_exact_normalizer_and_first_degree(algebra):
    cfg,kernel,co = algebra
    assert kernel.degree == 122
    assert kernel.q0 >= 2/cfg.epsilon_A
    previous = c.laurent_polynomial(kernel.a,kernel.degree-1)
    assert F(previous["scaled_coefficients"][kernel.degree-1],previous["power_h"]) < 2/cfg.epsilon_A
    assert kernel.arithmetic["polynomial_reconstruction_checked"]
    assert kernel.arithmetic["arithmetic_actions"] < c.DEFAULT_CAPS.arithmetic_actions
    assert co.c0 == F(65,131)
    assert 0 in co.modes and all(j == 0 or j % 2 for j in co.modes)
    assert all(co.signed_r(-j) == -co.signed_r(j) for j in co.modes if j > 0)
    assert co.norm == co.c0+sum(abs(r)/co.pi_hat for _,r in co.r)
    for j,w in co.masses:
        magnitude = co.c0 if j == 0 else abs(co.signed_r(j))/co.pi_hat
        assert F(w,co.total_mass) == magnitude/co.norm


def test_forged_constant_filter_is_rejected():
    # This formerly passed structure/q0 but is not T1 of the stated input.
    with pytest.raises(ValueError,match="Chebyshev"):
        c.CDFKernel(1,F(1,8),F(1,64),F(1,576),1152,1152,(0,147456,0),{})


@pytest.mark.parametrize("bits", [1,8,64,128])
def test_pi_enclosure_against_independent_decimal(bits):
    p = c.pi_enclosure(bits)
    independent = F(Decimal("3.141592653589793238462643383279502884197169399375105820974"))
    assert p["lower"] < independent < p["upper"]
    assert p["upper"]-p["lower"] <= F(1,1 << bits)
    assert p["alternating_remainders_used"]


def test_normalization_against_independent_quadrature(algebra):
    _,k,_ = algebra
    def Q(x):
        return float(eval_chebyt(k.degree,float(k.a)+(1+float(k.a))*math.cos(x)))
    integral = quad(Q,-math.pi,math.pi,points=[0],epsabs=1e-7,epsrel=1e-10,limit=400)[0]
    assert integral == pytest.approx(2*math.pi*float(k.q0),rel=2e-10)


@pytest.mark.parametrize("x", [-1,-.3,.3,1])
def test_main_affine_filter_matches_independent_step_convolution(algebra,x):
    _,k,co = algebra
    N = 2*math.pi*float(k.q0)
    def Q(t):
        return float(eval_chebyt(k.degree,float(k.a)+(1+float(k.a))*math.cos(t)))/N
    raw = quad(Q,x-math.pi,x,epsabs=1e-10,limit=400)[0]
    expected = (raw+float(k.epsilon_A)/2)/(1+1.5*float(k.epsilon_A))
    Fourier = sum(v*np.exp(1j*j*x) for j,v in co.complex_coefficients().items())
    assert Fourier.imag == pytest.approx(0,abs=1e-13)
    assert Fourier.real == pytest.approx(expected,abs=5e-10)


@pytest.mark.parametrize("change", ["bias_zero","bias_negative","mass","pi","cdf"])
def test_forged_represented_coefficients_rejected(algebra,change):
    _,_,co = algebra
    kwargs = {"bias_zero":{"coefficient_bias_bound":F(0)},
              "bias_negative":{"coefficient_bias_bound":F(-1)},
              "mass":{"masses":tuple((j,w+1) for j,w in co.masses)},
              "pi":{"pi_lower":F(31,10),"pi_upper":F(31000001,10000000),"pi_hat":F(62000001,20000000)},
              "cdf":{"cdf_ends":tuple(x+1 for x in co.cdf_ends)}}[change]
    with pytest.raises(ValueError):
        replace(co,**kwargs)


def synthetic(masses):
    return SimpleNamespace(masses=tuple(masses),total_mass=sum(w for _,w in masses))


def scripted(words,expected_bits):
    words = list(words); calls = []
    def source(bits):
        calls.append(bits); assert words
        return words.pop(0)
    return source,calls,words


@pytest.mark.parametrize("prefix,mode", [(2**62-1,-1),(2**62,0),(3*2**62,1),(2**64-1,1)])
def test_exact_half_open_dyadic_boundaries(prefix,mode):
    law = synthetic([(-1,1),(0,2),(1,1)])
    bits,calls,_ = scripted([prefix],[64]); result = c.dyadic_mode_sample(law,bits)
    assert result["mode"] == mode and result["used_bits"] == 64 and calls == [64]
    assert result["redraws"] == 0 and result["comparison_count"] > 0


@pytest.mark.parametrize("second,mode,status", [(0,-1,"sampled"),(2**64-1,0,"sampled"),((2**64-1)//3,None,"sampler_inconclusive")])
def test_same_prefix_refinement_and_abort(second,mode,status):
    first = (2**64-1)//3
    bits,calls,_ = scripted([first,second],[64,64])
    result = c.dyadic_mode_sample(synthetic([(-1,1),(0,1),(1,1)]),bits)
    assert calls == [64,64] and result["status"] == status and result["mode"] == mode
    assert int(result["prefix_hex"],16) == (first << 64)|second
    assert result["comparison_count"] > 3 and result["redraws"] == 0


def test_exhaustive_capped_sampler_coupling_not_conditioned_iid():
    law = synthetic([(-1,1),(0,1),(1,1)]); counts = {-1:0,0:0,1:0}; aborted = []
    for value in range(16):
        result = c.dyadic_mode_sample(law,lambda bits,v=value:v,max_bits=4)
        if result["mode"] is None:
            aborted.append(value)
        else:
            counts[result["mode"]] += 1
    assert aborted == [5,10] and list(counts.values()) == [5,4,5]
    assert F(len(aborted),16) == F(2,16)
    assert F(counts[0],14) != F(1,3)


def test_every_actual_coefficient_cdf_bin_selects_its_mode(algebra):
    _,_,co = algebra; lower = 0; N = 1 << 64
    for (j,mass),upper in zip(co.masses,co.cdf_ends):
        prefix = ((lower+upper)*N)//(2*co.total_mass)
        assert lower*N <= prefix*co.total_mass
        assert (prefix+1)*co.total_mass <= upper*N
        result = c.dyadic_mode_sample(co,lambda bits,p=prefix:p)
        assert result["mode"] == j and result["used_bits"] == 64
        lower = upper


@pytest.mark.parametrize("total", [3.0,True,F(3)])
def test_noninteger_sampler_total_rejected(total):
    law = synthetic([(-1,1),(0,1),(1,1)]); law.total_mass = total
    with pytest.raises(ValueError):
        c.dyadic_mode_sample(law,lambda bits:0)


def test_big_hex_serialization_without_global_guard_change():
    guard = sys.get_int_max_str_digits(); value = F((1 << 32767)+1,(1 << 32766)+3)
    record = c.rational_record(value); encoded = json.dumps(record,allow_nan=False)
    assert len(record["numerator_hex"]) > 4300
    assert c.rational_from_record(json.loads(encoded)) == value
    assert sys.get_int_max_str_digits() == guard
    with pytest.raises(ValueError):
        c.rational_from_record(dict(record,numerator_hex="0X1"))


@pytest.mark.parametrize("kind", ["normalization","arithmetic","source","sampler","overlap"])
def test_honest_refusal_not_downsizing(algebra,kind):
    cfg,_,co = algebra
    if kind == "normalization":
        with pytest.raises(c.CDFRefusal) as error:
            c.choose_filter_degree(cfg,caps=c.CDFCaps(degree=4))
        assert error.value.status == "normalization_not_sufficient"
        assert error.value.details["arithmetic_actions"] > 0
    elif kind == "arithmetic":
        with pytest.raises(c.CDFRefusal):
            c.choose_filter_degree(cfg,caps=c.CDFCaps(arithmetic_actions=1))
    elif kind == "source":
        with pytest.raises(c.CDFRefusal):
            c.plan_workload(c.CDFModel(),co,cfg,caps=c.CDFCaps(schedule_primitives=1))
    elif kind == "sampler":
        with pytest.raises(c.CDFRefusal):
            c.plan_workload(c.CDFModel(),co,replace(cfg,profile="full_tree_conditional"),caps=c.CDFCaps(cell_bits=1))
    else:
        with pytest.raises(c.CDFRefusal):
            c.plan_workload(c.CDFModel(n_data=32,z=2**-16,x=16),co,cfg)


def test_full_tree_exact_counts_and_unproved_premises(algebra):
    cfg,_,co = algebra; cfg = replace(cfg,profile="full_tree_conditional")
    plan = c.plan_workload(c.CDFModel(),co,cfg)
    assert plan["search_steps_bound"] == 5 and plan["confidence_allocation"]["uniform_tree_size"] == 31
    assert plan["batches"] == 73
    assert plan["batch_samples"] == math.ceil(512*co.norm**2/cfg.eta**2)
    assert plan["batch_samples"] > cfg.batch_samples
    assert not plan["counts_reduced_to_fit_caps"] and not plan["uniform_numeric_premises_formally_proved"]
    assert not plan["confidence_allocation"]["guaranteed_return_or_hardware_confidence"]
    with pytest.raises(c.CDFRefusal) as error:
        c.plan_workload(c.CDFModel(),co,cfg,caps=c.CDFCaps(batch_samples=128))
    assert error.value.details["planning_arithmetic"]["arithmetic_actions"] > 0


def test_completed_full_tree_uses_its_full_prescribed_schedule():
    # A lighter DECLARED instance; counts are still derived, never clamped.
    cfg = c.CDFConfig(delta=F(1,2),eta=F(39,40),failure_target=F(1,2),profile="full_tree_conditional")
    result = c.simulate_cdf(config=cfg,seed=17)
    plan = result["plan"]; dataset = result["dataset"]
    assert result["status"] == "conditional_premises_pending"
    assert len(dataset["modes"]) == plan["data_pairs"] == plan["batch_samples"]*plan["batches"]
    assert plan["batch_samples"] > cfg.batch_samples and not plan["counts_reduced_to_fit_caps"]
    assert result["resources"]["complete_preparations"] == 2*plan["data_pairs"]
    assert result["resources"]["flag_readouts"] == 2*plan["data_pairs"]
    assert result["recovery"]["queries"]
    assert not result["uniform_numeric_premises_proved"] and not result["hardware_confidence_claimed"]
    assert not result["source_theorem_transferred"] and not result["formalization_reproduced"]


@pytest.mark.parametrize("target", ["plan","materialize","representation"])
def test_reused_filter_degree_cannot_bypass_tighter_cap(algebra,target):
    cfg,kernel,co = algebra; caps = c.CDFCaps(degree=4)
    with pytest.raises(c.CDFRefusal,match="degree"):
        if target == "plan":
            c.plan_workload(c.CDFModel(),co,cfg,caps=caps)
        elif target == "materialize":
            c.materialize_trial_classes(c.CDFModel(),co,caps=caps)
        else:
            c.represent_coefficients(kernel,caps=caps)


def test_representation_validation_uses_its_effective_caps(algebra):
    _,kernel,_ = algebra
    with pytest.raises(c.CDFRefusal,match="coefficient_validation") as error:
        c.represent_coefficients(kernel,caps=c.CDFCaps(arithmetic_actions=900))
    assert error.value.details["construction"]["arithmetic_actions"] > 0
    assert error.value.details["validation"]["arithmetic_actions"] > 0


@pytest.mark.parametrize("bits", [64,2048])
def test_reused_coefficients_and_norm_square_respect_integer_bit_cap(algebra,bits):
    cfg,_,co = algebra
    with pytest.raises(c.CDFRefusal):
        c.plan_workload(c.CDFModel(),co,replace(cfg,profile="full_tree_conditional"),caps=c.CDFCaps(integer_bits=bits))


@pytest.mark.parametrize("mutation", ["actual_bits","declared_abort","declared_proxy"])
def test_sampler_plan_binding_rejects_before_rng(algebra,monkeypatch,mutation):
    cfg,_,co = algebra; plan = c.plan_workload(c.CDFModel(),co,cfg); caps = c.DEFAULT_CAPS
    table = {(j,q):.5 for j in co.modes for q in ("X","Y")}
    if mutation == "actual_bits":
        caps = c.CDFCaps(cell_bits=64)
    elif mutation == "declared_abort":
        plan["sampler_abort_upper_ideal_uniform"] = c.rational_record(0)
    else:
        plan["sampler_bit_work_proxy_upper"] = 0
    def forbidden(*args,**kwargs):
        raise AssertionError("RNG must not start on a mismatched sampler contract")
    monkeypatch.setattr(c.np.random,"SeedSequence",forbidden)
    with pytest.raises(c.CDFRefusal,match="sampler_execution_contract"):
        c.draw_cached_ideal_law_dataset(co,plan,table,caps=caps)


def test_dense_class_preflight_preserves_arithmetic_without_source_work(monkeypatch):
    def forbidden(*args,**kwargs):
        raise AssertionError("Source materialization must not start before dense preflight")
    monkeypatch.setattr(c,"materialize_trial_classes",forbidden)
    with pytest.raises(c.CDFRefusal,match="dense_class") as error:
        c.simulate_cdf(caps=c.CDFCaps(dense_classes=1))
    assert error.value.details["source_programs_spent"] == 0
    assert error.value.details["pipeline_spent"]["kernel_arithmetic"]["arithmetic_actions"] > 0
    assert error.value.details["pipeline_spent"]["coefficient_arithmetic"]["arithmetic_actions"] > 0
    assert "planning_arithmetic" in error.value.details["pipeline_spent"]


@pytest.mark.parametrize("seed", [True,-1,2**63])
def test_invalid_seed_is_admitted_before_any_arithmetic(monkeypatch,seed):
    def forbidden(*args,**kwargs):
        raise AssertionError("Kernel arithmetic must not start on invalid seed")
    monkeypatch.setattr(c,"choose_filter_degree",forbidden)
    with pytest.raises(ValueError,match="seed"):
        c.simulate_cdf(seed=seed)


def test_source_capture_failure_keeps_materialized_prefix(algebra):
    _,_,co = algebra
    def fail(*args):
        raise RuntimeError("fixture capture failure")
    with pytest.raises(c.CDFRefusal,match="source_capture") as error:
        c.materialize_trial_classes(c.CDFModel(),co,capture=fail)
    assert error.value.details["source_programs_spent"] == 1
    assert error.value.details["source_primitives_spent"] > 0


def test_invalid_mode_is_rejected_before_any_batch_numerical_work(algebra,monkeypatch):
    cfg,_,co = algebra
    ds = {"status":"complete","profile":cfg.profile,"batch_samples":cfg.batch_samples,"batches":cfg.batches,
          "modes":[0]*1152,"X":[1]*1152,"Y":[1]*1152}
    ds["modes"][128] = 2
    def forbidden(*args):
        raise AssertionError("No batch mean may be evaluated on invalid support")
    monkeypatch.setattr(c.math,"fsum",forbidden)
    with pytest.raises(c.CDFRefusal,match="support"):
        c.evaluate_real_batches(co,ds,0)
    with pytest.raises(c.CDFRefusal,match="support"):
        c.invert_blurred_cdf(co,ds,cfg)


@pytest.mark.parametrize("n", [1,2,3])
@pytest.mark.parametrize("j", [-7,-1,0,1,7])
def test_real_circuits_against_independent_matrix_and_dirty_resets(n,j):
    model = c.CDFModel(n_data=n); time = float(j*model.tau); dim = 1 << n
    # Independent bit-flip Hamiltonian; no supplied eigenphase constructs access.
    H = np.zeros((dim,dim),complex)
    for word in range(dim):
        H[word,word] += model.bias
        for bit in range(n):
            H[word,word] += model.z*(1 if not word & (1 << bit) else -1)
            H[word ^ (1 << bit),word] += model.x
    U = expm(-1j*time*H); reference = np.zeros((2*dim,2*dim),complex)
    even,odd = np.arange(0,2*dim,2),np.arange(1,2*dim,2)
    reference[np.ix_(even,even)] = np.eye(dim); reference[np.ix_(odd,odd)] = U
    actual = Operator(c.qcels.controlled_evolution(model.access_model(),time)).data
    assert np.linalg.norm(actual-reference,2) < 2e-12
    correlation = U[-1,-1]
    assert correlation == pytest.approx(c.independent_correlation(model,time),abs=2e-12)
    for q in ["X","Y"]:
        trial = c.build_trial(model,j,q)
        assert trial.count_ops()["reset"] == n+1 and trial.count_ops()["x"] == n
        dirty = DensityMatrix.from_label("+"*(n+1)).evolve(trial.remove_final_measurements(inplace=False))
        desired = (1+(correlation.real if q == "X" else correlation.imag))/2
        assert dirty.probabilities([0])[0] == pytest.approx(desired,abs=2e-12)
    if j == 0:
        assert c.validate_trial(model,j)["quadratures"]["Y"]["probability_zero"] == pytest.approx(.5,abs=1e-12)


def test_shifted_scalar_and_requested_applied_records(algebra):
    cfg,_,co = algebra; model = c.CDFModel(bias=1.0,energy_center=2**-54)
    assert c.rational_from_record(model.record()["centered_bias_conversion_error"]) > 0
    sources = c.materialize_trial_classes(model,co)
    assert any(c.rational_from_record(r["scalar_phase_conversion_error"]) > 0 for r in sources["classes"] if r["mode"])
    assert all(r["applied_time_hex"] == float(r["mode"]*model.tau).hex() for r in sources["classes"])


def test_huge_cancelling_offset_cannot_create_collapsed_zero_reference_error():
    with pytest.raises(ValueError,match="reference-resolution"):
        c.CDFModel(bias=2**60,energy_center=2**60)


def test_wide_source_separate_from_dense_simulation():
    model = c.CDFModel(n_data=32)
    circuit = c.build_trial(model,-3,"Y")
    assert circuit.num_qubits == 33 and circuit.count_ops()["x"] == 32
    lowered = c.qcels.lower_trial(circuit)
    assert lowered.num_qubits == 33 and len(lowered.data) < 20000
    with pytest.raises(c.CDFRefusal,match="dense"):
        c.validate_trial(model,-3)
    with pytest.raises(c.CDFRefusal,match="dense"):
        c.simulate_cdf(model)


@pytest.mark.parametrize("values,result", [([.375,.375,.5,.5],1),([.5,.5,.5,.1],0),([-.1,2,3,-2],1)])
def test_strict_real_votes_and_majority_tie(values,result):
    report = c.majority_decision(values,F(1,2))
    assert report["decision"] == result
    assert report["strict_high_votes"][0] == (F.from_float(values[0]) > F(3,8))
    with pytest.raises(ValueError):
        c.majority_decision([.1+10j],F(1,2))


def test_symbolic_geometry_and_width_recurrence():
    a,b = c.AffinePiPoint(F(-1,3),0),c.AffinePiPoint(F(1,3),0)
    x = a.midpoint(b); assert x.numeric(F(1,8)) == 0
    for vote in [0,1]:
        aa,bb = (a,x.shifted(F(2,3))) if vote == 0 else (x.shifted(F(-2,3)),b)
        width = bb.numeric(F(1,8))-aa.numeric(F(1,8))
        assert width == pytest.approx((b.numeric(F(1,8))-a.numeric(F(1,8)))/2+F(1,12),abs=1e-15)


def test_default_full_circuit_dataset_and_reference_result(demo):
    model = c.CDFModel(); cfg = c.CDFConfig(); ds = demo["dataset"]; resource = demo["resources"]
    assert ds["status"] == "complete" and len(ds["modes"]) == 1152
    assert demo["status"] == "empirical_result" and demo["recovery"]["queries"]
    assert abs(demo["energy_answer"]["numeric"]-demo["independent_reference"]["ground_energy"]) <= float(cfg.delta/model.tau)
    assert not demo["reference_used_by_decoder"]
    assert not demo["hardware_confidence_claimed"] and not demo["uniform_numeric_premises_proved"]
    assert resource["complete_preparations"] == resource["flag_readouts"] == 2304
    assert resource["initial_wire_resets"] == 4608
    assert resource["zero_mode_pairs"] > 0 and resource["zero_mode_quantum_trials"] == 2*resource["zero_mode_pairs"]
    assert {ds["Y"][i] for i,j in enumerate(ds["modes"]) if j == 0} == {-1,1}
    assert not resource["full_repeated_schedule_materialized"] and not resource["class_cache_discounts_quantum_work"]
    assert c.rational_from_record(resource["requested_evolution_magnitude"]) == 2*model.tau*sum(abs(j) for j in ds["modes"])
    assert resource["primitive_counts_all_occurrences"]["measure"] == 2304
    assert demo["verification"]["matrix_reference_calls"] == len(demo["plan"]["source_modes"])
    assert len(demo["source_classes"]["classes"]) < resource["complete_preparations"]
    json.dumps(demo,allow_nan=False)


def test_retained_default_draws_couple_to_actual_masses_and_bernoulli_laws(demo,algebra):
    _,_,co = algebra; ds = demo["dataset"]; bounds = {}; lower = 0
    for (j,_),upper in zip(co.masses,co.cdf_ends):
        bounds[j] = lower,upper; lower = upper
    probabilities = {(row["mode"],q):value["probability_zero"]
                     for row in demo["verification"]["checks"] for q,value in row["quadratures"].items()}
    for index,draw in enumerate(ds["draws"]):
        j = ds["modes"][index]; lo,hi = bounds[j]
        prefix = int(draw["prefix_hex"],16); denominator = 1 << draw["used_bits"]
        assert lo*denominator <= prefix*co.total_mass and (prefix+1)*co.total_mass <= hi*denominator
        assert ds["X"][index] == (1 if float.fromhex(draw["X_uniform_hex"]) < probabilities[(j,"X")] else -1)
        assert ds["Y"][index] == (1 if float.fromhex(draw["Y_uniform_hex"]) < probabilities[(j,"Y")] else -1)
    replay = c.draw_cached_ideal_law_dataset(co,demo["plan"],probabilities,seed=17)
    assert replay == ds


def test_unclipped_real_zero_batches_and_decoder_no_reference(algebra):
    cfg,_,co = algebra
    ds = {"status":"complete","profile":cfg.profile,"batch_samples":cfg.batch_samples,"batches":cfg.batches,
          "modes":[0]*1152,"X":[1]*1152,"Y":[-1]*1152}
    report = c.evaluate_real_batches(co,ds,0)
    assert min(report["real_batch_means"]) > 1 and not report["estimates_clipped"]
    first = c.invert_blurred_cdf(co,ds,cfg)
    ds["reference_energies"] = [-100000,100000]; ds["reference_weights"] = [0,1]
    assert c.invert_blurred_cdf(co,ds,cfg) == first
    assert first["queries"][0]["vote"]["decision"] == 0
    assert first["queries"][0]["after"][1]["pi_coefficient"]["numerator_hex"] == "0x0"
    with pytest.raises(c.CDFRefusal,match="prescribed"):
        c.invert_blurred_cdf(co,ds,replace(cfg,profile="full_tree_conditional"))


def test_sampler_abort_and_incomplete_resource_work(algebra,demo):
    cfg,_,co = algebra; model = c.CDFModel(); sources = demo["source_classes"]
    partial = {"status":"incomplete_data","modes":[0],"X":[1],"Y":[-1],
               "partial_trials":[{"mode":0,"quadrature":"X","pair_index":1,"outcome":1}]}
    resource = c.count_complete_schedule(model,partial,sources)
    assert resource["complete_preparations"] == 3 and resource["zero_mode_quantum_trials"] == 3
    assert resource["initial_wire_resets"] == 6
    assert c.rational_from_record(resource["applied_evolution_magnitude"]) == 0
    with pytest.raises(c.CDFRefusal,match="incomplete"):
        c.invert_blurred_cdf(co,partial,cfg)
    empty = {"status":"sampler_inconclusive","modes":[],"X":[],"Y":[],"partial_trials":[]}
    assert c.count_complete_schedule(model,empty,sources)["complete_preparations"] == 0


def test_aborted_partial_last_batch_keeps_all_pairs(demo,algebra):
    cfg,_,co = algebra; dataset = deepcopy(demo["dataset"])
    for key in ("modes","X","Y","draws"):
        dataset[key] = dataset[key][:129]
    dataset["status"] = "sampler_inconclusive"
    resources = c.count_complete_schedule(c.CDFModel(),dataset,demo["source_classes"])
    assert resources["completed_pairs"] == 129 and resources["complete_preparations"] == 258
    assert resources["flag_readouts"] == 258 and not resources["inference_eligible"]
    assert not resources["full_repeated_schedule_within_materialization_cap"]
    with pytest.raises(c.CDFRefusal,match="incomplete"):
        c.invert_blurred_cdf(co,dataset,cfg)


@pytest.mark.parametrize("change", ["missing_y","bad_sign","negative_gate","negative_depth","bad_scalar","bad_cutoff","bool_preparation","missing_source","bad_time"])
def test_negative_incomplete_schedules_rejected(demo,change):
    ds = deepcopy(demo["dataset"]); sources = deepcopy(demo["source_classes"])
    if change == "missing_y":
        ds["Y"].pop()
    elif change == "bad_sign":
        ds["X"][0] = 0
    elif change == "negative_gate":
        sources["classes"][0]["primitive_counts"]["reset"] = -1
    elif change == "negative_depth":
        sources["classes"][0]["dependency_depth"] = -1
    elif change == "bad_scalar":
        sources["classes"][0]["scalar_phase_conversion_error"] = c.rational_record(-1)
    elif change == "bad_cutoff":
        sources["requested_design_cutoff"] = c.rational_record(-1)
    elif change == "bool_preparation":
        sources["classes"][0]["preparations"] = True
    elif change == "missing_source":
        sources["classes"] = [r for r in sources["classes"] if not (r["mode"] == ds["modes"][0] and r["quadrature"] == "Y")]
    else:
        sources["classes"][0]["requested_time"] = c.rational_record(100)
    with pytest.raises(ValueError):
        c.count_complete_schedule(c.CDFModel(),ds,sources)


@pytest.mark.parametrize("bad", [True,float("nan"),float("inf")])
def test_invalid_inputs_precede_work(bad):
    with pytest.raises((ValueError,TypeError)):
        c.CDFConfig(delta=bad)
    with pytest.raises((ValueError,TypeError)):
        c.CDFModel(z=bad)


def test_fresh_step_is_still_planned():
    with pytest.raises(ValueError):
        c.CDFConfig(profile="fresh_step_conditional")
