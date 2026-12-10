from io import BytesIO
from pathlib import Path

from django.core.files import File
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.db import transaction
from PIL import Image

from operations.models import Product


class Command(BaseCommand):
    help = "Publica los tres paquetes gratuitos que ya distribuye el portafolio."

    def add_arguments(self, parser):
        parser.add_argument("source", type=Path)

    @transaction.atomic
    def handle(self, source, **options):
        for sku, name, slug, description in [
            ("SW-STOCK", "StockPilot", "stockpilot", "Libro de inventario para registrar movimientos y consultar existencias sin conexión."),
            ("SW-SALES", "Sales Desk", "business-sales-dashboard", "Analiza ingresos por sucursal y producto a partir de tus archivos CSV."),
            ("SW-DATA", "Data Office", "python-office-tools", "Compara catálogos, revisa diferencias y exporta los resultados."),
        ]:
            product, created = Product.objects.get_or_create(sku=sku, defaults={
                "name":name, "description":description, "price":0, "currency":"USD", "category":"Software descargable"})
            if not created:
                continue
            filename = name.replace(" ", "-") + "-standalone.zip"
            with (source / "downloads" / filename).open("rb") as stream:
                product.digital_file.save(filename, File(stream), save=False)
            with Image.open(source / "assets/product-screens" / (slug + ".webp")) as image:
                output = BytesIO()
                image.save(output, "WEBP", quality=85)
                product.photo.save(slug + ".webp", ContentFile(output.getvalue()), save=False)
            product.published = True
            product.save()
