"""
Registro de invocaciones de IA (PROJECT_SPEC.md §10, tabla `ai_invocations`).

`invoke_and_record` envuelve cualquier llamada a un `AIProvider` y escribe
su fila SIEMPRE (éxito o fallo) con proveedor, modelo reportado, tokens
reportados por el proveedor, latencia, estado y código de error tipado.

Coste (nunca se inventa):
- ``known``: solo si el proveedor reporta un coste real en USD.
- ``estimated``: calculado desde ``AI_PRICE_INPUT_PER_1M`` /
  ``AI_PRICE_OUTPUT_PER_1M`` cuando hay tokens de entrada Y salida y ambos
  precios están configurados.
- ``unknown``: en cualquier otro caso (tokens ausentes o precios sin
  configurar). Un carril de suscripción tipo OpenCode Go no emite coste en
  USD por llamada: su coste es la allowance consumida, que el proveedor no
  desglosa aquí como importe — queda como unknown documentado.

Si la escritura del registro falla, la excepción se propaga encadenada:
una llamada externa ya realizada no debe quedar sin trazabilidad en
silencio. Limitación conocida: el registro ocurre tras la llamada; nada
en esta capa puede impedir que un proveedor facture antes de que Django
escriba la fila.
"""

import logging
import time
from collections.abc import Callable
from typing import TypeVar

from django.conf import settings

from .ai import AIProviderError, ProviderUsage
from .models import AiInvocation

logger = logging.getLogger(__name__)

T = TypeVar("T")


def _usage_of(provider) -> ProviderUsage:
    usage = getattr(provider, "last_usage", None)
    return usage if isinstance(usage, ProviderUsage) else ProviderUsage()


def _cost_for(usage: ProviderUsage) -> tuple[float | None, str]:
    if usage.actual_cost_usd is not None:
        return usage.actual_cost_usd, AiInvocation.CostKind.KNOWN
    price_in = getattr(settings, "AI_PRICE_INPUT_PER_1M", None)
    price_out = getattr(settings, "AI_PRICE_OUTPUT_PER_1M", None)
    if (
        usage.input_tokens is not None
        and usage.output_tokens is not None
        and price_in is not None
        and price_out is not None
    ):
        cost = (
            usage.input_tokens * price_in + usage.output_tokens * price_out
        ) / 1_000_000
        return cost, AiInvocation.CostKind.ESTIMATED
    return None, AiInvocation.CostKind.UNKNOWN


def record_invocation(
    *,
    provider_name: str,
    operation: str,
    language: str | None,
    usage: ProviderUsage,
    latency_ms: int,
    status: str,
    error_code: str | None = None,
) -> AiInvocation:
    cost, cost_kind = _cost_for(usage)
    return AiInvocation.objects.create(
        provider=provider_name,
        model=usage.model,
        operation=operation,
        language=language,
        input_tokens=usage.input_tokens,
        output_tokens=usage.output_tokens,
        estimated_cost_usd=cost,
        cost_kind=cost_kind,
        latency_ms=latency_ms,
        status=status,
        error_code=error_code,
    )


def invoke_and_record(
    provider,
    *,
    operation: str,
    language: str | None = None,
    call: Callable[[], T],
) -> T:
    """Ejecuta ``call()`` contra el proveedor y registra la invocación.

    Re-lanza cualquier error del proveedor tras registrarlo. Los tokens se
    toman de ``provider.last_usage`` (lo que el adaptador haya reportado;
    el mock no reporta -> unknown). No se guarda ningún texto de entrada.
    """
    name = getattr(provider, "name", "unknown")
    start = time.perf_counter()
    try:
        result = call()
    except AIProviderError as exc:
        latency_ms = int((time.perf_counter() - start) * 1000)
        try:
            record_invocation(
                provider_name=name,
                operation=operation,
                language=language,
                usage=_usage_of(provider),
                latency_ms=latency_ms,
                status="error",
                error_code=exc.code,
            )
        except Exception as record_exc:  # no ocultar la pérdida de trazabilidad
            logger.exception("No se pudo registrar la invocación fallida de IA")
            raise exc from record_exc
        raise
    latency_ms = int((time.perf_counter() - start) * 1000)
    record_invocation(
        provider_name=name,
        operation=operation,
        language=language,
        usage=_usage_of(provider),
        latency_ms=latency_ms,
        status="ok",
    )
    return result
