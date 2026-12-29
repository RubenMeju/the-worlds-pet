"""
Comando de evaluación del proveedor (Sprint 4).

Modo simulado (defecto): transporte falso, sin red, sin escribir memoria.
Modo real: exige `--authorize-real`, credenciales/modelos configurados,
BD aislada (nombre con `test` o `eval`) y lectura de allowance de Go antes
de la primera llamada. Nunca debe lanzarse por accidente: sin la marca
explícita, el comando se niega.
"""

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection

from worldpet.ai import create_ai_provider
from worldpet.evaluation.cases import EXTRACTION_CASES
from worldpet.evaluation.runner import (
    BudgetExceeded,
    CallBudget,
    EvaluationRunner,
    canned_provider,
    fetch_go_usage,
)


class Command(BaseCommand):
    help = "Evalúa el AIProvider (simulado por defecto; real solo autorizado)"

    def add_arguments(self, parser):
        parser.add_argument(
            "--mode", choices=["simulated", "real"], default="simulated"
        )
        parser.add_argument(
            "--authorize-real",
            action="store_true",
            help="Marca explícita del propietario para llamadas reales",
        )
        parser.add_argument("--max-calls", type=int, default=40)
        parser.add_argument(
            "--output-dir",
            type=str,
            default="",
            help="Si se indica, escribe report.json y report.md",
        )

    def handle(self, *args, **options):
        mode = options["mode"]
        budget = CallBudget(max_calls=options["max_calls"])

        if mode == "simulated":
            runner = EvaluationRunner(
                provider_name="simulated",
                model="simulated-muse-ember-1.1",
                budget=budget,
                record_calls=False,
                allow_memory_writes=False,
            )

            def provider_for_case(case):
                payload = case.simulated_payload or {}
                return canned_provider([payload])

            report = runner.run_all(provider_for_case, mode="simulated")
            self._finish(report, options)
            return

        # --- Modo real: todas las puertas antes de la primera llamada ---
        if not options.get("authorize_real"):
            raise CommandError(
                "Modo real bloqueado: falta --authorize-real (autorización expresa)."
            )
        if getattr(settings, "AI_PROVIDER", "") != "opencode-go":
            raise CommandError("Modo real exige AI_PROVIDER=opencode-go.")
        missing = [
            name
            for name, value in [
                ("OPENCODE_API_KEY", getattr(settings, "OPENCODE_API_KEY", "")),
                (
                    "OPENCODE_MODEL_EXTRACTION",
                    getattr(settings, "OPENCODE_MODEL_EXTRACTION", ""),
                ),
                (
                    "OPENCODE_MODEL_CONVERSATION",
                    getattr(settings, "OPENCODE_MODEL_CONVERSATION", ""),
                ),
            ]
            if not value
        ]
        if missing:
            raise CommandError(f"Faltan variables de entorno: {', '.join(missing)}.")
        db_name = (connection.settings_dict.get("NAME") or "").lower()
        if "test" not in db_name and "eval" not in db_name:
            raise CommandError(
                "Modo real exige una BD aislada (el nombre debe contener "
                "'test' o 'eval'); nunca la BD de desarrollo."
            )

        usage_before = None
        try:
            usage_before = fetch_go_usage(
                settings.OPENCODE_API_KEY, settings.OPENCODE_BASE_URL
            )
        except Exception as exc:
            raise CommandError(
                f"No se pudo leer el allowance de Go ({exc}); "
                "sin baseline no se ejecuta ninguna llamada."
            )

        provider = create_ai_provider()
        runner = EvaluationRunner(
            provider_name="opencode-go",
            model=settings.OPENCODE_MODEL_EXTRACTION,
            budget=budget,
            record_calls=True,
            allow_memory_writes=True,
        )
        try:
            report = runner.run_all(
                lambda case: provider,
                real_provider=provider,
                mode="real",
                usage_before=usage_before,
            )
            usage_after = fetch_go_usage(
                settings.OPENCODE_API_KEY, settings.OPENCODE_BASE_URL
            )
            report.usage_after = usage_after
            budget.check_allowance(usage_before, usage_after)
        except BudgetExceeded as exc:
            raise CommandError(str(exc))
        self._finish(report, options)

    def _finish(self, report, options):
        self.stdout.write(f"modo={report.mode} llamadas={report.calls_used}")
        self.stdout.write(f"conteo={report.counts()}")
        if report.usage_before is not None or report.usage_after is not None:
            self.stdout.write(
                f"allowance antes={report.usage_before} despues={report.usage_after}"
            )
        output_dir = options.get("output_dir") or ""
        if output_dir:
            json_path = report.write_json(f"{output_dir}/report.json")
            md_path = report.write_markdown(f"{output_dir}/report.md")
            self.stdout.write(f"informe: {json_path} · {md_path}")
