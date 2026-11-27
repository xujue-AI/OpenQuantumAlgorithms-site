#!/usr/bin/env python3
"""No-op compatibility hook: the streamlined public package is no longer split across
chunked transport archives, eliminating the former O(N^2) multi-terabyte hash loop."""
from __future__ import annotations

import json
from pathlib import Path


def restore(root: Path) -> dict:
    return {"chunked_transport": False, "restored_payloads": 0}


if __name__ == "__main__":
    print(json.dumps(restore(Path.cwd()), sort_keys=True))
