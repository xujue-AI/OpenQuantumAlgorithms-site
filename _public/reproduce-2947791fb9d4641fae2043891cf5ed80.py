# SPDX-License-Identifier: MIT
"""Explicit fresh fixed-Q31 replay with finite process guards (Python 3.12)."""
import argparse
import json
from pathlib import Path
import resource
import signal
import sys

sys.dont_write_bytecode = True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--packet", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if sys.version_info[:2] != (3, 12):
        raise ValueError("Use Python 3.12 for the declared reproduction environment")
    if args.output.exists() or args.output.is_symlink():
        raise ValueError("Use a fresh output directory")
    resource.setrlimit(resource.RLIMIT_CPU, (90, 90))
    resource.setrlimit(resource.RLIMIT_FSIZE, (64 * 1024 * 1024, 64 * 1024 * 1024))
    def expired(signum, frame):
        raise TimeoutError("Complete fixed-Q31 replay wall limit exceeded")
    signal.signal(signal.SIGALRM, expired)
    signal.alarm(120)
    import q31_sparse
    report = q31_sparse.run_full(args.packet / "source", args.output)
    signal.alarm(0)
    if sum(path.stat().st_size for path in args.output.iterdir()) > 128 * 1024 * 1024:
        raise ValueError("Replay total output cap exceeded")
    print(json.dumps({key: report[key] for key in (
        "full_wires", "actual_unitary_primitives", "raw_norm_squared_float",
        "max_unconditional_probability_error", "matched_ideal_optimum_draws",
        "matched_physical_prices")}, indent=2))


if __name__ == "__main__":
    main()
