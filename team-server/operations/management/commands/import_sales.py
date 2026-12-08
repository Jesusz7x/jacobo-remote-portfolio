from decimal import Decimal
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from operations.models import Sale


class Command(BaseCommand):
    help = "Importa ventas fechadas con una referencia de lote única."

    def add_arguments(self, parser):
        parser.add_argument("csv")
        parser.add_argument("--batch", required=True)

    @transaction.atomic
    def handle(self, csv, batch, **options):
        import polars as pl
        if not batch.strip() or len(batch) > 100:
            raise CommandError("Indica un lote de hasta 100 caracteres.")
        if Sale.objects.filter(batch=batch).exists():
            raise CommandError("El lote ya existe.")
        data = pl.read_csv(csv, infer_schema=False)
        required = ["fecha", "sucursal", "producto", "cantidad", "precio", "moneda"]
        if not data.height or not set(required).issubset(data.columns):
            raise CommandError("Faltan ventas o encabezados.")
        data = data.select(required).with_columns(pl.col("fecha").str.to_date("%Y-%m-%d"))
        buffer = []
        for line, row in enumerate(data.iter_rows(named=True), start=2):
            import re
            if (not all(row.values()) or not re.fullmatch(r"[A-Z]{3}", row["moneda"])
                    or not re.fullmatch(r"\d{1,14}(\.\d{1,2})?", row["precio"])
                    or not re.fullmatch(r"[0-9]{1,10}", row["cantidad"])
                    or not 0 < int(row["cantidad"]) <= 2147483647
                    or not row["sucursal"].strip() or not row["producto"].strip()
                    or len(row["sucursal"]) > 160 or len(row["producto"]) > 200):
                raise CommandError(f"Venta inválida en la fila {line}.")
            buffer.append(Sale(batch=batch, line=line, date=row["fecha"], branch=row["sucursal"].strip(),
                               product=row["producto"].strip(), units=int(row["cantidad"]),
                               price=Decimal(row["precio"]), currency=row["moneda"]))
            if len(buffer) == 1000:
                Sale.objects.bulk_create(buffer)
                buffer.clear()
        Sale.objects.bulk_create(buffer)
        self.stdout.write(f"{data.height} ventas importadas.")
