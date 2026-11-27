#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Saved-only replay of a bounded stochastic-oracle sampling experiment.

This reader never imports producer modules or executes Python saved in a
bundle.  It checks source hashes, recorded algorithm order, every measured
phase and component outcome, PCG random-stream consistency, capped failures,
and all charged oracle/reset/measurement counters.  Its scalar phase law is
derived independently from two Grover eigenphases, not the producer's FFT.
Hash closure is integrity, rather than provenance; use a separately trusted
--expected-manifest-sha256 to bind the bundle to an independently reviewed
manifest.  High-precision transcript replay is not an expanded gate run,
native rotation-synthesis check, physical-resource estimate, or mixing proof.
"""
from __future__ import annotations

# Imported script directories must not supply sibling Python modules. When
# this script is inside a saved bundle, remove that entire bundle from module
# search before importing any nonfrozen dependency. sys/os are builtin/frozen
# on the required CPython 3.12 runtime.
import sys
import os
_script_dir = os.path.realpath(os.path.dirname(__file__))
_excluded_import_roots = [_script_dir]
_possible_bundle = os.path.dirname(os.path.dirname(_script_dir))
if (os.path.basename(_script_dir) == "scripts" and os.path.basename(os.path.dirname(_script_dir)) == "code"
        and os.path.isfile(os.path.join(_possible_bundle, "manifest.json"))):
    _excluded_import_roots.append(_possible_bundle)
sys.path[:] = [entry for entry in sys.path if not any(
    os.path.realpath(entry or os.curdir) == root or os.path.realpath(entry or os.curdir).startswith(root + os.sep)
    for root in _excluded_import_roots)]

import argparse
import ast
from collections import Counter
from dataclasses import fields, is_dataclass
from functools import lru_cache
from fractions import Fraction
import hashlib
import importlib.metadata
import importlib.machinery
import json
import math
from pathlib import Path, PurePosixPath
import re
import stat
import types

import numpy as np

MANIFEST_SCHEMAS = {"openquantum.stochastic_oracle_bundle.v1"}
RUN_SCHEMA = "openquantum.capped_stochastic_chain.v1"
MAX_FILES = 256
MAX_FILE_BYTES = 16 * 1024 * 1024
MAX_TOTAL_BYTES = 64 * 1024 * 1024
MAX_MANIFEST_BYTES = 1024 * 1024
MAX_RUNS = 256
MAX_RECORDS_PER_RUN = 1024
MAX_QASM_BYTES = 8 * 1024 * 1024
MAX_QASM_QUBITS = 16
MAX_QASM_OPERATIONS = 200_000
CDF_NUMERIC_GUARD = 2e-9
SHA = re.compile(r"^[0-9a-f]{64}$")
COMMIT = re.compile(r"^[0-9a-f]{40}$")


class VerificationError(ValueError):
    """Saved data failed a structural, semantic, or integrity check."""


class _ExpectedAbort(Exception):
    def __init__(self, reason):
        self.reason = reason


def _fail(message):
    raise VerificationError(message)


def _mapping(value, label):
    if type(value) is not dict:
        _fail(f"{label} must be an ordinary object")
    return value


def _keys(value, expected, label, optional=()):
    _mapping(value, label)
    if set(value) - set(expected) - set(optional) or set(expected) - set(value):
        _fail(f"{label} has missing or unexpected fields")


def _integer(value, label, lower, upper):
    if type(value) is not int or not lower <= value <= upper:
        _fail(f"{label} must be an integer in [{lower}, {upper}]")
    return value


def _real(value, label, lower=-1e6, upper=1e6):
    if type(value) not in (int, float):
        _fail(f"{label} must be an ordinary finite number")
    try:
        result = float(value)
    except (OverflowError, ValueError):
        _fail(f"{label} is outside its finite bound")
    if not math.isfinite(result) or not lower <= result <= upper:
        _fail(f"{label} is outside [{lower}, {upper}]")
    return result


def _same(actual, expected, label, *, tolerance=2e-12):
    number = _real(actual, label, -1e12, 1e12)
    if not math.isclose(number, float(expected), rel_tol=tolerance, abs_tol=tolerance):
        _fail(f"{label} differs from independently reconstructed value")


def _list(value, label, maximum):
    if type(value) is not list or len(value) > maximum:
        _fail(f"{label} must be a bounded ordinary list")
    return value


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            _fail(f"JSON duplicate field: {key}")
        result[key] = value
    return result


def _load_json(raw, label):
    try:
        return json.loads(raw, object_pairs_hook=_unique_object,
                          parse_constant=lambda token: _fail(f"{label} contains {token}"))
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError) as error:
        raise VerificationError(f"{label} is not bounded valid JSON") from error


def _relative_name(value):
    if type(value) is not str or not value or len(value) > 240:
        _fail("Bundle filename is not a bounded string")
    if any(ord(c) < 32 or ord(c) > 126 for c in value) or "\\" in value or ":" in value:
        _fail("Bundle filename contains a forbidden character")
    path = PurePosixPath(value)
    if path.is_absolute() or value != path.as_posix() or any(p in ("", ".", "..") for p in value.split("/")):
        _fail("Bundle filename is not a canonical relative path")
    return path


def _root(path):
    supplied = Path(path).absolute()
    # Reject a symlink at every existing ancestor, including the bundle root.
    for candidate in (supplied, *supplied.parents):
        if candidate.is_symlink():
            _fail("Bundle root or ancestor is a symlink")
    if not supplied.is_dir():
        _fail("Bundle root is not an existing directory")
    return supplied


def _read_regular(root, relative, maximum):
    path = root.joinpath(*_relative_name(relative).parts)
    for ancestor in path.parents:
        if ancestor == root.parent:
            break
        if ancestor.is_symlink():
            _fail("Bundle file has a symlink ancestor")
    try:
        mode = path.lstat().st_mode
        if not stat.S_ISREG(mode) or path.is_symlink():
            _fail("Bundle entry is not a regular, nonsymlink file")
        size = path.stat().st_size
        if size > maximum:
            _fail("Bundle entry exceeds its byte admission cap")
        # nofollow protects the final path if it changes after lstat.
        fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
        with os.fdopen(fd, "rb") as stream:
            if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
                _fail("Bundle entry changed to a nonregular file")
            raw = stream.read(maximum + 1)
        if len(raw) > maximum or len(raw) != size:
            _fail("Bundle entry changed size or exceeded its admission cap")
        return raw
    except OSError as error:
        raise VerificationError("Bundle entry is unreadable or missing") from error


def load_bundle(path, expected_manifest_sha256=None):
    root = _root(path)
    manifest_raw = _read_regular(root, "manifest.json", MAX_MANIFEST_BYTES)
    manifest_sha = hashlib.sha256(manifest_raw).hexdigest()
    if expected_manifest_sha256 is not None:
        if type(expected_manifest_sha256) is not str or not SHA.fullmatch(expected_manifest_sha256):
            _fail("Expected manifest SHA256 is malformed")
        if expected_manifest_sha256 != manifest_sha:
            _fail("Manifest differs from separately supplied trusted SHA256")
    manifest = _mapping(_load_json(manifest_raw, "manifest"), "manifest")
    for key in ("schema", "files", "environment", "source_commit", "settings"):
        if key not in manifest:
            _fail(f"Manifest is missing {key}")
    if manifest["schema"] not in MANIFEST_SCHEMAS:
        _fail("Unknown saved bundle schema")
    commit = _mapping(manifest["source_commit"], "source commit scope")
    _keys(commit, {"base_commit", "scope"}, "source commit scope")
    if type(commit["base_commit"]) is not str or not COMMIT.fullmatch(commit["base_commit"]):
        _fail("Manifest base commit is not an exact 40-character identity")
    if commit["scope"] not in {"base_checkout_only_uncommitted_source_snapshots_hashed",
                                "declared_source_base_only_snapshots_hashed"}:
        _fail("Manifest incorrectly identifies uncommitted staged source as committed source")
    _mapping(manifest["environment"], "environment")
    _mapping(manifest["settings"], "settings")
    entries = _mapping(manifest["files"], "manifest files")
    if not 1 <= len(entries) <= MAX_FILES or "manifest.json" in entries:
        _fail("Manifest file-count or self-reference admission failed")
    saved, admitted_total = {}, 0
    for name, info in entries.items():
        _relative_name(name)
        _keys(info, {"sha256", "bytes"}, f"manifest entry {name}")
        if type(info["sha256"]) is not str or not SHA.fullmatch(info["sha256"]):
            _fail("Manifest entry has malformed SHA256")
        expected_size = _integer(info["bytes"], "manifest size", 0, MAX_FILE_BYTES)
        admitted_total += expected_size
        if admitted_total > MAX_TOTAL_BYTES:
            _fail("Bundle exceeds total byte admission cap")
        raw = _read_regular(root, name, MAX_FILE_BYTES)
        if len(raw) != expected_size or hashlib.sha256(raw).hexdigest() != info["sha256"]:
            _fail(f"Bundle hash or size mismatch: {name}")
        saved[name] = raw
    # The complete artifact tree must be declared, without hidden extra files.
    observed = set()
    directory_count = 0
    for current, subdirs, files in os.walk(root, followlinks=False):
        directory_count += 1
        if directory_count > MAX_FILES * 2:
            _fail("Bundle exceeds directory admission cap")
        for dirname in subdirs:
            if Path(current, dirname).is_symlink():
                _fail("Bundle contains a symlink directory")
        for filename in files:
            name = Path(current, filename).relative_to(root).as_posix()
            if name != "manifest.json":
                _relative_name(name)
                observed.add(name)
            if len(observed) > MAX_FILES:
                _fail("Bundle exceeds observed file admission cap")
    if observed != set(entries):
        _fail("Bundle contains undeclared or missing files")
    if "experiment.json" not in saved:
        _fail("Bundle contains no experiment.json")
    experiment = _mapping(_load_json(saved["experiment.json"], "experiment"), "experiment")
    return manifest, experiment, saved, manifest_sha


@lru_cache(maxsize=14)
def independent_phase_law(phase_bits):
    """Two-eigenphase Dirichlet law for p=3/4, in QPE integer order."""
    width = _integer(phase_bits, "phase bits", 1, 14)
    size = 1 << width
    y = np.arange(size, dtype=float) / size
    theta = math.asin(math.sqrt(0.75)) / math.pi
    def eigenphase(phase):
        d = phase - y
        return (np.sinc(size * d) / np.sinc(d))**2
    weights = (eigenphase(theta) + eigenphase(1 - theta)) / 2
    if np.any(weights < 0) or abs(float(weights.sum()) - 1) > 2e-9:
        _fail("Independent phase law lost normalization")
    weights /= weights.sum()
    weights.setflags(write=False)
    return weights


def _decode_signed(code, bits):
    _integer(code, "fixed-point code", 0, (1 << bits) - 1)
    return code - (1 << bits) if code & (1 << (bits - 1)) else code


def _encode(x, arithmetic):
    scaled = Fraction(x) * (1 << arithmetic["fractional_bits"])
    lower = -(1 << (arithmetic["x_bits"] - 1))
    if scaled.denominator != 1 or not lower <= scaled.numerator < -lower:
        _fail("Controller point is outside the declared exact fixed-point grid")
    return scaled.numerator % (1 << arithmetic["x_bits"])


def _config(run):
    arithmetic = _mapping(run["arithmetic"], "arithmetic")
    _keys(arithmetic, {"x_bits", "fractional_bits", "value_bits", "max_operations"}, "arithmetic")
    w = _integer(arithmetic["x_bits"], "input bits", 1, 8)
    _integer(arithmetic["fractional_bits"], "fractional bits", 0, w - 1)
    _integer(arithmetic["value_bits"], "gradient bits", w + 3, 16)
    _integer(arithmetic["max_operations"], "source operation cap", 1, 200_000)
    estimator = _mapping(run["estimator"], "estimator")
    _keys(estimator, {"batch_factor", "post_bits", "max_level", "max_phase_bits",
                      "max_median_repetitions", "max_oracle_calls"}, "estimator")
    for key, lower, upper in (("batch_factor", 1, 32), ("post_bits", 1, 10),
                              ("max_level", 1, 12), ("max_phase_bits", 1, 14),
                              ("max_median_repetitions", 1, 1001), ("max_oracle_calls", 1, 100_000_000)):
        _integer(estimator[key], key, lower, upper)
    controller = _mapping(run["controller"], "controller")
    _keys(controller, {"steps", "epoch", "eta", "initial_x"}, "controller")
    _integer(controller["steps"], "steps", 1, 64)
    _integer(controller["epoch"], "epoch", 1, 64)
    _real(controller["eta"], "eta", 1e-9, 0.5)
    _real(controller["initial_x"], "initial point", -1000, 1000)
    _encode(controller["initial_x"], arithmetic)
    return arithmetic, estimator, controller


def _mean_plan(delta, s, estimator):
    magnitude, k = abs(delta), 1 << estimator["post_bits"]
    target, decoding = s / 4, 2 * magnitude / k
    if target <= decoding:
        raise _ExpectedAbort("decoding_precision_cap")
    epsilon = (target - decoding) / (4 * magnitude)
    width = 1
    while math.pi / (1 << width) + math.pi**2 / (1 << (2 * width)) > epsilon:
        width += 1
        if width > estimator["max_phase_bits"]:
            raise _ExpectedAbort("phase_precision_cap")
    failure = (s / (12 * magnitude))**6
    count = max(1, math.ceil(math.log(1 / failure) / (2 * (8 / math.pi**2 - 0.5)**2)))
    count += count % 2 == 0
    if count > estimator["max_median_repetitions"]:
        raise _ExpectedAbort("median_repetition_cap")
    return {"phase_bits": width, "repetitions": count, "target_error": target,
            "delta_failure": failure, "decoding_error_bound": decoding,
            "phase_error_bound": 4 * magnitude * (math.pi / (1 << width) + math.pi**2 / (1 << (2 * width))),
            "oracle_calls": count * (4 + 8 * ((1 << width) - 1))}


COUNTER_KEYS = {"oracle_calls", "full_gradient_evaluations", "qpe_repetitions", "grover_iterates",
                "qpe_clock_measurements", "classical_oracle_samples", "gaussian_draws",
                "quantized_updates", "reset_qubits", "qpe_invocations", "maximum_live_qubits",
                "gradient_readout_bits", "seed_readout_bits", "classical_input_x_gates",
                "classical_index_x_gates", "classical_index_h_gates"}

MCX_QUALIFIED_COUNTS = {3: 31, 4: 105, 5: 211, 6: 339, 7: 541,
                        8: 817, 9: 1133, 10: 1489, 11: 1885, 12: 2321}


def _gradient_signature(arithmetic):
    """Independent count of the literal modular-affine carry operations."""
    counts = Counter()
    width, output, frac = (arithmetic[k] for k in ("x_bits", "value_bits", "fractional_bits"))
    for shift, controls in ([(j, 1) for j in range(width)] + [(j + 1, 2) for j in range(width)]
                            + [(frac, 0), (frac + 2, 1)]):
        for carry in range(output - shift):
            counts[controls + carry] += 1
    return counts


def _gradient_source_count(arithmetic):
    return sum(_gradient_signature(arithmetic).values())


def _sampler_lowering_bound(x_code, r_code, arithmetic):
    counts = _gradient_signature(arithmetic)
    try:
        gradient = sum(n * (1 if c <= 2 else MCX_QUALIFIED_COUNTS[c]) for c, n in counts.items())
        output = arithmetic["value_bits"]
        equality = MCX_QUALIFIED_COUNTS[output]
    except KeyError:
        raise _ExpectedAbort("sampler_source_cap")
    delta_units = _decode_signed(x_code, arithmetic["x_bits"]) - _decode_signed(r_code, arithmetic["x_bits"])
    encoded = (3 * delta_units) % (1 << output)
    mask = ((1 << output) - 1) ^ encoded
    a = (4 * gradient + 2 * x_code.bit_count() + 4 * (x_code ^ r_code).bit_count()
         + 4 * mask.bit_count() + 2 * equality + 6)
    # The controller preflights the actual controlled implementation before
    # compressed simulation. Its 31-gate MCX plus 12 ordinary gates costs 43.
    return 2 * a + 43


def _template_counts(x_code, r_code, arithmetic):
    signature = _gradient_signature(arithmetic)
    try:
        gradient = sum(n * (1 if controls <= 2 else MCX_QUALIFIED_COUNTS[controls])
                       for controls, n in signature.items())
        equality = MCX_QUALIFIED_COUNTS[arithmetic["value_bits"]]
    except KeyError:
        _fail("Template requests unqualified MCX controls")
    output = arithmetic["value_bits"]
    delta = _decode_signed(x_code, arithmetic["x_bits"]) - _decode_signed(r_code, arithmetic["x_bits"])
    if not delta:
        _fail("A template has zero control-variate displacement")
    mask = ((1 << output) - 1) ^ ((3 * delta) % (1 << output))
    single_gate_overhead = 2 * x_code.bit_count() + 4 * (x_code ^ r_code).bit_count() + 4 * mask.bit_count() + 6
    source_a = 4 * sum(signature.values()) + single_gate_overhead + 2
    standard_a = 4 * gradient + single_gate_overhead + 2 * equality
    source_cq, standard_cq = 2 * source_a + 13, 2 * standard_a + 43
    if standard_cq > arithmetic["max_operations"]:
        _fail("Resource template exceeds actual controlled-Q lowering admission")
    return {"x_code": x_code, "reference_code": r_code,
            "A_source_operations": source_a, "CQ_source_operations": source_cq,
            "A_standard_operations": standard_a, "CQ_standard_operations": standard_cq,
            "gradient_calls_per_A": 4, "gradient_calls_per_CQ": 8,
            "qualification": "pinned noaux_v24 gatewise composition, no optimization or native synthesis"}


class _Replay:
    def __init__(self, run):
        self.run = run
        self.arithmetic, self.estimator, self.controller = _config(run)
        work = _mapping(run["work"], "work ledger")
        _keys(work, COUNTER_KEYS | {"records"}, "work ledger")
        self.records = _list(work["records"], "work records", MAX_RECORDS_PER_RUN)
        self.at = 0
        self.count = {key: 0 for key in COUNTER_KEYS}
        self.rng = np.random.default_rng(_integer(run["seed"], "seed", 0, 2**63 - 1))
        self.q = self.arithmetic["x_bits"] + 1 + self.arithmetic["value_bits"]
        self.ambiguous_phase_draws = 0

    def next(self, kind):
        if self.at >= len(self.records):
            _fail(f"Missing {kind} record")
        record = _mapping(self.records[self.at], f"record {self.at}")
        if record.get("kind") != kind:
            _fail(f"Expected {kind} at record {self.at}")
        self.at += 1
        return record

    def reserve(self, calls):
        if self.count["oracle_calls"] + calls > self.estimator["max_oracle_calls"]:
            raise _ExpectedAbort("oracle_operation_cap")
        self.count["oracle_calls"] += calls

    def live(self, qubits):
        self.count["maximum_live_qubits"] = max(self.count["maximum_live_qubits"], qubits)

    def full_gradient(self, x):
        if self.count["oracle_calls"] + 2 > self.estimator["max_oracle_calls"]:
            raise _ExpectedAbort("oracle_operation_cap")
        if _gradient_source_count(self.arithmetic) > self.arithmetic["max_operations"]:
            raise _ExpectedAbort("arithmetic_source_cap")
        self.reserve(2)
        record = self.next("full_gradient")
        _keys(record, {"kind", "x", "components", "value", "gradient_calls"}, "full-gradient record")
        _same(record["x"], x, "full-gradient point")
        parts = _list(record["components"], "full-gradient components", 2)
        if len(parts) != 2:
            _fail("Full-gradient refresh omitted a component")
        expected = [Fraction(x) + 1, 3 * Fraction(x) - 3]
        for value, answer in zip(parts, expected):
            if type(value) is not str or len(value) > 64:
                _fail("Component fraction is not a bounded string")
            try:
                observed = Fraction(value)
            except (ValueError, ZeroDivisionError):
                _fail("Component fraction is malformed")
            if observed != answer:
                _fail("Full-gradient component differs from independent affine answer")
        if _integer(record["gradient_calls"], "full-gradient charged calls", 2, 2) != 2:
            _fail("Full-gradient refresh must charge two gradient calls")
        gradient = float(sum(expected) / 2)
        _same(record["value"], gradient, "full-gradient value")
        self.count["full_gradient_evaluations"] += 1
        self.count["reset_qubits"] += 2 * self.q
        self.count["gradient_readout_bits"] += 2 * self.arithmetic["value_bits"]
        self.count["classical_input_x_gates"] += 2 * _encode(x, self.arithmetic).bit_count()
        self.count["classical_index_x_gates"] += 1
        self.live(self.q)
        return gradient

    def component_sample(self, x, reference, reference_gradient):
        if self.count["oracle_calls"] + 2 > self.estimator["max_oracle_calls"]:
            raise _ExpectedAbort("oracle_operation_cap")
        x_code, r_code = _encode(x, self.arithmetic), _encode(reference, self.arithmetic)
        if 2 * _gradient_source_count(self.arithmetic) + (x_code ^ r_code).bit_count() > self.arithmetic["max_operations"]:
            raise _ExpectedAbort("arithmetic_source_cap")
        self.reserve(2)
        record = self.next("classical_component_sample")
        _keys(record, {"kind", "seed", "x_code", "reference_code", "difference_units", "value", "gradient_calls"},
              "component sample")
        seed = int(self.rng.integers(0, 2))
        if _integer(record["seed"], "component seed", 0, 1) != seed:
            _fail("Component seed differs from fresh saved PCG stream")
        code_max = (1 << self.arithmetic["x_bits"]) - 1
        saved_x = _integer(record["x_code"], "component input code", 0, code_max)
        saved_r = _integer(record["reference_code"], "component reference code", 0, code_max)
        if saved_x != _encode(x, self.arithmetic) or saved_r != _encode(reference, self.arithmetic):
            _fail("Component sample uses different x/reference codes")
        delta = Fraction(x) - Fraction(reference)
        difference = (1 + 2 * seed) * delta
        units = int(difference * (1 << self.arithmetic["fractional_bits"]))
        signed_limit = 1 << (self.arithmetic["value_bits"] - 1)
        difference_units = _integer(record["difference_units"], "component difference units", -signed_limit, signed_limit - 1)
        charged = _integer(record["gradient_calls"], "component charged calls", 2, 2)
        if difference_units != units or charged != 2:
            _fail("Same-seed component arithmetic or charged calls differ")
        value = float(Fraction(reference_gradient) + difference)
        _same(record["value"], value, "component control-variate value")
        self.count["classical_oracle_samples"] += 1
        self.count["reset_qubits"] += self.q
        self.count["gradient_readout_bits"] += self.arithmetic["value_bits"]
        self.count["seed_readout_bits"] += 1
        self.count["classical_input_x_gates"] += x_code.bit_count() + (x_code ^ r_code).bit_count()
        self.count["classical_index_h_gates"] += 1
        self.live(self.q)
        return value

    def quantum_mean(self, x, reference, reference_gradient, s):
        plan = _mean_plan(x - reference, s, self.estimator)
        if self.count["oracle_calls"] + plan["oracle_calls"] > self.estimator["max_oracle_calls"]:
            raise _ExpectedAbort("oracle_operation_cap")
        if _sampler_lowering_bound(_encode(x, self.arithmetic), _encode(reference, self.arithmetic), self.arithmetic) > self.arithmetic["max_operations"]:
            raise _ExpectedAbort("sampler_source_cap")
        self.reserve(plan["oracle_calls"])
        record = self.next("quantum_mean")
        _keys(record, {"kind", "x_code", "reference_code", "plan", "phase_outcomes", "median_key", "value", "simulation"},
              "quantum-mean record")
        if record["simulation"] != "constructed_clean_subspace_fft":
            _fail("High-precision phase transcript has an unsupported simulation claim")
        code_max = (1 << self.arithmetic["x_bits"]) - 1
        saved_x = _integer(record["x_code"], "quantum input code", 0, code_max)
        saved_r = _integer(record["reference_code"], "quantum reference code", 0, code_max)
        if saved_x != _encode(x, self.arithmetic) or saved_r != _encode(reference, self.arithmetic):
            _fail("Quantum mean uses different x/reference codes")
        _keys(record["plan"], set(plan), "quantum-mean plan")
        for key, answer in plan.items():
            if type(answer) is int:
                if type(record["plan"][key]) is not int or record["plan"][key] != answer:
                    _fail(f"Quantum-mean {key} allocation differs")
            else:
                _same(record["plan"][key], answer, f"Quantum-mean {key}", tolerance=2e-14)
        outcomes = _list(record["phase_outcomes"], "phase outcomes", self.estimator["max_median_repetitions"])
        count, size = plan["repetitions"], 1 << plan["phase_bits"]
        if len(outcomes) != count:
            _fail("Quantum-mean transcript omitted median repetitions")
        outcomes = [_integer(y, "phase outcome", 0, size - 1) for y in outcomes]
        # np.random.Generator.choice(p=...) consumes one uniform per draw.
        # Check membership with an explicit numerical boundary allowance.
        uniforms = self.rng.random(count)
        cdf = np.cumsum(independent_phase_law(plan["phase_bits"]))
        cdf /= cdf[-1]
        for y, uniform in zip(outcomes, uniforms):
            lower, upper = (float(cdf[y - 1]) if y else 0.0), float(cdf[y])
            if not lower - CDF_NUMERIC_GUARD <= uniform <= upper + CDF_NUMERIC_GUARD:
                _fail("Saved phase outcome differs from independent PCG/CDF replay")
            if min(abs(uniform - lower), abs(uniform - upper)) <= CDF_NUMERIC_GUARD:
                self.ambiguous_phase_draws += 1
        k = 1 << self.estimator["post_bits"]
        keys = sorted(math.floor(k * math.sin(math.pi * min(y, size - y) / size)**2 + 0.5) for y in outcomes)
        median = keys[count // 2]
        if type(record["median_key"]) is not int or record["median_key"] != median:
            _fail("Saved median key differs from measured phase outcomes")
        value = reference_gradient + (x - reference) * (4 * median / k - 1)
        _same(record["value"], value, "quantum-mean decoded value")
        self.count["qpe_invocations"] += 1
        self.count["qpe_repetitions"] += count
        self.count["grover_iterates"] += count * (size - 1)
        self.count["qpe_clock_measurements"] += count * plan["phase_bits"]
        live = self.q + 3 + plan["phase_bits"]
        self.live(live)
        self.count["reset_qubits"] += count * live
        return value

    def plus(self, x, reference, reference_gradient, s):
        first = self.quantum_mean(x, reference, reference_gradient, s)
        second = self.component_sample(x, reference, reference_gradient)
        lvar = 3 * abs(x - reference)
        threshold = s / 4 + 16 * lvar**3 / s**2
        accepted = abs(first - second) <= threshold
        third = None if accepted else self.component_sample(x, reference, reference_gradient)
        record = self.next("qme_plus")
        fields = {"kind", "candidate", "s", "accepted", "threshold", "second_sample", "value"}
        if not accepted:
            fields.add("third_sample")
        _keys(record, fields, "QME+ record")
        if type(record["accepted"]) is not bool or record["accepted"] != accepted:
            _fail("Published QME+ threshold decision differs")
        for key, answer in (("candidate", first), ("s", s), ("threshold", threshold), ("second_sample", second)):
            _same(record[key], answer, f"QME+ {key}")
        value = first if accepted else third
        if third is not None:
            _same(record["third_sample"], third, "Fresh QME+ third sample")
        _same(record["value"], value, "QME+ output")
        return value

    def gradient(self, x, reference, reference_gradient):
        delta = x - reference
        if delta == 0:
            record = self.next("degenerate_control_variate")
            _keys(record, {"kind", "value"}, "degenerate control variate")
            _same(record["value"], reference_gradient, "Degenerate control-variate value")
            return reference_gradient
        sigma = 3 * abs(delta) / self.estimator["batch_factor"]
        mu0 = self.plus(x, reference, reference_gradient, sigma / 10)
        level = int(self.rng.geometric(0.5))
        record = self.next("geometric_level")
        _keys(record, {"kind", "level", "tail_probability", "mu0_already_paid"}, "geometric level")
        if type(record["level"]) is not int or record["level"] != level:
            _fail("Geometric level differs from saved fresh PCG stream")
        if record["mu0_already_paid"] is not True:
            _fail("Geometric tail discarded the already-paid base estimator")
        _same(record["tail_probability"], 2**(-self.estimator["max_level"]), "Capped geometric tail")
        if level > self.estimator["max_level"]:
            raise _ExpectedAbort("geometric_level_cap")
        muj = self.plus(x, reference, reference_gradient, 2**(-3 * level / 4) * sigma / 10)
        mujm1 = self.plus(x, reference, reference_gradient, 2**(-3 * (level - 1) / 4) * sigma / 10)
        value = mu0 + 2**level * (muj - mujm1)
        record = self.next("multilevel_result")
        _keys(record, {"kind", "level", "mu0", "muj", "mujm1", "value", "uncapped_unbiasedness_claim"}, "multilevel result")
        if _integer(record["level"], "multilevel level", 1, self.estimator["max_level"]) != level or record["uncapped_unbiasedness_claim"] is not False:
            _fail("Multilevel result changed its level or claims uncapped unbiasedness")
        for key, answer in (("mu0", mu0), ("muj", muj), ("mujm1", mujm1), ("value", value)):
            _same(record[key], answer, f"Multilevel {key}")
        return value

    def finish_counters(self):
        if self.at != len(self.records):
            _fail("Transcript contains unconsumed or extra work records")
        for key, answer in self.count.items():
            saved = self.run["work"][key]
            if type(saved) is not int or saved != answer:
                _fail(f"Work counter {key} differs from complete replay")


def verify_run(run):
    _keys(run, {"schema", "seed", "controller", "arithmetic", "estimator", "status", "abort_reason",
               "final_x", "trace", "work", "cpu_seconds", "wall_seconds", "analytic_continuous_target",
               "uncapped_unbiasedness_or_continuous_mixing_claim"}, "run")
    if run["schema"] != RUN_SCHEMA:
        _fail("Unknown saved chain schema")
    if run["uncapped_unbiasedness_or_continuous_mixing_claim"] is not False:
        _fail("Capped finite output incorrectly claims uncapped unbiasedness or continuous mixing")
    if run["analytic_continuous_target"] != {"mean": 0.5, "variance": 0.5}:
        _fail("Saved target parameters differ from the independently specified Gaussian")
    _real(run["cpu_seconds"], "CPU seconds", 0, 86400)
    _real(run["wall_seconds"], "wall seconds", 0, 86400)
    replay = _Replay(run)
    trace = _list(run["trace"], "controller trace", replay.controller["steps"])
    x, reference = float(replay.controller["initial_x"]), float(replay.controller["initial_x"])
    status, reason, at = "completed", None, 0
    try:
        reference_gradient = replay.full_gradient(reference)
        for k in range(replay.controller["steps"]):
            refresh = k % replay.controller["epoch"] == 0
            if refresh:
                reference = x
                reference_gradient = replay.full_gradient(x)
                gradient = reference_gradient
            else:
                gradient = replay.gradient(x, reference, reference_gradient)
            if at >= len(trace):
                _fail("Missing controller update record")
            row = _mapping(trace[at], "controller update")
            fields = {"k", "x", "reference", "reference_gradient", "refresh", "gradient", "normal",
                      "raw_next", "rounded_units", "outcome"}
            if row.get("outcome") == "updated":
                fields.add("next_x")
            _keys(row, fields, "controller update")
            if type(row["k"]) is not int or row["k"] != k or type(row["refresh"]) is not bool or row["refresh"] != refresh:
                _fail("Controller iteration or refresh order changed")
            for key, answer in (("x", x), ("reference", reference), ("reference_gradient", reference_gradient), ("gradient", gradient)):
                _same(row[key], answer, f"Controller {key}")
            normal = float(replay.rng.normal())
            _same(row["normal"], normal, "Fresh Gaussian increment", tolerance=1e-14)
            replay.count["gaussian_draws"] += 1
            raw = x - replay.controller["eta"] * gradient + math.sqrt(2 * replay.controller["eta"]) * normal
            _same(row["raw_next"], raw, "LMC raw update")
            units = math.floor(raw * (1 << replay.arithmetic["fractional_bits"]) + 0.5)
            if type(row["rounded_units"]) is not int or row["rounded_units"] != units:
                _fail("Finite-grid nearest-point rounding changed")
            lower = -(1 << (replay.arithmetic["x_bits"] - 1))
            at += 1
            if not lower <= units < -lower:
                if row["outcome"] != "domain_exit":
                    _fail("Out-of-domain update was clamped or retained")
                status, reason = "aborted", "domain_exit"
                break
            if row["outcome"] != "updated":
                _fail("Admitted finite-grid update was incorrectly stopped")
            x = units / (1 << replay.arithmetic["fractional_bits"])
            _same(row["next_x"], x, "Rounded next point")
            replay.count["quantized_updates"] += 1
    except _ExpectedAbort as error:
        status, reason = "aborted", error.reason
        if at >= len(trace):
            _fail("Missing explicit capped-controller failure record")
        row = _mapping(trace[at], "capped failure")
        _keys(row, {"k", "x", "reference", "outcome"}, "capped failure")
        if _integer(row["k"], "aborted iteration", 0, replay.controller["steps"] - 1) != at or row["outcome"] != reason:
            _fail("Recorded abort does not match the independently exhausted cap")
        _same(row["x"], x, "Aborted controller point")
        _same(row["reference"], reference, "Aborted controller reference")
        at += 1
    if at != len(trace) or run["status"] != status or run["abort_reason"] != reason:
        _fail("Controller termination or retained trace differs from replay")
    if status == "completed":
        if at != replay.controller["steps"]:
            _fail("Completed chain omitted prescribed iterations")
        _same(run["final_x"], x, "Completed output point")
    elif run["final_x"] is not None:
        _fail("Aborted chain reports a completed sample")
    replay.finish_counters()
    return {"seed": run["seed"], "status": status, "abort_reason": reason,
            "work": replay.count, "cdf_boundary_ambiguous_draws": replay.ambiguous_phase_draws}


def _primitive_checks(checks, settings):
    checks = _list(checks, "primitive law checks", 128)
    estimator = settings["estimator"]
    requested_widths = [2, 3]
    for level in range(estimator["max_level"] + 1):
        s = 1.5 * 2**(-3 * level / 4) / (10 * estimator["batch_factor"])
        try:
            requested_widths.append(_mean_plan(0.5, s, estimator)["phase_bits"])
        except _ExpectedAbort:
            _fail("Primitive-law settings exhaust the declared precision cap")
    if [item.get("phase_bits") for item in checks if type(item) is dict] != requested_widths:
        _fail("Primitive checks omitted or reordered a source/precision setting")
    for index, item in enumerate(checks):
        fields = {"phase_bits", "x_code", "reference_code", "arithmetic", "probabilities", "expected_probabilities",
                  "max_error", "source_num_qubits", "expanded_source_simulated"}
        if index >= 2:
            fields.add("observed_single_law_TV")
        _keys(item, fields, "primitive law check")
        code_max = (1 << settings["arithmetic"]["x_bits"]) - 1
        if _integer(item["x_code"], "primitive input code", 0, code_max) != 1 or _integer(item["reference_code"], "primitive reference code", 0, code_max) != 0:
            _fail("Primitive check changes the declared source input/reference")
        _deep_same(item["arithmetic"], settings["arithmetic"], "primitive arithmetic")
        width = _integer(item["phase_bits"], "primitive phase width", 1, 14)
        source_qubits = settings["arithmetic"]["x_bits"] + settings["arithmetic"]["value_bits"] + 4 + width
        if type(item["source_num_qubits"]) is not int or item["source_num_qubits"] != source_qubits:
            _fail("Primitive check changes source register width")
        if type(item["expanded_source_simulated"]) is not bool or item["expanded_source_simulated"] != (index < 2):
            _fail("High-precision check incorrectly claims expanded source simulation")
        if index < 2 and source_qubits > 16:
            _fail("Expanded source check exceeds the distinct dense-simulation cap")
        probabilities = _list(item["probabilities"], "primitive probabilities", 1 << width)
        if len(probabilities) != 1 << width:
            _fail("Primitive phase probability vector has incorrect dimension")
        observed = np.array([_real(v, "primitive probability", 0, 1) for v in probabilities])
        expected = independent_phase_law(width)
        error = float(np.max(abs(observed - expected)))
        if abs(float(observed.sum()) - 1) > 2e-9 or error > 2e-9:
            _fail("Saved primitive law differs from independent signed-Grover QPE")
        if "max_error" in item:
            _same(item["max_error"], error, "Primitive maximum discrepancy", tolerance=2e-9)
        if "expected_probabilities" in item:
            supplied = _list(item["expected_probabilities"], "supplied expected probabilities", 1 << width)
            if len(supplied) != len(expected) or any(abs(_real(v, "supplied probability", 0, 1) - e) > 2e-9 for v, e in zip(supplied, expected)):
                _fail("Saved expected probabilities are not independent phase probabilities")
            supplied_array = np.array(supplied, dtype=float)
            actual_error = float(np.max(abs(observed - supplied_array)))
            _same(item["max_error"], actual_error, "Recorded primitive maximum discrepancy", tolerance=2e-12)
            if "observed_single_law_TV" in item:
                _same(item["observed_single_law_TV"], float(np.sum(abs(observed - supplied_array)) / 2),
                      "Recorded single-law variation", tolerance=2e-12)
    return len(checks)


def _resource_summary(runs, arithmetic):
    """Gatewise composition from independent carry/equality/clock counts."""
    signature = _gradient_signature(arithmetic)
    try:
        gradient_bound = sum(n * (1 if controls <= 2 else MCX_QUALIFIED_COUNTS[controls])
                             for controls, n in signature.items())
    except KeyError:
        _fail("Gradient composition has an unqualified MCX control size")
    templates, totals, observed = {}, [], Counter()
    for run in runs:
        operations = 0
        for record in run["work"]["records"]:
            if record["kind"] in ("full_gradient", "classical_component_sample"):
                operations += 2 * gradient_bound
            if record["kind"] != "quantum_mean":
                continue
            pair = record["x_code"], record["reference_code"]
            if pair not in templates:
                templates[pair] = _template_counts(*pair, arithmetic)
            item = templates[pair]
            width, repeats = record["plan"]["phase_bits"], record["plan"]["repetitions"]
            clock = 2 * width + 5 * width * (width - 1) // 2 + 3 * (width // 2)
            operations += repeats * (item["A_standard_operations"] + ((1 << width) - 1) * item["CQ_standard_operations"] + clock)
        work = run["work"]
        operations += sum(work[key] for key in ("classical_input_x_gates", "classical_index_x_gates", "classical_index_h_gates",
                         "reset_qubits", "gradient_readout_bits", "seed_readout_bits", "qpe_clock_measurements"))
        totals.append({"seed": run["seed"], "status": run["status"], "primitive_operations_with_resets_and_readout": operations,
                       "oracle_calls": work["oracle_calls"], "maximum_live_qubits": work["maximum_live_qubits"],
                       "CPU_seconds": run["cpu_seconds"], "wall_seconds": run["wall_seconds"]})
        observed.update({key: work[key] for key in COUNTER_KEYS})
    observed["maximum_live_qubits"] = max(r["work"]["maximum_live_qubits"] for r in runs)
    return {"scope": "finite whole-run standard-gate composition including stopped work", "observed_work_totals": dict(observed),
            "gradient_standard_operations": gradient_bound, "templates": list(templates.values()), "runs": totals,
            "mean_primitive_operations_including_aborts": sum(v["primitive_operations_with_resets_and_readout"] for v in totals) / len(totals),
            "aggregate_oracle_calls": sum(v["oracle_calls"] for v in totals),
            "quantum_gate_work_simulated_expanded": False, "native_Clifford_T_synthesis_executed": False,
            "surface_code_baseline": "frozen existing project baseline; this new workload has not been synthesized or mapped",
            "physical_resource_estimated": False,
            "exclusions": ["native rotation/Toffoli realization, layout, scheduling, factories and surface-code physical cost remain open",
                "CPU time is the actual local ideal simulator/controller time, not hardware feed-forward latency",
                "no generic N,d component access, QRAM or large-instance quantum speedup is claimed"]}


ADMISSION_LABELS = ("domain_exit", "arithmetic_source_cap", "sampler_source_cap", "controlled_template_cap",
                    "phase_precision_cap", "decoding_precision_cap", "oracle_operation_cap")


def _admission_checks(examples):
    examples = _list(examples, "supplementary admission examples", len(ADMISSION_LABELS))
    if [item.get("label") for item in examples if type(item) is dict] != list(ADMISSION_LABELS):
        _fail("Supplementary admission examples omit, duplicate or reorder a prescribed case")
    reports = []
    for item in examples:
        _keys(item, {"label", "run"}, "supplementary admission example")
        report = verify_run(item["run"])
        expected = "sampler_source_cap" if item["label"] == "controlled_template_cap" else item["label"]
        if report["status"] != "aborted" or report["abort_reason"] != expected:
            _fail("Supplementary admission label does not match its independently replayed stop")
        reports.append({"label": item["label"], **report})
    return reports


def _jsonable(value):
    if is_dataclass(value):
        return {f.name: _jsonable(getattr(value, f.name)) for f in fields(value)}
    if isinstance(value, np.ndarray):
        return _jsonable(value.tolist())
    if isinstance(value, np.generic):
        return _jsonable(value.item())
    if isinstance(value, Fraction):
        return str(value)
    if type(value) is dict:
        return {k: _jsonable(v) for k, v in value.items()}
    if type(value) in (tuple, list):
        return [_jsonable(v) for v in value]
    if type(value) is float and not math.isfinite(value):
        return "-inf" if value < 0 else "inf" if value > 0 else "nan"
    return value


def _deep_same(observed, expected, label, depth=0):
    if depth > 32:
        _fail(f"{label} exceeds nested-data admission cap")
    if type(expected) is dict:
        _keys(observed, set(expected), label)
        for key, value in expected.items():
            _deep_same(observed[key], value, f"{label}.{key}", depth + 1)
    elif type(expected) is list:
        _list(observed, label, max(len(expected), 1))
        if len(observed) != len(expected):
            _fail(f"{label} has a different retained support or array size")
        for i, (actual, answer) in enumerate(zip(observed, expected)):
            _deep_same(actual, answer, f"{label}[{i}]", depth + 1)
    elif type(expected) is float:
        _same(observed, expected, label, tolerance=2e-9)
    elif type(observed) is not type(expected) or observed != expected:
        _fail(f"{label} differs from independently reconstructed metadata/value")


def _verify_environment(manifest, saved):
    environment = manifest["environment"]
    _keys(environment, {"python_version", "packages", "requirements_lock_sha256"}, "environment")
    if environment["python_version"] != "3.12.14":
        _fail("Saved run does not name the frozen Python 3.12.14 interpreter")
    if sys.version_info[:3] != (3, 12, 14):
        _fail("Saved reader must run with the frozen Python 3.12.14 interpreter")
    packages = _mapping(environment["packages"], "environment packages")
    required_packages = {"qiskit", "numpy", "scipy", "nbformat", "nbclient", "matplotlib", "pytest", "jupyter-book"}
    _keys(packages, required_packages, "environment packages")
    if packages["qiskit"] != "2.6.2":
        _fail("Finite MCX count qualification requires exact Qiskit 2.6.2")
    for package, version in packages.items():
        if type(package) is not str or not re.fullmatch(r"[A-Za-z0-9_.-]{1,80}", package):
            _fail("Environment contains an invalid package identity")
        if type(version) is not str or not re.fullmatch(r"[A-Za-z0-9_.+!-]{1,80}", version):
            _fail("Environment contains an invalid exact version")
        try:
            current = importlib.metadata.version(package)
        except importlib.metadata.PackageNotFoundError:
            _fail(f"Reader runtime lacks recorded package {package}")
        if current != version:
            _fail(f"Reader package {package} differs from the saved exact version")
    lock_sha = environment["requirements_lock_sha256"]
    if type(lock_sha) is not str or not SHA.fullmatch(lock_sha):
        _fail("Saved requirement lock identity is malformed")
    candidates = [raw for name, raw in saved.items() if PurePosixPath(name).name == "requirements-lock.txt"]
    if not candidates or any(hashlib.sha256(raw).hexdigest() != lock_sha for raw in candidates):
        _fail("Saved requirement locks do not match their frozen identity")
    normalize = lambda name: re.sub(r"[-_.]+", "-", name).lower()
    for raw in candidates:
        try:
            lock_lines = raw.decode("ascii").splitlines()
        except UnicodeDecodeError:
            _fail("Saved requirement lock is not plain ASCII")
        pins = {}
        for line in lock_lines:
            match = re.fullmatch(r"([A-Za-z0-9_.-]+)==([^;\s]+)(?:\s*;.*)?", line.strip())
            if match:
                key, value = normalize(match[1]), match[2]
                if key in pins and pins[key] != value:
                    _fail("Saved requirement lock has conflicting exact package pins")
                pins[key] = value
        if any(pins.get(normalize(name)) != version for name, version in packages.items()):
            _fail("Saved requirement lock omits or changes an exact declared package pin")


def _trusted_reference(bundle_root, saved):
    """Resolve and hash outside-bundle reference bytes before executing them."""
    root = Path(bundle_root).resolve()
    def outside(path):
        resolved = Path(path).resolve()
        if resolved.is_relative_to(root):
            _fail("Reference lookup points inside the saved bundle")
        return resolved
    package = sys.modules.get("openquantum")
    if package is not None:
        locations = list(getattr(package, "__path__", ()))
    else:
        # PathFinder resolves metadata without importing a parent initializer.
        spec = importlib.machinery.PathFinder.find_spec("openquantum", sys.path)
        if spec is None:
            _fail("Trusted reader-side independent reference package is unavailable")
        if spec.origin and spec.origin not in ("built-in", "frozen"):
            outside(spec.origin)
        locations = list(spec.submodule_search_locations or ())
    if not locations:
        _fail("Reference lookup did not resolve an outside-bundle package")
    locations = [str(outside(path)) for path in locations]
    spec = importlib.machinery.PathFinder.find_spec("openquantum.stochastic_oracle_reference", locations)
    if spec is None or not spec.origin or not spec.origin.endswith(".py"):
        _fail("Trusted reader-side independent reference module is unavailable")
    trusted_path = outside(spec.origin)
    if trusted_path.stat().st_size > 1024 * 1024:
        _fail("Trusted reference source exceeds its byte admission cap")
    raw = trusted_path.read_bytes()
    installed_sha = hashlib.sha256(raw).hexdigest()
    snapshots = [content for name, content in saved.items() if PurePosixPath(name).name == "stochastic_oracle_reference.py"]
    if len(snapshots) != 1 or hashlib.sha256(snapshots[0]).hexdigest() != installed_sha:
        _fail("Trusted independent reference code differs from the saved source snapshot")
    name = "_openquantum_trusted_saved_reader_reference"
    module = types.ModuleType(name)
    module.__file__ = str(trusted_path)
    sys.modules[name] = module
    try:
        # Execute exactly the prehashed, outside-bundle source bytes. No saved
        # code path is added to sys.path and no openquantum initializer runs.
        exec(compile(raw, str(trusted_path), "exec"), module.__dict__)
    except Exception as error:
        raise VerificationError("Trusted independent reference could not be loaded") from error
    return module


def _verify_references(experiment, settings, saved, bundle_root):
    """Replay the frozen independent reference from the trusted code path.

    Never add the bundle to sys.path and never execute its Python snapshot.
    The installed/reference module's bytes must match the artifact snapshot;
    a separately pinned manifest binds that snapshot to independent review.
    """
    arithmetic, estimator, controller = (settings[key] for key in ("arithmetic", "estimator", "controller"))
    # This probability reference evaluates the frozen K=128 family, without
    # source or cumulative-query exhaustion. Other caps need a new reference.
    frozen_arithmetic = {"x_bits": 3, "fractional_bits": 1, "value_bits": 6, "max_operations": 200_000}
    frozen_estimator = {"batch_factor": 1, "post_bits": 7, "max_level": 2, "max_phase_bits": 14,
                        "max_median_repetitions": 1001, "max_oracle_calls": 100_000_000}
    frozen_controller = {"steps": 4, "epoch": 2, "eta": 0.125, "initial_x": 0.0}
    if arithmetic != frozen_arithmetic or estimator != frozen_estimator or controller != frozen_controller:
        _fail("Independent reference is bound to the frozen finite task; changed source/query/controller caps need a new reference")
    reference = _trusted_reference(bundle_root, saved)
    try:
        provider = reference.make_capped_published_wrapper_provider(
            b=estimator["batch_factor"], level_cap=estimator["max_level"])
        grid = reference.FiniteGridSpec(arithmetic["x_bits"], arithmetic["fractional_bits"])
        chain = reference.finite_chain_reference(
            grid, eta=controller["eta"], steps=controller["steps"], x0=controller["initial_x"],
            epoch_length=controller["epoch"], gradient_law_provider=provider,
            gradient_backend_label="independent_capped_scalar_SZ23_Algorithm1_3")
        moments = reference.capped_published_wrapper_reference(
            1.0, 0.0, b=estimator["batch_factor"], level_cap=estimator["max_level"])
    except (ValueError, OverflowError) as error:
        raise VerificationError("Independent reference rejected the saved finite task/caps") from error
    _deep_same(experiment["independent_reference"], _jsonable(chain), "independent chain reference")
    _deep_same(experiment["finite_estimator_moments"], _jsonable(moments), "finite estimator moments")


def _angle(expression):
    if len(expression) > 100:
        _fail("QASM angle exceeds its expression admission cap")
    try:
        tree = ast.parse(expression, mode="eval")
    except (SyntaxError, RecursionError):
        _fail("QASM angle is not a bounded arithmetic expression")
    def visit(node, depth=0):
        if depth > 12:
            _fail("QASM angle expression is too deeply nested")
        if type(node) is ast.Constant and type(node.value) in (int, float):
            return _real(node.value, "QASM angle constant", -1e9, 1e9)
        if type(node) is ast.Name and node.id == "pi":
            return math.pi
        if type(node) is ast.UnaryOp and type(node.op) in (ast.UAdd, ast.USub):
            value = visit(node.operand, depth + 1)
            return value if type(node.op) is ast.UAdd else -value
        if type(node) is ast.BinOp and type(node.op) in (ast.Add, ast.Sub, ast.Mult, ast.Div):
            left, right = visit(node.left, depth + 1), visit(node.right, depth + 1)
            if type(node.op) is ast.Add:
                value = left + right
            elif type(node.op) is ast.Sub:
                value = left - right
            elif type(node.op) is ast.Mult:
                value = left * right
            else:
                if right == 0:
                    _fail("QASM angle divides by zero")
                value = left / right
            return _real(value, "QASM angle result", -1e9, 1e9)
        _fail("QASM angle contains executable or unsupported syntax")
    return visit(tree.body)


def inspect_standard_qasm(raw):
    """Bounded plain-QASM structural check; no arbitrary QASM compiler."""
    if len(raw) > MAX_QASM_BYTES:
        _fail("QASM demo exceeds its byte admission cap")
    try:
        lines = raw.decode("ascii").splitlines()
    except UnicodeDecodeError:
        _fail("QASM demo is not plain ASCII source")
    if not lines or lines[0].strip() != "OPENQASM 3.0;":
        _fail("QASM demo does not declare OpenQASM 3")
    quantum, classical, counts, phase = {}, {}, Counter(), 0.0
    declaration = re.compile(r"(qubit|bit)\[([0-9]+)\] ([A-Za-z_][A-Za-z0-9_]*);")
    wires = re.compile(r"([A-Za-z_][A-Za-z0-9_]*)\[([0-9]+)\]")
    gate = re.compile(r"([a-z]+)(?:\(([^;]+)\))? (.+);")
    arities = {name: 1 for name in ("x", "y", "z", "h", "s", "sdg", "t", "tdg", "p", "rx", "ry", "rz")}
    arities.update(cx=2, ccx=3)
    included = False
    def resolve(text, registers):
        match = wires.fullmatch(text.strip())
        if not match or match[1] not in registers or int(match[2]) >= registers[match[1]]:
            _fail("QASM contains undeclared or out-of-range wires")
        return match[1], int(match[2])
    for line in lines[1:]:
        line = line.strip()
        if not line or line.startswith("//"):
            continue
        if line == 'include "stdgates.inc";':
            if included:
                _fail("QASM repeats its standard gate include")
            included = True
            continue
        match = declaration.fullmatch(line)
        if match:
            name, size = match[3], int(match[2])
            if name in quantum or name in classical or not size:
                _fail("QASM repeats a register or declares an empty register")
            (quantum if match[1] == "qubit" else classical)[name] = size
            if sum(quantum.values()) > MAX_QASM_QUBITS or sum(classical.values()) > 256:
                _fail("QASM exceeds its quantum or classical wire cap")
            continue
        match = re.fullmatch(r"gphase\((.+)\);", line)
        if match:
            phase += _angle(match[1])
            continue
        match = re.fullmatch(r"(.+) = measure (.+);", line)
        if match:
            resolve(match[1], classical)
            resolve(match[2], quantum)
            counts["measure"] += 1
        elif line.startswith("barrier ") and line.endswith(";"):
            for wire in line[8:-1].split(","):
                resolve(wire, quantum)
            counts["barrier"] += 1
        elif line.startswith("reset ") and line.endswith(";"):
            resolve(line[6:-1], quantum)
            counts["reset"] += 1
        else:
            match = gate.fullmatch(line)
            if not match or match[1] not in arities:
                _fail("QASM contains custom/composite/control-flow or unsupported operations")
            name, angle, operands = match.groups()
            args = [resolve(wire, quantum) for wire in operands.split(",")]
            if len(args) != arities[name] or len(set(args)) != len(args):
                _fail("QASM gate has a changed arity or overlapping wires")
            if name in ("p", "rx", "ry", "rz"):
                if angle is None:
                    _fail("QASM rotation omitted its angle")
                _angle(angle)
            elif angle is not None:
                _fail("QASM Boolean/Clifford gate has an unsupported parameter")
            counts[name] += 1
        if sum(counts.values()) > MAX_QASM_OPERATIONS:
            _fail("QASM demo exceeds its expanded operation cap")
    if not included or not quantum or not counts:
        _fail("QASM demo omitted its standard include, registers, or actual instructions")
    return {"qubits": sum(quantum.values()), "clbits": sum(classical.values()),
            "operation_counts": dict(counts), "operations": sum(counts.values()),
            "global_phase": phase, "scope": "plain standard-gate structural/hash check; no expanded simulation"}


def verify_bundle(path, expected_manifest_sha256=None, *, verify_reference=True):
    manifest, experiment, saved, manifest_sha = load_bundle(path, expected_manifest_sha256)
    _verify_environment(manifest, saved)
    _keys(experiment, {"schema", "settings", "runs", "independent_reference", "primitive_law_checks",
                       "finite_estimator_moments", "resource_summary", "retained_outcomes", "limitations"}, "experiment",
          optional={"admission_examples"})
    if experiment["schema"] != "openquantum.stochastic_oracle_experiment.v1":
        _fail("Unknown saved experiment schema")
    if manifest.get("publication_complete") is not False:
        _fail("Private staged experiment incorrectly claims completed publication")
    _list(experiment["limitations"], "experiment limitations", 64)
    settings = _mapping(experiment["settings"], "experiment settings")
    _keys(settings, {"arithmetic", "estimator", "controller", "seed_start", "seed_count"}, "experiment settings")
    _deep_same(manifest["settings"], settings, "manifest settings")
    runs = _list(experiment.get("runs"), "saved runs", MAX_RUNS)
    if not runs:
        _fail("Experiment contains no retained prescribed runs")
    if len({r.get("seed") for r in runs if type(r) is dict}) != len(runs):
        _fail("Experiment drops or duplicates seed identities")
    start = _integer(settings["seed_start"], "seed start", 0, 2**63 - MAX_RUNS)
    count = _integer(settings["seed_count"], "seed count", 1, MAX_RUNS)
    if [r.get("seed") for r in runs] != list(range(start, start + count)):
        _fail("Experiment omitted, added or reordered prescribed seeds")
    for run in runs:
        _mapping(run, "saved run")
        if any(key not in run for key in ("arithmetic", "estimator", "controller")):
            _fail("Saved run omits a declared configuration")
        for key in ("arithmetic", "estimator", "controller"):
            _deep_same(run[key], settings[key], f"run {run.get('seed')} {key}")
    reports = [verify_run(run) for run in runs]
    primitive_count = _primitive_checks(experiment["primitive_law_checks"], settings)
    _deep_same(experiment["retained_outcomes"], dict(Counter(r["abort_reason"] or r["status"] for r in runs)), "retained outcomes")
    _deep_same(experiment["resource_summary"], _resource_summary(runs, settings["arithmetic"]), "resource summary")
    admission = _admission_checks(experiment["admission_examples"]) if "admission_examples" in experiment else []
    qasm = None
    if "demo_qasm" in manifest:
        qasm_name = manifest["demo_qasm"]
        _relative_name(qasm_name)
        if qasm_name not in saved:
            _fail("Manifest points to an undeclared QASM demo")
        qasm = inspect_standard_qasm(saved[qasm_name])
    if verify_reference:
        _verify_references(experiment, settings, saved, _root(path))
    aggregate = Counter()
    for report in reports:
        aggregate.update(report["work"])
    # maximum_live_qubits is a maximum over runs, not an additive workload.
    aggregate["maximum_live_qubits"] = max(r["work"]["maximum_live_qubits"] for r in reports)
    return {"schema": "openquantum.saved_stochastic_sampling_verification.v1", "status": "verified",
            "manifest_sha256": manifest_sha, "trusted_manifest_pin_supplied": expected_manifest_sha256 is not None,
            "files_checked": len(saved), "runs_checked": len(reports), "primitive_laws_checked": primitive_count,
            "independent_reference_replayed": bool(verify_reference), "aggregate_work": dict(aggregate),
            "outcomes": dict(Counter(r["abort_reason"] or "completed" for r in reports)),
            "cdf_boundary_ambiguous_draws": sum(r["cdf_boundary_ambiguous_draws"] for r in reports),
            "demo_qasm_structural_check": qasm,
            "supplementary_admission_examples_checked": len(admission), "supplementary_admission_reports": admission,
            "saved_source_python_executed": False, "producer_modules_imported": False,
            "expanded_high_precision_gate_simulation_or_physical_claim": False}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    parser.add_argument("--expected-manifest-sha256")
    parser.add_argument("--skip-reference", action="store_true",
                        help="Replay transcripts/hash closure only; explicitly omit independent chain/moment replay")
    args = parser.parse_args(argv)
    try:
        result = verify_bundle(args.bundle, args.expected_manifest_sha256, verify_reference=not args.skip_reference)
    except (VerificationError, OSError) as error:
        print(json.dumps({"status": "failed", "error": str(error)}, sort_keys=True))
        return 1
    print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
