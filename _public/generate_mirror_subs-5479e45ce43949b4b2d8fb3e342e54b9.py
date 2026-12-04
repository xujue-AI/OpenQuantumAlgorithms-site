#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Run the exact copied Mirror producer with one portable plot-cache directory.

Run this separate adapter from an unchanged, detached original ``code/`` tree
with its original ``PYTHONPATH=src`` and producer arguments. Only the captured
AST's audited ``plots`` temp-directory constant changes. The original source
files, source snapshot, CLI, model, scalars, sampling and packet fields do not.
The new invocation's layout receipt goes to stdout, outside the produced packet.
"""
from __future__ import annotations

import ast
import copy
import hashlib
import importlib.machinery
import json
import os
from pathlib import Path
import stat
import sys
import tempfile
import types

RAW_PRODUCER = "scripts/generate_mirror_subspace.py"
RAW_PRODUCER_BYTES = 22615
RAW_PRODUCER_SHA256 = "614857e76bc4a149d8469dbb0511e2b863d4309b38dcf316f0b6d654bff4e025"
SOURCE_MAP_SHA256 = "d1e793d355bde88341a46192d96b40079cac75b59ce46267ae8d718c3230528f"
MAX_FILE_BYTES = 64 * 1024
MAX_TOTAL_BYTES = 256 * 1024
SOURCE_PINS = {
    "LICENSE": (1093, "5040a62bb2735a171968f6ed4f10ebdb1f066a05d5549e3b3181129cda4ef67c"),
    "algorithms/energy-estimation/mirror-subspace.md": (13699, "14318a40e0259a7321b636912947f673481d2aaabe02e0dd1df0c35e28ea1ea5"),
    "notebooks/mirror_subspace.ipynb": (9551, "6278f0e9c61100db60be76bf51cd066b042235adb3fd9928e9bcc03db29d199c"),
    "pyproject.toml": (705, "fb96cdbcbb8c032581d62d8d04f261e988fced3e66a0f560ea79d7e9c2d72404"),
    "references/mirror-subspace.bib": (1731, "75b97f036d7527845421672dee69760ea5ce166e6e79bd609d6de0e4745d27e2"),
    "requirements-lock.txt": (1974, "6a74e5959e5b64c95e820aad7032b4240747cb92541878ea72c9cc55b86a3088"),
    RAW_PRODUCER: (RAW_PRODUCER_BYTES, RAW_PRODUCER_SHA256),
    "scripts/verify_mirror_subspace_saved.py": (18986, "e05dad852ec55619682617750b14c16ac974897793d8ce5119c5b031ed63eebb"),
    "src/openquantum/__init__.py": (401, "af9ea652a9f24962c7808f9155735420b5444f530a0431951b87922ffd9f9663"),
    "src/openquantum/grover.py": (4377, "cd637cd2373c79bc2ad97566f83d70c2953034ff7ded2a37805818e7d942bf21"),
    "src/openquantum/mirror_subspace.py": (32837, "cccc69821cf6c65250aca4f348ee547c00eb34a961f8c87c179ff6c92bf136f6"),
    "src/openquantum/mirror_subspace_reference.py": (12461, "aecff78d88c59aa90f9b8668e2dc4fed5b60e7cd92497b948f2f9c3a8af9ae3a"),
    "tests/test_mirror_subspace.py": (8935, "5fdadc3351e070da612b5c1a551b5540f6cc4ea0bf82f8d02c0a12708601d2cf"),
    "tests/test_mirror_subspace_reference.py": (9819, "4c17e5ff2f053f86ffb95607ac9b4988f20e16b09d9921d8640c76f5586884fa"),
    "tests/test_mirror_subspace_saved.py": (4822, "09ee3f91cd2ee6173c5a6eb175a9036373143b79f057843e9119625518d23c07"),
}
LOCAL_MODULES = {
    "openquantum": "src/openquantum/__init__.py",
    "openquantum.grover": "src/openquantum/grover.py",
    "openquantum.mirror_subspace": "src/openquantum/mirror_subspace.py",
    "openquantum.mirror_subspace_reference": "src/openquantum/mirror_subspace_reference.py",
}
AUDITED_STATEMENT = "os.environ.setdefault('MPLCONFIGDIR', tempfile.mkdtemp(prefix='mirror-mpl-', dir='/private/tmp'))"


def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def capture(path, cap=MAX_FILE_BYTES):
    """Capture a bounded, ordinary, single-link file without following a link."""
    path = Path(path)
    before = path.lstat()
    keys = ("st_dev", "st_ino", "st_mode", "st_nlink", "st_size", "st_mtime_ns", "st_ctime_ns")
    if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1 or before.st_size > cap:
        raise ValueError("Bounded ordinary single-link source file required")
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        if any(getattr(before, key) != getattr(os.fstat(descriptor), key) for key in keys):
            raise ValueError("Source changed before capture")
        with os.fdopen(descriptor, "rb", closefd=False) as stream:
            raw = stream.read(cap + 1)
        if len(raw) != before.st_size or any(
                getattr(before, key) != getattr(os.fstat(descriptor), key) for key in keys):
            raise ValueError("Source changed during capture")
    finally:
        os.close(descriptor)
    if any(getattr(before, key) != getattr(path.lstat(), key) for key in keys):
        raise ValueError("Source path changed after capture")
    return raw


def capture_source_tree(root):
    """Authenticate the exact complete copied source tree, without imports."""
    root = Path(root)
    expected_dirs = {p.as_posix() for name in SOURCE_PINS for p in Path(name).parents if p != Path(".")}
    actual, directories = set(), set()
    for index, path in enumerate(root.rglob("*")):
        if index >= 64 or path.is_symlink():
            raise ValueError("Copied source tree item/link bound exceeded")
        name = path.relative_to(root).as_posix()
        if path.is_dir():
            directories.add(name)
        elif path.is_file():
            actual.add(name)
        else:
            raise ValueError("Nonordinary copied source tree member")
    if actual != set(SOURCE_PINS) or directories != expected_dirs:
        raise ValueError("Exact closed original copied source tree required")
    captured, pins = {}, {}
    for name, (size, digest) in SOURCE_PINS.items():
        raw = capture(root / name)
        if pin(raw) != {"bytes": size, "sha256": digest}:
            raise ValueError(f"Original copied source identity differs: {name}")
        captured[name], pins[name] = raw, pin(raw)
    if sum(item["bytes"] for item in pins.values()) > MAX_TOTAL_BYTES:
        raise ValueError("Copied source total byte cap exceeded")
    if hashlib.sha256(json.dumps(pins, sort_keys=True, separators=(",", ":")).encode()).hexdigest() != SOURCE_MAP_SHA256:
        raise ValueError("Original copied source closure map differs")
    return captured, pins


def portable_ast(raw, filename, resolved_tempdir):
    """Change exactly one authenticated AST constant; preserve every location."""
    if pin(raw) != {"bytes": RAW_PRODUCER_BYTES, "sha256": RAW_PRODUCER_SHA256}:
        raise ValueError("Original captured Mirror producer identity differs")
    tree = ast.parse(raw, filename=str(filename))
    original_dump = ast.dump(tree, include_attributes=True)
    functions = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "plots"]
    literals = [node for node in ast.walk(tree) if isinstance(node, ast.Constant) and node.value == "/private/tmp"]
    expected = ast.parse(AUDITED_STATEMENT).body[0]
    if (len(functions) != 1 or len(literals) != 1
            or ast.dump(functions[0].body[0]) != ast.dump(expected)):
        raise ValueError("Audited sole plot-cache call differs")
    literal = functions[0].body[0].value.args[1].keywords[1].value
    if literal is not literals[0] or (literal.lineno, literal.col_offset, literal.end_col_offset) != (206, 85, 99):
        raise ValueError("Audited plot-cache constant position differs")
    literal.value = str(resolved_tempdir)
    restored = copy.deepcopy(tree)
    restored_function = next(node for node in restored.body if isinstance(node, ast.FunctionDef) and node.name == "plots")
    restored_function.body[0].value.args[1].keywords[1].value.value = "/private/tmp"
    if ast.dump(restored, include_attributes=True) != original_dump:
        raise ValueError("Captured source AST changed beyond the audited literal")
    return tree, {
        "raw_ast_sha256": hashlib.sha256(original_dump.encode()).hexdigest(),
        "adapted_ast_sha256": hashlib.sha256(ast.dump(tree, include_attributes=True).encode()).hexdigest(),
        "changed_ast_constants": 1,
        "scope": "plots:206 tempfile.mkdtemp dir keyword only",
        "original_literal": "/private/tmp",
        "resolved_tempdir": str(resolved_tempdir),
    }


def require_source_context(root):
    """Require the original caller's source path and a fresh local namespace."""
    source = root / "src"
    if os.pathsep in os.environ.get("PYTHONPATH", "") or Path(os.environ.get("PYTHONPATH", "")).resolve() != source:
        raise ValueError("Original copied-source PYTHONPATH=src context required")
    if any(name == "openquantum" or name.startswith("openquantum.") for name in sys.modules):
        raise ValueError("Fresh original copied-source module context required")


def check_local_modules(root):
    for name, relative in LOCAL_MODULES.items():
        module = sys.modules.get(name)
        if module is None or Path(getattr(module, "__file__", "")).resolve() != root / relative:
            raise ValueError(f"Producer imported a different local source: {name}")


def check_import_resolution(root):
    """Resolve local imports without importing or executing a candidate body."""
    package_path = str(root / "src/openquantum")
    package = importlib.machinery.PathFinder.find_spec("openquantum", sys.path)
    if (package is None or package.origin != str(root / LOCAL_MODULES["openquantum"])
            or list(package.submodule_search_locations or ()) != [package_path]):
        raise ValueError("Original copied source package import resolution differs")
    for name, relative in LOCAL_MODULES.items():
        if name == "openquantum":
            continue
        specification = importlib.machinery.PathFinder.find_spec(name, [package_path])
        if specification is None or specification.origin != str(root / relative):
            raise ValueError(f"Original copied local import resolution differs: {name}")


def main():
    root, own_path = Path.cwd().resolve(), Path(__file__).resolve()
    own_before = pin(capture(own_path))
    captured, before = capture_source_tree(root)
    require_source_context(root)
    temp_parent = Path(tempfile.gettempdir()).resolve()
    if not stat.S_ISDIR(temp_parent.lstat().st_mode):
        raise ValueError("Resolved standard-library temporary directory required")
    raw_path = root / RAW_PRODUCER
    tree, layout = portable_ast(captured[RAW_PRODUCER], raw_path, temp_parent)
    producer = types.ModuleType("_openquantum_captured_mirror_producer")
    producer.__file__ = str(raw_path)
    old_argv0, old_path0 = sys.argv[0], sys.path[0]
    # Match the original direct-script context while keeping all CLI operands.
    sys.argv[0], sys.path[0] = RAW_PRODUCER, str(raw_path.parent)
    completed = False
    try:
        check_import_resolution(root)
        exec(compile(tree, str(raw_path), "exec"), producer.__dict__)
        check_local_modules(root)
        capture_source_tree(root)
        producer.main()
        completed = True
    finally:
        sys.argv[0], sys.path[0] = old_argv0, old_path0
        _, after = capture_source_tree(root)
        if after != before or pin(capture(own_path)) != own_before:
            raise ValueError("Source or portable layout adapter changed during invocation")
        print(json.dumps({
            "schema": "openquantum.mirror.portable_plot_layout.v1",
            "scope": "New captured-source layout invocation; original scientific acceptance is not transferred",
            "raw_producer_pin": before[RAW_PRODUCER],
            "layout_adapter_pin": own_before,
            "source_closure_map_sha256": SOURCE_MAP_SHA256,
            "source_before_pins": before,
            "source_after_pins": after,
            "layout": layout,
            "original_producer_completed": completed,
            "global_tempfile_or_math_monkeypatch": False,
            "arguments_caps_model_sampling_scalars_or_packet_fields_changed": False,
            "historical_scientific_source_or_packet_acceptance_transferred": False,
        }, sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
