# SPDX-License-Identifier: MIT
"""Complete finite Gaussian filtered-jump preparation source.

This separate source route keeps all pre-existing modules and their limits
unchanged. Exact one-spin Hamiltonian access is gate-built; wider Pauli inputs
use the original explicit access and retain its generation/error boundaries.
No target density, spectrum matrix or dense correction becomes a quantum gate.
"""
from __future__ import annotations

import math
from qiskit import QuantumCircuit
from . import detailed_balance_access as access
from . import detailed_balance_channel as weak
from . import unconditional_filtered_jump as original
from . import amplification

MAX_SOURCE_WIRES = 24
MAX_RAW_OPERATIONS = 50_000
MAX_PRIMITIVES = 150_000
MAX_ROUNDS = 131_072


def integer(value, name, low, high):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f"{name} must be an integer in[{low},{high}]")
    return value


def real(value, name, low, high):
    if type(value) not in (float, int) or not math.isfinite(value) or not low < value <= high:
        raise ValueError(f"{name} must be finite in({low},{high}]")
    return float(value)


def guard(circuit, raw=False):
    limit = MAX_RAW_OPERATIONS if raw else MAX_PRIMITIVES
    if circuit.num_qubits > MAX_SOURCE_WIRES or len(circuit.data) > limit:
        raise ValueError("source width/operation materialization cap exceeded")


def axis(terms):
    values = {p: 0. for p in "IXYZ"}
    for c, label in terms:
        if len(label) != 1:
            raise ValueError("exact-axis access is a one-spin specialization")
        values[label] += c
    h = math.sqrt(values['X'] ** 2 + values['Y'] ** 2 + values['Z'] ** 2)
    if not 0 < h <= 16:
        raise ValueError("nonzero bounded one-spin Hamiltonian required")
    theta = math.atan2(math.hypot(values['X'], values['Y']), values['Z'])
    phi = math.atan2(values['Y'], values['X']) if values['X'] or values['Y'] else 0.
    return h, theta, phi, values['I']


def frame_before(circuit, theta, phi):
    if phi:
        circuit.rz(-phi, 0)
    if theta:
        circuit.ry(-theta, 0)


def frame_after(circuit, theta, phi):
    if theta:
        circuit.ry(theta, 0)
    if phi:
        circuit.rz(phi, 0)


def gaussian_access(terms, proposals, *, beta=1., clock_bits=6, product_steps=1):
    terms, proposals, n = access._labels(terms, proposals)
    integer(clock_bits, 'clock_bits', 1, 6)
    integer(product_steps, 'product_steps', 1, 128)
    beta = real(beta, 'beta', 0, 8)
    if n != 1:
        return access.build_gaussian_access(terms, proposals, beta=beta,
                                            clock_bits=clock_bits, product_steps=product_steps)
    mesh = access.gaussian_mesh(clock_bits, beta)
    p = (len(proposals) - 1).bit_length()
    width = n + clock_bits + p
    if width > MAX_SOURCE_WIRES:
        raise ValueError("exact-axis access width cap exceeded before construction")
    result = QuantumCircuit(width, name='Gaussian access with exact one-spin H circuit')
    clocks = list(range(1, 1 + clock_bits))
    proposal = list(range(1 + clock_bits, width))
    for q in proposal:
        result.h(q)
    preparation = access.positive_prepare(mesh['amplitudes'])
    result.compose(preparation, clocks, inplace=True)
    h, theta, phi, identity = axis(terms)
    evolution = QuantumCircuit(width)
    frame_before(evolution, theta, phi)
    for k, control in enumerate(clocks):
        interval = mesh['dt'] * (-(1 << k) if k == clock_bits - 1 else 1 << k)
        weak._crz(evolution, 2 * h * interval, control, 0)
        if identity:
            evolution.p(-identity * interval, control)
    frame_after(evolution, theta, phi)
    result.compose(evolution, inplace=True)
    access._select(result, proposals, proposal)
    result.compose(evolution.inverse(), inplace=True)
    result.compose(access.negative_dft(clock_bits), clocks, inplace=True)
    guard(result)
    result.metadata = {'n_system': n, 'clock_bits': clock_bits, 'proposal_bits': p,
                       'proposal_count': len(proposals), 'beta': beta,
                       'eta': float(mesh['eta']), 'dt': float(mesh['dt']),
                       'source_operations': len(result.data),
                       'exact_H_gate_specialization': True,
                       'Hamiltonian_PF_error': 0.,
                       'exactness_scope': 'ideal requested real angles; input/cast/SDK/native errors separate'}
    return result


def kernel_plan(terms, proposals, *, beta=1., clock_bits=6, product_steps=1,
                time_nodes=2, radius=1., conjugation_steps=1):
    terms, proposals, n = access._labels(terms, proposals)
    integer(n, 'system wires', 1, 12)
    integer(clock_bits, 'clock bits', 1, 6)
    integer(product_steps, 'product steps', 1, 128)
    integer(conjugation_steps, 'conjugation steps', 1, 8)
    if time_nodes not in (1, 2, 4):
        raise ValueError('one/two/four correction midpoint nodes required')
    beta, radius = real(beta, 'beta', 0, 8), real(radius, 'radius', 0, 2)
    norm = math.fsum(abs(c) for c, _ in terms)
    if not 0 < norm <= 16:
        raise ValueError('Hamiltonian l1 norm must be nonzero and<=16')
    mesh = access.gaussian_mesh(clock_bits, beta)
    times = [(j + .5) * radius / time_nodes for j in range(time_nodes)]
    weights = [(radius / time_nodes) / math.sinh(2 * math.pi * t) for t in times]
    weight_sum = math.fsum(weights)
    alpha = float(mesh['eta'] * max(mesh['gamma']))
    return {'terms': terms, 'proposals': proposals, 'n_system': n,
            'beta': beta, 'clock_bits': clock_bits, 'product_steps': product_steps,
            'conjugation_steps': conjugation_steps, 'time_nodes': time_nodes,
            'radius': radius, 'times': times, 'weights': weights,
            'weight_sum': weight_sum, 'alpha': alpha,
            'eta': float(mesh['eta']), 'correction_scale': 2 * alpha * weight_sum,
            'time_label_bits': (2 * time_nodes).bit_length() - 1,
            'Hamiltonian_l1_norm': norm, 'one_spin_exact_H_access': n == 1}


def correction_components(terms, proposals, **options):
    plan = kernel_plan(terms, proposals, **options)
    n, m = plan['n_system'], plan['clock_bits']
    p = (len(plan['proposals']) - 1).bit_length()
    weight, selector = n + m + p, n + m + p + 1
    labels = list(range(selector + 1, selector + 1 + plan['time_label_bits']))
    width = labels[-1] + 1
    if width > MAX_SOURCE_WIRES:
        raise ValueError('C workspace exceeds source cap before construction')
    result = QuantumCircuit(width, name='K for exact Hermitian correction involution')
    if plan['time_nodes'] == 1:
        result.h(labels[0])
    else:
        amplitudes = [math.sqrt(w / (2 * plan['weight_sum']))
                      for w in plan['weights'] for _ in (0, 1)]
        result.compose(access.positive_prepare(amplitudes), labels, inplace=True)
    if n == 1:
        h, theta, phi, _ = axis(plan['terms'])
        frame_before(result, theta, phi)
        angles = [2 * h * plan['beta'] * time * (1 if orientation == 0 else -1)
                  for time in plan['times'] for orientation in (0, 1)]
        original._multiplexed_rz(result, labels, 0, angles)
        frame_after(result, theta, phi)
    else:
        for _ in range(plan['conjugation_steps']):
            for c, label in plan['terms']:
                angles = [2*c*plan['beta']*time/plan['conjugation_steps'] if orientation == 0 else 0.
                          for time in plan['times'] for orientation in (0, 1)]
                original._pauli_multiplex(result, label, labels, angles)
            for c, label in reversed(plan['terms']):
                angles = [-2*c*plan['beta']*time/plan['conjugation_steps'] if orientation == 1 else 0.
                          for time in plan['times'] for orientation in (0, 1)]
                original._pauli_multiplex(result, label, labels, angles)
    result.h(selector)
    ga = gaussian_access(plan['terms'], plan['proposals'], beta=plan['beta'],
                         clock_bits=m, product_steps=plan['product_steps'])
    result.compose(ga, range(ga.num_qubits), inplace=True)
    mesh = access.gaussian_mesh(m, plan['beta'])
    angles = [2 * math.asin(math.sqrt(float(g) / max(mesh['gamma']))) for g in mesh['gamma']]
    access._multiplexed_ry(result, list(range(n, n + m)), weight, angles)
    guard(result, raw=True)
    factors = ([labels[0]], [selector], [selector, weight])
    return result, factors, {**plan, 'c_width': width, 'c_auxiliary_count': width - n,
                             'all_C_auxiliary_wires': list(range(n, width)),
                             'C_identity': 'W_C=K_dagger R K; R=Z_orientation Z_selector CZ_selector_weight',
                             'C_ideal_topology_involution': True,
                             'C_numeric_all_input_certificate': False}


def hermitian_correction(terms, proposals, **options):
    k, factors, plan = correction_components(terms, proposals, **options)
    result = QuantumCircuit(k.num_qubits, name='Actual Hermitian correction W_C')
    result.compose(k, inplace=True)
    for factor in factors:
        original._phase_ones(result, factor)
    result.compose(k.inverse(), inplace=True)
    primitive = original._lower(result)
    primitive.metadata = {**plan, 'source_operations': len(primitive.data),
                          'primitive_counts': dict(primitive.count_ops())}
    return primitive


def taylor2_access(terms, proposals, *, delta=.03125, **options):
    k, factors, plan = correction_components(terms, proposals, **options)
    delta = real(delta, 'correction delta', 0, 1)
    w = delta * plan['correction_scale']
    if not 0 < w <= .25:
        raise ValueError('delta*correction_scale must be<=1/4')
    n, a = plan['n_system'], plan['c_auxiliary_count']
    width = n + 2 * a + 3
    if width > MAX_SOURCE_WIRES:
        raise ValueError('independent-two-C workspace source exceeds24 before construction')
    degree = list(range(width - 3, width))
    pad = (2 - (1 + w + w*w/2)) / 2
    coefficients = [1., w, w*w/2, pad, pad, 0., 0., 0.]
    preparation = access.positive_prepare([math.sqrt(c/2) for c in coefficients])
    result = QuantumCircuit(width, name='Padded Taylor2 source with two independent C workspaces')
    result.compose(preparation, degree, inplace=True)
    mappings = [list(range(n)) + list(range(n + copy*a, n + (copy+1)*a)) for copy in (0, 1)]
    original._query(result, k, factors, mappings[0], degree, 1)
    original._degree_phase(result, degree, 1, minus_i=True)
    original._query(result, k, factors, mappings[0], degree, 2)
    original._query(result, k, factors, mappings[1], degree, 2)
    original._degree_phase(result, degree, 2)
    original._degree_phase(result, degree, 4)
    result.compose(preparation.inverse(), degree, inplace=True)
    primitive = original._lower(result)
    primitive.metadata = {**plan, 'delta': delta, 'delta_scale': w,
                          'n_system': n, 'degree_wires': degree,
                          'C_auxiliary_mappings': [mapping[n:] for mapping in mappings],
                          'accepted_branch_normalization': 2,
                          'source_operations': len(primitive.data),
                          'primitive_counts': dict(primitive.count_ops()),
                          'all_zero_signal_wires': list(range(n, width)),
                          'two_independent_C_workspaces': True}
    return primitive, preparation


def correction_dilation(terms, proposals, *, delta=.03125, **options):
    taylor, degree_preparation = taylor2_access(terms, proposals, delta=delta, **options)
    raw = amplification.build_oblivious_amplification(taylor, rounds=1,
                                                      n_system=taylor.metadata['n_system'])
    result = original._lower(raw)
    w = taylor.metadata['delta_scale']
    good = 5 * w ** 3 / 6
    result.metadata = {**taylor.metadata, 'source_operations': len(result.data),
                       'primitive_counts': dict(result.count_ops()),
                       'one_complete_OAA': True, 'postselection': False,
                       'ideal_good_block_error': good,
                       'ideal_all_outcome_diamond_error': 4 * good + 2 * good * good,
                       'all_OAA_auxiliary_outcomes_discarded': True}
    return result, degree_preparation


def weak_dilation(terms, proposals, *, beta=1., clock_bits=6, product_steps=1, delta=.0625):
    ga = gaussian_access(terms, proposals, beta=beta, clock_bits=clock_bits,
                         product_steps=product_steps)
    mesh = access.gaussian_mesh(clock_bits, beta)
    delta = weak._delta(delta, mesh)
    if delta * mesh['eta'] > .25:
        raise ValueError('completion contract requires delta*eta<=1/4')
    if 17 * len(ga.data) + 2 * mesh['M'] + 4 > access.MAX_PRIMITIVE_OPERATIONS:
        raise ValueError('controlled inverse source preflight exceeds original100k cap')
    flag = ga.num_qubits
    result = QuantumCircuit(flag + 1, name='All-outcome finite weak filtered-jump dilation')
    result.compose(ga, range(flag), inplace=True)
    angles = [2 * math.asin(math.sqrt(delta * mesh['eta'] * float(g))) for g in mesh['gamma']]
    access._multiplexed_ry(result, list(range(ga.metadata['n_system'], ga.metadata['n_system'] + clock_bits)), flag, angles)
    weak._conditional_inverse(result, ga, flag)
    guard(result)
    result.metadata = {**ga.metadata, 'weak_flag': flag, 'delta': delta,
                       'source_operations': len(result.data),
                       'primitive_counts': dict(result.count_ops()),
                       'all_jump_and_nonjump_labels_discarded': True}
    return result


def build_round(terms, proposals, *, delta=.0625, **options):
    half, degree_preparation = correction_dilation(terms, proposals, delta=delta/2, **options)
    n = half.metadata['n_system']
    weak_source = weak_dilation(terms, proposals, beta=half.metadata['beta'],
                                clock_bits=half.metadata['clock_bits'],
                                product_steps=half.metadata['product_steps'], delta=delta)
    result = QuantumCircuit(half.num_qubits, name='Complete unconditional Gaussian corrected weak round')
    for _ in range(2):
        for q in range(n, half.num_qubits):
            result.reset(q)
        result.compose(half, inplace=True)
        for q in range(n, half.num_qubits):
            result.reset(q)
        if _ == 0:
            result.compose(weak_source, range(weak_source.num_qubits), inplace=True)
            for q in range(n, weak_source.num_qubits):
                result.reset(q)
    guard(result)
    result.metadata = {**half.metadata, 'delta': delta,
                       'half_correction_delta': delta/2,
                       'source_operations': len(result.data),
                       'primitive_counts': dict(result.count_ops()),
                       'weak_dilation_operations': len(weak_source.data),
                       'half_dilation_operations': len(half.data),
                       'reset_instructions_per_round': int(result.count_ops().get('reset', 0)),
                       'correction_diamond_error_per_round': 2*half.metadata['ideal_all_outcome_diamond_error'],
                       'algorithm_retry_factor': 1, 'correction_heralds': 0,
                       'full_large_density_or_operator_executed': False}
    return result, {'half': half, 'weak': weak_source, 'degree_preparation': degree_preparation}


def build_preparation(terms, proposals, *, rounds, initial='plus', measure=False,
                      delta=.0625, **options):
    integer(rounds, 'rounds', 1, MAX_ROUNDS)
    if initial not in ('plus', 'zero', 'one') or type(measure) is not bool:
        raise ValueError('literal initial choice and bool measure required')
    one, parts = build_round(terms, proposals, delta=delta, **options)
    n = one.metadata['n_system']
    result = QuantumCircuit(one.num_qubits, n if measure else 0,
                            name='Complete finite Gibbs preparation with declared round loop')
    for q in range(result.num_qubits):
        result.reset(q)
    for q in range(n):
        if initial == 'plus':
            result.h(q)
        elif initial == 'one':
            result.x(q)
    with result.for_loop(range(rounds)):
        result.compose(one, inplace=True)
    if measure:
        for q in range(n):
            result.measure(q, q)
    expanded = one.num_qubits + (n if initial != 'zero' else 0) + rounds*len(one.data) + (n if measure else 0)
    result.metadata = {**one.metadata, 'rounds': rounds, 'initial': initial,
                       'retained_unmeasured_data': not measure,
                       'expanded_complete_source_operations': expanded,
                       'source_loop_operations': len(result.data),
                       'every_iteration_charged': True,
                       'loop_index_reservation': rounds,
                       'primitive_gate_error_or_physical_acceptance': False}
    return result, one, parts

