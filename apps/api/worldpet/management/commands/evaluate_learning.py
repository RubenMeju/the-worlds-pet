"""Evalúa el aprendizaje ES/EN sobre el banco (`canned` o `live` acotado)."""

import json

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection

from worldpet import services
from worldpet.ai import create_ai_provider
from worldpet.evaluation.learning_runner import run_learning_evaluation
from worldpet.evaluation.metrics import meets_learning_slo


class Command(BaseCommand):
    help = "Mide precisión/recall/cobertura del aprendizaje (canned por defecto)."

    def add_arguments(self, parser):
        parser.add_argument("--provider", choices=["canned", "live"], default="canned")
        parser.add_argument("--split", choices=["dev", "test"], default=None)
        parser.add_argument("--limit", type=int, default=None)
        parser.add_argument("--offset", type=int, default=0)
        parser.add_argument("--max-calls", type=int, default=30)
        parser.add_argument("--authorize-live", action="store_true")
        parser.add_argument("--allow-dev", action="store_true")
        parser.add_argument("--report", type=str, default="")

    def handle(self, *args, **options):
        db_name = (connection.settings_dict.get("NAME") or "").lower()
        if not options.get("allow_dev") and not any(
            marker in db_name for marker in ("test", "eval")
        ):
            raise CommandError("La evaluación exige BD aislada (nombre con test/eval).")
        services.initialize_pet()
        mode = options["provider"]
        live_provider = None
        if mode == "live":
            if not options.get("authorize_live"):
                raise CommandError("Modo live bloqueado: falta --authorize-live.")
            if getattr(settings, "AI_PROVIDER", "") != "opencode-go":
                raise CommandError("Modo live exige AI_PROVIDER=opencode-go.")
            live_provider = create_ai_provider()
            limit = options["limit"]
            if limit is None or limit > options["max_calls"]:
                options["limit"] = options["max_calls"]
        report = run_learning_evaluation(
            provider_mode=mode,
            split=options["split"],
            limit=options["limit"],
            offset=options["offset"],
            live_provider=live_provider,
        )
        # Las transacciones de evaluación se revierten (incluida su fila de
        # AiInvocation); el contador fiable es el del runner que envuelve al
        # proveedor. `before`/`scan` quedan solo como comprobación de BD.
        used = report.get("calls_used", 0) if mode == "live" else 0
        if mode == "live" and used > options["max_calls"]:
            raise CommandError(f"Se superó el máximo de llamadas ({used}>{options['max_calls']}).")
        report["slo"] = meets_learning_slo(report["metrics"])
        if options["report"]:
            with open(options["report"], "w", encoding="utf-8") as handle:
                json.dump(report, handle, ensure_ascii=False, indent=2)
        self.stdout.write(
            json.dumps(
                {
                    "mode": mode,
                    "calls_used": used,
                    "metrics": report["metrics"],
                    "slo": report["slo"],
                },
                ensure_ascii=False,
                indent=2,
            )
        )
