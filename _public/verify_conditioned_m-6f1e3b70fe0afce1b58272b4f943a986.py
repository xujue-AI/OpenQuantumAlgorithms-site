#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Passive, bounded identity checks for one conditioned-MPF portable packet.

This stdlib reader never imports packet modules, executes notebooks or renews
scientific acceptance. A trusted caller supplies the manifest digest and, when
checking the companion archive, its separate digest. ZIP members are read in
memory rather than extracted. SOURCE-MANIFEST and scientific/manifest.json are
checked against the externally authenticated packet mapping.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import struct
import zipfile
import zlib

MANIFEST_NAME = "packet-manifest.json"
SCHEMA = "conditioned-multiproduct-packet-v1"
MAX_MEMBERS = 512
MAX_MEMBER_BYTES = 64 * 1024 * 1024
MAX_TOTAL_BYTES = 128 * 1024 * 1024
MAX_MANIFEST_BYTES = 512 * 1024
MAX_ARCHIVE_BYTES = 128 * 1024 * 1024
MAX_CENTRAL_BYTES = 512 * 1024
MAX_PATH_LENGTH = 240
MAX_PATH_DEPTH = 12
MAX_TREE_ENTRIES = MAX_MEMBERS * MAX_PATH_DEPTH
MAX_GZIP_DECODED = 32 * 1024 * 1024
CHUNK = 64 * 1024


def _digest(value, label):
    if type(value) is not str or re.fullmatch(r"[0-9a-f]{64}", value) is None:
        raise ValueError(f"{label} must be an externally supplied lowercase SHA-256")
    return value


def _name(value):
    if (type(value) is not str or not 1 <= len(value) <= MAX_PATH_LENGTH
            or "\\" in value or "\0" in value):
        raise ValueError("Invalid packet-relative member name")
    path = PurePosixPath(value)
    if (not path.parts or path.is_absolute() or path.as_posix() != value or ".." in path.parts
            or len(path.parts) > MAX_PATH_DEPTH):
        raise ValueError("Noncanonical packet-relative member name")
    return path.parts


def _pairs(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError("Duplicate JSON object key")
        result[key] = value
    return result


def _json(raw, label):
    if len(raw) > MAX_MANIFEST_BYTES:
        raise ValueError(f"{label} exceeds its JSON byte cap")
    try:
        return json.loads(raw, object_pairs_hook=_pairs,
                          parse_constant=lambda _: (_ for _ in ()).throw(ValueError("Nonfinite JSON")))
    except (UnicodeError, json.JSONDecodeError, RecursionError) as exc:
        raise ValueError(f"Invalid bounded {label}") from exc


def _mapping(mapping):
    if type(mapping) is not dict or not 1 <= len(mapping) < MAX_MEMBERS:
        raise ValueError("Packet file mapping exceeds its member count cap")
    total = 0
    for name, record in mapping.items():
        _name(name)
        if (type(record) is not dict or set(record) != {"bytes", "sha256"}
                or type(record["bytes"]) is not int
                or not 0 <= record["bytes"] <= MAX_MEMBER_BYTES):
            raise ValueError("Invalid bounded packet-member record")
        _digest(record["sha256"], "member digest")
        total += record["bytes"]
        if total > MAX_TOTAL_BYTES:
            raise ValueError("Packet mapping exceeds its aggregate byte cap")
    if MANIFEST_NAME in mapping:
        raise ValueError("Packet manifest cannot hash itself")
    # A file cannot also be the parent directory of another member.
    for name in mapping:
        for parent in PurePosixPath(name).parents:
            if parent.as_posix() in mapping:
                raise ValueError("Packet member conflicts with an implied directory")
    return total


def _directory_flags():
    return os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0)


def _open_root(root):
    root = Path(root).absolute()
    if root != root.resolve() or not root.is_dir() or root.is_symlink():
        raise ValueError("Packet root must be a literal unlinked directory")
    descriptor = os.open(root, _directory_flags())
    if not stat.S_ISDIR(os.fstat(descriptor).st_mode):
        os.close(descriptor)
        raise ValueError("Packet root is not a directory")
    return descriptor


def _regular_read(descriptor, maximum, expected=None):
    before = os.fstat(descriptor)
    if (not stat.S_ISREG(before.st_mode) or before.st_nlink != 1
            or before.st_size > maximum or (expected is not None and before.st_size != expected)):
        raise ValueError("Member must be a singly linked bounded regular file")
    chunks, total = [], 0
    while True:
        block = os.read(descriptor, min(CHUNK, maximum - total + 1))
        if not block:
            break
        total += len(block)
        if total > maximum:
            raise ValueError("Member grew beyond its byte cap")
        chunks.append(block)
    after = os.fstat(descriptor)
    if (total != before.st_size or (before.st_dev, before.st_ino, before.st_size,
            before.st_mtime_ns, before.st_ctime_ns) != (after.st_dev, after.st_ino,
            after.st_size, after.st_mtime_ns, after.st_ctime_ns)):
        raise ValueError("Member changed during its bounded read")
    return b"".join(chunks)


def _read_member(root_fd, name, maximum, expected=None):
    parts = _name(name)
    directory = os.dup(root_fd)
    try:
        for part in parts[:-1]:
            child = os.open(part, _directory_flags(), dir_fd=directory)
            os.close(directory)
            directory = child
        flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
        file_fd = os.open(parts[-1], flags, dir_fd=directory)
        try:
            return _regular_read(file_fd, maximum, expected)
        finally:
            os.close(file_fd)
    except OSError as exc:
        raise ValueError(f"Unsafe or absent packet member: {name}") from exc
    finally:
        os.close(directory)


def _scan(root_fd, expected):
    implied = set()
    for name in expected:
        implied.update(parent.as_posix() for parent in PurePosixPath(name).parents
                       if parent.as_posix() != ".")
    actual, entries = set(), 0

    def visit(directory, prefix):
        nonlocal entries
        with os.scandir(directory) as children:
            for child in children:
                entries += 1
                if entries > MAX_TREE_ENTRIES:
                    raise ValueError("Packet tree exceeds its entry cap")
                name = f"{prefix}/{child.name}" if prefix else child.name
                _name(name)
                metadata = child.stat(follow_symlinks=False)
                if stat.S_ISDIR(metadata.st_mode):
                    if name not in implied:
                        raise ValueError("Undeclared packet directory")
                    next_fd = os.open(child.name, _directory_flags(), dir_fd=directory)
                    try:
                        visit(next_fd, name)
                    finally:
                        os.close(next_fd)
                elif (stat.S_ISREG(metadata.st_mode) and metadata.st_nlink == 1
                      and name in expected):
                    actual.add(name)
                else:
                    raise ValueError("Undeclared, linked or special packet entry")
    try:
        visit(root_fd, "")
    except OSError as exc:
        raise ValueError("Packet tree changed or contains an unsafe directory") from exc
    if actual != expected:
        raise ValueError("Packet tree does not have exact closed membership")


def _gzip(raw, name):
    """Validate one gzip frame with a fixed decoded-byte cap and chunk cap."""
    decoder = zlib.decompressobj(zlib.MAX_WBITS | 16)
    position, total, pending = 0, 0, b""
    try:
        while position < len(raw) or pending:
            if not pending:
                pending = raw[position:position + CHUNK]
                position += len(pending)
            output = decoder.decompress(pending, min(CHUNK, MAX_GZIP_DECODED - total + 1))
            total += len(output)
            if total > MAX_GZIP_DECODED:
                raise ValueError(f"{name} exceeds the decoded gzip cap")
            pending = decoder.unconsumed_tail
            if decoder.eof:
                if decoder.unused_data or pending or position != len(raw):
                    raise ValueError("Trailing or concatenated gzip data is unsupported")
                return total
        if not decoder.eof:
            raise ValueError("Truncated gzip frame")
    except zlib.error as exc:
        raise ValueError("Invalid gzip framing or checksum") from exc
    raise ValueError("Empty or incomplete gzip frame")


def _internal_manifests(saved, mapping):
    for internal_name, prefix, schema in (
        ("SOURCE-MANIFEST.json", "", None),
        ("scientific/manifest.json", "scientific/", "conditioned-mpf-scientific-result-v1"),
    ):
        if internal_name not in saved:
            raise ValueError(f"Missing internal manifest: {internal_name}")
        document = _json(saved[internal_name], internal_name)
        if type(document) is not dict or (schema is not None and document.get("schema") != schema):
            raise ValueError("Invalid internal manifest schema")
        files = document.get("files")
        _mapping(files)
        for name, record in files.items():
            full_name = prefix + name
            _name(full_name)
            if full_name == internal_name or mapping.get(full_name) != record:
                raise ValueError("Internal manifest differs from the packet mapping")
        if prefix:
            expected = {name for name in mapping if name.startswith(prefix)} - {internal_name}
            if {prefix + name for name in files} != expected:
                raise ValueError("Scientific manifest does not have exact closed membership")


def _archive_bytes(path):
    path = Path(path).absolute()
    if path != path.resolve() or path.is_symlink():
        raise ValueError("Archive must be a literal unlinked file")
    descriptor = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
                         | getattr(os, "O_NONBLOCK", 0))
    try:
        return _regular_read(descriptor, MAX_ARCHIVE_BYTES)
    finally:
        os.close(descriptor)


def _zip_admission(raw, member_count):
    # Authenticate and bound the central directory before ZipFile allocates its
    # Python member objects. The producer uses an ordinary single-disk ZIP,
    # without ZIP64, archive comments, descriptors or directory records.
    if len(raw) < 22 or raw[-22:-18] != b"PK\x05\x06":
        raise ValueError("Unsupported ZIP ending or comment")
    disk, central_disk, disk_count, total_count, central_size, central_start, comment = struct.unpack(
        "<4H2IH", raw[-18:])
    if (disk or central_disk or comment or disk_count != total_count
            or total_count != member_count or total_count > MAX_MEMBERS
            or central_size > MAX_CENTRAL_BYTES
            or central_start + central_size != len(raw) - 22):
        raise ValueError("ZIP central-directory admission failed")
    return central_start


def _verify_archive(raw, manifest_raw, mapping):
    records = dict(mapping)
    records[MANIFEST_NAME] = {"bytes": len(manifest_raw),
                              "sha256": hashlib.sha256(manifest_raw).hexdigest()}
    central_start = _zip_admission(raw, len(records))
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as bundle:
            infos = bundle.infolist()
            if len(infos) != len(records) or {info.filename for info in infos} != set(records):
                raise ValueError("ZIP members do not match the exact packet mapping")
            offset, total = 0, 0
            for info in sorted(infos, key=lambda item: item.header_offset):
                _name(info.filename)
                record = records[info.filename]
                if (info.is_dir() or info.create_system != 3
                        or not stat.S_ISREG(info.external_attr >> 16)
                        or info.external_attr & 0x10
                        or info.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED)
                        or info.flag_bits & ~0x800 or info.extract_version > 20
                        or info.file_size != record["bytes"] or info.file_size > MAX_MEMBER_BYTES
                        or info.header_offset != offset):
                    raise ValueError("Unsafe or unsupported ZIP member metadata")
                if offset + 30 > central_start or raw[offset:offset + 4] != b"PK\x03\x04":
                    raise ValueError("Invalid ZIP local header")
                fields = struct.unpack("<5H3I2H", raw[offset + 4:offset + 30])
                version, flags, method, _, _, crc, compressed, expanded, name_size, extra_size = fields
                if (version != info.extract_version or flags != info.flag_bits or method != info.compress_type
                        or crc != info.CRC or compressed != info.compress_size or expanded != info.file_size
                        or name_size > MAX_PATH_LENGTH * 4 or extra_size > 4096):
                    raise ValueError("ZIP local metadata differs from central metadata")
                offset += 30 + name_size + extra_size + compressed
                if offset > central_start:
                    raise ValueError("ZIP members overlap the central directory")
                digest, size = hashlib.sha256(), 0
                with bundle.open(info) as stream:
                    while True:
                        chunk = stream.read(min(CHUNK, record["bytes"] - size + 1))
                        if not chunk:
                            break
                        size += len(chunk)
                        if size > record["bytes"]:
                            raise ValueError("ZIP member exceeded its exact byte bound")
                        digest.update(chunk)
                total += size
                if total > MAX_TOTAL_BYTES or size != record["bytes"] or digest.hexdigest() != record["sha256"]:
                    raise ValueError("ZIP member digest or bounded size differs from packet")
            if offset != central_start:
                raise ValueError("ZIP has unaccounted local bytes")
    except (zipfile.BadZipFile, NotImplementedError, RuntimeError, UnicodeError, struct.error) as exc:
        raise ValueError("Invalid bounded ZIP archive") from exc


def verify_packet(root, *, manifest_sha256, archive=None, archive_sha256=None):
    """Check saved packet identity from explicit external pins; never execute it."""
    manifest_sha256 = _digest(manifest_sha256, "manifest digest")
    if (archive is None) != (archive_sha256 is None):
        raise ValueError("Archive path and its external SHA-256 must be supplied together")
    if archive is not None:
        archive_sha256 = _digest(archive_sha256, "archive digest")
    root_fd = _open_root(root)
    try:
        manifest_raw = _read_member(root_fd, MANIFEST_NAME, MAX_MANIFEST_BYTES)
        if hashlib.sha256(manifest_raw).hexdigest() != manifest_sha256:
            raise ValueError("External packet-manifest pin mismatch")
        manifest = _json(manifest_raw, MANIFEST_NAME)
        if type(manifest) is not dict or manifest.get("schema") != SCHEMA:
            raise ValueError("Unexpected packet-manifest schema")
        mapping = manifest.get("files")
        total = _mapping(mapping)
        if total + len(manifest_raw) > MAX_TOTAL_BYTES:
            raise ValueError("Packet including its manifest exceeds the aggregate byte cap")
        _scan(root_fd, set(mapping) | {MANIFEST_NAME})
        saved, gzip_decoded = {}, {}
        for name, record in mapping.items():
            raw = _read_member(root_fd, name, MAX_MEMBER_BYTES, record["bytes"])
            if hashlib.sha256(raw).hexdigest() != record["sha256"]:
                raise ValueError(f"Packet-member digest mismatch: {name}")
            if name.endswith(".gz"):
                gzip_decoded[name] = _gzip(raw, name)
            if name in ("SOURCE-MANIFEST.json", "scientific/manifest.json"):
                saved[name] = raw
        _internal_manifests(saved, mapping)
        if archive is not None:
            raw = _archive_bytes(archive)
            if hashlib.sha256(raw).hexdigest() != archive_sha256:
                raise ValueError("External archive pin mismatch")
            _verify_archive(raw, manifest_raw, mapping)
        return {"schema": "conditioned-multiproduct-saved-check-v1", "saved_identity_checked": True,
                "manifest_sha256": manifest_sha256, "members": len(mapping) + 1,
                "member_bytes": total + len(manifest_raw), "archive_checked": archive is not None,
                "gzip_decoded_bytes": gzip_decoded, "scientific_execution": False,
                "notebook_execution": False, "physical_or_uniform_backend_acceptance": False}
    finally:
        os.close(root_fd)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--manifest-sha256", required=True)
    parser.add_argument("--archive", type=Path)
    parser.add_argument("--archive-sha256")
    arguments = parser.parse_args(argv)
    print(json.dumps(verify_packet(arguments.root, manifest_sha256=arguments.manifest_sha256,
                                   archive=arguments.archive, archive_sha256=arguments.archive_sha256),
                     indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
