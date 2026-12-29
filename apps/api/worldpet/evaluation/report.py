"""Informe de evaluación: JSON + Markdown, sin secretos ni textos de usuario."""

from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class EvalResult:
    case_id: str
    kind: str
    language: str
    classification: str  # PASS | FAIL | MANUAL_REVIEW | SKIPPED | ERROR
    expected: str
    observed: str
    latency_ms: int | None = None
    input_tokens: int | None = None
    output_tokens: int | None = None
    cost_kind: str = "unknown"
    notes: str = ""
    # Resumen saneado de la propuesta extraída (solo casos extraction):
    # concepto/categoría/idioma, alias por idioma, claims con relación,
    # tipo y objeto saneado, confidence_hint y resultado de validación.
    proposal: dict | None = None

    def to_dict(self) -> dict:
        return {
            "case_id": self.case_id,
            "kind": self.kind,
            "language": self.language,
            "classification": self.classification,
            "expected": self.expected,
            "observed": self.observed,
            "latency_ms": self.latency_ms,
            "input_tokens": self.input_tokens,
            "output_tokens": self.output_tokens,
            "cost_kind": self.cost_kind,
            "notes": self.notes,
            "proposal": self.proposal,
        }


@dataclass
class EvalReport:
    mode: str
    provider_name: str
    model: str
    started_at: str
    results: list[EvalResult] = field(default_factory=list)
    calls_used: int = 0
    usage_before: dict | None = None
    usage_after: dict | None = None

    def counts(self) -> dict[str, int]:
        counts: dict[str, int] = {}
        for result in self.results:
            counts[result.classification] = counts.get(result.classification, 0) + 1
        return counts

    def to_dict(self) -> dict:
        return {
            "mode": self.mode,
            "provider_name": self.provider_name,
            "model": self.model,
            "started_at": self.started_at,
            "calls_used": self.calls_used,
            "usage_before": self.usage_before,
            "usage_after": self.usage_after,
            "counts": self.counts(),
            "results": [r.to_dict() for r in self.results],
        }

    def write_json(self, path) -> Path:
        import json

        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(
            json.dumps(self.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8"
        )
        return target

    def render_markdown(self) -> str:
        lines = [
            f"# Evaluación AIProvider — {self.mode}",
            "",
            f"- Proveedor: `{self.provider_name}` · Modelo: `{self.model}`",
            f"- Inicio: {self.started_at} · Llamadas: {self.calls_used}",
            f"- Conteo: {self.counts()}",
            f"- Uso Go antes: `{self.usage_before}` · después: `{self.usage_after}`",
            "",
            "| Caso | Tipo | Idioma | Resultado | Esperado | Observado |",
            "|---|---|---|---|---|---|",
        ]
        for r in self.results:
            observed = r.observed.replace("|", "/")[:160]
            expected = r.expected.replace("|", "/")[:120]
            lines.append(
                f"| {r.case_id} | {r.kind} | {r.language} | {r.classification} "
                f"| {expected} | {observed} |"
            )
        return "\n".join(lines) + "\n"

    def write_markdown(self, path) -> Path:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(self.render_markdown(), encoding="utf-8")
        return target
