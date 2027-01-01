"""Informe (solo lectura) de claims duplicados por semántica de objeto.

Caso real: dos enseñanzas guardaron el mismo hecho con `qualifiers`
distintos («puede volar en el aire» / «puede volar»; «puede moverse» y
«puede moverse con motor»). Agrupa claims `accepted` por
(sujeto, relación, tipo, polaridad, objeto semántico) con más de una fila
y los imprime. No borra ni fusiona nada: fusionar contextos que pueden
ser legítimos (día/noche) exige decisión humana caso a caso.
"""

from django.core.management.base import BaseCommand

from worldpet.models import KnowledgeClaim
from worldpet.relations import object_semantic_key


def _claim_label(claim: KnowledgeClaim) -> str:
    subject = claim.subject_concept.canonical_key if claim.subject_concept_id else "?"
    if claim.object_concept_id and claim.object_concept is not None:
        target = claim.object_concept.canonical_key
    else:
        target = str(claim.object_value)
    qualifiers = claim.qualifiers or {}
    suffix = f" qualifiers={qualifiers}" if qualifiers else ""
    return f"{subject} {claim.relation} -> {target} [{claim.status}]{suffix}"


class Command(BaseCommand):
    help = (
        "Informa de claims accepted duplicados (mismo sujeto/relación/objeto "
        "semántico, posiblemente con qualifiers distintos). Solo lectura."
    )

    def handle(self, *args, **options):
        claims = (
            KnowledgeClaim.objects.filter(status="accepted")
            .select_related("subject_concept", "object_concept")
            .order_by("created_at")
        )
        groups: dict[tuple, list[KnowledgeClaim]] = {}
        for claim in claims:
            key = (
                claim.subject_concept_id,
                claim.relation,
                claim.claim_type,
                claim.polarity,
                object_semantic_key(claim.relation, claim.object_concept_id, claim.object_value),
            )
            groups.setdefault(key, []).append(claim)
        duplicates = {key: items for key, items in groups.items() if len(items) > 1}
        for items in duplicates.values():
            for claim in items:
                self.stdout.write(f"duplicado: {_claim_label(claim)} ({claim.pk})")
        self.stdout.write(
            f"grupos={len(duplicates)} claims_duplicados={sum(len(i) for i in duplicates.values())}"
        )
