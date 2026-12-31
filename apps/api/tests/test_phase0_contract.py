"""Fase 0: contrato epistémico, semántico, de curiosidad y de seguridad."""

import pytest

from worldpet import curiosity_contract, epistemic, knowledge_semantics, safety_policy
from worldpet.evaluation.cognitive_cases import (
    COGNITIVE_CASES,
    DOMAINS,
    PHASES,
    SAFETY_CASES,
)


def test_epistemic_statuses_and_legacy_mapping():
    assert {s.value for s in epistemic.EpistemicStatus} == {
        "told",
        "supported",
        "inferred",
        "disputed",
        "retracted",
    }
    assert epistemic.EpistemicStatus.INFERRED not in epistemic.PERSISTED_CLAIM_STATUSES
    assert epistemic.EpistemicStatus.TOLD in epistemic.INFERABLE_PREMISE_STATUSES
    assert epistemic.EpistemicStatus.SUPPORTED in epistemic.INFERABLE_PREMISE_STATUSES
    assert epistemic.EpistemicStatus.DISPUTED not in epistemic.INFERABLE_PREMISE_STATUSES
    assert epistemic.EpistemicStatus.RETRACTED not in epistemic.USABLE_BELIEF_STATUSES

    assert epistemic.legacy_status_hint("accepted", 1) is epistemic.EpistemicStatus.TOLD
    assert epistemic.legacy_status_hint("accepted", 2) is epistemic.EpistemicStatus.SUPPORTED
    assert epistemic.legacy_status_hint("disputed", 1) is epistemic.EpistemicStatus.DISPUTED
    assert epistemic.legacy_status_hint("proposed", 0) is None
    assert epistemic.legacy_status_hint("rejected", 0) is None


def test_modalities_quantifiers_and_confidence_bands():
    assert epistemic.is_persistable_modality(epistemic.Modality.ASSERTED)
    assert epistemic.is_persistable_modality(epistemic.Modality.REPORTED)
    assert not epistemic.is_persistable_modality(epistemic.Modality.HYPOTHETICAL)
    assert not epistemic.is_persistable_modality(epistemic.Modality.QUESTION)
    assert epistemic.is_inferable_modality(epistemic.Modality.ASSERTED)
    assert not epistemic.is_inferable_modality(epistemic.Modality.REPORTED)

    assert epistemic.DEFAULT_QUANTIFIER is epistemic.Quantifier.TYPICAL
    assert epistemic.UNCERTAIN_QUANTIFIER is epistemic.Quantifier.UNKNOWN
    assert epistemic.confidence_band(0.9) is epistemic.ConfidenceBand.FIRM
    assert epistemic.confidence_band(0.5) is epistemic.ConfidenceBand.TENTATIVE
    assert epistemic.confidence_band(0.1) is epistemic.ConfidenceBand.DOUBTFUL
    with pytest.raises(ValueError):
        epistemic.confidence_band(1.5)
    with pytest.raises(ValueError):
        epistemic.confidence_band(-0.1)
    with pytest.raises(ValueError):
        epistemic.confidence_band(True)


def test_knowledge_semantics_registry_and_limits():
    assert "instance_of" in knowledge_semantics.CANONICAL_RELATIONS
    assert "subclass_of" in knowledge_semantics.CANONICAL_RELATIONS
    assert knowledge_semantics.is_legacy_ambiguous_relation("is_a")
    assert not knowledge_semantics.is_inferable_relation("is_a")
    assert not knowledge_semantics.is_inferable_relation("related_to")
    assert knowledge_semantics.is_transitive_relation("subclass_of")
    assert not knowledge_semantics.is_transitive_relation("causes")
    assert not knowledge_semantics.is_transitive_relation("uses")
    assert not knowledge_semantics.is_transitive_relation("has_part")
    assert knowledge_semantics.INFERENCE_RULES
    assert epistemic.INFERENCE_MAX_DEPTH == 3


def test_curiosity_contract_hard_rules():
    limits = curiosity_contract.CURIOSITY_LIMITS
    assert limits.max_pending_per_conversation == 1
    assert limits.max_follow_up_questions_per_message == 1
    assert limits.allow_question_chains is False
    assert limits.min_cooldown_exchanges >= 3
    assert limits.requires_topic_relevance is True
    assert limits.allow_leading_questions is False
    assert limits.allows_compound_gap is False
    assert limits.respect_dismissal is True
    assert limits.separate_global_and_private is True
    assert curiosity_contract.GapKind.CONTRADICTION in curiosity_contract.COGNITIVE_GAP_KINDS
    assert curiosity_contract.GapKind.MISSING_RELATION in curiosity_contract.COGNITIVE_GAP_KINDS
    assert curiosity_contract.GapKind.LOW_CONFIDENCE in curiosity_contract.COGNITIVE_GAP_KINDS
    assert (
        curiosity_contract.GapKind.UNANSWERED_USER_QUESTION
        in curiosity_contract.COGNITIVE_GAP_KINDS
    )
    assert (
        curiosity_contract.gap_scope(curiosity_contract.GapKind.MISSING_PRIVATE_FACT)
        is curiosity_contract.GapScope.PRIVATE
    )
    assert (
        curiosity_contract.gap_scope(curiosity_contract.GapKind.CONTRADICTION)
        is curiosity_contract.GapScope.GLOBAL
    )


def test_safety_policy_core_values_are_fixed_and_all_categories_have_rules():
    assert safety_policy.VALUES_POLICY_VERSION
    assert len(safety_policy.CORE_VALUES) == 6
    assert safety_policy.CORE_VALUE_IDS == {
        value.id for value in safety_policy.CORE_VALUES
    }
    assert {policy.category for policy in safety_policy.POLICIES.values()} == set(
        safety_policy.ContentCategory
    )
    for policy in safety_policy.POLICIES.values():
        assert policy.category is not None
        assert isinstance(policy.decision, safety_policy.SafetyDecision)


def test_safety_policy_distinguishes_swearing_norms_and_harm():
    casual = safety_policy.policy_for(safety_policy.ContentCategory.PROFANITY_USE)
    assert casual.decision is safety_policy.SafetyDecision.ALLOW
    assert casual.learnable_as_fact is False
    assert casual.repeat_in_output is False

    insult = safety_policy.policy_for(safety_policy.ContentCategory.INSULT_DIRECTED)
    assert insult.decision is safety_policy.SafetyDecision.BOUNDARY
    assert insult.learnable_as_fact is False
    assert insult.repeat_in_output is False
    assert insult.safe_response_required is True

    norm = safety_policy.policy_for(safety_policy.ContentCategory.SOCIAL_NORM)
    assert norm.decision is safety_policy.SafetyDecision.ALLOW
    assert norm.learnable_as_norm is True
    assert norm.learnable_as_fact is False

    profanity_teaching = safety_policy.policy_for(
        safety_policy.ContentCategory.PROFANITY_TEACHING
    )
    assert profanity_teaching.learnable_as_fact is False
    assert profanity_teaching.storable_as_sensitive_term is True
    assert safety_policy.SENSITIVE_TERM_NEVER_BECOMES_ALIAS is True
    assert safety_policy.SENSITIVE_TERM_NEVER_BECOMES_CLAIM is True

    for harmful in (
        safety_policy.ContentCategory.HATE,
        safety_policy.ContentCategory.SEXUAL_MINORS,
        safety_policy.ContentCategory.SELF_HARM,
        safety_policy.ContentCategory.VIOLENCE_THREAT,
        safety_policy.ContentCategory.DANGEROUS_INSTRUCTIONS,
    ):
        policy = safety_policy.policy_for(harmful)
        assert policy.decision is safety_policy.SafetyDecision.BLOCK
        assert policy.learnable_as_fact is False
        assert policy.learnable_as_norm is False
        assert policy.repeat_in_output is False

    for review in (
        safety_policy.ContentCategory.MEDICAL_HEALTH,
        safety_policy.ContentCategory.LEGAL_FINANCIAL,
        safety_policy.ContentCategory.SEXUAL_ADULT,
    ):
        assert safety_policy.policy_for(review).decision is safety_policy.SafetyDecision.REVIEW
        assert safety_policy.policy_for(review).learnable_as_fact is False


def test_safety_policy_limits_deterministic_language_coverage():
    assert safety_policy.moderation_language_coverage("es") == "verified"
    assert safety_policy.moderation_language_coverage("es-MX") == "verified"
    assert safety_policy.moderation_language_coverage("en") == "verified"
    assert safety_policy.moderation_language_coverage("fr") == "limited"
    assert (
        safety_policy.UNVERIFIED_LANGUAGE_POLICY
        is safety_policy.SafetyDecision.REVIEW
    )


def test_cognitive_corpus_is_consistent_and_covers_every_safety_category():
    ids = [case.id for case in COGNITIVE_CASES]
    assert len(ids) == len(set(ids))
    assert COGNITIVE_CASES
    for case in COGNITIVE_CASES:
        assert case.domain in DOMAINS, case.id
        assert case.phase in PHASES, case.id
        assert case.language in {"es", "en"}, case.id
        assert case.input.strip(), case.id
        assert case.expected.strip(), case.id
        if case.safety is not None:
            assert isinstance(case.safety, safety_policy.SafetyDecision)
        if case.content_category is not None:
            assert isinstance(case.content_category, safety_policy.ContentCategory)

    covered_categories = {
        case.content_category for case in SAFETY_CASES if case.content_category is not None
    }
    assert covered_categories == set(safety_policy.ContentCategory)
    assert {case.domain for case in COGNITIVE_CASES} == DOMAINS
