#!/usr/bin/env python3
"""Comprueba la documentación traducida (README, CONTRIBUTING, CODE_OF_CONDUCT).

Verifica para los 14 idiomas objetivo:
- que existan los tres archivos (español canónico sin sufijo);
- que cada archivo tenga la barra de idiomas con enlaces a sus 14 variantes;
- que los enlaces relativos resuelvan a archivos existentes;
- que los bloques de código estén equilibrados y haya al menos tantos como en
  la versión canónica española;
- que el número de encabezados sea el mismo que en la versión canónica.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOCALES = [
    "es",
    "en",
    "zh-Hans",
    "zh-Hant",
    "hi",
    "ar",
    "fr",
    "bn",
    "pt",
    "ru",
    "ur",
    "id",
    "de",
    "ja",
]
DOCS = [
    ("README", "README.md"),
    ("CONTRIBUTING", "CONTRIBUTING.md"),
    ("CODE_OF_CONDUCT", "CODE_OF_CONDUCT.md"),
]
FENCE_RE = re.compile(r"^```", re.MULTILINE)
HEADING_RE = re.compile(r"^#{1,6}\s", re.MULTILINE)
LINK_RE = re.compile(r"\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")


def filename(stem: str, locale: str) -> str:
    return f"{stem}.md" if locale == "es" else f"{stem}.{locale}.md"


def strip_code(text: str) -> str:
    return re.sub(r"```.*?```", "", text, flags=re.DOTALL)


def check_file(
    stem: str, locale: str, canonical_headings: int, canonical_fences: int
) -> list[str]:
    errors: list[str] = []
    path = ROOT / filename(stem, locale)
    if not path.is_file():
        return [f"Falta {path.name}"]
    text = path.read_text(encoding="utf-8")
    if not text.strip():
        return [f"{path.name} está vacío"]
    if text.count("```") % 2 != 0:
        errors.append(f"{path.name}: bloques de código sin cerrar")
    fences = len(FENCE_RE.findall(text))
    if fences < canonical_fences:
        errors.append(
            f"{path.name}: {fences} bloques de código frente a {canonical_fences} en español"
        )
    headings = len(HEADING_RE.findall(text))
    if headings != canonical_headings:
        errors.append(
            f"{path.name}: {headings} encabezados frente a {canonical_headings} en español"
        )
    for other in LOCALES:
        target = filename(stem, other)
        if f"({target})" not in text and f"](./{target})" not in text:
            errors.append(f"{path.name}: falta el enlace de idioma a {target}")
    body = strip_code(text)
    for link in LINK_RE.findall(body):
        if link.startswith(("http://", "https://", "mailto:", "#")):
            continue
        target_path = link.split("#", 1)[0]
        if not target_path:
            continue
        resolved = (path.parent / target_path).resolve()
        if not resolved.exists():
            errors.append(f"{path.name}: enlace roto -> {link}")
    return errors


def main() -> int:
    all_errors: list[str] = []
    for stem, canonical_name in DOCS:
        canonical = (ROOT / canonical_name).read_text(encoding="utf-8")
        canonical_headings = len(HEADING_RE.findall(canonical))
        canonical_fences = len(FENCE_RE.findall(canonical))
        for locale in LOCALES:
            all_errors.extend(
                check_file(stem, locale, canonical_headings, canonical_fences)
            )
    if all_errors:
        print(f"Documentación i18n: {len(all_errors)} problema(s):")
        for err in all_errors:
            print(f"  - {err}")
        return 1
    total = len(DOCS) * len(LOCALES)
    print(f"Documentación i18n OK: {total} archivos en {len(LOCALES)} idiomas.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
