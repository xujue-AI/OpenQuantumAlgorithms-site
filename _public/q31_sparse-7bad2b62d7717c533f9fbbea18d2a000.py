# SPDX-License-Identifier: MIT
"""Literal bounded 31-wire DQI evolution in exact dyadic Q(zeta_8).

Every input primitive is applied. Only exactly zero cyclotomic coefficients
are omitted from the sparse map. RY sine/cosine evaluation is recorded as
binary64 dyadics and independently enclosed around the ideal stored angle.
This module imports no quantum SDK, producer, native synthesizer or provider.
"""
from __future__ import annotations

from collections import Counter
from fractions import Fraction
import bisect
import hashlib
import itertools
import json
import math
from pathlib import Path
import random
import stat
import time

MAX_WIRES = 31
MAX_ENTRIES = 16384
MAX_VISITS = 5_000_000
MAX_EXPONENT = 4096
MAX_COEFFICIENT_BITS = 4200
MAX_BUFFER_BYTES = 128 * 1024 * 1024
MAX_RECORDS = 3165
MAX_SOURCE_BYTES = 128 * 1024
MAX_WALL_SECONDS = 100
ZERO = (0, 0, 0, 0)
ONE = (1, 0, 0, 0)
SOURCE_SHA = 'b1a422a454fd13ece43c21e83bce17cffa919174a1741544ee9445e6c9e1c22b'
LEDGER_SHA = '26f240f45234477a0e739004ccec8921c6c6581b1c631ee10ed0f786ed3324fc'
INPUT_SHA = '3ffac5f985d06910bd5c194a5e56b15beffaa3535d7b76b9e05743717faeab30'
SOURCE_MODULE_SHA = 'ba3015dbdf35fe3ccec6a79503f2e911b735c2ea716969f690eb5fbc5e3c61bf'
EXPECTED_COUNTS = {'reset': 31, 'barrier': 7, 'h': 385, 'cx': 1272,
                   't': 744, 'tdg': 558, 'x': 84, 'z': 14,
                   'ry': 57, 'measure': 13}


def strict_json(raw):
    def pairs(items):
        out = {}
        for key, value in items:
            if key in out:
                raise ValueError('Duplicate JSON key')
            out[key] = value
        return out
    return json.loads(raw, object_pairs_hook=pairs,
                      parse_constant=lambda value: (_ for _ in ()).throw(ValueError('Nonfinite JSON')))


def exact_source(path, digest, limit=MAX_SOURCE_BYTES):
    path = Path(path)
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_size > limit:
        raise ValueError('Bounded ordinary source file required')
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError('Source identity differs')
    return raw


def read_program(source_root):
    root = Path(source_root)
    folder = root / 'assets/generated/optimization/dqi-path-majority'
    raw = exact_source(folder / 'generated/program.ndjson', SOURCE_SHA)
    ledger = strict_json(exact_source(folder / 'generated/program-ledger.json', LEDGER_SHA))
    incoming = strict_json(exact_source(folder / 'input-k3.json', INPUT_SHA))
    exact_source(root / 'src/openquantum/optimization_dqi_path_majority.py', SOURCE_MODULE_SHA)
    if incoming != {'k': 3, 'signs': [1, 1, 1, 1, 0, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1]}:
        raise ValueError('Fixed Q31 input differs')
    records = [strict_json(line) for line in raw.splitlines()]
    if len(records) != MAX_RECORDS:
        raise ValueError('Full source record count differs')
    for row in records:
        if type(row) is not dict or set(row) - {'gate', 'qubits', 'classical', 'parameters_hex'}:
            raise ValueError('Primitive record fields differ')
        gate, qs = row.get('gate'), row.get('qubits')
        if gate not in EXPECTED_COUNTS or type(qs) is not list or not qs or len(set(qs)) != len(qs):
            raise ValueError('Primitive gate or wires differ')
        if any(type(q) is not int or not 0 <= q < MAX_WIRES for q in qs):
            raise ValueError('Primitive wire outside Q31')
        if gate != 'barrier' and len(qs) != (2 if gate == 'cx' else 1):
            raise ValueError('Primitive arity differs')
        if gate == 'ry':
            values = row.get('parameters_hex')
            if type(values) is not list or len(values) != 1 or type(values[0]) is not str or len(values[0]) > 48:
                raise ValueError('One bounded literal RY angle required')
            value = float.fromhex(values[0])
            if not math.isfinite(value) or abs(value) > 4:
                raise ValueError('Stored RY angle outside Taylor domain')
        elif row.get('parameters_hex'):
            raise ValueError('Only RY has a parameter')
        if gate == 'measure':
            cs = row.get('classical')
            if type(cs) is not list or len(cs) != 1 or type(cs[0]) is not int or qs != [15 + cs[0]] or not 0 <= cs[0] < 13:
                raise ValueError('Full assignment readout differs')
        elif row.get('classical'):
            raise ValueError('Unexpected classical primitive operands')
    if dict(Counter(row['gate'] for row in records)) != EXPECTED_COUNTS:
        raise ValueError('Full primitive gate multiset differs')
    if records[:31] != [{'gate': 'reset', 'qubits': [q]} for q in range(31)]:
        raise ValueError('Initial known-zero reset block differs')
    if [row['classical'][0] for row in records if row['gate'] == 'measure'] != list(range(13)):
        raise ValueError('Readout order differs')
    if ledger['source_wires'] != 31 or ledger['source_unitary_primitives'] != 3114:
        raise ValueError('Source ledger width/gate count differs')
    return records, ledger, incoming


def add(a, b):
    return tuple(a[i] + b[i] for i in range(4))


def sub(a, b):
    return tuple(a[i] - b[i] for i in range(4))


def scale(a, value):
    return tuple(value * x for x in a)


def sqrt2_times(a):
    # zeta-zeta^3=sqrt(2), zeta^4=-1.
    a0, a1, a2, a3 = a
    return (a1 - a3, a0 + a2, a1 + a3, a2 - a0)


def zeta_times(a):
    return (-a[3], a[0], a[1], a[2])


def inverse_zeta_times(a):
    return (a[1], a[2], a[3], -a[0])


def norm_numerators(a):
    a0, a1, a2, a3 = a
    return (a0 * a0 + a1 * a1 + a2 * a2 + a3 * a3,
            a0 * (a1 - a3) + a2 * (a1 + a3))


def fraction_record(value):
    return {'numerator_hex': hex(value.numerator), 'denominator_hex': hex(value.denominator)}


def dyadic_upper(value, bits=120):
    factor = 1 << bits
    return Fraction((value.numerator * factor + value.denominator - 1) // value.denominator, factor)


def rotation_values(angle):
    x = angle / 2
    c, s = Fraction.from_float(math.cos(x)), Fraction.from_float(math.sin(x))
    exponent = max(c.denominator.bit_length() - 1, s.denominator.bit_length() - 1)
    return (c.numerator << (exponent - (c.denominator.bit_length() - 1)),
            s.numerator << (exponent - (s.denominator.bit_length() - 1)), exponent, c, s)


def rotation_certificate(angle):
    if type(angle) is not float or not math.isfinite(angle) or abs(angle) > 4:
        raise ValueError('Bounded literal RY angle required')
    x = Fraction.from_float(angle) / 2
    square = x * x
    sin_term, cos_term = x, Fraction(1)
    sin_sum, cos_sum = sin_term, cos_term
    for j in range(1, 33):
        sin_term *= -square / ((2 * j) * (2 * j + 1))
        cos_term *= -square / ((2 * j - 1) * (2 * j))
        sin_sum += sin_term
        cos_sum += cos_term
    sin_remainder = abs(x) ** 67 / math.factorial(67)
    cos_remainder = abs(x) ** 66 / math.factorial(66)
    _, _, _, c, s = rotation_values(angle)
    error = dyadic_upper(abs(s - sin_sum) + sin_remainder + abs(c - cos_sum) + cos_remainder)
    return {'angle_hex': angle.hex(), 'sin_cos_dyadic_error_upper': fraction_record(error),
            'operator_error_upper': error, 'dyadic_norm_squared': c * c + s * s,
            'series_terms': 33, 'remainder_method': 'alternating tail after term32, |x|<=2'}


class SparseState:
    """All nonzero amplitudes at full indices; no amplitude pruning."""
    def __init__(self, wires, *, max_entries=MAX_ENTRIES, max_visits=MAX_VISITS):
        if type(wires) is not int or not 1 <= wires <= MAX_WIRES:
            raise ValueError('Bounded full wire count required before allocation')
        if type(max_entries) is not int or not 1 <= max_entries <= MAX_ENTRIES:
            raise ValueError('Entry limit cannot enlarge the source cap')
        if type(max_visits) is not int or not 1 <= max_visits <= MAX_VISITS:
            raise ValueError('Visit limit cannot enlarge the source cap')
        self.wires = wires
        self.max_entries, self.max_visits = max_entries, max_visits
        self.values = {0: ONE}
        self.exponent = 0
        self.visits = self.peak_entries = 0
        self.peak_buffer_envelope = 0
        self.gates = Counter()
        self.started = time.monotonic()
        self._admit(1, 1, 0)

    def _admit(self, visits, next_entries, next_exponent):
        if (type(self.values) is not dict or len(self.values) > self.max_entries
                or any(type(key) is not int or not 0 <= key < (1 << self.wires)
                       or type(value) is not tuple or len(value) != 4
                       or any(type(item) is not int or abs(item).bit_length() > MAX_COEFFICIENT_BITS
                              for item in value) for key, value in self.values.items())):
            raise ValueError('Existing sparse state outside admitted domain')
        if visits < 0 or self.visits + visits > self.max_visits:
            raise ValueError('Sparse primitive visit cap exceeded before operation')
        if next_entries > self.max_entries or not 0 <= next_exponent <= MAX_EXPONENT:
            raise ValueError('Sparse state/denominator cap exceeded before operation')
        # Two live dictionaries and a bounded pairing set/list. Integers have
        # a declared4200-bit ceiling. This is a source envelope, not RSS proof.
        per_entry = 512 + 4 * (32 + (MAX_COEFFICIENT_BITS + 7) // 8)
        envelope = (len(self.values) + next_entries) * per_entry + 96 * len(self.values)
        if envelope > MAX_BUFFER_BYTES:
            raise ValueError('Sparse source buffer envelope exceeded before operation')
        if time.monotonic() - self.started > MAX_WALL_SECONDS:
            raise TimeoutError('Sparse source wall cap elapsed')
        self.visits += visits
        self.peak_buffer_envelope = max(self.peak_buffer_envelope, envelope)

    def _finish(self, new, exponent, name):
        if len(new) > self.max_entries:
            raise ValueError('Exact nonzero output exceeds reserved entries')
        if any(max(abs(v).bit_length() for v in value) > MAX_COEFFICIENT_BITS for value in new.values()):
            raise ValueError('Cyclotomic coefficient bit cap exceeded')
        self.values, self.exponent = new, exponent
        self.gates[name] += 1
        self.peak_entries = max(self.peak_entries, len(new))

    def apply(self, gate, qubits, angle=None):
        if type(qubits) is not tuple or len(set(qubits)) != len(qubits) or any(type(q) is not int or not 0 <= q < self.wires for q in qubits):
            raise ValueError('Primitive operands outside admitted wires')
        if gate not in {'h', 'x', 'z', 't', 'tdg', 'ry', 'cx'} or len(qubits) != (2 if gate == 'cx' else 1):
            raise ValueError('Listed primitive and exact arity required')
        if gate == 'ry' and (type(angle) is not float or not math.isfinite(angle) or abs(angle) > 4):
            raise ValueError('Bounded RY parameter required')
        old, exponent = self.values, self.exponent
        mask = 1 << qubits[-1]
        if gate in {'h', 'ry'}:
            extra = 1 if gate == 'h' else rotation_values(angle)[2]
            self._admit(len(old), min(1 << self.wires, 2 * len(old)), exponent + extra)
            bases = {key & ~mask for key in old}
            new = {}
            if gate == 'ry':
                c, s, extra, _, _ = rotation_values(angle)
            for base in bases:
                left, right = old.get(base, ZERO), old.get(base | mask, ZERO)
                if gate == 'h':
                    out0, out1 = sqrt2_times(add(left, right)), sqrt2_times(sub(left, right))
                else:
                    out0, out1 = sub(scale(left, c), scale(right, s)), add(scale(left, s), scale(right, c))
                if out0 != ZERO:
                    new[base] = out0
                if out1 != ZERO:
                    new[base | mask] = out1
            self._finish(new, exponent + extra, gate)
            return
        self._admit(len(old), len(old), exponent)
        new = {}
        control = (1 << qubits[0]) if gate == 'cx' else 0
        for key, value in old.items():
            target = key
            if gate == 'x' or (gate == 'cx' and key & control):
                target ^= mask
            elif key & mask:
                if gate == 'z':
                    value = scale(value, -1)
                elif gate == 't':
                    value = zeta_times(value)
                elif gate == 'tdg':
                    value = inverse_zeta_times(value)
            new[target] = value
        self._finish(new, exponent, gate)

    def norm_components(self):
        rational = radical = 0
        for value in self.values.values():
            a, b = norm_numerators(value)
            rational += a
            radical += b
        return Fraction(rational, 1 << (2 * self.exponent)), Fraction(radical, 1 << (2 * self.exponent))

    def real_amplitude(self, key):
        a = self.values.get(key, ZERO)
        if a[1] or a[2] or a[3]:
            raise ValueError('Checkpoint is not real dyadic')
        return Fraction(a[0], 1 << self.exponent)

    def probability(self, key):
        a, b = norm_numerators(self.values.get(key, ZERO))
        if b:
            raise ValueError('Final probability has a radical component')
        return Fraction(a, 1 << (2 * self.exponent))

    def snapshot(self):
        return {'schema': 'openquantum.dqi.q31.exact_sparse_vector.v1',
                'full_wires': self.wires, 'full_dimension': 1 << self.wires,
                'denominator_exponent': self.exponent,
                'basis': '1,zeta8,zeta8^2,zeta8^3; zeta8^4=-1',
                'implicit_entries': 'exact zero only; no pruning/renormalization',
                'amplitudes': [{'full_index': key, 'coefficients_hex': [hex(x) for x in value]}
                               for key, value in sorted(self.values.items())]}


def independent_edges(paths):
    if type(paths) is not int or not 3 <= paths <= 12:
        raise ValueError('Path count within original generator domain required')
    edges = []
    for path in range(paths):
        first = 2 + 4 * path
        walk = (0, first, first + 1, first + 2, first + 3, 1)
        edges.extend(zip(walk, walk[1:]))
    return tuple(edges)


def independent_reference(signs):
    if type(signs) is not list or len(signs) != 15 or any(type(v) is not int or v not in (0, 1) for v in signs):
        raise ValueError('Exact fixed fifteen signs required')
    edges = independent_edges(3)
    rows = []
    histogram = Counter()
    total = 0
    for assignment in range(8192):
        score = 0
        for (left, right), sign in zip(edges, signs):
            a = 0 if left == 0 else (assignment >> (left - 1)) & 1
            b = 0 if right == 0 else (assignment >> (right - 1)) & 1
            score += (a ^ b) == sign
        signed = 2 * score - 15
        numerator = signed * signed + 15 * signed
        weight = numerator * numerator
        rows.append({'assignment': assignment, 'score': score, 'signed_amplitude_numerator': numerator, 'probability_numerator': weight})
        histogram[score] += 1
        total += weight
    if total != 8192 * 4020 or max(histogram) != 14 or histogram[14] != 5:
        raise AssertionError('Independent full assignment identities failed')
    optimum_weight = sum(row['probability_numerator'] for row in rows if row['score'] == 14)
    p = Fraction(optimum_weight, total)
    expected = sum(Fraction(row['score'] * row['probability_numerator'], total) for row in rows)
    if p != Fraction(8281, 411648) or expected != Fraction(2655, 268):
        raise AssertionError('Independent exact quality identities failed')
    return rows, p, expected, total


def minimum_repetitions(p, failure=Fraction(1, 100), maximum=10000):
    if type(p) is not Fraction or not 0 < p <= 1 or type(failure) is not Fraction or not 0 < failure < 1:
        raise ValueError('Exact bounded success/failure fractions required')
    if type(maximum) is not int or not 1 <= maximum <= 10000:
        raise ValueError('Repetition cap cannot be enlarged')
    if any(value.numerator.bit_length() > 256 or value.denominator.bit_length() > 256
           for value in (p, failure)):
        raise ValueError('Bounded rational repetition inputs required')
    if 1 - maximum * p > failure:
        raise ValueError('Bernoulli lower bound proves the fixed repetition cap insufficient')
    remaining = Fraction(1)
    for count in range(1, maximum + 1):
        remaining *= 1 - p
        if remaining <= failure:
            return count, remaining
    raise ValueError('Requested repetition plan exceeds fixed cap')


def exact_reference_draws(rows, total, repetitions=227, seed=20261120):
    if len(rows) != 8192 or type(repetitions) is not int or not 1 <= repetitions <= 10000 or type(seed) is not int:
        raise ValueError('Fixed full reference and bounded draw count required')
    cumulative = []
    sofar = 0
    for row in rows:
        sofar += row['probability_numerator']
        cumulative.append(sofar)
    if sofar != total:
        raise ValueError('Exact reference probability normalization differs')
    rng = random.Random(seed)
    draws = []
    for index in range(repetitions):
        position = bisect.bisect_right(cumulative, rng.randrange(total))
        row = rows[position]
        draws.append({'draw': index, 'assignment': row['assignment'], 'score': row['score']})
    accepted = [row for row in draws if row['score'] == 14]
    return {'seed': seed, 'repetitions': repetitions, 'draws': draws,
            'first_optimum': accepted[0] if accepted else None,
            'status': 'witness_found' if accepted else 'capped_failure',
            'source': 'Independent exact analytic reference law; not repaired raw state or QPU draws',
            'PRNG_or_independence_certificate': False}


def sqrt_interval(value, bits=256):
    if type(value) is not int or not 1 <= value <= 1000000 or type(bits) is not int or not 64 <= bits <= 512:
        raise ValueError('Bounded exact square-root enclosure required')
    scale = 1 << bits
    low = math.isqrt(value << (2 * bits))
    return Fraction(low, scale), Fraction(low + 1, scale)


def preparation_error(state):
    expected = {0} | {1 << i for i in range(15)} | {(1 << i) | (1 << j) for i in range(15) for j in range(i + 1, 15)}
    if set(state.values) != expected:
        raise AssertionError('Complete weight-two preparation support differs')
    low, high = sqrt_interval(4020, 256)
    inv_low, inv_high = 1 / high, 1 / low
    maximum = Fraction(0)
    for key in expected:
        weight = 2 if key.bit_count() == 2 else 15
        value = state.real_amplitude(key)
        maximum = max(maximum, abs(value - weight * inv_low), abs(value - weight * inv_high))
    # sqrt(121)=11, so l2 error is no greater than11 times max entry error.
    return 11 * maximum, maximum


def run_full(source_root, output):
    out = Path(output)
    if out.exists() or out.is_symlink():
        raise ValueError('Use a fresh output directory')
    records, ledger, incoming = read_program(source_root)
    out.mkdir(parents=True)
    state = SparseState(31)
    rotation_errors = []
    norm_product = Fraction(1)
    trace = []
    checkpoints = {}
    preparation_delta = None
    for index, row in enumerate(records):
        gate = row['gate']
        if gate == 'reset':
            if index >= 31 or state.values != {0: ONE} or state.exponent:
                raise ValueError('Only the actual initial known-zero reset block is admitted')
            continue
        if gate == 'measure':
            continue  # Complete Born marginal is computed on all full indices below.
        if gate == 'barrier':
            name = next(name for name, scope in ledger['stage_ranges'].items() if scope['barrier'] == index)
            rational, radical = state.norm_components()
            if radical or rational != norm_product:
                raise AssertionError('Exact native norm or dyadic RY norm identity failed')
            checkpoint = {'source_index': index, 'stage': name, 'support': len(state.values),
                          'denominator_exponent': state.exponent, 'raw_norm_squared': fraction_record(rational)}
            checkpoints[name] = checkpoint
            if name in {'preparation', 'sign', 'syndrome', 'decoder', 'hadamard'}:
                (out / (name + '-full-sparse-state.json')).write_text(json.dumps(state.snapshot(), separators=(',', ':')) + '\n')
            if name == 'preparation':
                preparation_delta, maximum = preparation_error(state)
                checkpoints[name]['reference_l2_error_upper'] = fraction_record(preparation_delta)
                checkpoints[name]['reference_max_entry_error_upper'] = fraction_record(maximum)
            continue
        angle = float.fromhex(row['parameters_hex'][0]) if gate == 'ry' else None
        if gate == 'ry':
            cert = rotation_certificate(angle)
            rotation_errors.append(cert['operator_error_upper'])
            norm_product *= cert['dyadic_norm_squared']
        state.apply(gate, tuple(row['qubits']), angle)
        trace.append({'source_index': index, 'gate': gate, 'support': len(state.values),
                      'denominator_exponent': state.exponent, 'cumulative_sparse_visits': state.visits})
    if sum(state.gates.values()) != 3114 or len(rotation_errors) != 57 or preparation_delta is None:
        raise AssertionError('Full actual primitive pass did not complete')
    rows, p, expected_score, total = independent_reference(incoming['signs'])
    actual = [Fraction(0)] * 8192
    garbage = {}
    joint = []
    for key in sorted(state.values):
        assignment = (key >> 15) & 8191
        auxiliary = (key & 32767) | ((key >> 28) << 15)
        probability = state.probability(key)
        actual[assignment] += probability
        garbage[auxiliary] = garbage.get(auxiliary, Fraction(0)) + probability
        joint.append({'full_index': key, 'assignment': assignment, 'auxiliary': auxiliary,
                      'probability_numerator_hex': hex(probability.numerator), 'probability_denominator_hex': hex(probability.denominator)})
    raw_mass = sum(actual)
    maximum_probability_error = max(abs(actual[row['assignment']] - Fraction(row['probability_numerator'], total)) for row in rows)
    actual_optimum = sum(actual[row['assignment']] for row in rows if row['score'] == 14)
    actual_score = sum(actual[row['assignment']] * row['score'] for row in rows)
    product = Fraction(1)
    for error in rotation_errors:
        product *= 1 + error
    numerical_state_error = product - 1
    source_reference_error = dyadic_upper(numerical_state_error + preparation_delta, 80)
    if source_reference_error > Fraction(1, 10**10):
        raise AssertionError('Predeclared source/reference TV allowance exceeded')
    p_lower = p - Fraction(1, 10**10)
    repetitions, failure = minimum_repetitions(p_lower)
    if repetitions != 227 or maximum_probability_error > Fraction(1, 10**10) or set(garbage) != {0}:
        raise AssertionError('Full unconditional output or predeclared quality check failed')
    # All final signed amplitudes share the exact sqrt(2) factor after13H.
    maximum_signed_amplitude_error = 0.0
    for row in rows:
        value = state.values.get(row['assignment'] << 15, ZERO)
        if value[0] or value[2] or value[3] != -value[1]:
            raise AssertionError('Final complete complex amplitude shape differs')
        scalar = float(Fraction(value[1], 1 << state.exponent)) * math.sqrt(2)
        reference = row['signed_amplitude_numerator'] / math.sqrt(total)
        maximum_signed_amplitude_error = max(maximum_signed_amplitude_error, abs(scalar - reference))
    if maximum_signed_amplitude_error > 2e-10:
        raise AssertionError('Full signed amplitude comparison failed without phase fitting')
    report = {'schema': 'openquantum.dqi.q31.full_literal_output.v1',
              'full_wires': 31, 'full_dimension': 1 << 31, 'actual_unitary_primitives': 3114,
              'initial_known_zero_resets': 31, 'assignment_readout_mappings': 13,
              'all_ancillary_values_marginalized': True, 'gate_fusion': False,
              'pruned_nonzero_amplitudes': 0, 'postselection_or_renormalization': False,
              'backend': 'Exact dyadic cyclotomic literal gates; enclosed numerical RY c/s only',
              'source_ndjson_sha256': SOURCE_SHA, 'source_ledger_sha256': LEDGER_SHA,
              'source_input_sha256': INPUT_SHA, 'checkpoints': checkpoints,
              'raw_norm_squared': fraction_record(raw_mass), 'raw_norm_squared_float': float(raw_mass),
              'dyadic_RY_norm_product': fraction_record(norm_product),
              'max_unconditional_probability_error': float(maximum_probability_error),
              'max_signed_amplitude_error': maximum_signed_amplitude_error,
              'auxiliary_probability': {str(key): fraction_record(value) for key, value in garbage.items()},
              'independent_exact_optimum_probability': str(p), 'raw_optimum_probability': float(actual_optimum),
              'independent_expected_score': str(expected_score), 'raw_expected_score': float(actual_score),
              'RY_evaluation_state_error_upper': fraction_record(numerical_state_error),
              'ideal_source_to_reference_state_and_TV_error_upper': fraction_record(source_reference_error),
              'ideal_source_optimum_probability_lower': fraction_record(p_lower),
              'old13_empty_slot_failure_exact_reference': str((1 - p) ** 13),
              'old13_quality_certified': False, 'matched_ideal_optimum_draws': repetitions,
              'matched_empty_slot_failure_upper': fraction_record(failure),
              'all227_QPU_draws_executed': False,
              'source_native_T_and_Tdagger_per_draw': 1302, 'unsynthesized_RY_per_draw': 57,
              'complete_operational_events_per_draw_excluding_barriers': 3158,
              'matched227_operational_events': 3158 * repetitions,
              'matched227_unitary_primitives': 3114 * repetitions,
              'matched227_native_T_Tdagger_occurrences': 1302 * repetitions,
              'matched227_unsynthesized_RY_occurrences': 57 * repetitions,
              'matched_physical_prices': None, 'old13_physical_prices_reused': False,
              'limits': {'wires': MAX_WIRES, 'entries': MAX_ENTRIES, 'visits': MAX_VISITS,
                         'coefficient_bits': MAX_COEFFICIENT_BITS, 'exponent': MAX_EXPONENT,
                         'source_buffer_bytes': MAX_BUFFER_BYTES, 'wall_seconds': MAX_WALL_SECONDS},
              'observed_sparse_visits': state.visits, 'peak_entries': state.peak_entries,
              'peak_source_buffer_envelope': state.peak_buffer_envelope,
              'source_global_zero_entries_are_implicit': True,
              'known_zero_input_only': True, 'hardware_reset_noise_or_source_synthesis_or_physical_formal_kernel_publication_acceptance': False}
    (out / 'full-output-law.json').write_text(json.dumps({'denominator_reference': total,
        'raw_marginal': [{'assignment': index, 'probability': fraction_record(value)} for index, value in enumerate(actual)],
        'reference': rows, 'joint_nonzero': joint}, separators=(',', ':')) + '\n')
    (out / 'literal-primitive-trace.json').write_text(json.dumps(trace, separators=(',', ':')) + '\n')
    (out / 'reference-model-227-draws.json').write_text(json.dumps(exact_reference_draws(rows, total), indent=2) + '\n')
    (out / 'RESULT.json').write_text(json.dumps(report, indent=2) + '\n')
    return report
