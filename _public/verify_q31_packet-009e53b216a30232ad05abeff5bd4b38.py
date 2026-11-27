#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Bounded authentication of a retained Q31 DQI packet, from saved bytes only.

No producer, simulator, notebook, SDK, estimator or scientific routine is
imported or executed. An independently supplied manifest digest is mandatory.
The optional archive digest additionally binds the ZIP's exact representation.
The checker streams files, gzip members and ZIP members without extraction,
JSON decoding of scientific results or numerical-state reconstruction.

Manifest fields: schema, files={name:{bytes,sha256}}, and
gzip_members={name:{decoded_bytes,decoded_sha256}}. Additional provenance fields
are authenticated by the external manifest digest but are not interpreted.
The API's finite deadline is cooperative; the CLI adds real-time/CPU limits.
These do not certify blocked I/O, RSS, interpreter startup or hostile writers.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import gzip
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import signal
import stat
import sys
import time
import zipfile
import zlib

SCHEMA = "openquantum.dqi.q31.public_packet.v1"
MANIFEST = "manifest.json"
ARCHIVE = "packet.zip"
READER_NAME = "code/verify_q31_packet.py"
MAX_FILES = 64
MAX_ENTRIES = 256
MAX_DEPTH = 8
MAX_MANIFEST_BYTES = 128 << 10
MAX_FILE_BYTES = 64 << 20
MAX_TOTAL_BYTES = 128 << 20
MAX_DECODED_BYTES = 64 << 20
MAX_DECODED_TOTAL_BYTES = 128 << 20
MAX_SECONDS = 55.0
CHUNK = 1 << 20
HASH = re.compile(r"[0-9a-f]{64}\Z")
NOFOLLOW = getattr(os, "O_NOFOLLOW", 0)
DIRECTORY = getattr(os, "O_DIRECTORY", 0)

# Immutable original emitted inputs and actual simulator source. Source headers
# retain their original status; hashing them adds no scientific acceptance.
SOURCE_PINS = {
    "source/src/openquantum/optimization_dqi_path_majority.py":
        {"bytes": 36874, "sha256": "ba3015dbdf35fe3ccec6a79503f2e911b735c2ea716969f690eb5fbc5e3c61bf"},
    "source/assets/generated/optimization/dqi-path-majority/generated/program.ndjson":
        {"bytes": 94905, "sha256": "b1a422a454fd13ece43c21e83bce17cffa919174a1741544ee9445e6c9e1c22b"},
    "source/assets/generated/optimization/dqi-path-majority/generated/program.qasm":
        {"bytes": 39912, "sha256": "a43c9d0ae35facdf0f19d68053bff42488db092ca9ba96f24eac787ab52fc1bd"},
    "source/assets/generated/optimization/dqi-path-majority/generated/program-ledger.json":
        {"bytes": 6199, "sha256": "26f240f45234477a0e739004ccec8921c6c6581b1c631ee10ed0f786ed3324fc"},
    "source/assets/generated/optimization/dqi-path-majority/input-k3.json":
        {"bytes": 71, "sha256": "3ffac5f985d06910bd5c194a5e56b15beffaa3535d7b76b9e05743717faeab30"},
    "code/q31_sparse.py":
        {"bytes": 27721, "sha256": "df0b0e29f44452a2610a4bbb5dbce8d291fc995819bcdf5cd9d2d457cc5baee7"},
}
RAW_RESULT_PINS = {
    "results/RESULT.json.gz":
        {"decoded_bytes": 44509, "decoded_sha256": "8fc1041c706767aff290c3af5650f2b5d3e5f53d729cb0f77574b194b7acc2aa"},
    "results/decoder-full-sparse-state.json.gz":
        {"decoded_bytes": 114116, "decoded_sha256": "2b4c2de7a80d0c3b68e4d981b7dd6f2300b5962d76e8965a0790e7ccd10e4dda"},
    "results/full-output-law.json.gz":
        {"decoded_bytes": 53584490, "decoded_sha256": "ec48977cce1badca33d2ab1b926c6ecc0ce54bb2fc25dc1d400499308f49a78e"},
    "results/hadamard-full-sparse-state.json.gz":
        {"decoded_bytes": 14900587, "decoded_sha256": "cfd82ca4e836a2709391ee26e398195b559a72f680b841f563fc2ca742c3f913"},
    "results/literal-primitive-trace.json.gz":
        {"decoded_bytes": 337231, "decoded_sha256": "1834f92461277e79605e5cc960f5e157128261955c2545f17992a2e668b740e6"},
    "results/preparation-full-sparse-state.json.gz":
        {"decoded_bytes": 107383, "decoded_sha256": "59a13fe3b65223a371eb6b2af65030c6a19b47dcdc0ec9c0d83efc3fce16983d"},
    "results/reference-model-227-draws.json.gz":
        {"decoded_bytes": 17374, "decoded_sha256": "356646006a46464724baf3dbd21941760a5c666ae078198f3c1b34352dfef242"},
    "results/sign-full-sparse-state.json.gz":
        {"decoded_bytes": 107411, "decoded_sha256": "63f30f557a2a3c3ff80687adb365bd17406bc11df88d08ae36386a1e39b6ef7c"},
    "results/syndrome-full-sparse-state.json.gz":
        {"decoded_bytes": 107945, "decoded_sha256": "5c2b29064ccf4c6e4e2c1dbd323fd50277a3cc5c27101f62b32fc79033480d08"},
}


class VerificationError(ValueError):
    """A saved packet differs from its bounded authentication contract."""


def require(condition, message):
    if not condition:
        raise VerificationError(message)


def digest(value):
    require(type(value) is str and HASH.fullmatch(value) is not None,
            "A lowercase SHA-256 digest is required")
    return value


def member_name(value):
    require(type(value) is str and 0 < len(value) <= 240 and value.isascii(),
            "Invalid packet member name")
    require("\\" not in value and ":" not in value and "\x00" not in value,
            "Unsafe packet member name")
    path = PurePosixPath(value)
    require(not path.is_absolute() and value == path.as_posix()
            and all(part not in {"", ".", ".."} for part in value.split("/"))
            and len(path.parts) <= MAX_DEPTH, "Unsafe packet member path")
    return value


def strict_json(raw):
    def pairs(values):
        result = {}
        for key, value in values:
            require(key not in result, "Duplicate manifest JSON key")
            result[key] = value
        return result
    try:
        return json.loads(raw, object_pairs_hook=pairs,
                          parse_constant=lambda value: require(False, "Nonfinite manifest JSON"))
    except VerificationError:
        raise
    except (UnicodeError, json.JSONDecodeError, RecursionError, ValueError) as error:
        raise VerificationError("Invalid manifest JSON") from error


def checkpoint(deadline):
    require(time.monotonic() < deadline, "Saved verification deadline exceeded")


@contextmanager
def ordinary_member(rootfd, name, maximum, deadline):
    member_name(name)
    checkpoint(deadline)
    parts = name.split("/")
    held = []
    fd = None
    try:
        parent = rootfd
        for part in parts[:-1]:
            child = os.open(part, os.O_RDONLY | DIRECTORY | NOFOLLOW, dir_fd=parent)
            require(stat.S_ISDIR(os.fstat(child).st_mode), "Member ancestor is not a directory")
            held.append(child)
            parent = child
        fd = os.open(parts[-1], os.O_RDONLY | NOFOLLOW, dir_fd=parent)
        info = os.fstat(fd)
        require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1,
                "An ordinary, unlinked packet file is required")
        require(0 <= info.st_size <= maximum, "Packet file size cap exceeded")
        with os.fdopen(fd, "rb", closefd=False) as stream:
            yield stream, info
            after = os.fstat(fd)
            require((info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns,
                     info.st_ctime_ns, info.st_nlink)
                    == (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns,
                        after.st_ctime_ns, after.st_nlink), "Packet file changed while read")
    finally:
        if fd is not None:
            os.close(fd)
        for item in reversed(held):
            os.close(item)


def stream_hash(stream, expected_bytes, maximum, deadline):
    require(type(expected_bytes) is int and 0 <= expected_bytes <= maximum,
            "Invalid bounded member byte count")
    count = 0
    hashed = hashlib.sha256()
    while True:
        checkpoint(deadline)
        block = stream.read(min(CHUNK, expected_bytes - count + 1))
        if not block:
            break
        count += len(block)
        require(count <= expected_bytes, "Stream exceeds declared byte count")
        hashed.update(block)
    require(count == expected_bytes, "Stream differs from declared byte count")
    return hashed.hexdigest()


def inventory(rootfd, deadline):
    found, directories = {}, set()
    entries, total = 0, 0
    def visit(fd, prefix, depth):
        nonlocal entries, total
        require(depth <= MAX_DEPTH, "Packet directory depth cap exceeded")
        checkpoint(deadline)
        with os.scandir(fd) as items:
            for entry in items:
                checkpoint(deadline)
                entries += 1
                require(entries <= MAX_ENTRIES, "Packet inventory entry cap exceeded")
                name = member_name(prefix + entry.name)
                info = entry.stat(follow_symlinks=False)
                require(not stat.S_ISLNK(info.st_mode), "Packet contains a symlink")
                if stat.S_ISDIR(info.st_mode):
                    directories.add(name)
                    child = os.open(entry.name, os.O_RDONLY | DIRECTORY | NOFOLLOW, dir_fd=fd)
                    try:
                        visit(child, name + "/", depth + 1)
                    finally:
                        os.close(child)
                else:
                    require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1,
                            "Packet contains a linked or nonregular file")
                    require(len(found) < MAX_FILES and info.st_size <= MAX_FILE_BYTES,
                            "Packet file count or size cap exceeded")
                    total += info.st_size
                    require(total <= MAX_TOTAL_BYTES, "Packet total byte cap exceeded")
                    found[name] = (info.st_dev, info.st_ino, info.st_size,
                                   info.st_mtime_ns, info.st_ctime_ns, info.st_nlink)
    visit(rootfd, "", 0)
    return found, directories, total


def manifest_rows(raw):
    document = strict_json(raw)
    require(type(document) is dict and document.get("schema") == SCHEMA,
            "Packet manifest schema differs")
    files = document.get("files")
    require(type(files) is dict and 1 <= len(files) <= MAX_FILES - 2,
            "Invalid manifest file map")
    total = 0
    for name, pin in files.items():
        member_name(name)
        require(name not in {MANIFEST, ARCHIVE}, "Manifest has a cyclic member row")
        require(type(pin) is dict and set(pin) == {"bytes", "sha256"},
                "Invalid manifest member pin")
        require(type(pin["bytes"]) is int and 0 <= pin["bytes"] <= MAX_FILE_BYTES,
                "Invalid manifest member byte count")
        digest(pin["sha256"])
        total += pin["bytes"]
    require(total <= MAX_TOTAL_BYTES, "Manifest payload byte cap exceeded")
    gz = document.get("gzip_members")
    require(type(gz) is dict and len(gz) <= len(files), "Invalid gzip member map")
    total_decoded = 0
    for name, pin in gz.items():
        require(name in files and name.endswith(".gz"), "Gzip member is absent or misnamed")
        require(type(pin) is dict and set(pin) == {"decoded_bytes", "decoded_sha256"},
                "Invalid gzip decoded pin")
        require(type(pin["decoded_bytes"]) is int
                and 0 <= pin["decoded_bytes"] <= MAX_DECODED_BYTES,
                "Gzip decoded byte cap exceeded")
        digest(pin["decoded_sha256"])
        total_decoded += pin["decoded_bytes"]
    require(total_decoded <= MAX_DECODED_TOTAL_BYTES, "Gzip decoded total byte cap exceeded")
    require({name for name in files if name.endswith(".gz")} == set(gz),
            "A gzip file lacks a decoded identity row")
    require(all(files.get(name) == pin for name, pin in SOURCE_PINS.items()),
            "Immutable original source identity rows differ")
    require(all(gz.get(name) == pin for name, pin in RAW_RESULT_PINS.items()),
            "Immutable original decoded result identity rows differ")
    return files, gz


def expected_directories(names):
    result = set()
    for name in names:
        parts = name.split("/")
        for count in range(1, len(parts)):
            result.add("/".join(parts[:count]))
    return result


def verify_gzip(rootfd, name, pin, deadline):
    with ordinary_member(rootfd, name, MAX_FILE_BYTES, deadline) as (source, _):
        try:
            with gzip.GzipFile(fileobj=source, mode="rb") as decoded:
                actual = stream_hash(decoded, pin["decoded_bytes"], MAX_DECODED_BYTES, deadline)
        except (gzip.BadGzipFile, EOFError, OSError, zlib.error) as error:
            raise VerificationError("Invalid, corrupt or truncated gzip member") from error
    require(actual == pin["decoded_sha256"], "Gzip decoded identity differs")


def verify_archive(rootfd, expected, deadline, archive_digest):
    with ordinary_member(rootfd, ARCHIVE, MAX_FILE_BYTES, deadline) as (source, info):
        actual_archive_digest = stream_hash(source, info.st_size, MAX_FILE_BYTES, deadline)
        if archive_digest is not None:
            require(actual_archive_digest == digest(archive_digest), "Archive byte identity differs")
        source.seek(0)
        try:
            with zipfile.ZipFile(source, mode="r") as archive:
                rows = archive.infolist()
                require(len(rows) == len(expected) <= MAX_FILES - 1,
                        "Archive member count differs")
                names, declared = set(), 0
                for row in rows:
                    checkpoint(deadline)
                    name = member_name(row.filename)
                    require(name in expected and name not in names, "Archive has extra or duplicate member")
                    names.add(name)
                    mode = row.external_attr >> 16
                    require(not row.is_dir() and stat.S_IFMT(mode) in {0, stat.S_IFREG},
                            "Archive has a directory or nonregular member")
                    require(not row.flag_bits & 1 and row.compress_type in
                            {zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED},
                            "Encrypted or unsupported ZIP member")
                    pin = expected[name]
                    require(row.file_size == pin["bytes"] <= MAX_FILE_BYTES
                            and row.compress_size <= MAX_FILE_BYTES,
                            "Archive member byte count differs")
                    declared += row.file_size
                    require(declared <= MAX_TOTAL_BYTES, "Archive decoded total byte cap exceeded")
                    with archive.open(row, "r") as stream:
                        actual = stream_hash(stream, pin["bytes"], MAX_FILE_BYTES, deadline)
                    require(actual == pin["sha256"], "Archive member identity differs")
                require(names == set(expected), "Archive membership differs")
        except (zipfile.BadZipFile, RuntimeError, NotImplementedError, EOFError, OSError, zlib.error) as error:
            raise VerificationError("Invalid or corrupt packet archive") from error
    return actual_archive_digest


def verify_packet(bundle, manifest_sha256, *, archive_sha256=None,
                  seconds=MAX_SECONDS):
    """Authenticate a closed saved packet; return small non-scientific counts."""
    digest(manifest_sha256)
    require(NOFOLLOW and DIRECTORY and os.open in os.supports_dir_fd
            and os.scandir in os.supports_fd,
            "Anchored no-follow filesystem APIs are required")
    require(type(seconds) in (int, float) and 0 < seconds <= MAX_SECONDS,
            "Verification deadline may only be tightened")
    deadline = time.monotonic() + seconds
    rootfd = None
    try:
        rootfd = os.open(os.fspath(bundle), os.O_RDONLY | DIRECTORY | NOFOLLOW)
        require(stat.S_ISDIR(os.fstat(rootfd).st_mode), "Packet root is not a directory")
        before = inventory(rootfd, deadline)
        require(MANIFEST in before[0] and ARCHIVE in before[0], "Packet lacks manifest or archive")
        with ordinary_member(rootfd, MANIFEST, MAX_MANIFEST_BYTES, deadline) as (stream, info):
            raw = stream.read(MAX_MANIFEST_BYTES + 1)
            require(len(raw) == info.st_size <= MAX_MANIFEST_BYTES, "Manifest byte cap exceeded")
        require(hashlib.sha256(raw).hexdigest() == manifest_sha256,
                "Externally pinned manifest identity differs")
        files, gz = manifest_rows(raw)
        require(READER_NAME in files, "Packet lacks its exact saved reader")
        reader = Path(__file__)
        info = reader.lstat()
        require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1
                and info.st_size <= MAX_MANIFEST_BYTES,
                "Running reader is not a bounded ordinary source file")
        running = reader.read_bytes()
        require(files[READER_NAME] == {"bytes": len(running), "sha256": hashlib.sha256(running).hexdigest()},
                "Running reader differs from its saved packet snapshot")
        expected = set(files) | {MANIFEST, ARCHIVE}
        require(set(before[0]) == expected
                and before[1] == expected_directories(expected),
                "Closed filesystem inventory differs")
        for name, pin in files.items():
            with ordinary_member(rootfd, name, MAX_FILE_BYTES, deadline) as (stream, info):
                require(info.st_size == pin["bytes"], "Packet member byte count differs")
                actual = stream_hash(stream, pin["bytes"], MAX_FILE_BYTES, deadline)
            require(actual == pin["sha256"], "Packet member identity differs")
        for name, pin in gz.items():
            verify_gzip(rootfd, name, pin, deadline)
        zipped = dict(files)
        zipped[MANIFEST] = {"bytes": len(raw), "sha256": manifest_sha256}
        archive_identity = verify_archive(rootfd, zipped, deadline, archive_sha256)
        require(inventory(rootfd, deadline) == before, "Packet changed during authentication")
        return {"status": "saved_bytes_authenticated_no_scientific_execution",
                "files": len(expected), "gzip_members": len(gz),
                "packet_bytes": before[2], "manifest_sha256": manifest_sha256,
                "archive_sha256": archive_identity,
                "archive_byte_pin_supplied": archive_sha256 is not None}
    except (OSError, OverflowError) as error:
        raise VerificationError("Packet filesystem boundary failure") from error
    finally:
        if rootfd is not None:
            os.close(rootfd)


@contextmanager
def cli_limits():
    def alarm(signum, frame):
        raise VerificationError("CLI real-time limit exceeded")
    old_handler = signal.signal(signal.SIGALRM, alarm)
    signal.setitimer(signal.ITIMER_REAL, MAX_SECONDS)
    try:
        try:
            import resource
            soft, hard = resource.getrlimit(resource.RLIMIT_CPU)
            ceiling = int(MAX_SECONDS)
            new_soft = ceiling if soft == resource.RLIM_INFINITY else min(soft, ceiling)
            new_hard = ceiling + 1 if hard == resource.RLIM_INFINITY else min(hard, ceiling + 1)
            resource.setrlimit(resource.RLIMIT_CPU, (min(new_soft, new_hard), new_hard))
        except ImportError:
            pass
        yield
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, old_handler)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--packet", type=Path, required=True)
    parser.add_argument("--manifest-sha256", required=True)
    parser.add_argument("--archive-sha256")
    arguments = parser.parse_args(argv)
    try:
        with cli_limits():
            report = verify_packet(arguments.packet, arguments.manifest_sha256,
                                   archive_sha256=arguments.archive_sha256)
        print(json.dumps(report, sort_keys=True))
        return 0
    except (VerificationError, OSError) as error:
        print("Q31 saved packet refused: " + str(error), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
