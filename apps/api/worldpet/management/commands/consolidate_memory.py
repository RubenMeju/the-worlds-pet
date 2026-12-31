"""Recalcula confianza/estado de claims existentes (consolidación perezosa)."""

from django.core.management.base import BaseCommand

from worldpet import consolidation
from worldpet.models import KnowledgeClaim


class Command(BaseCommand):
    help = "Reconsolida la confianza y el estado epistémico de los claims existentes."

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Calcula sin guardar cambios.",
        )

    def handle(self, *args, **options):
        dry_run = bool(options.get("dry_run"))
        reviewed = 0
        changed = 0
        bursts = 0
        for claim in KnowledgeClaim.objects.all().order_by("created_at"):
            reviewed += 1
            before = (claim.confidence, claim.epistemic_status)
            standing = consolidation.recompute_claim_standing(claim, save=not dry_run)
            if standing.suspicious_burst:
                bursts += 1
            after = (standing.confidence, standing.epistemic_status)
            if after != before:
                changed += 1
        self.stdout.write(
            f"claims={reviewed} cambios={changed} rafagas={bursts} dry_run={dry_run}"
        )
