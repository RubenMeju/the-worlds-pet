#!/usr/bin/env python3
"""Verifica que las fuentes .blend y el GLB publicados de V6 coinciden con el manifiesto.

Uso:
    python3 art/mascot-design/pip-baby-v6/verify_sources.py

Cualquier cambio en un .blend o en el GLB exige actualizar SOURCE_MANIFEST.json
en el mismo commit (y el cache-busting ?v= del runtime cuando toque el GLB).
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
MANIFEST = HERE / "SOURCE_MANIFEST.json"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def is_tracked(rel: str) -> bool:
    """Un clon limpio solo tendrá el archivo si está versionado en git."""
    try:
        r = subprocess.run(
            ["git", "-C", str(ROOT), "ls-files", "--error-unmatch", rel],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )
    except OSError:
        return True  # sin git disponible: se confía en la comprobación de existencia
    return r.returncode == 0


def main() -> int:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    errors = 0
    for rel, expected in sorted(manifest["files"].items()):
        path = ROOT / rel
        if not path.exists():
            print(f"MISSING {rel}")
            errors += 1
            continue
        if not is_tracked(rel):
            print(
                f"UNTRACKED {rel} (el manifiesto no puede apuntar a archivos ignorados)"
            )
            errors += 1
            continue
        actual = sha256(path)
        if actual != expected:
            print(f"HASH_MISMATCH {rel}: {actual} != {expected}")
            errors += 1
        else:
            print(f"OK {rel}")
    if errors:
        print(f"\n{errors} error(es) de fuentes V6", file=sys.stderr)
        return 1
    print("\nFuentes y GLB V6 verificados contra SOURCE_MANIFEST.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
