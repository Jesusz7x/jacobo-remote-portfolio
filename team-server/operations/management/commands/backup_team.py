"""Export the Django database and referenced immutable uploads as one private snapshot."""
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
from tempfile import NamedTemporaryFile
from zipfile import ZIP_DEFLATED, ZipFile

from django.core.files.storage import default_storage
from django.core.management import BaseCommand, CommandError, call_command
from django.db import connection, transaction

from operations.models import FileComparison, Product, StoreLine


class Command(BaseCommand):
    help = "Crea una copia privada para restaurar con la misma versión del panel."

    def add_arguments(self, parser):
        parser.add_argument("destination", type=Path)

    def handle(self, destination, **options):
        destination = destination.resolve()
        if destination.exists():
            raise CommandError("El archivo de destino ya existe.")
        with NamedTemporaryFile(dir=destination.parent) as temp:
            with ZipFile(temp, "w", ZIP_DEFLATED, allowZip64=True) as archive:
                with transaction.atomic():
                    if connection.vendor == "postgresql":
                        with connection.cursor() as cursor:
                            cursor.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
                    from io import TextIOWrapper
                    with archive.open("database.json", "w", force_zip64=True) as entry:
                        with TextIOWrapper(entry, encoding="utf-8") as stream:
                            call_command("dumpdata", natural_foreign=True, natural_primary=True,
                                         exclude=["contenttypes", "auth.permission", "sessions"], stdout=stream)
                    names = set(Product.objects.exclude(photo="").values_list("photo", flat=True))
                    names.update(Product.objects.exclude(digital_file="").values_list("digital_file", flat=True))
                    names.update(StoreLine.objects.exclude(digital_file="").values_list("digital_file", flat=True))
                    for row in FileComparison.objects.values_list("previous", "current", "result").iterator():
                        names.update(name for name in row if name)
                hashes = {}
                for name in sorted(names):
                    path = PurePosixPath(name)
                    if path.is_absolute() or ".." in path.parts:
                        raise CommandError("Ruta de archivo inválida.")
                    digest = hashlib.sha256()
                    with default_storage.open(name, "rb") as source:
                        with archive.open("files/" + name, "w", force_zip64=True) as target:
                            while chunk := source.read(1024 * 1024):
                                target.write(chunk)
                                digest.update(chunk)
                    hashes[name] = digest.hexdigest()
                archive.writestr("files.json", json.dumps(hashes, ensure_ascii=False))
            temp.flush()
            os.fsync(temp.fileno())
            os.link(temp.name, destination)
        self.stdout.write("Copia creada.")
