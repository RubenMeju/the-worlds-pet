from django.core.management.base import BaseCommand

from worldpet import services


class Command(BaseCommand):
    help = (
        "Inicializa la mascota singleton provisional si no existe "
        "(transaccional e idempotente; no sobrescribe datos existentes)."
    )

    def handle(self, *args, **options):
        _pet, pet_created, personality_created = services.initialize_pet()
        if pet_created:
            self.stdout.write(
                self.style.SUCCESS(
                    "Semilla creada: mascota provisional con personalidad a 50 "
                    "en los seis rasgos."
                )
            )
        elif personality_created:
            self.stdout.write(
                "La mascota ya existía; se ha creado solo la personalidad que faltaba."
            )
        else:
            self.stdout.write("La semilla ya existe; no se ha modificado ningún dato.")
