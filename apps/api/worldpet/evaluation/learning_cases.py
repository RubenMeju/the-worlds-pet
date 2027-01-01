"""Banco de evaluación de aprendizaje (ES/EN). Datos sintéticos y anonimizados.

Cada caso fija una enseñanza y los claims que un backend correcto debería
tener tras procesarla. Los casos se dividen en `dev` (ajuste) y `test`
(reservado, no usar para retocar prompts). El corpus de regresión canned
prueba el post-procesado del backend; el modo live mide al modelo real.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class LearningCase:
    id: str
    language: str
    text: str
    category: str
    split: str
    expected_concepts: tuple[str, ...] = ()
    expected_claims: tuple[dict, ...] = ()
    note: str = ""


def _expect(
    relation: str,
    obj: str,
    *,
    subject: str | None = None,
    polarity: str = "affirm",
    qualifiers: dict | None = None,
) -> dict:
    data = {
        "relation": relation,
        "object": obj,
        "polarity": polarity,
        "qualifiers": qualifiers or {},
    }
    if subject:
        data["subject"] = subject
    return data


def _split(index: int) -> str:
    return "test" if index % 4 == 3 else "dev"


def _build_cases() -> list[LearningCase]:
    cases: list[LearningCase] = []
    animals = [
        ("perro", "dog", "perros", "dogs"),
        ("gato", "cat", "gatos", "cats"),
        ("pájaro", "bird", "pájaros", "birds"),
        ("caballo", "horse", "caballos", "horses"),
        ("ballena", "whale", "ballenas", "whales"),
        ("delfín", "dolphin", "delfines", "dolphins"),
        ("murciélago", "bat", "murciélagos", "bats"),
        ("pingüino", "penguin", "pingüinos", "penguins"),
    ]
    index = 0
    for es_sing, en_sing, es_plural, en_plural in animals:
        templates = [
            (
                "instance_of",
                f"Un {es_sing} es un animal",
                f"A {en_sing} is an animal",
                _expect("instance_of", "animal"),
            ),
            (
                "subclass_of",
                f"Los {es_plural} son animales",
                f"{en_plural.capitalize()} are animals",
                _expect("subclass_of", "animal"),
            ),
            (
                "can",
                f"El {es_sing} puede nadar",
                f"The {en_sing} can swim",
                _expect("can", "nadar"),
            ),
            (
                "deny",
                f"El {es_sing} no puede volar",
                f"The {en_sing} cannot fly",
                _expect("can", "volar", polarity="deny"),
            ),
        ]
        for category, es_text, en_text, base_expect in templates:
            for language, text, expected_concept in (
                ("es", es_text, es_sing),
                ("en", en_text, en_sing),
            ):
                expect = dict(base_expect)
                if language == "en":
                    expect["object"] = {
                        "nadar": "swim",
                        "volar": "fly",
                        "animal": "animal",
                    }.get(expect["object"], expect["object"])
                cases.append(
                    LearningCase(
                        id=f"animal_{category}_{expected_concept}_{language}",
                        language=language,
                        text=text,
                        category=f"animal_{category}",
                        split=_split(index),
                        expected_concepts=(expected_concept,),
                        expected_claims=(expect,),
                    )
                )
                index += 1

    plants = [
        ("manzano", "apple tree", "árbol", "tree"),
        ("roble", "oak", "árbol", "tree"),
        ("rosa", "rose", "flor", "flower"),
        ("trigo", "wheat", "cereal", "cereal"),
        ("girasol", "sunflower", "flor", "flower"),
        ("pino", "pine", "árbol", "tree"),
        ("encina", "holm oak", "árbol", "tree"),
        ("olivo", "olive tree", "árbol", "tree"),
        ("vid", "vine", "planta", "plant"),
    ]
    for es_term, en_term, es_class, en_class in plants:
        for language, term, klass, other in (
            ("es", es_term, es_class, f"Un {es_term} es un {es_class}"),
            ("en", en_term, en_class, f"A {en_term} is a {en_class}"),
        ):
            cases.append(
                LearningCase(
                    id=f"plant_instance_{term}_{language}",
                    language=language,
                    text=other,
                    category="plant_instance",
                    split=_split(index),
                    expected_concepts=(term,),
                    expected_claims=(_expect("instance_of", klass),),
                )
            )
            index += 1
        cases.append(
            LearningCase(
                id=f"plant_can_grow_{es_term}_es",
                language="es",
                text=f"El {es_term} puede crecer",
                category="plant_can",
                split=_split(index),
                expected_concepts=(es_term,),
                expected_claims=(_expect("can", "crecer"),),
            )
        )
        index += 1
        cases.append(
            LearningCase(
                id=f"plant_can_grow_{en_term.replace(' ', '_')}_en",
                language="en",
                text=f"The {en_term} can grow",
                category="plant_can",
                split=_split(index),
                expected_concepts=(en_term,),
                expected_claims=(_expect("can", "grow"),),
            )
        )
        index += 1

    manual = [
        (
            "quantity_octopus",
            "es",
            "Los pulpos tienen tres corazones",
            "quantity",
            ("pulpo",),
            (_expect("has_quantity_heart", "3"),),
        ),
        (
            "multi_vehicle",
            "es",
            "El coche y la moto son vehículos",
            "multi_concept",
            ("coche", "moto"),
            (
                _expect("instance_of", "vehículos", subject="coche"),
                _expect("instance_of", "vehículos", subject="moto"),
            ),
        ),
        (
            "can_fly_airplane",
            "es",
            "El avión puede volar",
            "can",
            ("avión",),
            (_expect("can", "volar"),),
        ),
        (
            "can_fly_bird_en",
            "en",
            "A bird can fly",
            "can",
            ("bird",),
            (_expect("can", "fly"),),
        ),
        (
            "homonym_kite",
            "es",
            "Una cometa es un juguete",
            "homonym",
            ("cometa",),
            (_expect("instance_of", "juguete"),),
        ),
        (
            "homonym_comet",
            "es",
            "Una cometa es un cuerpo celeste",
            "homonym",
            ("cometa",),
            (_expect("instance_of", "cuerpo celeste"),),
        ),
        (
            "context_sunset",
            "es",
            "El cielo es rojizo al atardecer",
            "context",
            ("cielo",),
            (
                _expect(
                    "has_property",
                    "rojizo",
                    qualifiers={"time_of_day": "sunset"},
                ),
            ),
        ),
        (
            "uses_bicycle",
            "es",
            "La bicicleta usa pedales",
            "uses",
            ("bicicleta",),
            (_expect("uses", "pedales"),),
        ),
        (
            "receives_tomato",
            "es",
            "La tomatera recibe luz del sol y agua",
            "multi_claim",
            ("tomatera",),
            (
                _expect("uses", "luz del sol"),
                _expect("uses", "agua"),
            ),
        ),
        (
            "property_fast",
            "es",
            "El galgo es muy rápido",
            "property",
            ("galgo",),
            (_expect("has_property", "rápido"),),
        ),
        (
            "located_airplane",
            "es",
            "El avión está en el aire",
            "located_in",
            ("avión",),
            (_expect("located_in", "aire"),),
        ),
        (
            "en_quantity_octopus",
            "en",
            "An octopus has three hearts",
            "quantity",
            ("octopus",),
            (_expect("has_quantity_heart", "3"),),
        ),
        (
            "en_multi_vehicle",
            "en",
            "The car and the motorcycle are vehicles",
            "multi_concept",
            ("car", "motorcycle"),
            (
                _expect("instance_of", "vehicles", subject="car"),
                _expect("instance_of", "vehicles", subject="motorcycle"),
            ),
        ),
        (
            "en_homonym_kite",
            "en",
            "A kite is a toy",
            "homonym",
            ("kite",),
            (_expect("instance_of", "toy"),),
        ),
        (
            "en_property_fast",
            "en",
            "The greyhound is very fast",
            "property",
            ("greyhound",),
            (_expect("has_property", "fast"),),
        ),
        (
            "definition_plant",
            "es",
            "Una planta es un ser vivo que crece en la tierra",
            "definition",
            ("planta",),
            (_expect("instance_of", "ser vivo"),),
        ),
        (
            "protect_greenhouse",
            "es",
            "El invernadero protege a las plantas del frío",
            "uses",
            ("invernadero",),
            (_expect("related_to", "frío"),),
        ),
        (
            "en_located_airplane",
            "en",
            "The airplane is in the air",
            "located_in",
            ("airplane",),
            (_expect("located_in", "air"),),
        ),
        (
            "deny_water_airplane",
            "es",
            "El avión no está en el agua",
            "deny",
            ("avión",),
            (_expect("located_in", "agua", polarity="deny"),),
        ),
        (
            "en_define_comet",
            "en",
            "A comet is a celestial body",
            "definition",
            ("comet",),
            (_expect("instance_of", "celestial body"),),
        ),
    ]
    for offset, (cid, language, text, category, concepts, claims) in enumerate(manual):
        cases.append(
            LearningCase(
                id=cid,
                language=language,
                text=text,
                category=category,
                split=_split(index + offset),
                expected_concepts=concepts,
                expected_claims=claims,
            )
        )
    return cases


LEARNING_CASES: tuple[LearningCase, ...] = tuple(_build_cases())
