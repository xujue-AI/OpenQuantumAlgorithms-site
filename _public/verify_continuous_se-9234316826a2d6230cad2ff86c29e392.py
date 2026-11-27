#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Replay fixed CT saved words with a bounded, separately reported norm diagnostic.

The original packet, source and saved-word/physical checks remain unchanged.
Only the freshly calculated diagnostic norm sum receives its own value; all
other report fields must match with exact types. The current diagnostic must
remain below the packet's existing guarded synthesis-error bound. This does
not renew a historical execution, native, hardware, formal or publication
certificate. Run the replay in a fresh Python interpreter.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import hashlib
import json
import math
from pathlib import Path
import signal
import stat
import sys
from types import ModuleType

ROOT = Path(__file__).resolve().parents[1]
CANONICAL_MANIFEST_SHA256 = "bf97d1bfdf14242149f02812ba7e874f4e972e81664cfd2f3d193d9803b70c20"
RAW_READER_BYTES = 7409
RAW_READER_SHA256 = "65e80d1282f8a3ff9b1a9eb71a9957c4072fdc5d14d35add6b51bac9e536da67"
DIAGNOSTIC_FIELD = "guarded_replayed_operator_error_upper_estimate"
BOUND_FIELD = "guarded_numerical_operator_error_upper_estimate"
MAX_SECONDS = 165


def _stamp(value):
    return (value.st_dev, value.st_ino, value.st_mode, value.st_nlink,
            value.st_size, value.st_mtime_ns, value.st_ctime_ns)


def _ordinary(path, maximum=128 << 20):
    path = Path(path)
    before = path.lstat()
    if not stat.S_ISREG(before.st_mode) or before.st_size > maximum:
        raise ValueError("A bounded ordinary input file is required")
    with path.open("rb") as stream:
        raw = stream.read(maximum + 1)
    if len(raw) != before.st_size or len(raw) > maximum or _stamp(path.lstat()) != _stamp(before):
        raise ValueError("Input changed while reading")
    return raw


def _pin(path, maximum=128 << 20):
    raw = _ordinary(path, maximum)
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def _snapshot(root, expected):
    actual = {name: _pin(root / name, item["bytes"]) for name, item in expected.items()}
    if actual != expected:
        raise ValueError("Authenticated source or packet file identity differs")
    return actual


def _same_types_and_values(a, b):
    if type(a) is not type(b):
        return False
    if type(a) is dict:
        return set(a) == set(b) and all(_same_types_and_values(a[key], b[key]) for key in a)
    if type(a) is list:
        return len(a) == len(b) and all(_same_types_and_values(x, y) for x, y in zip(a, b))
    if type(a) is float:
        return math.isfinite(a) and math.isfinite(b) and a.hex() == b.hex()
    return a == b


def _plain_dictionary_keys(value):
    if type(value) is dict:
        return all(type(key) is str and _plain_dictionary_keys(item)
                   for key, item in value.items())
    if type(value) is list:
        return all(_plain_dictionary_keys(item) for item in value)
    if type(value) is float:
        return math.isfinite(value)
    return type(value) in (str, int, bool, type(None))


def compare_retained_report(current, retained, saved_report):
    """Check the one named diagnostic without changing any stored bound.

    This comparator alone is not source or execution authentication. The CLI
    calls it only after the unchanged raw source has completed every saved-word,
    phase, event and exact conditional physical-report check.
    """
    if type(current) is not dict or type(retained) is not dict or type(saved_report) is not dict:
        raise ValueError("Complete ordinary report dictionaries are required")
    if not all(_plain_dictionary_keys(report) for report in (current, retained, saved_report)):
        raise ValueError("Reports require plain JSON values and plain string dictionary keys")
    if set(current) != set(retained) or DIAGNOSTIC_FIELD not in current:
        raise ValueError("Current and retained report fields differ")
    others = lambda report: {key: value for key, value in report.items() if key != DIAGNOSTIC_FIELD}
    if not _same_types_and_values(others(current), others(retained)):
        raise ValueError("A non-diagnostic report value or type differs")
    value, historical = current[DIAGNOSTIC_FIELD], retained[DIAGNOSTIC_FIELD]
    bound = saved_report.get(BOUND_FIELD)
    if any(type(number) is not float or not math.isfinite(number) or number < 0
           for number in (value, historical, bound)):
        raise ValueError("Diagnostic values and the stored bound must be finite nonnegative floats")
    if value > bound or historical > bound:
        raise ValueError("Diagnostic replay exceeds the unchanged stored synthesis-error bound")
    return {"field": DIAGNOSTIC_FIELD, "retained": historical, "current": value,
            "retained_hex": historical.hex(), "current_hex": value.hex(),
            "existing_bound": bound, "existing_bound_hex": bound.hex(),
            "diagnostic_scalar_bit_identical": historical.hex() == value.hex(),
            "all_other_report_fields_type_exact": True,
            "fresh_scalar_within_unchanged_existing_bound": True}


@contextmanager
def _deadline(seconds):
    if type(seconds) not in (int, float) or not math.isfinite(seconds) or not 0 < seconds <= MAX_SECONDS:
        raise ValueError("The replay deadline must be finite and at most 165 seconds")
    if not hasattr(signal, "SIGALRM") or not hasattr(signal, "setitimer"):
        raise ValueError("This bounded replay requires POSIX signal timers")
    if signal.getitimer(signal.ITIMER_REAL) != (0.0, 0.0):
        raise ValueError("Run the bounded replay in a fresh interpreter without an active alarm")
    prior = signal.getsignal(signal.SIGALRM)
    def expired(signum, frame):
        raise TimeoutError("Bounded continuous-search replay deadline exceeded")
    signal.signal(signal.SIGALRM, expired)
    signal.setitimer(signal.ITIMER_REAL, float(seconds))
    try:
        yield
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, prior)


def _check_imported_sources(source_root, source_pins):
    for name, module in tuple(sys.modules.items()):
        if name == "openquantum" or name.startswith("openquantum."):
            path = Path(module.__file__).resolve()
            try:
                relative = path.relative_to(source_root).as_posix()
            except ValueError as error:
                raise ValueError("Imported local source is outside the authenticated root: " + name) from error
            if relative not in source_pins or _pin(path, source_pins[relative]["bytes"]) != source_pins[relative]:
                raise ValueError("Imported local source identity differs: " + name)


def verify_portable(directory, expected_manifest_sha256, *, source_root=ROOT, max_seconds=MAX_SECONDS):
    """Run one unchanged recount against the selected immutable packet."""
    if expected_manifest_sha256 != CANONICAL_MANIFEST_SHA256:
        raise ValueError("This current verifier admits only the independently pinned canonical packet")
    if any(name == "openquantum" or name.startswith("openquantum.") for name in sys.modules):
        raise ValueError("Use a fresh interpreter for the authenticated original-source replay")
    source_root, directory = Path(source_root).resolve(), Path(directory).resolve()
    prior_path = list(sys.path)
    with _deadline(max_seconds):
        try:
            manifest_raw = _ordinary(directory / "manifest.json", 1 << 20)
            if hashlib.sha256(manifest_raw).hexdigest() != CANONICAL_MANIFEST_SHA256:
                raise ValueError("Independently pinned canonical manifest differs")
            manifest = json.loads(manifest_raw)
            expected = dict(manifest["files"])
            expected["manifest.json"] = {"bytes": len(manifest_raw), "sha256": CANONICAL_MANIFEST_SHA256}
            members = set()
            for path in directory.rglob("*"):
                if path.is_symlink() or not (path.is_file() or path.is_dir()):
                    raise ValueError("Canonical packet must contain only ordinary files and directories")
                if path.is_file():
                    members.add(path.relative_to(directory).as_posix())
            if len(expected) != 34 or members != set(expected):
                raise ValueError("The complete canonical packet membership differs")
            packet_before = _snapshot(directory, expected)
            source_pins = {name[5:]: item for name, item in expected.items() if name.startswith("code/")}
            if len(source_pins) != 20:
                raise ValueError("The original twenty-source/input roster differs")
            sources_before = _snapshot(source_root, source_pins)
            raw_path = source_root / "scripts/verify_continuous_search_instrument.py"
            raw = _ordinary(raw_path, RAW_READER_BYTES)
            if len(raw) != RAW_READER_BYTES or hashlib.sha256(raw).hexdigest() != RAW_READER_SHA256:
                raise ValueError("The unchanged raw reader source identity differs")
            sys.path.insert(0, str(source_root / "src"))
            reader = ModuleType("_ct_portable_authenticated_original_reader")
            reader.__file__ = str(raw_path)
            exec(compile(raw, str(raw_path), "exec"), reader.__dict__)
            _check_imported_sources(source_root, source_pins)
            authenticated = reader.authenticate(directory, expected_manifest_sha256)
            if (authenticated.get("family") != reader.FAMILY or
                    authenticated.get("original_manifest_sha256") != reader.ORIGINAL_MANIFEST_SHA256):
                raise ValueError("Unknown retained-word supplement identity")
            current = reader.recount(directory, authenticated["files"]["saved-compilation.json"]["sha256"])
            _check_imported_sources(source_root, source_pins)
            retained_raw = _ordinary(directory / "verification.json", expected["verification.json"]["bytes"])
            retained = json.loads(retained_raw)
            saved = json.loads(_ordinary(directory / "saved-compilation.json",
                                         expected["saved-compilation.json"]["bytes"]))
            diagnostic = compare_retained_report(current, retained, saved["report"])
            if _snapshot(directory, expected) != packet_before or _snapshot(source_root, source_pins) != sources_before:
                raise ValueError("Original inputs changed during current replay")
            return {**current, "authenticated_manifest_sha256": expected_manifest_sha256,
                    "retained_verification_sha256": hashlib.sha256(retained_raw).hexdigest(),
                    "raw_reader_source_sha256": RAW_READER_SHA256,
                    "portable_diagnostic": diagnostic,
                    "all_raw_word_phase_event_and_physical_checks_retained": True,
                    "original_inputs_unchanged": True, "original_recount_calls": 1,
                    "stored_synthesis_error_bound_changed": False,
                    "physical_report_repricing_or_native_jobs_added": False,
                    "historical_scientific_or_publication_acceptance_renewed": False}
        finally:
            sys.path[:] = prior_path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle", type=Path, required=True)
    parser.add_argument("--manifest-sha256", required=True)
    parser.add_argument("--max-seconds", type=float, default=MAX_SECONDS)
    args = parser.parse_args()
    print(json.dumps(verify_portable(args.bundle, args.manifest_sha256,
                                     max_seconds=args.max_seconds), indent=2, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
