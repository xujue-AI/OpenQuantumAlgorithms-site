# SPDX-License-Identifier: MIT
"""New private qubitization-H2 input/profile contract; no scientific imports.

The tuple is the supplied full JW H2 binary64 model after the existing nuclear
identity addition. Source/data provenance is in contracts/H2_MODEL.json and
inputs/INPUTS.json. New circuits and confidence require fresh source checks;
old coefficient or circuit acceptance is not transferred.
"""
from fractions import Fraction
import math

MAX_DATA_QUBITS = 12
MAX_TERMS = 64
MAX_PHASE_BITS = 16
MAX_SOURCE_WIRES = 48
MAX_BODY_PRIMITIVES = 100_000
MAX_EXPANDED_PRIMITIVES = 10**12
MAX_OPERATOR_QUBITS = 9
MAX_STATE_QUBITS = 20
MAX_COMPLEX_ENTRIES = 2**20

_H2_HEX = (
    ('-0x1.7302f36f44cc8p-4', 'IIII'),
    ('0x1.60a1f83bf7af8p-3', 'IIIZ'),
    ('-0x1.ce57d8d07ad2ap-3', 'IIZI'),
    ('0x1.ef4215ac43de2p-4', 'IIZZ'),
    ('0x1.60a1f83bf7af8p-3', 'IZII'),
    ('0x1.59f6ae70e9930p-3', 'IZIZ'),
    ('0x1.728c0e8f31cc7p-5', 'YYYY'),
    ('0x1.728c0e8f31cc7p-5', 'XXYY'),
    ('0x1.728c0e8f31cc7p-5', 'YYXX'),
    ('0x1.728c0e8f31cc7p-5', 'XXXX'),
    ('-0x1.ce57d8d07ad28p-3', 'ZIII'),
    ('0x1.54440e79ee621p-3', 'ZIIZ'),
    ('0x1.54440e79ee620p-3', 'IZZI'),
    ('0x1.65ab7479f53e1p-3', 'ZIZI'),
    ('0x1.ef4215ac43de2p-4', 'ZZII'),
)
H2_TERMS = tuple((float.fromhex(h), label) for h, label in _H2_HEX)
H2_HF_BASIS = 5

def pair(value):
    value = value if isinstance(value, Fraction) else Fraction(value)
    return [value.numerator, value.denominator]


def fraction(value):
    if isinstance(value, Fraction):
        return value
    if isinstance(value, (list, tuple)) and len(value) == 2:
        if any(isinstance(x, bool) or not isinstance(x, int) for x in value):
            raise ValueError("rational pair requires integers")
        return Fraction(value[0], value[1])
    raise ValueError("explicit rational pair required")


def normalize_terms(terms):
    if not isinstance(terms, (list, tuple)) or not 1 <= len(terms) <= MAX_TERMS:
        raise ValueError("explicit1..64 unique Pauli terms required")
    result, seen, width = [], set(), None
    for item in terms:
        if not isinstance(item, (list, tuple)) or len(item) != 2:
            raise ValueError("coefficient/label pair required")
        coefficient, label = item
        if isinstance(coefficient, bool) or not isinstance(coefficient, (int, float)):
            raise ValueError("finite real coefficient required")
        original = coefficient
        try:
            coefficient = float(coefficient)
        except (TypeError, ValueError, OverflowError) as error:
            raise ValueError("finite binary64 coefficient required") from error
        if isinstance(original, int) and Fraction.from_float(coefficient) != Fraction(original):
            raise ValueError("exact integer coefficient is not binary64-exact")
        if not math.isfinite(coefficient) or coefficient == 0 or abs(coefficient) > 1e4:
            raise ValueError("nonzero finite bounded coefficient required")
        if not isinstance(label, str) or not 1 <= len(label) <= MAX_DATA_QUBITS or any(x not in "IXYZ" for x in label):
            raise ValueError("bounded Pauli label required")
        width = len(label) if width is None else width
        if len(label) != width or label in seen:
            raise ValueError("equal width and unique labels required")
        seen.add(label)
        result.append((coefficient, label))
    return tuple(result)


def input_record(terms):
    terms = normalize_terms(terms)
    width = len(terms[0][1])
    identity = "I" * width
    shift = next((Fraction.from_float(c) for c, p in terms if p == identity), Fraction(0))
    residual = tuple((c, p) for c, p in terms if p != identity)
    if not residual:
        raise ValueError("qubitization application requires nonidentity access")
    alpha = sum((abs(Fraction.from_float(c)) for c, _ in residual), Fraction(0))
    return {"n_data": width, "n_index": (len(residual)-1).bit_length(),
            "full_terms": [{"coefficient_hex": c.hex(), "label": p} for c, p in terms],
            "residual_terms": [[c, p] for c, p in residual], "alpha_fraction": pair(alpha),
            "identity_fraction": pair(shift), "input_is_fixed_h2": terms == H2_TERMS,
            "source_acceptance_transferred": False}


def default_request(*, energy_error=Fraction(1, 50), true_weight=Fraction(49, 50)):
    return {"energy_error": pair(energy_error), "failure": pair(Fraction(1, 100)),
            "median_failure_allowance": pair(Fraction(1, 200)),
            "access_energy_error_max": pair(Fraction(1, 5000)),
            "trial_tv_max": pair(Fraction(1, 100)),
            "decode_error_max": pair(Fraction(1, 10**10)),
            "true_ground_weight_lower": pair(true_weight), "true_gap_lower": pair(Fraction(1, 2)),
            "loaded_weight_penalty_upper": pair(Fraction(3, 100)),
            "physical_values": None, "hardware_confidence_certified": False,
            "input_model_error_included": False}


def replica_terms(copies):
    if isinstance(copies, bool) or not isinstance(copies, int) or not 1 <= copies <= 3:
        raise ValueError("bounded one..three noninteracting H2 copies required")
    residual = [(c, p) for c, p in H2_TERMS if p != "IIII"]
    identity = next(c for c, p in H2_TERMS if p == "IIII")
    terms = [(float(identity * copies), "I" * (4 * copies))]
    for site in range(copies):
        terms.extend((c, "I" * (4 * (copies-site-1)) + p + "I" * (4 * site)) for c, p in residual)
    return normalize_terms(terms)


def profiles():
    primary = {"name": "h2-b10-r45", "terms": H2_TERMS, "phase_bits": 10, "trials": 45,
               "initial_basis": H2_HF_BASIS, "request": default_request(), "numerical_requested": True,
               "molecular_growth_claim": False}
    high = {"name": "h2-b14-r45-source-only", "terms": H2_TERMS, "phase_bits": 14, "trials": 45,
            "initial_basis": H2_HF_BASIS,
            "request": {**default_request(energy_error=Fraction(1, 1000)), "source_only": True},
            "numerical_requested": False, "molecular_growth_claim": False}
    size = []
    for copies, bits, trials in ((2, 11, 75), (3, 12, 99)):
        basis = sum(H2_HF_BASIS << (4 * j) for j in range(copies))
        size.append({"name": f"h2-replica{copies}-source-only", "terms": replica_terms(copies),
                     "phase_bits": bits, "trials": trials, "initial_basis": basis,
                     "request": {**default_request(true_weight=Fraction(49, 50)**copies),
                                 "source_only": True,
                                 "loaded_ground_weight_lower": pair(Fraction(49, 50)**copies-Fraction(3, 100)),
                                 "ground_promise_scope": "noninteracting fixed H2 copies; conditional source contract"},
                     "numerical_requested": False, "molecular_growth_claim": False,
                     "ground_promise_scope": "noninteracting copies of the supplied fixed H2 residual; identity multiplied with binary64 rounding"})
    return (primary, high, *size)
