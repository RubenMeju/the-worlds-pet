"""Repara disputes falsos de relaciones multivalor ya persistidos.

Caso real: «un coche tiene un motor, un volante, un pedal de acelerador
y un freno» quedó `disputed` entero por tratarse cada pieza como
contradictoria con la anterior. Este comando devuelve esos claims a
`accepted` (sin borrar nada); `--dry-run` solo informa.
"""

from django.core.management.base import BaseCommand

from worldpet import consolidation
from worldpet.models import KnowledgeClaim


def _claim_label(claim: KnowledgeClaim) -> str:
    subject = claim.subject_concept.canonical_key if claim.subject_concept_id else "?"
    if claim.object_concept_id and claim.object_concept is not None:
        target = claim.object_concept.canonical_key
    else:
        target = str(claim.object_value)
    return f"{subject} {claim.relation} -> {target}"


class Command(BaseCommand):
    help = (
        "Revierte a accepted los claims disputed en falso por ser de "
        "relaciones multivalor (has_part, can, uses…) con objetos distintos."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Informa de los claims reparables sin guardar cambios.",
        )

    def handle(self, *args, **options):
        dry_run = bool(options.get("dry_run"))
        claims = consolidation.repair_false_disputes(save=not dry_run)
        for claim in claims:
            action = "reparable" if dry_run else "reparado"
            self.stdout.write(f"{action}: {_claim_label(claim)} ({claim.pk})")
        verb = "reparables" if dry_run else "reparados"
        self.stdout.write(f"{verb}={len(claims)} dry_run={dry_run}")
