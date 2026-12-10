import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from django.apps import apps
from django.conf import settings
from django.core.management import BaseCommand, CommandError, call_command
from django.db import transaction


class Command(BaseCommand):
    help = "Restaura la copia en una instalación nueva con almacenamiento local vacío."

    def add_arguments(self, parser):
        parser.add_argument("snapshot", type=Path)

    def handle(self, snapshot, **options):
        from django.contrib.auth.models import User, Group
        from django.contrib.admin.models import LogEntry
        from django.contrib.sessions.models import Session
        models = [User, Group, LogEntry, Session, *apps.get_app_config("operations").get_models()]
        if any(model.objects.exists() for model in models):
            raise CommandError("La restauración requiere una base recién migrada, antes de crear roles.")
        media = Path(settings.MEDIA_ROOT)
        if "s3" in settings.STORAGES["default"]["BACKEND"].lower() or (media.exists() and any(media.iterdir())):
            raise CommandError("Selecciona un directorio local vacío.")
        media.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=media.parent) as directory, ZipFile(snapshot) as archive:
            stage = Path(directory)
            files = stage / "files"
            files.mkdir()
            import shutil
            with archive.open("database.json") as source, (stage / "database.json").open("wb") as target:
                shutil.copyfileobj(source, target)
            for name, expected in json.loads(archive.read("files.json")).items():
                dest = (files / name).resolve()
                if not dest.is_relative_to(files) or dest == files:
                    raise CommandError("Ruta inválida.")
                dest.parent.mkdir(parents=True, exist_ok=True)
                digest = hashlib.sha256()
                with archive.open("files/" + name) as source, dest.open("xb") as target:
                    while chunk := source.read(1024 * 1024):
                        digest.update(chunk)
                        target.write(chunk)
                if digest.hexdigest() != expected:
                    raise CommandError("El archivo no coincide con la copia.")
            with transaction.atomic():
                call_command("loaddata", str(stage / "database.json"))
                files.replace(media)
        self.stdout.write("Copia restaurada.")
