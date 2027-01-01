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
                expected = (subject, "volar")
            else:
                question = f"Can a {subject} fly?"
                expected = (subject, "fly")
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

    # Definiciones bilingües (16)
    defs = [
        ("perro", "dog", "animal", "animal"),
        ("gato", "cat", "animal", "animal"),
        ("manzana", "apple", "fruta", "fruit"),
        ("roble", "oak", "árbol", "tree"),
        ("rosa", "rose", "flor", "flower"),
        ("pulpo", "octopus", "animal", "animal"),
        ("avión", "airplane", "vehículo", "vehicle"),
        ("trigo", "wheat", "cereal", "cereal"),
    ]
    for es_term, en_term, es_class, en_class in defs:
        for language, term, klass, question in (
            ("es", es_term, es_class, f"¿Qué es un {es_term}?"),
            ("en", en_term, en_class, f"What is a {en_term}?"),
        ):
            cases.append(
                ReasoningCase(
                    id=f"definition_{term}_{language}",
                    language=language,
                    category="definition",
                    split=_split(index),
                    seeds=(SeedClaim(term, "instance_of", klass),),
                    question=question,
                    expected_points=(klass,),
                )
            )
            index += 1

    # Cantidades bilingües (10)
    quantities = [
        ("pulpo", "octopus", "corazones", "hearts", "heart", 3),
        ("coche", "car", "ruedas", "wheels", "wheel", 4),
        ("moto", "motorcycle", "ruedas", "wheels", "wheel", 2),
        ("pájaro", "bird", "alas", "wings", "wing", 2),
        ("gato", "cat", "patas", "legs", "leg", 4),
    ]
    for es_term, en_term, es_attr, en_attr, attr_key, value in quantities:
        for language, term, attr, question in (
            ("es", es_term, es_attr, f"¿Cuántos {es_attr} tiene un {es_term}?"),
            ("en", en_term, en_attr, f"How many {en_attr} does a {en_term} have?"),
        ):
            rel = f"has_quantity_{attr_key}"
            cases.append(
                ReasoningCase(
                    id=f"quantity_{en_term}_{language}",
                    language=language,
                    category="quantity",
                    split=_split(index),
                    seeds=(SeedClaim(term, rel, str(value), object_is_concept=False),),
                    question=question,
                    expected_points=(str(value),),
                )
            )
            index += 1

    # Excepciones bilingües (12)
    exceptions = [
        ("pingüino", "penguin", "ave", "bird", "volar", "fly"),
        ("murciélago", "bat", "ave", "bird", "volar", "fly"),
        ("delfín", "dolphin", "pez", "fish", "respirar bajo el agua", "breathe underwater"),
    ]
    for es_term, en_term, es_class, en_class, es_act, en_act in exceptions:
        for language, term, klass, act, question, expected, deny_term in (
            (
                "es",
                es_term,
                es_class,
                es_act,
                f"¿Puede {es_term} {es_act}?",
                f"no puede {es_act}|no {es_act}",
                es_act,
            ),
            (
                "en",
                en_term,
                en_class,
                en_act,
                f"Can a {en_term} {en_act}?",
                f"cannot {en_act}|can't {en_act}|does not {en_act}|doesn't {en_act}",
                en_act,
            ),
        ):
            cases.append(
                ReasoningCase(
                    id=f"exception_{en_term}_{language}",
                    language=language,
                    category="exception",
                    split=_split(index),
                    seeds=(
                        SeedClaim(term, "instance_of", klass),
                        SeedClaim(klass, "can", act),
                        SeedClaim(term, "can", deny_term, polarity="deny"),
                    ),
                    question=question,
                    expected_points=(expected,),
                )
            )
            index += 1

    # Enumeraciones bilingües (10)
    enumerations = [
        (
            "vehículos",
            "vehicles",
            ["coche", "moto", "bicicleta"],
            ["car", "motorcycle", "bicycle"],
            "vehicle",
        ),
        ("animales", "animals", ["perro", "gato", "pájaro"], ["dog", "cat", "bird"], "animal"),
        ("plantas", "plants", ["tomatera", "rosa"], ["tomato plant", "rose"], "plant"),
        ("frutas", "fruits", ["manzana", "plátano"], ["apple", "banana"], "fruit"),
        (
            "herramientas",
            "tools",
            ["martillo", "destornillador"],
            ["hammer", "screwdriver"],
            "tool",
        ),
    ]
    for es_class, en_class, es_members, en_members, class_key in enumerations:
        for language, class_term, members, question in (
            ("es", es_class, es_members, f"¿Qué {es_class} conoces?"),
            ("en", en_class, en_members, f"What {en_class} do you know?"),
        ):
            seeds = tuple(
                SeedClaim(member, "instance_of", class_key if language == "es" else class_key)
                for member in members
            )
            cases.append(
                ReasoningCase(
                    id=f"enumeration_{class_key}_{language}",
                    language=language,
                    category="enumeration",
                    split=_split(index),
                    seeds=seeds,
                    question=question,
                    expected_points=tuple(members),
                )
            )
            index += 1

    # Soluciones prácticas bilingües (8)
    howtos = [
        ("tomatera", "tomato plant", "invernadero", "greenhouse", "frío", "cold"),
        ("coche", "car", "garaje", "garage", "lluvia", "rain"),
        ("comida", "food", "nevera", "fridge", "calor", "heat"),
        ("libro", "book", "biblioteca", "library", "humedad", "damp"),
    ]
    for es_sub, en_sub, es_place, en_place, es_risk, en_risk in howtos:
        for language, subject, place, risk, question in (
            ("es", es_sub, es_place, es_risk, f"¿Cómo protejo mi {es_sub}?"),
            ("en", en_sub, en_place, en_risk, f"How do I protect my {en_sub}?"),
        ):
            cases.append(
                ReasoningCase(
                    id=f"howto_{en_sub.replace(' ', '_')}_{language}",
                    language=language,
                    category="howto",
                    split=_split(index),
                    seeds=(
                        SeedClaim(subject, "instance_of", "cosa" if language == "es" else "thing"),
                        SeedClaim(subject, "located_in", place),
                        SeedClaim(
                            place,
                            "related_to",
                            risk,
                            qualifiers={"action": "protect"},
                        ),
                    ),
                    question=question,
                    expected_points=(place, risk),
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
            ("no puede volar|no vuela",),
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
            ("varias cosas|a qué te refieres|cuál te refieres|what do you mean",),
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
    extras = [
        ("casa", "house", "habitaciones", "rooms", "room", 5),
        ("reloj", "clock", "manecillas", "hands", "hand", 2),
        ("araña", "spider", "patas", "legs", "leg", 8),
    ]
    for es_term, en_term, es_attr, en_attr, attr_key, value in extras:
        for language, term, attr, question in (
            ("es", es_term, es_attr, f"¿Cuántos {es_attr} tiene un {es_term}?"),
            ("en", en_term, en_attr, f"How many {en_attr} does a {en_term} have?"),
        ):
            cases.append(
                ReasoningCase(
                    id=f"quantity_extra_{en_term}_{language}",
                    language=language,
                    category="quantity",
                    split="dev",
                    seeds=(
                        SeedClaim(
                            term, f"has_quantity_{attr_key}", str(value), object_is_concept=False
                        ),
                    ),
                    question=question,
                    expected_points=(str(value),),
                )
            )
    return cases


REASONING_CASES: tuple[ReasoningCase, ...] = tuple(_build_cases())
