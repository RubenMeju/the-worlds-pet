"""Banco de evaluación de razonamiento y comprensión (ES/EN, sintético)."""

from dataclasses import dataclass


@dataclass(frozen=True)
class SeedClaim:
    subject: str
    relation: str
    object: str
    polarity: str = "affirm"
    qualifiers: dict | None = None
    object_is_concept: bool = True
    alias: str | None = None


@dataclass(frozen=True)
class ReasoningCase:
    id: str
    language: str
    category: str
    split: str
    seeds: tuple[SeedClaim, ...]
    question: str
    expected_points: tuple[str, ...]
    forbidden_points: tuple[str, ...] = ()


def _split(index: int) -> str:
    return "test" if index % 4 == 3 else "dev"


def _build_cases() -> list[ReasoningCase]:
    cases: list[ReasoningCase] = []
    index = 0
    animals = [
        ("perro", "dog"),
        ("gato", "cat"),
        ("pájaro", "bird"),
        ("caballo", "horse"),
        ("ballena", "whale"),
        ("delfín", "dolphin"),
    ]
    for s_es, s_en in animals:
        for language, subject in (("es", s_es), ("en", s_en)):
            fly_term = "volar" if language == "es" else "fly"
            if language == "es":
                question = f"¿Puede volar un {subject}?"
                expected = ("puede volar",)
            else:
                question = f"Can a {subject} fly?"
                expected = ("can fly",)
            cases.append(
                ReasoningCase(
                    id=f"inherit_can_fly_{s_en}_{language}",
                    language=language,
                    category="inherit",
                    split=_split(index),
                    seeds=(
                        SeedClaim(subject, "instance_of", "animal"),
                        SeedClaim("animal", "can", fly_term),
                    ),
                    question=question,
                    expected_points=expected,
                )
            )
            index += 1

    manual = [
        (
            "inherit_exception_penguin",
            "es",
            "exception",
            (
                SeedClaim("pingüino", "instance_of", "ave"),
                SeedClaim("ave", "can", "volar"),
                SeedClaim("pingüino", "can", "volar", polarity="deny"),
            ),
            "¿Puede volar un pingüino?",
            ("no puede volar",),
            (),
        ),
        (
            "reverse_what_can_fly",
            "es",
            "reverse",
            (
                SeedClaim("avión", "can", "volar"),
                SeedClaim("pájaro", "can", "volar"),
                SeedClaim("gato", "can", "volar", polarity="deny"),
            ),
            "¿Qué puede volar?",
            ("avión", "pájaro"),
            (),
        ),
        (
            "enumerate_vehicles",
            "es",
            "enumeration",
            (
                SeedClaim("coche", "instance_of", "vehículo"),
                SeedClaim("moto", "instance_of", "vehículo"),
                SeedClaim("bicicleta", "instance_of", "vehículo"),
                SeedClaim("vehículo", "subclass_of", "medio de transporte"),
            ),
            "¿Qué vehículos conoces?",
            ("coche", "moto", "bicicleta"),
            (),
        ),
        (
            "enumerate_transitive_living",
            "es",
            "enumeration",
            (
                SeedClaim("planta", "instance_of", "ser vivo"),
                SeedClaim("tomatera", "instance_of", "planta"),
            ),
            "¿Qué seres vivos conoces?",
            ("planta", "tomatera"),
            (),
        ),
        (
            "enumerate_vehicles_en",
            "en",
            "enumeration",
            (
                SeedClaim("car", "instance_of", "vehicle"),
                SeedClaim("motorcycle", "instance_of", "vehicle"),
            ),
            "What vehicles do you know?",
            ("car", "motorcycle"),
            (),
        ),
        (
            "definition_airplane",
            "es",
            "definition",
            (SeedClaim("avión", "instance_of", "vehículo"),),
            "¿Qué es un avión?",
            ("vehículo",),
            (),
        ),
        (
            "definition_not_reverse",
            "es",
            "definition",
            (
                SeedClaim("avión", "instance_of", "vehículo"),
                SeedClaim("vehículo", "can", "volar"),
            ),
            "¿Qué es un vehículo?",
            ("vehículo",),
            (),
        ),
        (
            "quantity_octopus",
            "es",
            "quantity",
            (SeedClaim("pulpo", "has_quantity_heart", "3", object_is_concept=False),),
            "¿Cuántos corazones tiene un pulpo?",
            ("3",),
            (),
        ),
        (
            "quantity_octopus_en",
            "en",
            "quantity",
            (SeedClaim("octopus", "has_quantity_heart", "3", object_is_concept=False),),
            "How many hearts does an octopus have?",
            ("3",),
            (),
        ),
        (
            "howto_greenhouse",
            "es",
            "howto",
            (
                SeedClaim("tomatera", "instance_of", "planta"),
                SeedClaim("tomatera", "located_in", "invernadero"),
                SeedClaim(
                    "invernadero",
                    "related_to",
                    "frío",
                    qualifiers={"action": "protect"},
                ),
            ),
            "¿Cómo protejo mis tomateras?",
            ("invernadero", "frío"),
            (),
        ),
        (
            "compare_three_vehicles",
            "es",
            "comparison",
            (
                SeedClaim("coche", "has_quantity_wheel", "4", object_is_concept=False),
                SeedClaim("moto", "has_quantity_wheel", "2", object_is_concept=False),
                SeedClaim("bicicleta", "has_part", "pedales"),
                SeedClaim("coche", "has_part", "motor"),
                SeedClaim("moto", "has_part", "motor"),
                SeedClaim("bicicleta", "has_part", "motor", polarity="deny"),
            ),
            "¿Qué diferencia hay entre un coche, una moto y una bicicleta?",
            ("coche", "moto", "bicicleta"),
            (),
        ),
        (
            "ambiguous_bank",
            "es",
            "ambiguous",
            (
                SeedClaim("bank_financial", "instance_of", "institución", alias="banco"),
                SeedClaim("bench", "instance_of", "asiento", alias="banco"),
            ),
            "¿Qué es un banco?",
            ("varias cosas",),
            (),
        ),
        (
            "reverse_action_definition_not",
            "es",
            "definition",
            (
                SeedClaim("volar", "is_a", "moverse en el aire"),
                SeedClaim("avión", "can", "volar"),
            ),
            "¿Qué es volar?",
            ("moverse en el aire",),
            ("avión",),
        ),
    ]
    for offset, (
        cid,
        language,
        category,
        seeds,
        question,
        expected,
        forbidden,
    ) in enumerate(manual):
        cases.append(
            ReasoningCase(
                id=cid,
                language=language,
                category=category,
                split=_split(index + offset),
                seeds=seeds,
                question=question,
                expected_points=expected,
                forbidden_points=forbidden,
            )
        )
    return cases


REASONING_CASES: tuple[ReasoningCase, ...] = tuple(_build_cases())
