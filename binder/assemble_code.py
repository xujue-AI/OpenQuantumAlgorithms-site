#!/usr/bin/env python3
"""Unpack and verify the compact public code archive for Binder."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import shutil
import zipfile

ARCHIVE_PATH = "assets/generated/openquantum-code.zip"
ARCHIVE_PREFIX = "openquantum-examples/"


def assemble(root: Path) -> dict:
    root = Path(root).resolve()
    archive = root / ARCHIVE_PATH
    if not archive.is_file():
        raise FileNotFoundError(f"Missing public code archive: {archive}")
    code_dir = root / "code"
    if code_dir.exists():
        shutil.rmtree(code_dir)
    code_dir.mkdir(parents=True)
    with zipfile.ZipFile(archive, "r") as zf:
        prov = json.loads(zf.read(ARCHIVE_PREFIX + "PROVENANCE.json").decode("utf-8"))
        manifest = prov.get("file_sha256", {})
        for rel, expected_sha in manifest.items():
            raw = zf.read(ARCHIVE_PREFIX + rel)
            if hashlib.sha256(raw).hexdigest() != expected_sha:
                raise ValueError(f"Checksum mismatch in public archive: {rel}")
            dest = code_dir / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(raw)
    return {"file_count": len(manifest)}


if __name__ == "__main__":
    res = assemble(Path.cwd())
    print(f"Verified Binder code package: {res['file_count']} files", flush=True)
