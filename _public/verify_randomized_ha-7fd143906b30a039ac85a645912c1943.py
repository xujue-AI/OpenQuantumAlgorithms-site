#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Authenticate the unchanged saved packet with exact signed-atan certificates.

This separate reader replaces the frozen reader's platform-libm hex equality
with exact rational enclosures.  Ordinary saved angles must contain atan(x) in
that binary64 value's strict nearest rounding cell.  One explicitly pinned
Darwin angle in the canonical packet is a directed adjacent float: its correct
neighbor's cell and error below one exact spacing are proved separately.  The
original saved angle still drives the unchanged chronological Pauli/Born word.
No source execution, random draws, native cost or physical/formal acceptance
is renewed.  The frozen verifier and every saved packet byte remain unchanged.
"""
from __future__ import annotations

import argparse
from fractions import Fraction
import hashlib
import io
import json
import math
import os
from pathlib import Path
import stat
import struct
import time
from types import ModuleType
import zipfile

FROZEN_VERIFIER_SHA256 = "f80e0f8238bdd68eaf3d0875fa28304c9c8c591fb49678c10bfeeeab6b3287e4"
FROZEN_VERIFIER_BYTES = 12996
CANONICAL_MANIFEST_SHA256 = "7ae274ef314ceb120a7752542705ebcd5eb476afa8b8614dd9e02bab2d398602"
CANONICAL_ARCHIVE_SHA256 = "fa0fb000ce3f6569644a92031daab0679ae43df002f7241da81d25a3c7ab9533"
PINNED_ADJACENT_ARGUMENT = "-0x1.e44737e4196a7p-2"
PINNED_ADJACENT_SAVED = "-0x1.c45bc70675566p-2"
PINNED_CORRECT_NEIGHBOR = "-0x1.c45bc70675565p-2"
ATAN_TERMS = 64
MAX_CACHED_ANGLES = 4096


def _load_frozen_reader(path=None):
    """Execute only exact pinned regular stdlib-reader bytes, never its main."""
    path = Path(path or Path(__file__).parent / "verify_randomized_hamiltonian_access_saved.py").absolute()
    if any(candidate.is_symlink() for candidate in (path, *path.parents)):
        raise ValueError("Frozen verifier source path contains a symlink")
    descriptor = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0))
    with os.fdopen(descriptor, "rb") as stream:
        before = os.fstat(stream.fileno())
        if not stat.S_ISREG(before.st_mode) or before.st_size != FROZEN_VERIFIER_BYTES:
            raise ValueError("Frozen verifier source is not its pinned bounded regular file")
        raw = stream.read(FROZEN_VERIFIER_BYTES + 1)
        after = os.fstat(stream.fileno())
    if ((before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns)
            != (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns)
            or len(raw) != FROZEN_VERIFIER_BYTES
            or hashlib.sha256(raw).hexdigest() != FROZEN_VERIFIER_SHA256):
        raise ValueError("Frozen verifier source identity changed")
    module = ModuleType("_randomized_hamiltonian_frozen_authenticated")
    module.__file__ = str(path)
    exec(compile(raw, str(path), "exec"), module.__dict__)
    return module, raw


_RAW, _RAW_SOURCE = _load_frozen_reader()
# Authentication/decoding/Pauli helpers are the unchanged pinned implementations.
MAX_FILES, MAX_MEMBER, MAX_TOTAL = _RAW.MAX_FILES, _RAW.MAX_MEMBER, _RAW.MAX_TOTAL
digest, _read, _path = _RAW.digest, _RAW._read, _RAW._path
decode, compressed_json, _pauli = _RAW.decode, _RAW.compressed_json, _RAW._pauli


def _check_deadline(deadline):
    if time.monotonic() > deadline:
        raise ValueError("Saved Pauli replay exceeded its deadline")


def _small_atan_interval(x, deadline):
    """Exact alternating Taylor enclosure, including its next term, |x|<=1/2."""
    if type(x) is not Fraction or abs(x) > Fraction(1, 2):
        raise ValueError("Exact small atan input is outside its proven domain")
    if x < 0:
        low, high = _small_atan_interval(-x, deadline)
        return -high, -low
    total, term = Fraction(0), x
    for j in range(ATAN_TERMS):
        _check_deadline(deadline)
        total += term / (2*j+1)
        term *= -x*x
    other = total + term/(2*ATAN_TERMS+1)
    return min(total, other), max(total, other)


def _pi_interval(deadline):
    # Machin identity: pi=16 atan(1/5)-4 atan(1/239).
    a, b = _small_atan_interval(Fraction(1, 5), deadline)
    c, d = _small_atan_interval(Fraction(1, 239), deadline)
    return 16*a-4*d, 16*b-4*c


def _atan_interval(x, deadline):
    """Principal signed atan enclosure; all transformations are rational."""
    if type(x) is not Fraction:
        raise ValueError("Exact rational atan input required")
    if x < 0:
        low, high = _atan_interval(-x, deadline)
        return -high, -low
    if x <= Fraction(1, 2):
        return _small_atan_interval(x, deadline)
    p, q = _pi_interval(deadline)
    if x > 1:
        a, b = _atan_interval(1/x, deadline)
        return p/2-b, q/2-a
    # Here 1/2<x<=1, hence |(x-1)/(x+1)|<=1/3.
    a, b = _small_atan_interval((x-1)/(x+1), deadline)
    return p/4+a, q/4+b


def _neighbor(value, upward):
    """Adjacent binary64 by exact bit order; no platform math.nextafter call."""
    if type(value) is not float or not math.isfinite(value):
        raise ValueError("Finite built-in binary64 value required")
    bits = struct.unpack(">Q", struct.pack(">d", value))[0]
    if value == 0:
        bits = 1 if upward else (1 << 63) | 1
    else:
        bits += 1 if ((value > 0) == upward) else -1
    result = struct.unpack(">d", struct.pack(">Q", bits))[0]
    if not math.isfinite(result):
        raise ValueError("Angle rounding cell needs finite neighbors")
    return result


def _rounding_cell(value):
    center = Fraction.from_float(value)
    lower = (Fraction.from_float(_neighbor(value, False))+center)/2
    upper = (center+Fraction.from_float(_neighbor(value, True)))/2
    return lower, upper


def _dyadic_enclosure(low, high, value):
    # Compact outward exact report values, also fine enough for subnormal cells.
    bits = max(128, value.as_integer_ratio()[1].bit_length()+64)
    scale = 1 << bits
    lower = Fraction((low.numerator*scale)//low.denominator, scale)
    upper = Fraction(-((-high.numerator*scale)//high.denominator), scale)
    return lower, upper


class AngleCertificates:
    """Bounded memo of proofs; every segment retains a fresh deadline/sign check."""
    def __init__(self, *, canonical_packet=False):
        self.canonical_packet = canonical_packet
        self._cache = {}
        self._counts = {}
        self.segments = 0
        self.adjacent_segments = 0

    def check(self, argument, theta, deadline):
        _check_deadline(deadline)
        if (type(argument) is not float or not math.isfinite(argument)
                or type(theta) is not float or not math.isfinite(theta)):
            raise ValueError("Saved signed atan requires finite built-in binary64 values")
        key = (argument.hex(), theta.hex())
        if argument == 0:
            if theta.hex() != argument.hex():
                raise ValueError("Saved atan signed zero differs")
        elif theta == 0 or ((argument > 0) != (theta > 0)):
            raise ValueError("Saved atan sign/principal branch differs")
        if key not in self._cache:
            certificate = self._certificate(argument, theta, deadline)
            if len(self._cache) < MAX_CACHED_ANGLES:
                self._cache[key] = certificate
        else:
            certificate = self._cache[key]
        self.segments += 1
        if certificate["kind"] == "pinned_directed_adjacent_saved_angle":
            self.adjacent_segments += 1
        if key in self._cache:
            self._counts[key] = self._counts.get(key, 0)+1
        return certificate

    def _certificate(self, argument, theta, deadline):
        if argument == 0:
            return {"kind": "exact_signed_zero", "argument_hex": argument.hex(),
                    "saved_theta_hex": theta.hex(), "atan_interval_exact": ["0", "0"]}
        low, high = _atan_interval(Fraction.from_float(argument), deadline)
        low, high = _dyadic_enclosure(low, high, theta)
        cell_low, cell_high = _rounding_cell(theta)
        kind, correct = "strict_saved_nearest_rounding_cell", theta
        error = None
        if not cell_low < low <= high < cell_high:
            # The canonical packet alone permits this single historically saved
            # Darwin libm pair. No adjacent-angle allowance applies elsewhere.
            if (not self.canonical_packet
                    or argument.hex() != PINNED_ADJACENT_ARGUMENT
                    or theta.hex() != PINNED_ADJACENT_SAVED):
                raise ValueError("Saved signed atan exact rounding-cell certificate differs")
            correct = _neighbor(theta, True)
            if correct.hex() != PINNED_CORRECT_NEIGHBOR:
                raise ValueError("Pinned saved atan correct neighbor differs")
            cell_low, cell_high = _rounding_cell(correct)
            spacing = Fraction.from_float(correct)-Fraction.from_float(theta)
            if not (cell_low < low <= high < cell_high
                    and Fraction.from_float(theta) < low <= high < Fraction.from_float(correct)
                    and high-Fraction.from_float(theta) < spacing):
                raise ValueError("Pinned saved atan directed-neighbor certificate differs")
            kind = "pinned_directed_adjacent_saved_angle"
            error = {"signed_direction": "saved_angle_below_mathematical_atan",
                     "absolute_error_upper_exact": str(high-Fraction.from_float(theta)),
                     "one_adjacent_spacing_exact": str(spacing),
                     "saved_angle_correctly_rounded": False}
        result = {"kind": kind, "argument_hex": argument.hex(),
                  "saved_theta_hex": theta.hex(), "correct_nearest_theta_hex": correct.hex(),
                  "atan_interval_exact": [str(low), str(high)],
                  "strict_correct_rounding_cell_exact": [str(cell_low), str(cell_high)],
                  "Taylor_terms": ATAN_TERMS, "sign_and_principal_branch_preserved": True}
        if error is not None:
            result["saved_directed_neighbor"] = error
        return result

    def report(self):
        return {"argument_rule": "Exact rational represented by binary64((normalized_time/runtime)/(even_order+1)); original operation order",
                "method": "Exact rational alternating atan remainder, rational range reduction/Machin pi when needed, strict binary64 midpoint cells",
                "certified_segments": self.segments,
                "strict_saved_nearest_or_zero_segments": self.segments-self.adjacent_segments,
                "pinned_directed_adjacent_saved_segments": self.adjacent_segments,
                "canonical_packet_exception_enabled": self.canonical_packet,
                "memo_capacity": MAX_CACHED_ANGLES,
                "certificates": [{**record, "segments": self._counts[key]}
                                 for key, record in sorted(self._cache.items())]}


def _probabilities(hamiltonian, trajectory, preparation, deadline, angles):
    n = hamiltonian["n"]
    if type(n) is not int or not 1 <= n <= 4:
        raise ValueError("Saved quantum references admit at most four data wires")
    if preparation == "zero":
        original = [1+0j]+[0j]*((1 << n)-1)
    elif preparation == "plus_i":
        original = [(1j)**index.bit_count()/math.sqrt(1 << n) for index in range(1 << n)]
    else:
        raise ValueError("Unknown saved preparation")
    vector = original[:]
    terms = hamiltonian["terms"]
    if type(terms) is not list or not 1 <= len(terms) <= 4096:
        raise ValueError("Saved Hamiltonian term count differs")
    for term in terms:
        coefficient = term.get("coefficient")
        label = term.get("pauli_q0_first")
        if (type(coefficient) is not float or not math.isfinite(coefficient) or coefficient == 0
                or type(label) is not str or len(label) != n or set(label)-set("IXYZ")
                or term.get("coefficient_hex") != coefficient.hex()):
            raise ValueError("Saved signed Pauli input differs")
    runtime = trajectory.get("runtime")
    normalized_time = trajectory.get("normalized_time")
    segments = trajectory.get("segments")
    if (type(runtime) is not int or not 1 <= runtime <= 4096
            or type(normalized_time) is not float or not math.isfinite(normalized_time)
            or trajectory.get("normalized_time_hex") != normalized_time.hex()
            or type(segments) is not list or len(segments) != runtime):
        raise ValueError("Saved trajectory schedule/value/type differs")
    factors = 0
    for segment in trajectory["segments"]:
        if time.monotonic() > deadline:
            raise ValueError("Saved Pauli replay exceeded its deadline")
        order = segment["even_order"]
        if type(order) is not int or order % 2 or not 0 <= order <= 64 or len(segment["prefix_terms"]) != order:
            raise ValueError("Invalid saved paired order")
        theta = segment["theta"]
        if type(theta) is not float or theta.hex() != segment["theta_hex"]:
            raise ValueError("Saved angle value/type differs")
        argument = (trajectory["normalized_time"]/trajectory["runtime"])/(order+1)
        angles.check(argument, theta, deadline)
        indices = [segment["rotation_term"], *segment["prefix_terms"]]
        if any(type(index) is not int or not 0 <= index < len(terms) for index in indices):
            raise ValueError("Saved Pauli indices differ")
        factors += order+1
        if factors > 200000:
            raise ValueError("Saved matrix-factor work cap exceeded")
        term = terms[segment["rotation_term"]]
        sign = 1 if term["coefficient"] > 0 else -1
        transformed = _pauli(vector, term["pauli_q0_first"])
        vector = [math.cos(theta)*a+1j*sign*math.sin(theta)*b for a, b in zip(vector, transformed, strict=True)]
        for index in segment["prefix_terms"]:
            term = terms[index]
            sign = 1 if term["coefficient"] > 0 else -1
            vector = [sign*x for x in _pauli(vector, term["pauli_q0_first"])]
        if order//2 % 2:
            vector = [-x for x in vector]
    signal = sum(a.conjugate()*b for a, b in zip(original, vector, strict=True))
    return ((1+signal.real)/2, (1+signal.imag)/2)


def verify(bundle, manifest_sha256, archive_sha256, *, max_seconds=60):
    start = time.monotonic()
    if type(max_seconds) not in (int, float) or not math.isfinite(max_seconds) or not 0 < max_seconds <= 180:
        raise ValueError("Saved-reader deadline must be in (0,180] seconds")
    deadline = start+max_seconds
    bundle = Path(bundle).absolute()
    if bundle.is_symlink() or bundle != bundle.resolve() or not bundle.is_dir():
        raise ValueError("An explicit regular packet directory is required")
    manifest_raw = _read(bundle/"manifest.json", 128*1024)
    if digest(manifest_raw) != manifest_sha256:
        raise ValueError("Manifest anchor differs")
    manifest = decode(manifest_raw)
    if manifest.get("schema") != "openquantum.randomized_hamiltonian_access.packet.v1" or type(manifest.get("files")) is not dict:
        raise ValueError("Unsupported packet schema")
    files = manifest["files"]
    if not 1 <= len(files) <= MAX_FILES:
        raise ValueError("Packet member count exceeds its bound")
    actual = {p.relative_to(bundle).as_posix() for p in bundle.rglob("*") if p.is_file()}
    if actual != set(files) | {"manifest.json", "packet.zip"}:
        raise ValueError("Closed packet inventory differs")
    materialized = {}
    total = 0
    for name, pin in files.items():
        if time.monotonic()-start > max_seconds:
            raise ValueError("Saved verification deadline exceeded")
        _path(name)
        if type(pin.get("bytes")) is not int or not 0 <= pin["bytes"] <= MAX_MEMBER:
            raise ValueError("Invalid member size")
        raw = _read(bundle/name, pin["bytes"])
        if len(raw) != pin["bytes"] or digest(raw) != pin["sha256"]:
            raise ValueError("Member anchor differs: "+name)
        materialized[name] = raw
        total += len(raw)
        if total > MAX_TOTAL:
            raise ValueError("Packet aggregate bound exceeded")
    archive = _read(bundle/"packet.zip", MAX_TOTAL)
    if digest(archive) != archive_sha256:
        raise ValueError("Archive anchor differs")
    with zipfile.ZipFile(io.BytesIO(archive)) as zipped:
        entries = zipped.infolist()
        if len(entries) != len(files)+1 or len({x.filename for x in entries}) != len(entries):
            raise ValueError("Archive cardinality/duplicates differ")
        if {x.filename for x in entries} != set(files) | {"manifest.json"}:
            raise ValueError("Archive membership differs")
        for entry in entries:
            expected = manifest_raw if entry.filename == "manifest.json" else materialized[entry.filename]
            if (entry.file_size != len(expected) or entry.file_size > MAX_MEMBER
                    or entry.compress_type not in {zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED}
                    or entry.flag_bits & 1 or entry.is_dir()
                    or stat.S_IFMT(entry.external_attr >> 16) != stat.S_IFREG):
                raise ValueError("Archive member size/type/compression differs")
            with zipped.open(entry) as stream:
                decoded = stream.read(len(expected)+1)
            if decoded != expected:
                raise ValueError("Archive member differs")
    if materialized.get("code/scripts/verify_randomized_hamiltonian_access_saved.py") != _RAW_SOURCE:
        raise ValueError("Authenticated packet frozen verifier source differs")
    portable_source_before = _read(Path(__file__), 128*1024)
    angles = AngleCertificates(
        canonical_packet=(manifest_sha256 == CANONICAL_MANIFEST_SHA256
                          and archive_sha256 == CANONICAL_ARCHIVE_SHA256),
    )
    study = decode(materialized["study.json"])
    rows = 0
    born = 0
    maximum = 0.0
    total_ops = 0
    for case in study["cases"]:
        gamma = int(case["runtime_multiplier"])
        name = f"gamma-{gamma}.json.gz"
        binding = study["compressed_scientific_members"][name]
        run = compressed_json(materialized[name], binding["bytes"], binding["sha256"])
        if run["status"] != "completed_bounded_paired_sampler" or run["completed_pairs"] != len(run["records"]):
            raise ValueError("Saved complete run status/cardinality differs")
        for row in run["records"]:
            if time.monotonic()-start > max_seconds:
                raise ValueError("Saved chronological replay exceeded its deadline")
            expected = _probabilities(run["plan"]["hamiltonian"], row["trajectory"], run["preparation"], deadline, angles)
            values = row.get("born_probabilities_zero")
            if type(values) is not list or len(values) != 2 or any(type(x) is not float or not math.isfinite(x) or not 0 <= x <= 1 for x in values):
                raise ValueError("Saved Born probability value/type differs")
            difference = max(abs(x-y) for x, y in zip(expected, row["born_probabilities_zero"], strict=True))
            maximum = max(maximum, difference)
            if difference > 1e-10:
                raise ValueError("Saved Born law differs from the independent chronological word")
            rows += 1
            born += 2
            total_ops += row["literal_source_operations"]
    if _read(Path(__file__), 128*1024) != portable_source_before:
        raise ValueError("Portable verifier source changed during replay")
    return {"schema": "openquantum.randomized_hamiltonian_access.saved_portable_result.v1",
            "status": "authenticated_records_exact_signed_atan_certificates_and_independent_chronological_Born_replay",
            "files": len(files), "trajectories": rows, "Born_values": born,
            "source_operations_reported": total_ops,
            "maximum_Born_residual": maximum,
            "source_execution_renewed": False, "PRNG_execution_renewed": False,
            "native_physical_formal_kernel_publication_accepted": False,
            "frozen_verifier_sha256": FROZEN_VERIFIER_SHA256,
            "portable_verifier_sha256": digest(portable_source_before),
            "manifest_sha256": manifest_sha256, "archive_sha256": archive_sha256,
            "saved_angles_modified": False, "raw_verifier_modified": False,
            "atan_certificates": angles.report(),
            "seconds": time.monotonic()-start}


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--bundle", type=Path, required=True)
    parser.add_argument("--manifest-sha256", required=True)
    parser.add_argument("--archive-sha256", required=True)
    parser.add_argument("--max-seconds", type=float, default=60)
    args = parser.parse_args()
    print(json.dumps(verify(args.bundle, args.manifest_sha256, args.archive_sha256, max_seconds=args.max_seconds), sort_keys=True))


if __name__ == "__main__":
    main()
