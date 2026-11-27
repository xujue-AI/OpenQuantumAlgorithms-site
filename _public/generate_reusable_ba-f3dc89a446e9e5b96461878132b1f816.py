# SPDX-License-Identifier: MIT
"""Run the pinned bath controller with authenticated recorded protocol words.

The original controller rebuilds its selected binary64 words using platform
libm. This explicit current caller instead supplies the exact recorded table.
It does not change that controller, the source generator, or historical data.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import stat
import types

ROOT = Path(__file__).resolve().parents[1]
CONTROLLER = "scripts/generate_reusable_bath_procedures.py"
CONTROLLER_SHA256 = "f65221d020415a4a883ec39d1e20d2a7b26d99f035f73df4001619d096fc419a"
SOURCE = "src/openquantum/simulation/reusable_bath_same_h_source.py"
SOURCE_SHA256 = "0b45e0636c1228d11e489e0bac3260e1f6437b60b029aae442d5c8cc7803a687"
PROTOCOL = "assets/generated/simulation/reusable-bath-same-h-resumed-20261123/protocol.json"
PROTOCOL_SHA256 = "a9dd15b864af838dcb40da2d19c682bfa28529808175c3449e218ef8bab4b54c"
MAX_INPUT_BYTES = 128 * 1024


def read_pinned(path: Path, expected: str) -> bytes:
    """Read one bounded ordinary file and require its exact external pin."""
    if path.is_symlink():
        raise ValueError("recorded input must not be a symlink")
    info = path.stat()
    if not stat.S_ISREG(info.st_mode) or info.st_size > MAX_INPUT_BYTES:
        raise ValueError("recorded input must be a bounded ordinary file")
    with path.open("rb") as stream:
        raw = stream.read(MAX_INPUT_BYTES + 1)
    if len(raw) != info.st_size or len(raw) > MAX_INPUT_BYTES:
        raise ValueError("recorded input changed or exceeded its byte cap")
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError("recorded input differs from its exact pin")
    return raw


class RecordedProtocolSource:
    """Delegate all source operations and replace only the controller input."""

    def __init__(self, source, protocol_raw: bytes):
        self._source = source
        self._protocol_raw = protocol_raw

    def __getattr__(self, name):
        return getattr(self._source, name)

    def make_protocol(self):
        # The original check still authenticates every scalar, word and cell.
        return self._source.check_protocol(json.loads(self._protocol_raw))


def prepare_controller(protocol_path: Path):
    protocol_raw = read_pinned(protocol_path, PROTOCOL_SHA256)
    controller_raw = read_pinned(ROOT / CONTROLLER, CONTROLLER_SHA256)
    read_pinned(ROOT / SOURCE, SOURCE_SHA256)
    controller = types.ModuleType("openquantum_recorded_bath_controller")
    controller.__file__ = str(ROOT / CONTROLLER)
    # Compile the authenticated bytes, so the loaded body is exactly pinned.
    exec(compile(controller_raw, controller.__file__, "exec"), controller.__dict__)
    if Path(controller.source.__file__).resolve() != (ROOT / SOURCE).resolve():
        raise ValueError("original controller resolved a different source module")
    provider = RecordedProtocolSource(controller.source, protocol_raw)
    provider.make_protocol()
    # This binding is local to this new caller. The source module is unchanged.
    controller.source = provider
    return controller


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--max-seconds", type=int, default=240)
    parser.add_argument("--protocol", type=Path, default=ROOT / PROTOCOL,
                        help="Exact recorded table; a copied file must retain its SHA256")
    parser.add_argument("--describe-protocol", action="store_true",
                        help="Authenticate inputs and report scope without running the controller")
    args = parser.parse_args(argv)
    if not 30 <= args.max_seconds <= 600:
        parser.error("bounded global deadline 30..600 seconds required")
    if args.output is None and not args.describe_protocol:
        parser.error("--output is required for a fresh bounded execution")
    controller = prepare_controller(args.protocol)
    identity = {"protocol_sha256": PROTOCOL_SHA256,
                "original_controller_sha256": CONTROLLER_SHA256,
                "original_source_sha256": SOURCE_SHA256,
                "protocol_role": "exact recorded binary64 words and finite53 cells",
                "platform_libm_reconstruction": False,
                "historical_execution_acceptance_transferred": False,
                "status": "inputs_authenticated",
                "fresh_bounded_controller_requested": not args.describe_protocol}
    print(json.dumps(identity, sort_keys=True))
    if not args.describe_protocol:
        controller.main(["--output", str(args.output),
                         "--max-seconds", str(args.max_seconds)])


if __name__ == "__main__":
    main()
