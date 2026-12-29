"""
Interfaz de proveedor de IA (PROJECT_SPEC.md §10).

Los adaptadores solo traducen entre esta frontera y cada proveedor: no conocen
la base de datos, no asignan identidades de conceptos y no deciden qué se
acepta. La validación de sus salidas se hace aquí con esquemas Pydantic.
La integración real con OpenCode Go llega en la Fase 2.
"""

from dataclasses import dataclass, field
from typing import Literal, Protocol, runtime_checkable

from django.conf import settings
from pydantic import BaseModel, model_validator


class ProviderNotConfiguredError(RuntimeError):
    """El proveedor seleccionado no tiene configuración suficiente."""


class ProviderNotImplementedError(RuntimeError):
    """El adaptador existe como estructura, pero aún no hace llamadas (Fase 2)."""


ClaimType = Literal["fact", "opinion", "preference", "proposal"]
Band = Literal["low", "medium", "high"]


class KnowledgeProposal(BaseModel):
    """Propuesta de conocimiento: todavía no es memoria (§8)."""

    concept: str
    category: str | None = None
    aliases: dict[str, str] = {}
    relation: str
    object_concept: str | None = None
    object_value: str | int | None = None
    value_language: str | None = None
    claim_type: ClaimType = "fact"
    language: str

    @model_validator(mode="after")
    def exactly_one_object(self) -> "KnowledgeProposal":
        if (self.object_concept is None) == (self.object_value is None):
            raise ValueError(
                "Exactamente uno de object_concept y object_value debe estar presente."
            )
        return self


class MemoryClaim(BaseModel):
    relation: str
    object_text: str
    status: Literal["accepted", "disputed"]


class MemoryContext(BaseModel):
    concept: str | None = None
    claims: list[MemoryClaim] = []
    learned_from_language: str | None = None


class PersonalitySummary(BaseModel):
    curiosity: Band = "medium"
    sociability: Band = "medium"
    humor: Band = "medium"
    courage: Band = "medium"
    affection: Band = "medium"
    patience: Band = "medium"


class PetStateInput(BaseModel):
    mood: str
    energy: float


class GeneratePetResponseInput(BaseModel):
    user_text: str
    language: str
    memory_context: MemoryContext
    personality: PersonalitySummary
    pet_state: PetStateInput


class PetResponse(BaseModel):
    text: str


@dataclass(frozen=True)
class ConceptRef:
    """Referencia opaca aportada por el backend para resolver alias (§10)."""

    id: str
    canonical_key: str


@runtime_checkable
class AIProvider(Protocol):
    name: str

    def extract_knowledge(
        self, *, text: str, language: str | None = None
    ) -> KnowledgeProposal:
        """Extrae una propuesta que el backend aún debe validar (§8)."""
        ...

    def generate_pet_response(self, input: GeneratePetResponseInput) -> PetResponse: ...

    def resolve_alias(
        self, *, term: str, language: str, candidates: list[ConceptRef]
    ) -> ConceptRef | None: ...


class MockAIProvider:
    """Determinista, por fixtures. Solo tests y desarrollo sin consumo (§10)."""

    name = "mock"

    def extract_knowledge(
        self, *, text: str, language: str | None = None
    ) -> KnowledgeProposal:
        normalized = text.strip()
        if "pulpo" in normalized.lower():
            return KnowledgeProposal(
                concept="octopus",
                category="animal",
                aliases={"es": "pulpo", "en": "octopus"},
                relation="has",
                object_value="tres corazones",
                value_language="es",
                claim_type="fact",
                language="es",
            )
        lowered = normalized.lower()
        return KnowledgeProposal(
            concept=lowered,
            aliases={"es": lowered},
            relation="is",
            object_value=lowered,
            value_language="es",
            claim_type="fact",
            language="es",
        )

    def generate_pet_response(self, input: GeneratePetResponseInput) -> PetResponse:
        if input.memory_context.claims:
            return PetResponse(text=input.memory_context.claims[0].object_text)
        if input.language.lower().startswith("en"):
            return PetResponse(text="I don't know that yet. Will you teach me?")
        return PetResponse(text="No sé qué es eso todavía. ¿Me lo enseñas?")

    def resolve_alias(
        self, *, term: str, language: str, candidates: list[ConceptRef]
    ) -> ConceptRef | None:
        needle = term.strip().lower()
        for candidate in candidates:
            if candidate.canonical_key.lower() == needle:
                return candidate
        return None


@dataclass(frozen=True)
class OpenCodeGoConfig:
    api_key: str = field(repr=False)
    base_url: str = "https://opencode.ai/inference/go"
    timeout_ms: int = 20_000
    extraction_model: str = ""
    conversation_model: str = ""


class OpenCodeGoProvider:
    """
    Primer adaptador real (estructura de la Fase 1).

    La implementación de las llamadas (endpoint/modelos concretos, timeouts,
    reintentos, registro de invocaciones) se realiza en la Fase 2 tras el
    spike de verificación (§10, P-03/P-04). Aquí solo se valida la config.
    """

    name = "opencode-go"

    def __init__(self, config: OpenCodeGoConfig) -> None:
        if not config.api_key:
            raise ProviderNotConfiguredError(
                "AI_PROVIDER=opencode-go requiere OPENCODE_API_KEY "
                "en el entorno del backend."
            )
        self.config = config

    def extract_knowledge(
        self, *, text: str, language: str | None = None
    ) -> KnowledgeProposal:
        raise ProviderNotImplementedError(
            "OpenCodeGoProvider.extract_knowledge se implementa en la Fase 2 "
            "(PROJECT_SPEC.md §10)."
        )

    def generate_pet_response(self, input: GeneratePetResponseInput) -> PetResponse:
        raise ProviderNotImplementedError(
            "OpenCodeGoProvider.generate_pet_response se implementa en la "
            "Fase 2 (PROJECT_SPEC.md §10)."
        )


def create_ai_provider() -> AIProvider:
    """Factoría por configuración del backend (§10, §14)."""
    provider = (getattr(settings, "AI_PROVIDER", "mock") or "mock").lower()
    if provider == "mock":
        return MockAIProvider()
    if provider == "opencode-go":
        return OpenCodeGoProvider(
            OpenCodeGoConfig(
                api_key=getattr(settings, "OPENCODE_API_KEY", ""),
                base_url=getattr(
                    settings, "OPENCODE_BASE_URL", "https://opencode.ai/inference/go"
                ),
                timeout_ms=int(getattr(settings, "AI_TIMEOUT_MS", 20_000)),
                extraction_model=getattr(settings, "OPENCODE_MODEL_EXTRACTION", ""),
                conversation_model=getattr(settings, "OPENCODE_MODEL_CONVERSATION", ""),
            )
        )
    raise ProviderNotConfiguredError(f"Proveedor de IA no soportado: {provider!r}")
