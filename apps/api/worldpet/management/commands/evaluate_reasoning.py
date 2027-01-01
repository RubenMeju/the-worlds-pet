"""Evalúa el razonamiento/comprensión ES/EN (fallback determinista o live)."""

import json

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection

from worldpet import services
from worldpet.ai import create_ai_provider
from worldpet.evaluation.reasoning_runner import run_reasoning_evaluation


class Command(BaseCommand):
    help = "Mide el banco de razonamiento (fallback determinista por defecto)."

    def add_arguments(self, parser):
        parser.add_argument("--provider", choices=["canned", "live"], default="canned")
        parser.add_argument("--split", choices=["dev", "test"], default=None)
        parser.add_argument("--limit", type=int, default=None)
        parser.add_argument("--offset", type=int, default=0)
        parser.add_argument("--max-calls", type=int, default=20)
        parser.add_argument("--authorize-live", action="store_true")
        parser.add_argument("--allow-dev", action="store_true")
        parser.add_argument("--report", type=str, default="")

    def handle(self, *args, **options):
        db_name = (connection.settings_dict.get("NAME") or "").lower()
        if not options.get("allow_dev") and not any(
            marker in db_name for marker in ("test", "eval")
        ):
            raise CommandError(
                "El banco de razonamiento exige BD aislada (nombre con test/eval); "
                "usa --allow-dev solo si sabes que los datos existentes contaminan."
            )
        services.initialize_pet()
        mode = options["provider"]
        provider = None
        if mode == "live":
            if not options.get("authorize_live"):
                raise CommandError("Modo live bloqueado: falta --authorize-live.")
            if getattr(settings, "AI_PROVIDER", "") != "opencode-go":
                raise CommandError("Modo live exige AI_PROVIDER=opencode-go.")
            provider = create_ai_provider()
            if options["limit"] is None or options["limit"] > options["max_calls"]:
                options["limit"] = options["max_calls"]
        report = run_reasoning_evaluation(
            split=options["split"],
            limit=options["limit"],
            offset=options["offset"],
            provider=provider,
        )
        used = report.get("calls_used", 0) if mode == "live" else 0
        report["calls_used"] = used
        if mode == "live" and used > options["max_calls"]:
            raise CommandError(f"Se superó el máximo de llamadas ({used}>{options['max_calls']}).")
        if options["report"]:
            with open(options["report"], "w", encoding="utf-8") as handle:
                json.dump(report, handle, ensure_ascii=False, indent=2)
        failed = [case["id"] for case in report["cases"] if not case["passed"]]
        self.stdout.write(
            json.dumps(
                {
                    "mode": mode,
                    "calls_used": used,
                    "metrics": report["metrics"],
                    "failed": failed[:20],
                },
                ensure_ascii=False,
                indent=2,
            )
        )
