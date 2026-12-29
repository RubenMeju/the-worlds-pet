import pytest
from django.test import override_settings

from worldpet.ai import MockAIProvider, ProviderUsage, ProviderTimeoutError
from worldpet.ai_usage import invoke_and_record
from worldpet.models import AiInvocation

pytestmark = pytest.mark.django_db


class _UsageProvider:
    name = "fake"

    def __init__(self, usage, result="ok", error=None):
        self.last_usage = usage
        self._result = result
        self._error = error

    def __call__(self):
        if self._error:
            raise self._error
        return self._result


def test_success_without_tokens_registers_unknown_cost():
    provider = MockAIProvider()
    out = invoke_and_record(
        provider,
        operation="extract_knowledge",
        language="es",
        call=lambda: provider.extract_knowledge(
            text="Los pulpos tienen tres corazones"
        ),
    )
    assert out.concept == "octopus"
    row = AiInvocation.objects.get()
    assert row.provider == "mock"
    assert row.operation == "extract_knowledge"
    assert row.language == "es"
    assert row.status == "ok"
    assert row.error_code is None
    assert row.input_tokens is None  # el mock no reporta: no se inventa
    assert row.estimated_cost_usd is None
    assert row.cost_kind == "unknown"
    assert row.latency_ms is not None and row.latency_ms >= 0


def test_estimated_cost_from_configured_prices():
    provider = _UsageProvider(
        ProviderUsage(input_tokens=1_000_000, output_tokens=500_000, model="m1")
    )
    with override_settings(AI_PRICE_INPUT_PER_1M=0.25, AI_PRICE_OUTPUT_PER_1M=2.0):
        invoke_and_record(provider, operation="generate_pet_response", call=provider)
    row = AiInvocation.objects.get()
    assert row.cost_kind == "estimated"
    assert row.estimated_cost_usd == pytest.approx(0.25 + 1.0)
    assert row.model == "m1"


def test_known_cost_when_provider_reports_it():
    provider = _UsageProvider(
        ProviderUsage(input_tokens=10, output_tokens=5, actual_cost_usd=0.001)
    )
    invoke_and_record(provider, operation="extract_knowledge", call=provider)
    row = AiInvocation.objects.get()
    assert row.cost_kind == "known"
    assert row.estimated_cost_usd == 0.001


def test_failure_is_registered_with_typed_error_code_and_reraised():
    provider = _UsageProvider(
        ProviderUsage(model="m1"), error=ProviderTimeoutError("tarde")
    )
    with pytest.raises(ProviderTimeoutError):
        invoke_and_record(provider, operation="extract_knowledge", call=provider)
    row = AiInvocation.objects.get()
    assert row.status == "error"
    assert row.error_code == "timeout"
    assert row.cost_kind == "unknown"


def test_partial_tokens_without_prices_stays_unknown():
    provider = _UsageProvider(ProviderUsage(input_tokens=100, output_tokens=50))
    invoke_and_record(provider, operation="extract_knowledge", call=provider)
    row = AiInvocation.objects.get()
    assert row.estimated_cost_usd is None
    assert row.cost_kind == "unknown"
    assert row.input_tokens == 100 and row.output_tokens == 50
