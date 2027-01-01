"""Refresca las instantáneas de apoyo social (solo lectura sobre claims)."""

from django.core.management.base import BaseCommand

from worldpet import consensus


class Command(BaseCommand):
    help = "Recalcula claim_support_snapshots para todos los grupos activos."

    def handle(self, *args, **options):
        updated = consensus.refresh_support_snapshots()
        self.stdout.write(f"snapshots_actualizados={updated}")
