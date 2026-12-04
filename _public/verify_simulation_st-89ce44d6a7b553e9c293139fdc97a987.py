# SPDX-License-Identifier: MIT
"""DRAFT: bounded Linux saved stochastic-QSP replay with canonical inputs.

This entry point preserves the original five CLI options. It admits only the
canonical unchanged packets and review, then loads the authenticated controller.
The sole 900-second Linux proof and complete code-export closure are pending.
"""
from __future__ import annotations

import argparse
import hashlib
from itertools import combinations
import os
from pathlib import Path
import signal
import stat
import sys
from types import ModuleType, SimpleNamespace


ROOT = Path(__file__).resolve().parents[1]
LOGICAL_NAME = "assets/generated/simulation/stochastic-qsp"
PHYSICAL_NAME = LOGICAL_NAME + "/physical"
INDEPENDENT_NAME = LOGICAL_NAME + "/phase-safe-20261118/independent-review.json"
INDEPENDENT_SHA256 = "fa0a8cced6ed3061710d382ad8ebed07f20d2c1bd40cfe0aff4e8b1312a75b79"
LOGICAL_MANIFEST_SHA256 = "e11c99164f5070960dee99b8219c3007fcd60c0e493429e64c705a02553b2023"
PHYSICAL_MANIFEST_SHA256 = "14682b8c7cc9b328d8673bea41eadcba4a39af725879fa596d3c1fcf772cff13"
FIXTURE_PINS = (
    (LOGICAL_NAME + "/manifest.json", 9649, LOGICAL_MANIFEST_SHA256),
    (PHYSICAL_NAME + "/manifest.json", 20523, PHYSICAL_MANIFEST_SHA256),
    (INDEPENDENT_NAME, 12741, INDEPENDENT_SHA256),
)
CONTROLLER_NAME = "scripts/stochastic_qsp_saved/reader.py"
CONTROLLER_BYTES = 24434
CONTROLLER_SHA256 = "2b38ca84d1a61a660b3a7e61667acaa56706853c05195791ee8e6cf6cb2cd4ce"
SUPPORT_NAME = "scripts/stochastic_qsp_saved/source_output_support.py"
SUPPORT_BYTES = 14550
SUPPORT_SHA256 = "ae4e48a7e42c72ae2a11db51a2498ce29944115b632372e165383ba8af6eba75"
ADAPTER_NAME = "scripts/compiled_replay_portable.py"
ADAPTER_BYTES = 13171
ADAPTER_SHA256 = "a8a3a94b0ef66d929702735ad41223d92e730737ed8c4eff31c36ad69db41431"
MAX_ADMISSION_BYTES = 1 << 20


def build_parser(root=ROOT):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--logical-packet", type=Path, default=root / LOGICAL_NAME)
    parser.add_argument("--physical-packet", type=Path, default=root / PHYSICAL_NAME)
    parser.add_argument("--independent-report", type=Path, required=True)
    parser.add_argument("--independent-report-sha256", required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    return parser


def ordinary_chain(path):
    """Reject a symlink or non-directory ancestor, including dangling links."""
    for index, item in enumerate((path, *path.parents)):
        try:
            mode = item.lstat().st_mode
        except FileNotFoundError:
            continue
        except OSError as error:
            raise ValueError(f"ordinary path required: {path}") from error
        if stat.S_ISLNK(mode):
            raise ValueError(f"symlink path refused: {item}")
        if index and not stat.S_ISDIR(mode):
            raise ValueError(f"directory ancestor required: {item}")


def canonical_path(value, *, root, relative_allowed):
    raw = Path(value)
    if ".." in raw.parts:
        raise ValueError(f"parent alias refused: {raw}")
    if not raw.is_absolute() and not relative_allowed:
        raise ValueError("fresh output must be an absolute path")
    path = raw if raw.is_absolute() else root / raw
    ordinary_chain(path)
    try:
        resolved = path.resolve(strict=False)
    except (OSError, RuntimeError) as error:
        raise ValueError(f"canonical path required: {path}") from error
    if resolved != path:
        raise ValueError(f"canonical path required: {path}")
    return path


def require_separation(root, output, work, receipt):
    paths = (output, work, receipt)
    for path in paths:
        if path.is_relative_to(root) or root.is_relative_to(path):
            raise ValueError("output, work and receipt must be outside the source root")
        if path.exists() or path.is_symlink():
            raise ValueError(f"fresh output/work/receipt required: {path}")
    for first, second in combinations(paths, 2):
        if first.is_relative_to(second) or second.is_relative_to(first):
            raise ValueError("output, work and receipt must be disjoint")


def admit_paths(args, *, root=ROOT, cwd=None):
    """Perform inert CLI/path admission; create no directories or processes."""
    root = canonical_path(root, root=ROOT, relative_allowed=False)
    if not root.is_dir():
        raise ValueError("ordinary source root directory required")
    current = Path.cwd() if cwd is None else Path(cwd)
    current = canonical_path(current, root=root, relative_allowed=False)
    if current != root:
        raise ValueError("canonical source cwd required")
    supplied = (
        ("logical-packet", args.logical_packet, LOGICAL_NAME, True),
        ("physical-packet", args.physical_packet, PHYSICAL_NAME, True),
        ("independent-report", args.independent_report, INDEPENDENT_NAME, False),
    )
    for option, value, name, is_directory in supplied:
        path = canonical_path(value, root=root, relative_allowed=True)
        if path != root / name:
            raise ValueError(f"--{option} supports only canonical fixture path: {root / name}")
        if is_directory and not path.is_dir():
            raise ValueError(f"canonical packet directory required: {path}")
        if not is_directory and not path.is_file():
            raise ValueError(f"canonical independent report file required: {path}")
    if args.independent_report_sha256 != INDEPENDENT_SHA256:
        raise ValueError("--independent-report-sha256 must equal the canonical review SHA256")
    output = canonical_path(args.output_dir, root=root, relative_allowed=False)
    work = canonical_path(output.parent / (output.name + ".work"), root=root, relative_allowed=False)
    receipt = canonical_path(output.parent / (output.name + ".receipt.json"), root=root, relative_allowed=False)
    require_separation(root, output, work, receipt)
    return SimpleNamespace(source_root=root, adapter_path=root / ADAPTER_NAME,
                           output_dir=output, work_dir=work, receipt=receipt)


def read_pinned(path, expected_bytes, expected_sha256):
    """Read one bounded regular file and require its exact size and SHA256."""
    if type(expected_bytes) is not int or not 0 < expected_bytes <= MAX_ADMISSION_BYTES:
        raise ValueError("bounded positive file size required")
    if (type(expected_sha256) is not str or len(expected_sha256) != 64
            or not set(expected_sha256) <= set("0123456789abcdef")):
        raise ValueError("literal lowercase SHA256 required")
    path = canonical_path(path, root=ROOT, relative_allowed=False)
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    fd = None
    try:
        fd = os.open(path, flags)
        before = os.fstat(fd)
        if not stat.S_ISREG(before.st_mode) or before.st_size != expected_bytes:
            raise ValueError(f"pinned regular file size differs: {path}")
        chunks, remaining = [], expected_bytes + 1
        while remaining:
            block = os.read(fd, min(65536, remaining))
            if not block:
                break
            chunks.append(block)
            remaining -= len(block)
        raw = b"".join(chunks)
        after = os.fstat(fd)
        current = path.lstat()
    except OSError as error:
        raise ValueError(f"pinned regular file unavailable: {path}") from error
    finally:
        if fd is not None:
            os.close(fd)
    fields = ("st_dev", "st_ino", "st_mode", "st_size", "st_mtime_ns", "st_ctime_ns")
    if any(getattr(before, name) != getattr(after, name)
           or getattr(before, name) != getattr(current, name) for name in fields):
        raise ValueError(f"pinned file changed during admission: {path}")
    if len(raw) != expected_bytes or hashlib.sha256(raw).hexdigest() != expected_sha256:
        raise ValueError(f"pinned file SHA256 differs: {path}")
    return raw


def admit_fixture_hashes(root=ROOT):
    for name, size, sha256 in FIXTURE_PINS:
        read_pinned(root / name, size, sha256)


def require_linux_runtime():
    if sys.version_info[:2] != (3, 12):
        raise ValueError("locked Python 3.12 environment required")
    if not sys.platform.startswith("linux"):
        raise ValueError("Linux /proc and pidfd process contract required")
    if not hasattr(os, "pidfd_open") or not hasattr(signal, "pidfd_send_signal"):
        raise ValueError("Linux pidfd APIs required")


def load_controller(root=ROOT):
    path = root / CONTROLLER_NAME
    raw = read_pinned(path, CONTROLLER_BYTES, CONTROLLER_SHA256)
    read_pinned(root / SUPPORT_NAME, SUPPORT_BYTES, SUPPORT_SHA256)
    read_pinned(root / ADAPTER_NAME, ADAPTER_BYTES, ADAPTER_SHA256)
    module = ModuleType("_openquantum_stochastic_qsp_saved_controller")
    module.__file__ = str(path)
    module.__package__ = ""
    exec(compile(raw, str(path), "exec"), module.__dict__)
    if read_pinned(path, CONTROLLER_BYTES, CONTROLLER_SHA256) != raw:
        raise ValueError("controller changed during authenticated load")
    return module


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        admitted = admit_paths(args)
        admit_fixture_hashes()
        require_linux_runtime()
        controller = load_controller()
    except ValueError as error:
        parser.error(str(error))
    return controller.run(admitted)


if __name__ == "__main__":
    raise SystemExit(main())
