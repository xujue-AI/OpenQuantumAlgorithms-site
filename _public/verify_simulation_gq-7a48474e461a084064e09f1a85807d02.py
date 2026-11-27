#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Verify the selected Hamiltonian GQSP companion with its original guards.

The unchanged reader generates a fresh bounded companion while the separately
identified portable compiler preserves exact signatures and canonical gates.
All twenty recomputed diagnostics keep their original role-specific guards;
every other companion field and both QASM streams remain exact. Canonical
source/packet bytes and historical execution identities are not changed.
"""
from __future__ import annotations

import argparse
import ast
from contextlib import contextmanager
from copy import deepcopy
import hashlib
import json
import math
from pathlib import Path
import stat
import sys
import tempfile
import time
from types import CodeType, ModuleType

ROOT = Path(__file__).resolve().parents[1]
RAW_NAME = "scripts/verify_simulation_gqsp_hamiltonian_physical_saved.py"
RAW_BYTES = 30821
RAW_SHA256 = "c9ef2e40a0e22586348d9958766660850709b100c60d5416ea59389951e8c4ad"
COMPILER_NAME = "scripts/compiled_replay_portable.py"
COMPILER_BYTES = 13171
COMPILER_SHA256 = "a8a3a94b0ef66d929702735ad41223d92e730737ed8c4eff31c36ad69db41431"
MAX_BYTES = 32 * 1024 * 1024
DENSE_GUARD = 5e-10
QASM_GUARD = 5e-12
SUMMARY_SCHEMA = "openquantum.gqsp.hamiltonian_saved_verification.v1"
SUMMARY_STATUS = "passed_saved_only_phase_safe_verification"
QASM_NAMES = ("offset-compiled-phase-safe.qasm", "mixed-compiled-phase-safe.qasm")
PINS = {
    "logical_manifest_sha256": "e04db2ceea93cb9b1b80c4e505c837f522ce820952801c72ac6f0b37a3ec506c",
    "logical_study_sha256": "cbc8259bd35a6bdbf3e35a4fb96c72177c7ac856341e53fd951f8f686a8598b3",
    "physical_manifest_sha256": "963b50b5e9c564197c9460338af2e816e8cfe75f8d96d04be0556c7210b38722",
    "physical_report_sha256": "e1779387599a5cb121fedbb52caf1271bf15d31359cc05f85b3c28454c3bd93f",
    "companion_manifest_sha256": "94bdc24033e8070b4a4ae85d6786a701fd22050b33becdc3f620893f45ec61d6",
    "companion_summary_sha256": "826ee2e30f7b6ae4ce2d6dd1b13c38e1603b34c03585a49ab156af94cb08bf2c",
}
ROW_IDENTITIES = (
    ("one-spin", "offset", 1, "computed_conditional_restricted_catalog_model"),
    ("one-spin", "mixed", 1, "computed_conditional_restricted_catalog_model"),
    ("normalized-chain-n1", "mixed", 1, "computed_conditional_restricted_catalog_model"),
    ("normalized-chain-n2", "mixed", 2, "restricted_catalog_infeasible"),
    ("normalized-chain-n4", "mixed", 4, "restricted_catalog_infeasible"),
    ("normalized-chain-n8", "mixed", 8, "restricted_catalog_infeasible"),
    ("normalized-chain-n16", "mixed", 16, "compiler_domain_refusal"),
    ("normalized-chain-n32", "mixed", 32, "compiler_domain_refusal"),
)
E_NAME = "guarded_replayed_operator_error_upper_estimate"
G_NAME = "guarded_numerical_operator_error_upper_estimate"
METRIC_PATHS = frozenset(
    [("rows", index, "saved_word_replay", name)
     for index in range(6) for name in (E_NAME, G_NAME)]
    + [("rows", index, "full_unitary_error") for index in range(4)]
    + [("rows", index, name) for index in range(2)
       for name in ("retained_dense_result_max_discrepancy", "corrected_qasm_full_unitary_error")])
_TRAVERSAL_ACTIVE = False


def require(value, label):
    if not value:
        raise ValueError("Portable Hamiltonian GQSP: " + label)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def file_pin(raw):
    return {"bytes": len(raw), "sha256": digest(raw)}


def read_ordinary(path, maximum=MAX_BYTES, expected=None):
    path = Path(path)
    before = path.lstat()
    require(stat.S_ISREG(before.st_mode) and not path.is_symlink()
            and 0 <= before.st_size <= maximum, "bounded ordinary file required")
    with path.open("rb") as stream:
        raw = stream.read(maximum + 1)
    after = path.lstat()
    require((before.st_dev, before.st_ino, before.st_mode, before.st_size, before.st_mtime_ns)
            == (after.st_dev, after.st_ino, after.st_mode, after.st_size, after.st_mtime_ns)
            and len(raw) == before.st_size, "file changed during bounded read")
    if expected is not None:
        require(digest(raw) == expected, "independent file hash differs")
    return raw


def original_code(raw, path, name):
    module_code = compile(raw, str(path), "exec", dont_inherit=True)
    found = [item for item in module_code.co_consts if isinstance(item, CodeType) and item.co_name == name]
    require(len(found) == 1, "one original function code required")
    return found[0]


def load_raw_reader(root=None):
    root = ROOT if root is None else Path(root).resolve()
    path = root / RAW_NAME
    raw = read_ordinary(path, RAW_BYTES, RAW_SHA256)
    require(len(raw) == RAW_BYTES, "raw reader byte count differs")
    module = ModuleType("_portable_hamiltonian_original_reader")
    module.__file__ = str(path)
    exec(compile(raw, str(path), "exec", dont_inherit=True), module.__dict__)
    for name in ("verify_release", "same", "api"):
        require(getattr(module, name).__code__ == original_code(raw, path, name),
                "genuine raw function code differs")
    require(module.ROOT == root, "raw source ROOT differs")
    return module, raw


def load_compiler():
    path = ROOT / COMPILER_NAME
    raw = read_ordinary(path, COMPILER_BYTES, COMPILER_SHA256)
    require(len(raw) == COMPILER_BYTES, "portable compiler byte count differs")
    module = ModuleType("_portable_hamiltonian_compiler_role")
    module.__file__ = str(path)
    exec(compile(raw, str(path), "exec", dont_inherit=True), module.__dict__)
    require(module.ROOT == ROOT, "portable compiler ROOT differs")
    return module, raw


def _replace_ast_once(function, before, after):
    """Replace one authenticated expression/statement and retain its original."""
    before = ast.parse(before).body[0]
    after = ast.parse(after).body[0]
    found = []
    class Replace(ast.NodeTransformer):
        def generic_visit(self, node):
            if ast.dump(node, include_attributes=False) == ast.dump(before, include_attributes=False):
                found.append(deepcopy(node))
                return ast.copy_location(deepcopy(after), node)
            return super().generic_visit(node)
    Replace().visit(function)
    require(len(found) == 1, "one exact traversal statement required")
    return found[0]


def _restore_ast_once(function, current, original):
    current = ast.parse(current).body[0]
    found = []
    class Restore(ast.NodeTransformer):
        def generic_visit(self, node):
            if ast.dump(node, include_attributes=False) == ast.dump(current, include_attributes=False):
                found.append(node)
                return deepcopy(original)
            return super().generic_visit(node)
    Restore().visit(function)
    require(len(found) == 1, "one traversal restoration required")


def _mapped_signature(base, path, raw, compiler):
    """Keep every emitted signature record; reuse only fresh block lookups."""
    original = deepcopy(compiler._function(ast.parse(raw, filename=str(path)), "_signature"))
    put = compiler._function(ast.Module(body=original.body, type_ignores=[]), "put")
    wanted = ast.parse('digest.update(json.dumps(value, separators=(",", ":"), sort_keys=True).encode())').body[0]
    require(len(put.body) == 2
            and ast.dump(put.body[0], include_attributes=False) == ast.dump(wanted, include_attributes=False),
            "original signature serialization grammar differs")
    insertion = ast.parse("_signature_encoder = _make_signature_encoder()").body[0]
    ast.copy_location(insertion, original.body[0])
    original.body.insert(1, insertion)
    replacement = ast.parse("digest.update(_signature_encoder(value))").body[0]
    ast.copy_location(replacement, put.body[0])
    put.body[0] = replacement
    ast.fix_missing_locations(original)
    namespace = dict(base.__globals__)
    require(namespace.get("_make_signature_encoder") is compiler.make_signature_encoder,
            "unchanged portable signature encoder identity differs")
    exec(compile(ast.Module(body=[deepcopy(original)], type_ignores=[]), str(path), "exec"), namespace)
    require(namespace["_signature"].__code__ == base.__code__,
            "starting signature is not the exact shared portable function")
    adapted = deepcopy(original)
    walk = compiler._function(ast.Module(body=adapted.body, type_ignores=[]), "walk")
    additions = [ast.parse(value).body[0] for value in (
        "_qpos = {bit: index for index, bit in enumerate(block.qubits)}",
        "_cpos = {bit: index for index, bit in enumerate(block.clbits)}")]
    for statement in additions:
        ast.copy_location(statement, walk.body[0])
    walk.body[0:0] = additions
    leaf = ast.parse("_leaf_classes = _LEAF_CLASSES | {Barrier, Measure, Reset}").body[0]
    ast.copy_location(leaf, adapted.body[0])
    adapted.body.insert(2, leaf)
    pairs = (
        ("qs = [qmap[block.find_bit(bit).index] for bit in item.qubits]",
         "qs = [qmap[_qpos[bit]] for bit in item.qubits]"),
        ("cs = [cmap[block.find_bit(bit).index] for bit in item.clbits]",
         "cs = [cmap[_cpos[bit]] for bit in item.clbits]"),
        ('put(["if_else", cmap[block.find_bit(bit).index], value, len(op.blocks)])',
         'put(["if_else", cmap[_cpos[bit]], value, len(op.blocks)])'),
        ("if op.base_class not in _LEAF_CLASSES | {Barrier, Measure, Reset}:\n"
         "    definition = op.definition\n"
         "    if definition is None:\n"
         '        raise ValueError("Source signature needs an explicit gate definition")\n'
         "    walk(definition, qs, cs)",
         "if op.base_class not in _leaf_classes:\n"
         "    definition = op.definition\n"
         "    if definition is None:\n"
         '        raise ValueError("Source signature needs an explicit gate definition")\n'
         "    walk(definition, qs, cs)"),
    )
    originals = [_replace_ast_once(adapted, before, after) for before, after in pairs]
    ast.fix_missing_locations(adapted)
    restored = deepcopy(adapted)
    for (_, after), node in zip(pairs, originals):
        _restore_ast_once(restored, after, node)
    del compiler._function(ast.Module(body=restored.body, type_ignores=[]), "walk").body[:2]
    del restored.body[2]
    require(ast.dump(restored, include_attributes=True) == ast.dump(original, include_attributes=True),
            "signature lookup overlay changed another AST field")
    exec(compile(ast.Module(body=[adapted], type_ignores=[]), str(path), "exec"), namespace)
    return namespace["_signature"]


def _mapped_pack(base, path, raw, compiler):
    """Keep all pack records and guards, with a unique live constructor lookup."""
    require(base.__code__ == original_code(raw, path, "_pack"), "original pack code differs")
    original = deepcopy(compiler._function(ast.parse(raw, filename=str(path)), "_pack"))
    adapted = deepcopy(original)
    additions = [ast.parse(value).body[0] for value in (
        "_qpos = {bit: index for index, bit in enumerate(circuit.qubits)}",
        "_cpos = {bit: index for index, bit in enumerate(circuit.clbits)}",
        "_canonical_names = {cls: name for name, cls in _CANONICAL.items()}")]
    for statement in additions:
        ast.copy_location(statement, adapted.body[1])
    adapted.body[1:1] = additions
    pairs = (
        ("q = [circuit.find_bit(bit).index for bit in item.qubits]",
         "q = [_qpos[bit] for bit in item.qubits]"),
        ("c = [circuit.find_bit(bit).index for bit in item.clbits]",
         "c = [_cpos[bit] for bit in item.clbits]"),
        ('rows.append(["if_else", q, c, circuit.find_bit(bit).index, int(value),\n'
         "             [_pack(arm, depth+1) for arm in operation.blocks]])",
         'rows.append(["if_else", q, c, _cpos[bit], int(value),\n'
         "             [_pack(arm, depth+1) for arm in operation.blocks]])"),
        ("canonical = next(key for key, cls in _CANONICAL.items() if operation.base_class is cls)",
         "canonical = _canonical_names[operation.base_class]"),
    )
    originals = [_replace_ast_once(adapted, before, after) for before, after in pairs]
    # Replace just the membership expression, retaining every branch and its order.
    target = ast.parse("operation.base_class in _CANONICAL.values()", mode="eval").body
    found = [node for node in ast.walk(adapted) if isinstance(node, ast.Compare)
             and ast.dump(node, include_attributes=False) == ast.dump(target, include_attributes=False)]
    require(len(found) == 1, "one original canonical pack membership required")
    old_membership = deepcopy(found[0].comparators[0])
    found[0].comparators[0] = ast.copy_location(ast.Name(id="_canonical_names", ctx=ast.Load()), old_membership)
    ast.fix_missing_locations(adapted)
    restored = deepcopy(adapted)
    for (_, after), node in zip(pairs, originals):
        _restore_ast_once(restored, after, node)
    del restored.body[1:4]
    changed = ast.parse("operation.base_class in _canonical_names", mode="eval").body
    membership = [node for node in ast.walk(restored) if isinstance(node, ast.Compare)
                  and ast.dump(node, include_attributes=False) == ast.dump(changed, include_attributes=False)]
    require(len(membership) == 1, "one canonical pack membership restoration required")
    membership[0].comparators[0] = old_membership
    require(ast.dump(restored, include_attributes=True) == ast.dump(original, include_attributes=True),
            "pack lookup overlay changed another AST field")
    namespace = dict(base.__globals__)
    exec(compile(ast.Module(body=[adapted], type_ignores=[]), str(path), "exec"), namespace)
    result = namespace["_pack"]
    namespace["_pack"] = result
    return result


@contextmanager
def hamiltonian_traversal_adapter(compiler, modules, sources):
    """Hamiltonian-only allocation/lookups; no circuit, route or digest cache."""
    global _TRAVERSAL_ACTIVE
    require(compiler._ACTIVE is True and not _TRAVERSAL_ACTIVE,
            "one active unchanged compiler context required")
    resources, replay = modules["resources"], modules["replay"]
    signature, pack = resources._signature, replay._pack
    require(all(getattr(modules[role], "_signature") is signature
                for role in ("replay", "reconstruction", "workloads")),
            "current signature aliases differ")
    require(modules["reconstruction"]._pack is pack,
            "original pack aliases differ")
    constructors = dict(replay._CANONICAL)
    leaves = set(resources._LEAF_CLASSES)
    require(len(set(constructors.values())) == len(constructors),
            "canonical constructor names must be unique")
    resource_path = ROOT / compiler.PINS["resources"][0]
    replay_path = ROOT / compiler.PINS["replay"][0]
    mapped_signature = _mapped_signature(signature, resource_path,
        sources[compiler.PINS["resources"][0]], compiler)
    mapped_pack = _mapped_pack(pack, replay_path,
        sources[compiler.PINS["replay"][0]], compiler)
    changes = [(modules[role], "_signature", mapped_signature)
               for role in ("resources", "replay", "reconstruction", "workloads")]
    changes += [(modules[role], "_pack", mapped_pack) for role in ("replay", "reconstruction")]
    previous = [(module, name, getattr(module, name)) for module, name, _ in changes]
    _TRAVERSAL_ACTIVE = True
    try:
        for module, name, function in changes:
            setattr(module, name, function)
        yield
    finally:
        for module, name, function in reversed(previous):
            setattr(module, name, function)
        _TRAVERSAL_ACTIVE = False
        require(all(getattr(module, name) is function for module, name, function in previous)
                and replay._CANONICAL == constructors and resources._LEAF_CLASSES == leaves,
                "Hamiltonian traversal context did not restore its original aliases/classes")


def validate_max_seconds(value):
    require(type(value) is int and 1 <= value <= 90, "original deadline must be in 1..90 seconds")
    return value


def finite_metric(value, label):
    require(type(value) is float and math.isfinite(value) and value >= 0,
            label + " must be an explicit finite nonnegative float")
    return value


def exact_except_metrics(actual, canonical, path=()):
    require(type(actual) is type(canonical), "companion type differs at " + repr(path))
    if path in METRIC_PATHS:
        finite_metric(actual, repr(path))
        finite_metric(canonical, "canonical " + repr(path))
    elif type(canonical) is dict:
        require(set(actual) == set(canonical), "companion fields differ at " + repr(path))
        for key in canonical:
            exact_except_metrics(actual[key], canonical[key], path + (key,))
    elif type(canonical) is list:
        require(len(actual) == len(canonical), "companion list length differs at " + repr(path))
        for index, value in enumerate(canonical):
            exact_except_metrics(actual[index], value, path + (index,))
    elif type(canonical) is float:
        require(math.isfinite(actual) and actual.hex() == canonical.hex(),
                "constant companion float word differs at " + repr(path))
    else:
        require(actual == canonical, "companion value differs at " + repr(path))


def compare_companion_summary(actual, canonical, physical_report):
    """Compare fixed diagnostic roles; this data check alone is not a replay."""
    require(type(actual) is dict and type(canonical) is dict
            and actual.get("schema") == canonical.get("schema") == SUMMARY_SCHEMA
            and actual.get("status") == canonical.get("status") == SUMMARY_STATUS,
            "selected companion schema/status required")
    require(type(physical_report) is dict, "authenticated physical report required")
    rows = physical_report["main_strategies"] + physical_report["normalized_accepted_output_size_scaling"]
    require(type(actual.get("rows")) is list and type(canonical.get("rows")) is list
            and len(rows) == len(actual["rows"]) == len(canonical["rows"]) == 8,
            "exact eight-row membership required")
    exact_except_metrics(actual, canonical)
    checked = []
    for index, (row, identity) in enumerate(zip(rows, ROW_IDENTITIES)):
        for item in (row, actual["rows"][index], canonical["rows"][index]):
            require(type(item) is dict
                    and (item.get("case_name"), item.get("strategy"), item.get("system_qubits"),
                         item.get("physical_model_status")) == identity
                    and type(item.get("system_qubits")) is int,
                    "authenticated row identity differs")
        require(type(row.get("compilation_completed")) is bool
                and row["compilation_completed"] is (index < 6), "compiled/refusal row scope differs")
        if index >= 6:
            require(actual["rows"][index]["full_unitary_checked"] is False,
                    "compiler refusal cannot claim full-unitary verification")
            continue
        compilation = row["actual_compilation"]
        allowance = finite_metric(row["source_budget"]["accepted_output_synthesis_norm_allowance"], "source allowance")
        compiled_allowance = finite_metric(compilation["operator_error_allowance"], "compiled allowance")
        recorded = finite_metric(compilation[G_NAME], "recorded native total")
        require(1e-9 <= compiled_allowance <= .1 and allowance.hex() == compiled_allowance.hex()
                and recorded <= compiled_allowance, "original compilation/source allowance differs")
        for label, summary in (("canonical", canonical), ("current", actual)):
            item = summary["rows"][index]
            replay = item["saved_word_replay"]
            e = finite_metric(replay[E_NAME], label + " E")
            g = finite_metric(replay[G_NAME], label + " G")
            require(g.hex() == max(recorded, e).hex() and e <= g <= allowance,
                    label + " replay total/max/source guard failed")
            checked.extend([(index, label, "E", e), (index, label, "G", g)])
            require(item["full_unitary_checked"] is (index < 4), "full-unitary row scope differs")
            if index < 4:
                s = finite_metric(item["full_unitary_error"], label + " S")
                require(s <= allowance and s <= g + DENSE_GUARD
                        and item["global_phase_alignment_used"] is False,
                        label + " full-unitary source/replay guard failed")
                checked.append((index, label, "S", s))
            if index < 2:
                d = finite_metric(item["retained_dense_result_max_discrepancy"], label + " D")
                q = finite_metric(item["corrected_qasm_full_unitary_error"], label + " Q")
                require(d <= DENSE_GUARD and q <= QASM_GUARD
                        and item["retained_dense_result_numerical_guard"].hex() == DENSE_GUARD.hex()
                        and item["retained_dense_results_reproduced"] is True,
                        label + " original dense/QASM guard failed")
                checked.extend([(index, label, "D", d), (index, label, "Q", q)])
    require(len(METRIC_PATHS) == 20 and len(checked) == 40, "twenty diagnostic positions required")
    projection = []
    kind_by_name = {E_NAME: "E", G_NAME: "G", "full_unitary_error": "S",
                    "retained_dense_result_max_discrepancy": "D", "corrected_qasm_full_unitary_error": "Q"}
    for path in sorted(METRIC_PATHS):
        index = path[1]
        old_value, new_value = canonical, actual
        for part in path:
            old_value, new_value = old_value[part], new_value[part]
        row = rows[index]
        compilation = row["actual_compilation"]
        projection.append({"path": list(path), "kind": kind_by_name[path[-1]],
                           "canonical": old_value, "canonical_hex": old_value.hex(),
                           "current": new_value, "current_hex": new_value.hex(),
                           "source_allowance_A": row["source_budget"]["accepted_output_synthesis_norm_allowance"],
                           "compiled_allowance_U": compilation["operator_error_allowance"],
                           "recorded_native_total_C": compilation[G_NAME],
                           "DENSE_guard": DENSE_GUARD, "QASM_guard": QASM_GUARD})
    require(len(json.dumps(projection, allow_nan=False).encode()) <= 128 * 1024,
            "diagnostic comparison projection exceeds its bounded domain")
    return {"verified_metric_positions": 20, "all_other_fields_exact": True,
            "canonical_and_current_original_guards_passed": True,
            "metric_values": projection,
            "cross_run_epsilon_window": False, "historical_scalars_copied": False,
            "comparison_alone_establishes_source_execution": False}


def compare_qasm_members(fresh_members, canonical_members):
    require(type(fresh_members) is dict and type(canonical_members) is dict, "QASM member maps required")
    result = {}
    for name in QASM_NAMES:
        require(name in fresh_members and name in canonical_members
                and type(fresh_members[name]) is bytes and type(canonical_members[name]) is bytes
                and fresh_members[name] == canonical_members[name], "complete canonical QASM bytes differ")
        result[name] = file_pin(fresh_members[name])
    return result


def authenticate_release(raw, logical_dir, physical_dir, companion_dir):
    logical, study, logical_manifest = raw.load_packet(
        logical_dir, PINS["logical_manifest_sha256"], "study.json", PINS["logical_study_sha256"])
    physical, report, physical_manifest = raw.load_packet(
        physical_dir, PINS["physical_manifest_sha256"], "physical-resources.json", PINS["physical_report_sha256"])
    companion, summary, companion_manifest = raw.load_packet(
        companion_dir, PINS["companion_manifest_sha256"], "verification.json", PINS["companion_summary_sha256"])
    manifest = raw.json_bytes(companion_manifest)
    originals = {name: PINS[name] for name in (
        "logical_manifest_sha256", "logical_study_sha256", "physical_manifest_sha256", "physical_report_sha256")}
    require(summary.get("schema") == SUMMARY_SCHEMA and summary.get("status") == SUMMARY_STATUS
            and manifest.get("schema") == "openquantum.gqsp.hamiltonian_phase_companion_manifest.v1"
            and summary.get("original_evidence_pins") == manifest.get("original_evidence_pins") == originals,
            "canonical companion original-evidence binding differs")
    require(type(summary.get("new_verifier_exporter_pins")) is dict
            and set(summary["new_verifier_exporter_pins"]) == set(raw.NEW_SOURCES),
            "canonical verifier/exporter source membership differs")
    sources = {}
    for role, path in raw.NEW_SOURCES.items():
        current = read_ordinary(ROOT / path)
        require(summary["new_verifier_exporter_pins"][role] == {"file": path, "sha256": digest(current)}
                and companion[role + "-source.py"] == current,
                "canonical verifier/exporter source snapshot differs")
        sources[path] = current
    for role, record in report["source_files"].items():
        path = record["file"]
        require(type(path) is str and not Path(path).is_absolute() and ".." not in Path(path).parts,
                "relative original source path required")
        current = read_ordinary(ROOT / path, expected=record["sha256"])
        require(current == physical[role + "-source.txt"], "physical source snapshot differs")
        sources[path] = current
    require(all(name in logical and digest(logical[name]) == expected
                for name, expected in study["source_sha256"].items()), "logical source snapshot differs")
    packet_pins = {"logical": {"manifest": file_pin(logical_manifest), "members": {name: file_pin(value) for name, value in logical.items()}},
                   "physical": {"manifest": file_pin(physical_manifest), "members": {name: file_pin(value) for name, value in physical.items()}},
                   "companion": {"manifest": file_pin(companion_manifest), "members": {name: file_pin(value) for name, value in companion.items()}}}
    return report, companion, summary, sources, packet_pins


def verify_portable_release(logical_dir, physical_dir, *, logical_manifest_sha256,
                            logical_study_sha256, physical_manifest_sha256, physical_report_sha256,
                            companion_dir, companion_manifest_sha256, companion_summary_sha256,
                            max_seconds=90):
    """Run the original bounded output mode, then join the immutable companion."""
    validate_max_seconds(max_seconds)
    supplied = {name: value for name, value in locals().items() if name in PINS}
    require(supplied == PINS, "this current reader requires all six selected canonical anchors")
    started = time.monotonic()
    raw, raw_source = load_raw_reader()
    compiler, compiler_source = load_compiler()
    raw_result = comparison = qasms = context_receipt = None
    original_sys_path = list(sys.path)
    sources = packets = None
    original_bindings = []
    try:
        report, canonical_members, canonical, sources, packets = authenticate_release(
            raw, logical_dir, physical_dir, companion_dir)
        sources[COMPILER_NAME] = compiler_source
        sources[str(Path(__file__).resolve().relative_to(ROOT))] = read_ordinary(__file__)
        modules = raw.api()
        core = {role: compiler._raw_module(role)[0] for role in compiler.PINS}
        for role, (path, size, expected) in compiler.PINS.items():
            value = read_ordinary(ROOT / path, size, expected)
            require(len(value) == size, "portable core source byte count differs")
            sources[path] = value
        origins = {"replay_compilation_report": "src/openquantum/scalable_instrument_reconstruction.py",
                   "dumps_phase_safe": "src/openquantum/phase_safe_qasm.py", "parse_qasm": "scripts/tail_resource_qasm.py"}
        require(Path(modules["resources"].__file__).resolve() == ROOT / "src/openquantum/scalable_instrument_resources.py"
                and Path(modules["gh"].__file__).resolve() == ROOT / "src/openquantum/simulation/gqsp_hamiltonian.py",
                "genuine source/API import origin differs")
        for name, path in origins.items():
            function = modules[name]
            require(Path(function.__globals__["__file__"]).resolve() == ROOT / path
                    and function.__code__ == original_code(sources[path], ROOT / path, name),
                    "original helper import origin/code differs")
        original_bindings = [(core[role], name, getattr(core[role], name)) for role, name in (
            ("resources", "_signature"), ("replay", "_signature"), ("reconstruction", "_signature"),
            ("replay", "_unpack"), ("workloads", "_signature"),
            ("replay", "_pack"), ("reconstruction", "_pack"))]
        original_bindings += [(modules["resources"], "gridsynth_unitary", modules["resources"].gridsynth_unitary),
                              (modules["gh"], "compile_polynomial", modules["gh"].compile_polynomial)]
        with tempfile.TemporaryDirectory(prefix="openquantum-hamiltonian-companion-") as temporary:
            parent = Path(temporary).resolve()
            output = parent / "fresh"
            with compiler.exact_adapter() as context_receipt:
                with hamiltonian_traversal_adapter(compiler, core, sources):
                    raw_result = raw.verify_release(
                        logical_dir, physical_dir,
                        logical_manifest_sha256=logical_manifest_sha256, logical_study_sha256=logical_study_sha256,
                        physical_manifest_sha256=physical_manifest_sha256, physical_report_sha256=physical_report_sha256,
                        output_dir=output, companion_dir=None, max_seconds=max_seconds)
            require(raw_result["verified_rows"] == 8 and raw_result["full_unitary_rows"] == 4
                    and raw_result["corrected_qasm_files"] == 2
                    and raw_result["native_grid_synthesis_calls"] == raw_result["native_qdk_calls"]
                    == raw_result["inverse_phase_solver_calls"] == 0,
                    "genuine raw source/replay scope differs")
            fresh_manifest = read_ordinary(output / "manifest.json")
            fresh_summary = read_ordinary(output / "verification.json")
            fresh_members, actual, _ = raw.load_packet(output, digest(fresh_manifest), "verification.json", digest(fresh_summary))
            require(raw.json_bytes(fresh_manifest).get("schema") == "openquantum.gqsp.hamiltonian_phase_companion_manifest.v1"
                    and raw.json_bytes(fresh_manifest).get("original_evidence_pins") == canonical["original_evidence_pins"],
                    "fresh generated companion evidence binding differs")
            comparison = compare_companion_summary(actual, canonical, report)
            qasms = compare_qasm_members(fresh_members, canonical_members)
            for role, path in raw.NEW_SOURCES.items():
                require(fresh_members[role + "-source.py"] == canonical_members[role + "-source.py"] == sources[path],
                        "fresh/canonical verifier/exporter source join differs")
            fresh_output_pins = {"manifest": file_pin(fresh_manifest),
                                 "members": {name: file_pin(value) for name, value in fresh_members.items()}}
        require(all(getattr(owner, name) is value for owner, name, value in original_bindings)
                and compiler._ACTIVE is False and not _TRAVERSAL_ACTIVE,
                "one original compiler/native binding was not restored")
        require(raw.verify_release.__code__ == original_code(raw_source, ROOT / RAW_NAME, "verify_release"),
                "genuine raw reader function changed")
    finally:
        try:
            if sources is not None:
                require(all(read_ordinary(ROOT / path) == value for path, value in sources.items()),
                        "source changed during current replay")
            if packets is not None:
                _, _, _, repeated_sources, repeated_packets = authenticate_release(raw, logical_dir, physical_dir, companion_dir)
                require(repeated_packets == packets and all(sources[path] == value for path, value in repeated_sources.items()),
                        "canonical companion/source/packet joins changed during replay")
            if original_bindings:
                require(all(getattr(owner, name) is value for owner, name, value in original_bindings)
                        and compiler._ACTIVE is False and not _TRAVERSAL_ACTIVE,
                        "compiler/native context failed to restore")
        finally:
            sys.path[:] = original_sys_path
    return {"status": "passed_current_hamiltonian_companion_with_original_guards",
            "genuine_raw_function_invoked": True, "literal_raw_cli_invoked": False,
            "raw_reader_sha256": RAW_SHA256, "current_compiler_role": {
                "file": COMPILER_NAME, **file_pin(compiler_source), "context": context_receipt},
            "current_reader_role": {"file": str(Path(__file__).resolve().relative_to(ROOT)),
                                    **file_pin(sources[str(Path(__file__).resolve().relative_to(ROOT))])},
            "original_raw_output_mode_result": raw_result, "comparison": comparison,
            "canonical_qasm_pins": qasms, "generated_output_pins": fresh_output_pins,
            "canonical_packets_unchanged": True, "source_bytes_unchanged": True,
            "original_context_bindings_restored": True, "sys_path_restored": sys.path == original_sys_path,
            "source_pins": {path: file_pin(value) for path, value in sorted(sources.items())},
            "original_internal_max_seconds": max_seconds, "external_release_seconds": 180,
            "elapsed_seconds": time.monotonic() - started,
            "historical_execution_or_scalar_identity_transferred": False,
            "new_native_or_phase_solver_or_kernel_or_population_jobs": False,
            "formal_or_hardware_or_publication_acceptance_renewed": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--logical-dir", type=Path, required=True)
    parser.add_argument("--physical-dir", type=Path, required=True)
    for name in ("logical-manifest-sha256", "logical-study-sha256", "physical-manifest-sha256", "physical-report-sha256"):
        parser.add_argument("--" + name, required=True)
    parser.add_argument("--companion-dir", type=Path, required=True)
    parser.add_argument("--companion-manifest-sha256", required=True)
    parser.add_argument("--companion-summary-sha256", required=True)
    parser.add_argument("--max-seconds", type=int, default=90)
    parser.add_argument("--report", type=Path)
    args = vars(parser.parse_args())
    report = args.pop("report")
    result = verify_portable_release(**args)
    if report is not None:
        require(not report.exists() and not report.is_symlink() and report.parent.is_dir()
                and not any(path.is_symlink() for path in report.parents), "fresh ordinary report destination required")
        with report.open("xb") as stream:
            stream.write((json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n").encode())
    print(json.dumps(result, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
