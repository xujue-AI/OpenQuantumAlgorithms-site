#!/usr/bin/env python3
"""Bind a declared fresh HDQI container to the unchanged canonical sources.

The original packet and its saved reader retain their exact identities. This
separate stdlib consumer authenticates that canonical packet, the raw source
root used by the producer, and the fresh packet's seventeen embedded sources.
It then applies the unchanged saved reader to the producer-declared fresh
manifest/archive identities. Producer stdout is a declaration, not independent
proof of a fresh execution or historical scientific identity. No source,
reference, PRNG, notebook, native, physical or acceptance claim is renewed.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
from pathlib import Path, PurePosixPath
import stat
import time
from types import ModuleType
import zipfile
import zlib

READER_BYTES = 45501
READER_SHA256 = "78736e3fe355ef5d15fbfda229fd7a88946babdadb070cd72f532580acd7ad00"
CANONICAL_MANIFEST_SHA256 = "034b42eb3ddae87c0ac825e0d98e203fcee492ad8e835379e8bec03a0fb1b601"
CANONICAL_ARCHIVE_SHA256 = "1279147184b644e3a79358400a06a5ce85df487bc3fff0e409c8a924f579f823"
MAX_REPORT_BYTES = 64 << 10
MAX_REPORT_LINES = 256
DECLARATION_FIELDS = frozenset((
    "status", "files", "payload_bytes", "manifest_sha256", "archive_sha256",
    "wall_seconds", "source_pins", "actual_notebook_kernel_or_native_or_physical_jobs"))
FALSE_READER_FLAGS = (
    "fresh_quantum_source_replay", "fresh_independent_Hamiltonian_reference_execution",
    "scientific_or_numerical_acceptance_renewed", "native_QDK_GPU_physical_jobs",
    "actual_notebook_kernel_execution", "formal_or_publication_acceptance_renewed")


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _stamp(value):
    return (value.st_dev, value.st_ino, value.st_mode, value.st_nlink,
            value.st_size, value.st_mtime_ns, value.st_ctime_ns)


def _bootstrap_bytes(path, maximum):
    """Admit authenticated local reader bytes through ordinary POSIX descriptors."""
    path = Path(path).absolute()
    _require(all(hasattr(os, name) for name in ("O_DIRECTORY", "O_NOFOLLOW", "O_NONBLOCK")),
             "POSIX descriptor APIs required")
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_NONBLOCK
    parent = os.open(path.anchor, flags)
    descriptor = None
    try:
        for part in path.parts[1:-1]:
            _require(part not in (".", ".."), "noncanonical reader parent")
            child = os.open(part, flags, dir_fd=parent)
            os.close(parent)
            parent = child
        before = os.stat(path.name, dir_fd=parent, follow_symlinks=False)
        _require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
                 and before.st_size <= maximum, "bounded ordinary reader source required")
        descriptor = os.open(path.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK,
                             dir_fd=parent)
        _require(_stamp(os.fstat(descriptor)) == _stamp(before), "reader changed before admission")
        chunks, size = [], 0
        while True:
            part = os.read(descriptor, min(65536, maximum + 1 - size))
            if not part:
                break
            chunks.append(part)
            size += len(part)
            _require(size <= maximum, "reader source grew beyond byte bound")
        _require(_stamp(os.fstat(descriptor)) == _stamp(before)
                 and _stamp(os.stat(path.name, dir_fd=parent, follow_symlinks=False)) == _stamp(before),
                 "reader source changed during admission")
        return b"".join(chunks)
    finally:
        if descriptor is not None:
            os.close(descriptor)
        os.close(parent)


def _load_reader(path=None):
    path = Path(path or Path(__file__).parent / "verify_hamiltonian_dqi_saved.py").absolute()
    raw = _bootstrap_bytes(path, READER_BYTES)
    _require(len(raw) == READER_BYTES and hashlib.sha256(raw).hexdigest() == READER_SHA256,
             "canonical saved-reader source identity differs")
    module = ModuleType("_hdqi_fresh_authenticated_saved_reader")
    module.__file__ = str(path)
    # Only externally hash-pinned local stdlib reader bytes execute, never supplied packet code.
    exec(compile(raw, str(path), "exec"), module.__dict__)
    return module, raw


def _declaration(raw, reader, budget):
    _require(len(raw) <= MAX_REPORT_BYTES, "producer stdout byte bound exceeded")
    lines = raw.decode("utf-8").splitlines()
    _require(len(lines) <= MAX_REPORT_LINES, "producer stdout line bound exceeded")
    try:
        parsed = reader._json(raw, budget)
    except (ValueError, UnicodeError):
        found = []
        for index, line in enumerate(lines):
            budget.tick()
            if not line.strip().startswith("{"):
                continue
            try:
                value = reader._json(line.encode("utf-8"), budget)
            except ValueError as error:
                raise ValueError("malformed JSON-looking producer stdout line") from error
            if type(value) is dict and value.get("status") == "bounded_science_packet_generated":
                found.append((index + 1, value))
        _require(len(found) == 1, "unique typed producer JSON declaration required")
        line_number, parsed = found[0]
        profile = {"format": "unique_bounded_line_declaration", "line": line_number}
    else:
        profile = {"format": "pure_json", "line": None}
    _require(type(parsed) is dict and set(parsed) == DECLARATION_FIELDS
             and parsed["status"] == "bounded_science_packet_generated",
             "complete typed bounded-science producer declaration required")
    _require(parsed["actual_notebook_kernel_or_native_or_physical_jobs"] is False,
             "producer declaration cannot promote execution scope")
    reader.integer(parsed["files"], reader.MAX_MEMBERS, 1)
    reader.integer(parsed["payload_bytes"], reader.MAX_PAYLOAD_BYTES + 2 * reader.MAX_FILE_BYTES, 1)
    for name in ("manifest_sha256", "archive_sha256"):
        reader.sha_string(parsed[name])
    _require(type(parsed["wall_seconds"]) in (int, float)
             and math.isfinite(parsed["wall_seconds"]) and 0 <= parsed["wall_seconds"] <= 120,
             "producer declaration exceeds original finite 120-second command scope")
    _require(type(parsed["source_pins"]) is dict, "producer source roster required")
    return parsed, profile


def _remaining(budget):
    budget.tick()
    remaining = budget.deadline - time.monotonic()
    _require(remaining > 0, "global fresh-reader time limit exceeded")
    return remaining


def _source_snapshot(root, sources, pins, reader, budget):
    root, names, directories = reader.inventory(root, budget)
    expected_dirs = {parent.as_posix() for name in sources
                     for parent in PurePosixPath(name).parents if parent.as_posix() != "."}
    _require(names == set(sources) and directories == expected_dirs,
             "trusted raw source root must contain exactly the canonical seventeen-file closure")
    snapshot = {}
    for name, expected in sources.items():
        budget.tick()
        raw = reader.ordinary_bytes(root / name, pins["code/" + name]["bytes"])
        _require(len(raw) == pins["code/" + name]["bytes"] and reader.digest(raw) == expected,
                 "trusted raw source pin differs: " + name)
        snapshot[name] = raw
    return root, snapshot


def verify_fresh_bundle(bundle, *, producer_report, source_root, canonical_bundle=None,
                        max_seconds=60):
    _require(type(max_seconds) in (int, float) and math.isfinite(max_seconds)
             and 0 < max_seconds <= 60, "global fresh-reader deadline must be in (0,60] seconds")
    started = time.monotonic()
    reader, reader_raw = _load_reader()
    budget = reader.Budget(max_seconds)
    budget.deadline = started + max_seconds
    canonical_root = Path(canonical_bundle or Path(__file__).resolve().parents[1]
                          / "assets/generated/hamiltonian-dqi").absolute()
    canonical_check = reader.verify_saved_bundle(
        canonical_root, expected_manifest_sha256=CANONICAL_MANIFEST_SHA256,
        expected_archive_sha256=CANONICAL_ARCHIVE_SHA256, max_seconds=_remaining(budget))
    canonical_raw = reader.ordinary_bytes(canonical_root / "manifest.json", 1 << 20)
    _require(reader.digest(canonical_raw) == CANONICAL_MANIFEST_SHA256,
             "canonical manifest changed after authenticated reading")
    canonical = reader._json(canonical_raw, budget)
    sources = canonical["source_sha256"]
    _require(len(sources) == 17, "canonical seventeen-source roster required")
    source_path, source_bytes = _source_snapshot(source_root, sources, canonical["files"], reader, budget)
    report_path = Path(producer_report).absolute()
    report_raw = reader.ordinary_bytes(report_path, MAX_REPORT_BYTES)
    declared, declaration_profile = _declaration(report_raw, reader, budget)
    _require(declared["source_pins"] == sources, "declared source roster differs from canonical identity")
    fresh_root = Path(bundle).absolute()
    fresh_manifest_raw = reader.ordinary_bytes(fresh_root / "manifest.json", 1 << 20)
    _require(reader.digest(fresh_manifest_raw) == declared["manifest_sha256"],
             "declared fresh manifest identity differs")
    fresh = reader._json(fresh_manifest_raw, budget)
    _require(type(fresh) is dict and fresh.get("source_sha256") == sources,
             "fresh embedded source roster differs from canonical identity")
    fresh_files = fresh.get("files")
    _require(type(fresh_files) is dict and declared["files"] == len(fresh_files) + 2,
             "declared fresh member count differs")
    for name, raw in source_bytes.items():
        budget.tick()
        _require(fresh_files.get("code/" + name) == canonical["files"]["code/" + name]
                 and reader.ordinary_bytes(fresh_root / "code" / name, len(raw)) == raw,
                 "fresh embedded source bytes differ: " + name)
    archive_raw = reader.ordinary_bytes(fresh_root / "packet.zip")
    _require(reader.digest(archive_raw) == declared["archive_sha256"],
             "declared fresh archive identity differs")
    fresh_check = reader.verify_saved_bundle(
        fresh_root, expected_manifest_sha256=declared["manifest_sha256"],
        expected_archive_sha256=declared["archive_sha256"], max_seconds=_remaining(budget))
    _require(declared["payload_bytes"] == fresh_check["retained_bytes"]
             + len(fresh_manifest_raw) + len(archive_raw), "declared fresh payload byte total differs")
    for check in (canonical_check, fresh_check):
        _require(all(check.get(name) is False for name in FALSE_READER_FLAGS),
                 "unchanged reader execution or acceptance scope was promoted")
    _, after_sources = _source_snapshot(source_path, sources, canonical["files"], reader, budget)
    _require(after_sources == source_bytes and reader.ordinary_bytes(report_path, MAX_REPORT_BYTES) == report_raw,
             "trusted source root or producer declaration changed during invocation")
    _require(reader.ordinary_bytes(canonical_root / "manifest.json", 1 << 20) == canonical_raw
             and reader.digest(reader.ordinary_bytes(canonical_root / "packet.zip")) == CANONICAL_ARCHIVE_SHA256
             and reader.ordinary_bytes(Path(reader.__file__), READER_BYTES) == reader_raw,
             "canonical packet or running reader changed during invocation")
    budget.tick()
    return {
        "status": "fresh_declared_container_bound_to_canonical_sources_and_saved_checks",
        "canonical_manifest_sha256": CANONICAL_MANIFEST_SHA256,
        "canonical_archive_sha256": CANONICAL_ARCHIVE_SHA256,
        "canonical_reader_sha256": READER_SHA256,
        "canonical_source_count": 17, "canonical_source_roster_and_bytes_matched": True,
        "trusted_raw_source_root_matched": True,
        "producer_stdout": {"bytes": len(report_raw), "sha256": reader.digest(report_raw),
                            **declaration_profile},
        "fresh_manifest_sha256": declared["manifest_sha256"],
        "fresh_archive_sha256": declared["archive_sha256"],
        "fresh_identity_binding": "producer-declared container digests; not independent execution or historical-science authentication",
        "independent_fresh_container_authentication": False,
        "fresh_producer_execution_established": False,
        "historical_scientific_identity_established": False,
        "fresh_PRNG_certificate": False,
        "saved_reader": fresh_check,
        **{name: False for name in FALSE_READER_FLAGS},
        "limits_are_cooperative_reading_not_universal_hostile_filesystem_runtime_guarantees": True,
        "wall_seconds": time.monotonic() - started,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle", type=Path, required=True)
    parser.add_argument("--producer-report", type=Path, required=True)
    parser.add_argument("--source-root", type=Path, required=True)
    parser.add_argument("--canonical-bundle", type=Path)
    parser.add_argument("--max-seconds", type=float, default=60)
    args = parser.parse_args(argv)
    result = verify_fresh_bundle(args.bundle, producer_report=args.producer_report,
                                 source_root=args.source_root, canonical_bundle=args.canonical_bundle,
                                 max_seconds=args.max_seconds)
    print(json.dumps(result, sort_keys=True, allow_nan=False))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ValueError, TypeError, OSError, zipfile.BadZipFile, zlib.error) as error:
        print("HDQI fresh reader refused: " + str(error), file=__import__("sys").stderr)
        raise SystemExit(2)
