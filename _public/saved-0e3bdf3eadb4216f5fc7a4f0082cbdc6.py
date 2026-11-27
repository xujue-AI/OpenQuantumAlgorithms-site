# SPDX-License-Identifier: MIT
"""Bounded ordinary-file capture for private structured-Dyson packets.

This module imports no scientific package or method implementation.  A caller
must supply the exact manifest digest and independently authenticated source
snapshot pins.  A packet's self-declared hashes are not its trust anchor.
Capture and journal contracts cover controlled, process-visible ordinary-file
custody; they do not claim power-loss persistence or physical accuracy.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from collections import Counter
from fractions import Fraction
import hashlib
import json
import math
import os
from pathlib import Path, PurePosixPath
import re
import stat
import zlib

MAX_FILES = 512
MAX_DIRECTORIES = 512
MAX_DEPTH = 12
MAX_FILE_BYTES = 32 * 1024**2
MAX_PACKET_BYTES = 128 * 1024**2
MAX_EXPANDED_BYTES = 128 * 1024**2
MAX_ARRAY_ENTRIES = 16384
MAX_JOURNAL_LINES = 4096
MAX_JOURNAL_RECORD_BYTES = 16384
MAX_JOURNAL_BYTES = 4 * 1024**2
MANIFEST_SCHEMA = "private.structured_dyson.manifest.v1"
ARRAY_SCHEMA = "private.structured_dyson.complex_array.v1"
JOURNAL_SCHEMA = "private.structured_dyson.progress.v1"
_SHA = re.compile(r"[0-9a-f]{64}\Z")
_COMPONENT = re.compile(r"[A-Za-z0-9._-]+\Z")


class SavedRefusal(ValueError):
    """The packet, capture shape or caller authority was not accepted."""


def need(condition, message):
    if not condition:
        raise SavedRefusal(message)


def _integer(value, name, maximum, minimum=0):
    need(type(value) is int and minimum <= value <= maximum,
         name + " must be a bounded integer")
    return value


def relative_name(value):
    need(type(value) is str and 0 < len(value) <= 512, "bounded relative name required")
    path = PurePosixPath(value)
    need(not path.is_absolute() and path.as_posix() == value
         and len(path.parts) <= MAX_DEPTH, "canonical relative name required")
    need(all(_COMPONENT.fullmatch(part) and part not in {".", "..", ".git", "__pycache__"}
             for part in path.parts), "unsafe packet component")
    return value


def pin(raw):
    need(type(raw) is bytes, "raw bytes required for a pin")
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def _pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise SavedRefusal("duplicate JSON key")
        result[key] = value
    return result


def _constant(value):
    raise SavedRefusal("non-finite JSON constant: " + value)


def load_json(raw):
    need(type(raw) in {bytes, str}, "JSON bytes or text required")
    need(len(raw) <= MAX_FILE_BYTES, "JSON byte cap exceeded")
    try:
        value = json.loads(raw, object_pairs_hook=_pairs, parse_constant=_constant)
    except SavedRefusal:
        raise
    except (ValueError, UnicodeError, RecursionError) as error:
        raise SavedRefusal("invalid bounded JSON") from error
    # Exponents such as 1e999 parse as Float infinity without parse_constant.
    def finite(item, depth=0):
        need(depth <= 48, "JSON nesting cap exceeded")
        if type(item) is float:
            need(math.isfinite(item), "non-finite JSON Float")
        elif type(item) is list:
            for child in item:
                finite(child, depth + 1)
        elif type(item) is dict:
            need(all(type(key) is str for key in item), "JSON object keys must be text")
            for child in item.values():
                finite(child, depth + 1)
    finite(value)
    return value


def canonical_json_bytes(record):
    try:
        raw = (json.dumps(record, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()
    except (ValueError, TypeError, RecursionError) as error:
        raise SavedRefusal("record is not finite canonical JSON") from error
    need(len(raw) <= MAX_FILE_BYTES, "canonical JSON cap exceeded")
    return raw


def json_safe(record):
    """Preserve exact rational values while making a finite source record JSON-ready."""
    if type(record) is Fraction:
        return {"numerator": record.numerator, "denominator": record.denominator}
    if type(record) is tuple:
        return [json_safe(value) for value in record]
    if type(record) is list:
        return [json_safe(value) for value in record]
    if type(record) is dict:
        need(all(type(key) is str for key in record), "JSON source keys must be text")
        return {key: json_safe(value) for key, value in record.items()}
    need(record is None or type(record) in {str, int, bool, float}, "unsupported JSON source value")
    need(type(record) is not float or math.isfinite(record), "non-finite source Float")
    return record


def native_resources(record):
    """Recount actual unitary descriptors; no compiler, simulator or physical model."""
    need(type(record) is dict and record.get("schema") == "private.structured_dyson.native_program.v1",
         "canonical native program record required")
    need(type(record.get("name")) is str
         and re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,63}", record["name"]),
         "bounded source program name required")
    metadata = record.get("metadata")
    need(type(metadata) is dict and all(metadata.get(key) is False
         for key in ("data_preparation", "reset", "readout")),
         "access-only resource recount excludes consumer preparation and readout")
    n = _integer(record.get("n_qubits"), "allocated source wires", 128, 1)
    operations = record.get("operations")
    need(type(operations) is list and len(operations) <= 200000,
         "bounded literal operation list required")
    counts, used, depth, cx_depth = Counter(), set(), [0] * n, [0] * n
    rotations = {"ry", "rz", "p"}
    names = rotations | {"h", "x", "z", "s", "sdg", "t", "tdg", "cx"}
    for operation in operations:
        need(type(operation) is dict and set(operation) == {"name", "wires", "angle", "angle_hex"},
             "literal gate record required")
        name, wires = operation["name"], operation["wires"]
        need(type(name) is str and name in names and type(wires) is list
             and len(wires) == (2 if name == "cx" else 1)
             and all(type(wire) is int and 0 <= wire < n for wire in wires)
             and len(set(wires)) == len(wires),
             "literal gate allocation or grammar differs")
        angle = operation["angle"]
        need((name in rotations and type(angle) is float and math.isfinite(angle)
              and operation["angle_hex"] == angle.hex())
             or (name not in rotations and angle is None and operation["angle_hex"] is None),
             "literal native angle/hex differs")
        counts[name] += 1
        used.update(wires)
        level = 1 + max(depth[wire] for wire in wires)
        for wire in wires:
            depth[wire] = level
        if name == "cx":
            level = 1 + max(cx_depth[wire] for wire in wires)
            for wire in wires:
                cx_depth[wire] = level
    counts = dict(sorted(counts.items()))
    _integer(record.get("primitive_count"), "recorded primitive count", 200000)
    recorded_counts = record.get("gate_counts")
    need(type(recorded_counts) is dict
         and all(type(key) is str and type(value) is int for key, value in recorded_counts.items())
         and record["primitive_count"] == len(operations) and recorded_counts == counts,
         "native primitive/count inventory differs")
    return {"schema": "private.structured_dyson.native_resources.v1",
            "name": record.get("name"), "allocated_qubits": n, "used_qubits": len(used),
            "primitive_count": len(operations), "gate_counts": counts,
            "native_dependency_depth": max(depth, default=0),
            "cx_dependency_depth": max(cx_depth, default=0),
            "depth_definition": "greedy per-wire dependency; native unit duration and all-to-all connectivity",
            "cx_depth_definition": "CX-only per-wire dependencies; other gates omitted",
            "serial_primitive_depth_upper": len(operations),
            "discrete_T_Tdg_count": counts.get("t", 0) + counts.get("tdg", 0),
            "arbitrary_rotation_candidates": sum(counts.get(name, 0) for name in rotations),
            "rotation_count_scope": "all emitted RY/RZ/P including zero and special angles",
            "initialization_primitives": 0, "system_preparation_primitives": 0, "readout_primitives": 0,
            "reset_or_readout_in_access": False, "literal_counts_recounted": True,
            "SDK_materialization_performed": False, "synthesis_T_count": None,
            "synthesis_verified": False, "physical_qubits": None, "physical_runtime": None,
            "physical_resources_computed": False, "physical_accuracy_verified": False,
            "source_angle_or_operator_verified": False, "consumer_reference_workspace_included": False,
            "controller_and_communication_timing": None}


def _stat_tuple(value):
    return tuple(getattr(value, key) for key in
                 ("st_dev", "st_ino", "st_mode", "st_nlink", "st_size", "st_mtime_ns", "st_ctime_ns"))


def _read_fd(fd):
    before = os.fstat(fd)
    need(stat.S_ISREG(before.st_mode) and before.st_size <= MAX_FILE_BYTES,
         "bounded ordinary file required")
    chunks, total = [], 0
    while True:
        chunk = os.read(fd, min(1024**2, MAX_FILE_BYTES + 1 - total))
        if not chunk:
            break
        chunks.append(chunk)
        total += len(chunk)
        need(total <= MAX_FILE_BYTES, "file byte cap exceeded")
    after = os.fstat(fd)
    need(total == before.st_size and _stat_tuple(before) == _stat_tuple(after),
         "ordinary file changed during capture")
    return b"".join(chunks)


def _root_fd(root):
    root = Path(root)
    need(root.is_absolute() and ".." not in root.parts, "absolute canonical packet path required")
    need(hasattr(os, "O_NOFOLLOW") and hasattr(os, "O_DIRECTORY"), "local no-follow directory API required")
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    fd = os.open(root.anchor, flags)
    try:
        for component in root.parts[1:]:
            need(component not in {".", ".."}, "unsafe root component")
            next_fd = os.open(component, flags, dir_fd=fd)
            os.close(fd)
            fd = next_fd
        return fd
    except Exception:
        os.close(fd)
        raise


def _capture_tree(root):
    files, total, directory_count = {}, 0, 0
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    def walk(fd, prefix, depth):
        nonlocal total, directory_count
        directory_count += 1
        need(directory_count <= MAX_DIRECTORIES and depth <= MAX_DEPTH,
             "packet directory cap exceeded")
        before = os.fstat(fd)
        names = []
        with os.scandir(fd) as iterator:
            for item in iterator:
                need(len(names) < MAX_FILES + MAX_DIRECTORIES,
                     "per-directory entry cap exceeded")
                names.append(item.name)
        names.sort()
        for component in names:
            name = relative_name(prefix + component)
            entry = os.stat(component, dir_fd=fd, follow_symlinks=False)
            if stat.S_ISDIR(entry.st_mode):
                child = os.open(component, flags, dir_fd=fd)
                try:
                    need(_stat_tuple(entry) == _stat_tuple(os.fstat(child)),
                         "directory entry changed before child capture")
                    walk(child, name + "/", depth + 1)
                finally:
                    os.close(child)
            else:
                need(stat.S_ISREG(entry.st_mode) and len(files) < MAX_FILES,
                     "ordinary payload/file-count cap required")
                child = os.open(component, os.O_RDONLY | os.O_NOFOLLOW, dir_fd=fd)
                try:
                    need(_stat_tuple(entry) == _stat_tuple(os.fstat(child)),
                         "directory entry changed before file capture")
                    raw = _read_fd(child)
                finally:
                    os.close(child)
                total += len(raw)
                need(total <= MAX_PACKET_BYTES, "encoded packet byte cap exceeded")
                files[name] = raw
        need(_stat_tuple(before) == _stat_tuple(os.fstat(fd)),
             "packet directory changed during capture")
    fd = _root_fd(root)
    try:
        walk(fd, "", 0)
    finally:
        os.close(fd)
    return files


def _expanded(raw):
    need(len(raw) >= 18 and raw[:4] == b"\x1f\x8b\x08\x00"
         and raw[4:8] == b"\x00\x00\x00\x00", "single deterministic gzip header required")
    try:
        stream = zlib.decompressobj(31)
        result = stream.decompress(raw, MAX_FILE_BYTES + 1)
    except zlib.error as error:
        raise SavedRefusal("invalid gzip member") from error
    need(len(result) <= MAX_FILE_BYTES and stream.eof
         and not stream.unconsumed_tail and not stream.unused_data,
         "gzip member exceeds cap or has a trailing member")
    return result


@dataclass
class CapturedBundle:
    root: Path
    manifest_sha256: str
    manifest: dict
    _files: dict[str, bytes] = field(repr=False)
    _expanded_sizes: dict[str, int] = field(default_factory=dict, repr=False)

    @property
    def names(self):
        return tuple(sorted(self._files))

    def raw_bytes(self, name):
        name = relative_name(name)
        need(name in self._files, "captured payload is missing")
        return self._files[name]

    def bytes(self, name):
        raw = self.raw_bytes(name)
        result = _expanded(raw) if name.endswith(".gz") else raw
        if name not in self._expanded_sizes:
            self._expanded_sizes[name] = len(result)
        need(sum(self._expanded_sizes.values()) <= MAX_EXPANDED_BYTES,
             "aggregate unique expanded byte cap exceeded")
        return result

    def json(self, name):
        return load_json(self.bytes(name))

    def array_record(self, name, *, max_entries=MAX_ARRAY_ENTRIES):
        _integer(max_entries, "array entry cap", MAX_ARRAY_ENTRIES, 1)
        value = self.json(name)
        need(type(value) is dict and set(value) == {"schema", "shape", "values"}
             and value["schema"] == ARRAY_SCHEMA, "canonical complex-array record required")
        shape, values = value["shape"], value["values"]
        need(type(shape) is list and len(shape) == 2, "matrix shape required")
        rows = _integer(shape[0], "array rows", max_entries, 1)
        columns = _integer(shape[1], "array columns", max_entries, 1)
        need(rows * columns <= max_entries and type(values) is list
             and len(values) == rows * columns, "bounded complete array values required")
        for pair in values:
            need(type(pair) is list and len(pair) == 2
                 and all((type(part) is float and math.isfinite(part))
                         or (type(part) is int and part.bit_length() <= 1023) for part in pair),
                 "finite complex pair required")
        return value


def capture_bundle(root, manifest_sha256, *, source_pins, required_files=(),
                   manifest_schema=MANIFEST_SCHEMA):
    need(type(manifest_sha256) is str and _SHA.fullmatch(manifest_sha256),
         "caller manifest digest required")
    need(type(source_pins) is dict and source_pins, "caller source snapshot pins required")
    files = _capture_tree(root)
    need("manifest.json" in files, "packet manifest is missing")
    raw = files["manifest.json"]
    need(pin(raw)["sha256"] == manifest_sha256, "caller manifest digest differs")
    manifest = load_json(raw)
    need(type(manifest) is dict and set(manifest) ==
         {"schema", "status", "mode", "source_commit", "payload_files", "payload_bytes", "files"},
         "exact completed manifest grammar required")
    need(manifest["schema"] == manifest_schema and manifest["status"] == "completed"
         and manifest["mode"] in {"primary", "scaling"}
         and type(manifest["source_commit"]) is str
         and re.fullmatch(r"[0-9a-f]{40}", manifest["source_commit"]),
         "completed source-bound manifest required")
    inventory = manifest["files"]
    need(type(inventory) is dict and set(inventory) == set(files) - {"manifest.json"},
         "closed packet namespace differs")
    for name, expected in inventory.items():
        relative_name(name)
        need(type(expected) is dict and set(expected) == {"bytes", "sha256"}
             and type(expected["bytes"]) is int and type(expected["sha256"]) is str
             and _SHA.fullmatch(expected["sha256"]) and expected == pin(files[name]),
             "payload manifest pin differs: " + name)
    _integer(manifest["payload_files"], "manifest payload files", MAX_FILES - 1, 1)
    _integer(manifest["payload_bytes"], "manifest payload bytes", MAX_PACKET_BYTES, 1)
    need(manifest["payload_files"] == len(inventory)
         and manifest["payload_bytes"] == sum(len(files[name]) for name in inventory),
         "manifest encoded totals differ")
    need(all(relative_name(name) in files for name in required_files), "required payload is missing")
    for name, expected in source_pins.items():
        name = relative_name(name)
        need(name.startswith("source/") and name in files and type(expected) is dict
             and expected == pin(files[name]), "caller source snapshot differs: " + name)
    actual_source = {name for name in files if name.startswith("source/")}
    need(actual_source == set(source_pins), "complete source snapshot namespace differs")
    expanded_sizes = {name: len(raw) for name, raw in files.items() if not name.endswith(".gz")}
    need(sum(expanded_sizes.values()) <= MAX_EXPANDED_BYTES, "expanded ordinary-byte cap exceeded")
    return CapturedBundle(Path(root), manifest_sha256, manifest, files, expanded_sizes)


class Journal:
    """Exclusive bounded NDJSON writer for one process-visible job."""

    def __init__(self, path):
        self.path = Path(path)
        need(self.path.is_absolute() and ".." not in self.path.parts,
             "absolute canonical journal destination required")
        parent = _root_fd(self.path.parent)
        try:
            self.fd = os.open(self.path.name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                              0o600, dir_fd=parent)
        finally:
            os.close(parent)
        self.records, self.total_bytes, self.closed = 0, 0, False

    def write(self, record):
        need(not self.closed and type(record) is dict
             and not {"schema", "index"}.intersection(record), "journal fields may not replace authority")
        need(type(record.get("event")) is str
             and re.fullmatch(r"[a-z0-9_]{1,80}", record["event"]), "bounded journal event required")
        need(self.records < MAX_JOURNAL_LINES, "journal line cap exceeded")
        raw = (json.dumps({"schema": JOURNAL_SCHEMA, "index": self.records, **record},
                          sort_keys=True, allow_nan=False) + "\n").encode()
        need(len(raw) <= MAX_JOURNAL_RECORD_BYTES
             and self.total_bytes + len(raw) <= MAX_JOURNAL_BYTES, "journal byte cap exceeded")
        written = 0
        while written < len(raw):
            progress = os.write(self.fd, raw[written:])
            need(progress > 0, "journal write made no progress")
            written += progress
        os.fsync(self.fd)
        self.records += 1
        self.total_bytes += len(raw)

    def close(self):
        if not self.closed:
            os.fsync(self.fd)
            os.close(self.fd)
            self.closed = True


def journal_records(raw):
    need(type(raw) is bytes and len(raw) <= MAX_JOURNAL_BYTES and raw.endswith(b"\n"),
         "bounded complete journal bytes required")
    lines = raw.splitlines()
    need(0 < len(lines) <= MAX_JOURNAL_LINES, "bounded journal line count required")
    result = []
    for index, line in enumerate(lines):
        need(len(line) + 1 <= MAX_JOURNAL_RECORD_BYTES, "journal record cap exceeded")
        value = load_json(line)
        need(type(value) is dict and value.get("schema") == JOURNAL_SCHEMA
             and type(value.get("index")) is int and value["index"] == index
             and type(value.get("event")) is str
             and re.fullmatch(r"[a-z0-9_]{1,80}", value["event"]), "journal sequence differs")
        result.append(value)
    return result
