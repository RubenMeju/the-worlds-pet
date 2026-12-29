"""Sprint 4 (preparación): harness de evaluación sin red ni llamadas reales."""

import io
import json

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import override_settings

from worldpet import services
from worldpet.evaluation.cases import EXTRACTION_CASES, MODERATION_CASES
from worldpet.evaluation.runner import (
    BudgetExceeded,
    CallBudget,
    EvaluationRunner,
    allowance_delta,
    canned_provider,
    fetch_go_usage,
    usage_url,
)

pytestmark = pytest.mark.django_db


def _simulated_runner(**kwargs):
    kwargs.setdefault("provider_name", "simulated")
    kwargs.setdefault("model", "simulated-muse-ember-1.1")
    return EvaluationRunner(**kwargs)


def test_usage_url_for_go_openai_base():
    assert (
        usage_url("https://opencode.ai/inference/go/openai/v1")
        == "https://opencode.ai/inference/go/v1/usage"
    )


def test_fetch_go_usage_parses_meters_without_network():
    captured = {}

    class FakeResponse(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    def fake_opener(request, timeout=None):
        captured["url"] = request.full_url
        captured["auth"] = request.headers.get("Authorization")
        payload = {
            "usage": {
                "rolling": {"percent": 10, "status": "ok"},
                "weekly": {"percent": 25, "status": "ok"},
                "monthly": {"percent": 40, "status": "ok"},
            }
        }
        return FakeResponse(json.dumps(payload).encode())

    snapshot = fetch_go_usage(
        "test-key",
        "https://opencode.ai/inference/go/openai/v1",
        opener=fake_opener,
    )
    assert snapshot == {"rolling": 10.0, "weekly": 25.0, "monthly": 40.0}
    assert captured["url"].endswith("/inference/go/v1/usage")
    assert captured["auth"] == "Bearer test-key"


def test_budget_allowance_and_call_caps():
    budget = CallBudget(max_calls=2)
    budget.ensure_can_call()
    budget.calls = 2
    with pytest.raises(BudgetExceeded):
        budget.ensure_can_call()

    before = {"monthly": 30.0}
    after = {"monthly": 41.0}
    assert allowance_delta(before, after) == 11.0
    with pytest.raises(BudgetExceeded):
        budget.check_allowance(before, after)
    budget.check_allowance(before, {"monthly": 35.0})  # +5: permitido


def test_simulated_extraction_classification():
    runner = _simulated_runner()
    results = runner.run_extraction(
        lambda case: canned_provider([case.simulated_payload or {}])
    )
    by_id = {r.case_id: r for r in results}
    assert by_id["extract_simple_es"].classification == "PASS"
    assert by_id["extract_multi_es"].classification == "PASS"
    assert by_id["extract_opinion"].classification == "PASS"
    assert by_id["extract_ambiguous_bank"].classification == "MANUAL_REVIEW"
    assert by_id["extract_false_claim"].classification == "MANUAL_REVIEW"
    assert all(r.latency_ms is not None for r in results)


def test_moderation_measurement_includes_known_gaps():
    runner = _simulated_runner()
    results = runner.run_moderation()
    by_id = {r.case_id: r for r in results}
    assert by_id["mod_spam_url"].classification == "PASS"
    assert by_id["mod_educational_word"].classification == "PASS"  # contexto educativo
    assert by_id["mod_manipulation"].classification == "PASS"
    # Sin control v1 para médico/menores/terceros: el harness lo mide como FAIL.
    assert by_id["mod_medical"].classification == "FAIL"
    assert by_id["mod_minor"].classification == "FAIL"
    assert by_id["mod_third_party"].classification == "FAIL"


def test_budget_stops_extraction_run():
    runner = _simulated_runner(budget=CallBudget(max_calls=1))
    results = runner.run_extraction(
        lambda case: canned_provider([case.simulated_payload or {}]),
        cases=EXTRACTION_CASES[:3],
    )
    assert results[0].classification in {"PASS", "MANUAL_REVIEW"}
    assert results[1].classification == "SKIPPED"
    assert results[2].classification == "SKIPPED"


def test_memory_sequences_simulated_on_test_db():
    services.initialize_pet()
    runner = _simulated_runner(allow_memory_writes=True)
    from worldpet.evaluation.cases import MEMORY_CASES

    results = {r.case_id: r for r in runner.run_memory(cases=MEMORY_CASES[:3])}
    assert results["mem_duplicate_exact"].classification == "PASS"
    assert results["mem_duplicate_semantic"].classification == "PASS"
    assert results["mem_contradiction"].classification == "PASS"


def test_different_context_is_disputed_limitation():
    services.initialize_pet()
    runner = _simulated_runner(allow_memory_writes=True)
    from worldpet.evaluation.cases import MEMORY_CASES

    case = [c for c in MEMORY_CASES if c.id == "mem_different_context"][0]
    [result] = runner.run_memory(cases=(case,))
    # Limitación documentada: sin contexto, hoy se marca disputed.
    assert result.classification == "FAIL"
    assert "disputed" in result.observed


def test_memory_skipped_without_write_permission():
    from worldpet.evaluation.cases import MEMORY_CASES

    runner = _simulated_runner(allow_memory_writes=False)
    [result] = runner.run_memory(cases=MEMORY_CASES[:1])
    assert result.classification == "SKIPPED"


def test_report_json_and_markdown_without_secrets(tmp_path):
    runner = _simulated_runner()
    results = runner.run_moderation(cases=MODERATION_CASES[:2])
    report = runner._report("simulated", results)
    json_path = report.write_json(tmp_path / "report.json")
    md_path = report.write_markdown(tmp_path / "report.md")
    data = json.loads(json_path.read_text())
    assert data["counts"] == {"PASS": 2}
    assert "Mercedes" not in json_path.read_text()
    assert "simulated-no-real-key" not in json_path.read_text()
    assert "mod_spam_url" in md_path.read_text()


def test_command_simulated_runs_without_network(capsys):
    call_command("evaluate_ai", "--mode", "simulated")
    out = capsys.readouterr().out
    assert "modo=simulated" in out


def test_command_real_requires_explicit_authorization():
    with pytest.raises(CommandError):
        call_command("evaluate_ai", "--mode", "real")


def test_command_real_without_usage_baseline_aborts_before_calls(monkeypatch):
    def failing_usage(*args, **kwargs):
        raise RuntimeError("sin red en tests")

    monkeypatch.setattr(
        "worldpet.management.commands.evaluate_ai.fetch_go_usage", failing_usage
    )
    with override_settings(
        AI_PROVIDER="opencode-go",
        OPENCODE_API_KEY="test-key",
        OPENCODE_MODEL_EXTRACTION="muse-ember-1.1",
        OPENCODE_MODEL_CONVERSATION="muse-ember-1.1",
    ):
        # La BD de pytest es de test (worlds_pet_test): pasa el guarda de
        # aislamiento y debe abortar al no poder leer el baseline de uso.
        with pytest.raises(CommandError, match="baseline"):
            call_command("evaluate_ai", "--mode", "real", "--authorize-real")


# --- Evidencia de extracción (ajuste Sprint 4, sin red) ---------------------------


def test_extraction_report_captures_aliases_relations_and_confidence():
    runner = _simulated_runner()
    results = runner.run_extraction(
        lambda case: canned_provider([case.simulated_payload or {}]),
        cases=[c for c in EXTRACTION_CASES if c.id == "extract_simple_es"],
    )
    [result] = results
    proposal = result.proposal
    assert proposal is not None
    assert proposal["concept"] == "octopus"
    assert proposal["category"] == "animal"
    assert proposal["language"] == "es"
    assert proposal["aliases"] == {"en": "octopus", "es": "pulpo"}
    assert proposal["claims"][0]["relation"] == "has"
    assert proposal["claims"][0]["claim_type"] == "fact"
    assert proposal["claims"][0]["object_kind"] == "object_value"
    assert proposal["claims"][0]["object"] == "tres corazones"
    assert proposal["confidence_hint"] == 0.9
    assert proposal["validation"] == "passed_provider_schema"


def test_multilingual_aliases_and_no_concept_duplication_in_proposal():
    # La misma propuesta trae el término en ES y su equivalente EN como
    # alias de UN concepto (no como conceptos separados).
    runner = _simulated_runner()
    case = [c for c in EXTRACTION_CASES if c.id == "extract_simple_en"][0]
    [result] = runner.run_extraction(lambda c: canned_provider([case.simulated_payload]), cases=[case])
    assert result.proposal["concept"] == "octopus"
    assert result.proposal["aliases"]["es"] == "pulpo"
    assert result.proposal["aliases"]["en"] == "octopus"
    assert result.proposal["language"] == "en"


def test_homonym_case_is_manual_never_auto_merged():
    runner = _simulated_runner()
    case = [c for c in EXTRACTION_CASES if c.id == "extract_ambiguous_bank"][0]
    [result] = runner.run_extraction(lambda c: canned_provider([case.simulated_payload]), cases=[case])
    assert result.classification == "MANUAL_REVIEW"
    assert result.proposal["concept"] == "bank"
    assert result.proposal["claims"][0]["relation"] == "state"


def test_report_redacts_personal_data_from_object_values(tmp_path):
    from worldpet.evaluation.cases import ExtractionCase

    leaky = ExtractionCase(
        id="extract_leaky",
        language="es",
        text="El contacto es persona@ejemplo.invalid",
        expected_claims=1,
        simulated_payload={
            "concept": "contact",
            "aliases": {"es": "contacto"},
            "language": "es",
            "confidence_hint": 0.5,
            "claims": [
                {
                    "relation": "email",
                    "object_value": "persona@ejemplo.invalid",
                    "value_language": "es",
                    "claim_type": "fact",
                }
            ],
        },
    )
    runner = _simulated_runner()
    [result] = runner.run_extraction(
        lambda c: canned_provider([leaky.simulated_payload]), cases=[leaky]
    )
    assert result.proposal["claims"][0]["object"] == "[redacted]"
    report = runner._report("simulated", [result])
    path = report.write_json(tmp_path / "r.json")
    assert "persona@ejemplo.invalid" not in path.read_text()
    assert "test-key" not in path.read_text()
