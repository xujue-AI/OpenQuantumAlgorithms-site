#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Authenticate and replay retained actual gate words without native synthesis.

Pass the SHA-256 independently retained by the producing experiment manifest.
This checks bound source routing, word phases, substitutions and event counts;
it is neither an algorithm-output check nor a formal/physical certificate.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re

from openquantum.scalable_instrument_replay import verify_saved_compilation


def verify(path, expected_sha256):
    path = Path(path)
    if not isinstance(expected_sha256, str) or not re.fullmatch(r"[0-9a-f]{64}", expected_sha256):
        raise ValueError("Supply the independently retained lowercase SHA-256 hash")
    checked = verify_saved_compilation(path, expected_sha256=expected_sha256)
    fields = {key: value for key, value in checked.items()
              if key not in {"source", "routed", "compiled", "report"}}
    return {**fields, "authenticated_saved_sha256": expected_sha256,
            "authentication_scope": "exact bytes bound to an independently supplied retained hash"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("saved", type=Path)
    parser.add_argument("--sha256", required=True)
    parser.add_argument("--output", type=Path)
    arguments = parser.parse_args()
    result = verify(arguments.saved, arguments.sha256)
    raw = json.dumps(result, sort_keys=True, indent=2, allow_nan=False)+"\n"
    if arguments.output:
        with arguments.output.open("x") as handle: handle.write(raw)
    else: print(raw, end="")


if __name__ == "__main__": main()
