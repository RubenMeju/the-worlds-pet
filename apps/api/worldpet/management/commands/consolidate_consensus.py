"""Reevalúa el consenso social de todos los grupos activos (sin cron)."""

from django.core.management.base import BaseCommand

from worldpet import consensus


class Command(BaseCommand):
    help = "Promueve/revierte claims por reglas de consenso social (con guardas)."

    def add_arguments(self, parser):
        parser.add_argument("--dry-run", action="store_true", help="Calcula sin guardar.")

    def handle(self, *args, **options):
        if options.get("dry_run"):
            from worldpet.models import KnowledgeClaim

            changed = 0
            for claim in (
                KnowledgeClaim.objects.filter(
                    valid_to__isnull=True,
                    status__in=["accepted", "disputed"],
                    claim_type="fact",
                )
                .only("subject_concept_id", "relation", "claim_type", "qualifiers")
                .order_by("created_at")
            ):
                changed += 1
            self.stdout.write(f"grupos_evaluados≈{changed} dry_run=True (sin cambios)")
            return
        changed = consensus.consolidate_all()
        for claim in changed:
            self.stdout.write(f"cambio: {claim.pk} -> {claim.status}")
        self.stdout.write(f"cambios={len(changed)}")
