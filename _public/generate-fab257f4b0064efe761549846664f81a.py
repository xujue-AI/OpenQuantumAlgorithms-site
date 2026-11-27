# SPDX-License-Identifier: MIT
"""Portable bounded emission; this command never allocates a quantum state."""
from __future__ import annotations
import argparse
from collections import Counter
from fractions import Fraction
import hashlib
import importlib.util
import json
from pathlib import Path
import resource
import signal
import sys

sys.dont_write_bytecode = True
import time

MODULE_SHA = "ba3015dbdf35fe3ccec6a79503f2e911b735c2ea716969f690eb5fbc5e3c61bf"
MAX_BYTES = 8 * 1024 * 1024
MAX_OPERATIONS = 20000
MAX_DRAWS = 10000


def load_source(packet):
    path = Path(packet) / "source/src/openquantum/optimization_dqi_path_majority.py"
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 128 * 1024:
        raise ValueError("An ordinary bounded original module is required")
    if hashlib.sha256(path.read_bytes()).hexdigest() != MODULE_SHA:
        raise ValueError("Original module identity differs")
    spec = importlib.util.spec_from_file_location("q31_original_source", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def ideal_optimum_probability(k):
    if type(k) is not int or not 3 <= k <= 12:
        raise ValueError("The fixed path family requires integer k in 3..12")
    m, n = 5 * k, 4 * k + 1
    return Fraction(5 * ((m - 2) * (2 * m - 2)) ** 2,
                    (1 << n) * (m ** 3 + 3 * m ** 2 - 2 * m))


def ideal_draw_plan(p, maximum=MAX_DRAWS, bits=128):
    """Bounded dyadic enclosure of (1-p)^r; no growing Fraction powers."""
    if (type(p) is not Fraction or not 0 < p <= 1
            or max(p.numerator.bit_length(), p.denominator.bit_length()) > 256
            or type(maximum) is not int or not 1 <= maximum <= MAX_DRAWS):
        raise ValueError("Bounded rational probability and draw cap required")
    scale = 1 << bits
    lo = hi = scale
    missed = p.denominator - p.numerator
    for draws in range(1, maximum + 1):
        lo = lo * missed // p.denominator
        hi = (hi * missed + p.denominator - 1) // p.denominator
        if 100 * hi <= scale:
            return {"status": "ideal_coefficient_reference_plan", "draws": draws,
                    "miss_lower": str(Fraction(lo, scale)),
                    "miss_upper": str(Fraction(hi, scale)), "dyadic_bits": bits,
                    "source_execution_or_synthesis_certified": False}
    return {"status": "no_one_percent_plan_within_cap", "draw_cap": maximum,
            "miss_lower_at_cap": str(Fraction(lo, scale)),
            "miss_upper_at_cap": str(Fraction(hi, scale)), "dyadic_bits": bits,
            "source_execution_or_synthesis_certified": False}


def qasm_line(row):
    gate, wires = row["gate"], row["qubits"]
    refs = ",".join("q[" + str(q) + "]" for q in wires)
    if gate == "measure":
        return "measure " + refs + " -> c[" + str(row["classical"][0]) + "];\n"
    if gate == "ry":
        return "ry(" + repr(float.fromhex(row["parameters_hex"][0])) + ") " + refs + ";\n"
    return gate + " " + refs + ";\n"


def emit(packet, output, k):
    if type(k) is not int or not 3 <= k <= 12:
        raise ValueError("Only integer k in 3..12 is admitted")
    destination = Path(output)
    if destination.exists() or destination.is_symlink():
        raise ValueError("Use a fresh output directory")
    module = load_source(packet)
    signs = (1, 1, 1, 1, 0) + (1,) * (5 * k - 5)
    deadline = time.monotonic() + 25
    plan = module.make_plan(k, signs, deadline=deadline)
    # Materialize only bounded primitive records. No state, operator or shots.
    records = [operation.record() for operation in module.iter_operations(plan, deadline=deadline)]
    if len(records) > MAX_OPERATIONS:
        raise ValueError("Operation cap exceeded")
    ndjson = b"".join(module.iter_ndjson(plan, deadline=deadline))
    if len(ndjson) > MAX_BYTES or [json.loads(line) for line in ndjson.splitlines()] != records:
        raise ValueError("Bounded exports do not describe the same literal stream")
    counts = dict(Counter(row["gate"] for row in records))
    if counts != {key: value for key, value in plan.source_counts.items() if value}:
        raise ValueError("Actual emitted counts differ from the source plan")
    qasm = ("OPENQASM 2.0;\ninclude \"qelib1.inc\";\nqreg q[" + str(plan.source_wires)
            + "];\ncreg c[" + str(plan.n) + "];\n" + "".join(qasm_line(row) for row in records)).encode("ascii")
    if len(qasm) > MAX_BYTES:
        raise ValueError("QASM export cap exceeded")
    p = ideal_optimum_probability(k)
    report = {"schema": "openquantum.dqi.q31.portable_emission.v1", "k": k,
              "module_sha256": MODULE_SHA, "source_wires": plan.source_wires,
              "m": plan.m, "n": plan.n, "source_records": len(records),
              "actual_emitted_counts": counts,
              "unitary_primitives": sum(v for g, v in counts.items() if g not in {"barrier", "reset", "measure"}),
              "operational_events_excluding_barriers": len(records) - counts["barrier"],
              "ndjson_sha256": hashlib.sha256(ndjson).hexdigest(),
              "qasm_sha256": hashlib.sha256(qasm).hexdigest(),
              "ideal_coefficient_reference_optimum_probability": str(p),
              "ideal_coefficient_reference_repetition_plan": ideal_draw_plan(p),
              "quantum_state_simulated": False, "physical_prices": None,
              "note": "The unchanged original module retains historical source-only status; fixed Q31 acceptance is separate."}
    destination.mkdir(parents=True)
    for name, raw in (("program.ndjson", ndjson), ("program.qasm", qasm),
                      ("input.json", (json.dumps({"k": k, "signs": list(signs)}, indent=2) + "\n").encode()),
                      ("emission.json", (json.dumps(report, indent=2) + "\n").encode())):
        (destination / name).write_bytes(raw)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--packet", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--k", type=int, choices=range(3, 13), default=3)
    args = parser.parse_args()
    resource.setrlimit(resource.RLIMIT_CPU, (30, 30))
    resource.setrlimit(resource.RLIMIT_FSIZE, (MAX_BYTES, MAX_BYTES))
    def expired(signum, frame):
        raise TimeoutError("Complete generator wall limit exceeded")
    signal.signal(signal.SIGALRM, expired)
    signal.alarm(30)
    result = emit(args.packet, args.output, args.k)
    signal.alarm(0)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
