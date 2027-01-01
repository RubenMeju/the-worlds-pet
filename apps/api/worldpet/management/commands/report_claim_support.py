"""Informe de solo lectura del apoyo social por claim/grupo."""

from django.core.management.base import BaseCommand

from worldpet import consensus
from worldpet.models import KnowledgeClaim


class Command(BaseCommand):
    help = "Muestra apoyo (usuarios limpios, cuota, días) por grupo de claims activos."

    def handle(self, *args, **options):
        claims = list(
            KnowledgeClaim.objects.filter(
                valid_to__isnull=True, status__in=["accepted", "disputed"], claim_type="fact"
            )
            .select_related("subject_concept", "object_concept")
            .order_by("created_at")
        )
        support = consensus.support_for_claims(claims)
        # Agrupar por sujeto+relación+tipo+marco para mostrar competencia.
        groups: dict[tuple, list[KnowledgeClaim]] = {}
        for claim in claims:
            key = (
                claim.subject_concept.canonical_key,
                claim.relation,
                claim.claim_type,
                claim.qualifiers or {},
            )
            groups.setdefault(key, []).append(claim)
        shown = 0
        for (subject, relation, _ctype, _q), group in groups.items():
            if len(group) < 2:
                continue
            shown += 1
            self.stdout.write(f"grupo: {subject} {relation}")
            for claim in group:
                stats = support[claim.id]
                self.stdout.write(
                    f"  {claim.id} status={claim.status} users={stats.clean_users}"
                    f" weighted={stats.weighted_clean_users:.2f}"
                    f" (raw={stats.users}, cluster={stats.cluster_users})"
                    f" share={stats.share:.2f} days={stats.distinct_days}"
                    f" span={stats.span_days:.0f} value={claim.object_concept_id or claim.object_value}"
                )
        self.stdout.write(f"grupos_con_disputa={shown}")
