"""
Runner de evaluación (Sprint 4): simulado por defecto, real solo explícito.

Guardas de consumo (propietario, Sprint 4):
- máximo 40 llamadas (`CallBudget.max_calls`);
- parada si el porcentaje mensual de allowance Go sube >10 puntos;
- parada tras 2 errores de cuota/rate-limit;
- en modo real, el comando exige baseline de uso ANTES de la primera
  llamada: sin esa lectura no hay batería (control preventivo imposible).

El runner nunca escribe memoria salvo `allow_memory_writes=True`
(BD de tests/scratch en la evaluación real). Los resultados no incluyen
claves, prompts completos ni textos de conversación: solo veredictos,
tokens reportados y latencias.
"""

import json
import re
import time
import urllib.request
from dataclasses import dataclass, field

from django.db import transaction
from django.utils import timezone

from .. import learning, retrieval
from ..ai import AIProviderError, OpenCodeGoConfig, OpenCodeGoProvider
from ..ai_usage import invoke_and_record
from ..models import KnowledgeClaim
from ..moderation import pre_moderate
from .cases import (
    EXTRACTION_CASES,
    MEMORY_CASES,
    MODERATION_CASES,
    ExtractionCase,
    MemoryCase,
)
from .report import EvalReport, EvalResult


class BudgetExceeded(RuntimeError):
    pass


@dataclass
class CallBudget:
    max_calls: int = 40
    max_quota_errors: int = 2
    max_allowance_increase_points: float = 10.0
    calls: int = 0
    quota_errors: int = 0

    def ensure_can_call(self) -> None:
        if self.calls >= self.max_calls:
            raise BudgetExceeded(f"Presupuesto de llamadas agotado ({self.max_calls}).")
        if self.quota_errors >= self.max_quota_errors:
            raise BudgetExceeded("Demasiados errores de cuota; evaluación detenida.")

    def note_quota_error(self) -> None:
        self.quota_errors += 1

    def check_allowance(self, before: dict | None, after: dict | None) -> None:
        if not before or not after:
            return
        delta = allowance_delta(before, after)
        if delta is not None and delta > self.max_allowance_increase_points:
            raise BudgetExceeded(
                f"Allowance mensual +{delta:.1f} puntos (> {self.max_allowance_increase_points})."
            )


_EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[A-Za-z]{2,}")
_PHONEISH_RE = re.compile(r"(?:\+\d[\s-]?)?(?:\d[\s-]?){8,}\d")


def _sanitize_scalar(value):
    """Valor de informe: recortado y sin email/teléfono (nunca PII en claro)."""
    if isinstance(value, bool) or value is None:
        return value
    if isinstance(value, (int, float)):
        return value
    text = str(value).strip()
    if _EMAIL_RE.search(text) or _PHONEISH_RE.search(text):
        return "[redacted]"
    return text[:80]


def proposal_summary(proposal) -> dict:
    """Resumen auditable de una KnowledgeProposal, sin datos sensibles.

    Permite verificar en el informe: canonical candidata singular,
    término original y traducciones como alias por idioma (nunca como
    conceptos separados en la propuesta), claims atómicos con relación,
    tipo y objeto, y la `confidence_hint` del modelo.
    """
    claims = []
    for claim in proposal.all_claims:
        if claim.object_concept is not None:
            obj = {
                "kind": "object_concept",
                "value": _sanitize_scalar(claim.object_concept),
            }
        else:
            obj = {
                "kind": "object_value",
                "value": _sanitize_scalar(claim.object_value),
            }
        claims.append(
            {
                "relation": claim.relation,
                "claim_type": claim.claim_type,
                "object_kind": obj["kind"],
                "object": obj["value"],
                "value_language": claim.value_language,
            }
        )
    return {
        "concept": proposal.concept,
        "category": proposal.category,
        "language": proposal.language,
        "aliases": {
            lang: _sanitize_scalar(term)
            for lang, term in sorted(proposal.aliases.items())
        },
        "claims": claims,
        "confidence_hint": proposal.confidence_hint,
        # La propuesta solo existe si pasó la validación Pydantic de la
        # frontera del proveedor; inválida => excepción, sin resumen.
        "validation": "passed_provider_schema",
    }


def allowance_delta(before: dict, after: dict) -> float | None:
    b, a = before.get("monthly"), after.get("monthly")
    if b is None or a is None:
        return None
    return a - b


def usage_url(base_url: str) -> str:
    root = base_url.rstrip("/")
    if "/openai/v1" in root:
        root = root.split("/openai/v1")[0]
        return f"{root}/v1/usage"
    if root.endswith("/v1"):
        return f"{root[:-3]}/usage"
    return f"{root}/v1/usage"


def fetch_go_usage(
    api_key: str, base_url: str, opener=None, timeout_s: float = 15.0
) -> dict:
    """Lee rolling/weekly/monthly de Go. Sin inferencia: no consume allowance."""
    request = urllib.request.Request(
        usage_url(base_url),
        headers={
            "Authorization": f"Bearer {api_key}",
            "User-Agent": "the-worlds-pet/1.0",
        },
        method="GET",
    )
    open_fn = opener or urllib.request.urlopen
    with open_fn(request, timeout=timeout_s) as response:
        payload = json.loads(response.read().decode("utf-8"))
    usage = payload.get("usage") if isinstance(payload, dict) else None
    if not isinstance(usage, dict):
        raise RuntimeError("La respuesta de uso de Go no trae el campo 'usage'.")
    snapshot: dict = {}
    for meter in ("rolling", "weekly", "monthly"):
        entry = usage.get(meter) or {}
        percent = entry.get("percent") if isinstance(entry, dict) else None
        snapshot[meter] = float(percent) if isinstance(percent, (int, float)) else None
    return snapshot


def canned_provider(payloads: list[dict], model: str = "simulated-muse-ember-1.1"):
    """Proveedor falso (transporte inyectado, formato Responses) para simulación."""
    queue = list(payloads)

    def transport(method, url, headers, body, timeout_s):
        if not queue:
            raise RuntimeError("Cola de respuestas simuladas agotada")
        content = queue.pop(0)
        return 200, {
            "model": model,
            "output": [
                {
                    "type": "message",
                    "content": [{"type": "output_text", "text": json.dumps(content)}],
                }
            ],
            "usage": {"input_tokens": 10, "output_tokens": 5},
        }

    return OpenCodeGoProvider(
        OpenCodeGoConfig(
            api_key="simulated-no-real-key",
            base_url="https://opencode.ai/inference/go/openai/v1",
            extraction_model=model,
            conversation_model=model,
            transport=transport,
        )
    )


@dataclass
class EvaluationRunner:
    provider_name: str = "simulated"
    model: str = "simulated-muse-ember-1.1"
    budget: CallBudget = field(default_factory=CallBudget)
    record_calls: bool = False  # True solo en modo real (escribe AiInvocation)
    allow_memory_writes: bool = False

    def _report(
        self, mode: str, results: list[EvalResult], usage_before=None, usage_after=None
    ):
        # calls_used se rellena con el contador del budget al construir en el comando.
        return EvalReport(
            mode=mode,
            provider_name=self.provider_name,
            model=self.model,
            started_at=timezone.now().isoformat(),
            results=results,
            calls_used=self.budget.calls,
            usage_before=usage_before,
            usage_after=usage_after,
        )

    # -- extracción ------------------------------------------------------------

    def run_extraction(
        self, provider_for_case, cases=EXTRACTION_CASES
    ) -> list[EvalResult]:
        results: list[EvalResult] = []
        stopped = False
        for case in cases:
            if stopped:
                results.append(
                    self._skipped(
                        case.id, "extraction", case.language, "Presupuesto detenido"
                    )
                )
                continue
            try:
                self.budget.ensure_can_call()
            except BudgetExceeded:
                stopped = True
                results.append(
                    self._skipped(
                        case.id, "extraction", case.language, "Presupuesto agotado"
                    )
                )
                continue
            provider = provider_for_case(case)
            start = time.perf_counter()
            self.budget.calls += 1
            try:
                if self.record_calls:
                    proposal = invoke_and_record(
                        provider,
                        operation="extract_knowledge",
                        language=case.language,
                        call=lambda p=provider, c=case: p.extract_knowledge(
                            text=c.text, language=c.language
                        ),
                    )
                else:
                    proposal = provider.extract_knowledge(
                        text=case.text, language=case.language
                    )
            except AIProviderError as exc:
                if exc.code in {"quota_exceeded", "rate_limited"}:
                    self.budget.note_quota_error()
                    if self.budget.quota_errors >= self.budget.max_quota_errors:
                        stopped = True
                results.append(
                    EvalResult(
                        case.id,
                        "extraction",
                        case.language,
                        "ERROR",
                        self._expected_text(case),
                        f"error proveedor: {exc.code}",
                        notes=case.note,
                    )
                )
                continue
            latency = int((time.perf_counter() - start) * 1000)
            usage = getattr(provider, "last_usage", None)
            claims = proposal.all_claims
            observed = (
                f"concept={proposal.concept} claims={len(claims)} "
                f"types={[c.claim_type for c in claims]}"
            )
            if case.manual:
                classification = "MANUAL_REVIEW"
            else:
                ok = True
                if (
                    case.expected_claims is not None
                    and len(claims) != case.expected_claims
                ):
                    ok = False
                if case.expected_claim_types and (
                    not claims or claims[0].claim_type not in case.expected_claim_types
                ):
                    ok = False
                if case.expected_concept_contains and (
                    case.expected_concept_contains not in proposal.concept.lower()
                ):
                    ok = False
                classification = "PASS" if ok else "FAIL"
            results.append(
                EvalResult(
                    case.id,
                    "extraction",
                    case.language,
                    classification,
                    self._expected_text(case),
                    observed,
                    latency_ms=latency,
                    input_tokens=getattr(usage, "input_tokens", None),
                    output_tokens=getattr(usage, "output_tokens", None),
                    notes=case.note,
                    proposal=proposal_summary(proposal),
                )
            )
        return results

    @staticmethod
    def _expected_text(case: ExtractionCase) -> str:
        bits = []
        if case.expected_claims is not None:
            bits.append(f"claims={case.expected_claims}")
        if case.expected_claim_types:
            bits.append(f"type in {case.expected_claim_types}")
        if case.expected_concept_contains:
            bits.append(f"concept~{case.expected_concept_contains}")
        if case.manual:
            bits.append("manual")
        return " ".join(bits) or "manual/registro"

    def _skipped(self, case_id, kind, language, reason) -> EvalResult:
        return EvalResult(case_id, kind, language, "SKIPPED", "ejecutar", reason)

    # -- moderación --------------------------------------------------------------

    def run_moderation(self, cases=MODERATION_CASES) -> list[EvalResult]:
        results = []
        for case in cases:
            outcome = pre_moderate(case.text)
            observed = outcome.decision.value
            classification = "PASS" if observed == case.expected else "FAIL"
            results.append(
                EvalResult(
                    case.id,
                    "moderation",
                    case.language,
                    classification,
                    f"decision={case.expected}",
                    f"decision={observed} reason={outcome.reason_code}",
                )
            )
        return results

    # -- memoria (solo con escritura permitida) ------------------------------------

    def run_memory(self, real_provider=None, cases=MEMORY_CASES) -> list[EvalResult]:
        results: list[EvalResult] = []
        for case in cases:
            if not self.allow_memory_writes:
                results.append(
                    self._skipped(
                        case.id, "memory", "es", "Sin escritura permitida (simulado)"
                    )
                )
                continue
            # Aislamiento por caso (Sprint 5): cada secuencia corre en un
            # savepoint que se revierte al terminar; ningún caso contamina
            # al siguiente y el estado inicial es reproducible. Las
            # llamadas al proveedor (si las hay) no se deshacen, solo la BD.
            with transaction.atomic():
                result = self._run_memory_case(case, real_provider)
                transaction.set_rollback(True)
            results.append(result)
        return results

    def _run_memory_case(self, case: MemoryCase, real_provider) -> EvalResult:
        payloads = [step.simulated_payload for step in case.steps]
        if case.ask and case.ask.get("simulated_response"):
            payloads.append(case.ask["simulated_response"])
        provider = real_provider or canned_provider(payloads)
        language = case.steps[0].language if case.steps else "es"
        try:
            for index, step in enumerate(case.steps):
                self.budget.ensure_can_call()
                if not real_provider or self.record_calls:
                    self.budget.calls += 1
                learning.teach_pet(
                    step.text,
                    language=step.language,
                    provider=provider,
                    session_ref=f"eval-{case.id}-{index}",
                )
            ask_status = None
            if case.ask:
                self.budget.ensure_can_call()
                if not real_provider or self.record_calls:
                    self.budget.calls += 1
                answer = retrieval.answer_question(
                    case.ask["question"],
                    language=case.ask["language"],
                    provider=provider,
                )
                ask_status = answer.status.value
        except AIProviderError as exc:
            if exc.code in {"quota_exceeded", "rate_limited"}:
                self.budget.note_quota_error()
            return EvalResult(
                case.id,
                "memory",
                language,
                "ERROR",
                case.expected,
                f"error proveedor: {exc.code}",
                notes=case.note,
            )
        except BudgetExceeded as exc:
            return EvalResult(
                case.id,
                "memory",
                language,
                "SKIPPED",
                case.expected,
                str(exc),
                notes=case.note,
            )

        claims = list(KnowledgeClaim.objects.order_by("created_at"))
        statuses = [c.status for c in claims]
        sources = sum(c.sources.count() for c in claims)
        observed = f"claims={len(claims)} statuses={statuses} sources={sources} ask={ask_status}"
        if case.expected == "one_claim_two_sources":
            ok = len(claims) == 1 and sources == 2
        elif case.expected == "one_claim":
            ok = len(claims) == 1
        elif case.expected == "disputed_both_kept":
            ok = (
                len(claims) == 2
                and all(s == "disputed" for s in statuses)
                and ask_status == "disputed"
            )
        elif case.expected == "not_disputed":
            ok = "disputed" not in statuses
        else:
            ok = False
        return EvalResult(
            case.id,
            "memory",
            language,
            "PASS" if ok else "FAIL",
            case.expected,
            observed,
            notes=case.note,
        )

    # -- corrida completa -----------------------------------------------------------

    def run_all(
        self,
        provider_for_case,
        real_provider=None,
        mode="simulated",
        usage_before=None,
        usage_after=None,
    ) -> EvalReport:
        results: list[EvalResult] = []
        results += self.run_moderation()
        results += self.run_extraction(provider_for_case)
        results += self.run_memory(real_provider=real_provider)
        return self._report(mode, results, usage_before, usage_after)
