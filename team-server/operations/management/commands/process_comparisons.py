import logging
from operations.notifications import notify_worker

from django.core.management.base import BaseCommand
from django.db import connection, transaction
from operations.comparison import compare
from operations.models import FileComparison

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = "Procesa las comparaciones pendientes de la empresa."

    def add_arguments(self, parser):
        parser.add_argument("--once", action="store_true")

    def handle(self, *args, **options):
        while True:
            with transaction.atomic():
                queue = FileComparison.objects.filter(status="pendiente").order_by("pk")
                job = queue.select_for_update(skip_locked=connection.features.has_select_for_update_skip_locked).first()
                if job:
                    try:
                        compare(job)
                        job.status = "completada"
                    except ValueError as exc:
                        job.status, job.error = "rechazada", str(exc)
                    except Exception:
                        logger.exception("Error al comparar archivos del expediente %s", job.pk)
                        job.status, job.error = "error", "Revisa los archivos y el registro del servidor."
                    job.save(update_fields=["status", "error", "result"])
            if options["once"]:
                return
            if job is None:
                notify_worker(wait=True)
