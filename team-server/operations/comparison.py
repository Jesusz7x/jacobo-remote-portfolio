import csv
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory

import duckdb
from django.core.files import File


def compare(job):
    with TemporaryDirectory() as folder, duckdb.connect() as db:
        db.execute("SET threads=2")
        headers = []
        for table, field in [("anterior", job.previous), ("actual", job.current)]:
            path = Path(folder) / (table + ".csv")
            with field.open("rb") as source, path.open("wb") as target:
                shutil.copyfileobj(source, target)
            with path.open(encoding="utf-8-sig", newline="") as stream:
                columns = next(csv.reader(stream), [])
            if len(columns) < 2 or len(set(c.casefold() for c in columns)) != len(columns) or not all(columns):
                raise ValueError("Se requieren una clave y columnas con nombres únicos.")
            headers.append(columns)
            db.read_csv(str(path), header=True, all_varchar=True, delimiter=",").create(table)
        if headers[0] != headers[1]:
            raise ValueError("Los encabezados deben coincidir en nombre y orden.")
        identifiers = ['"' + c.replace('"', '""') + '"' for c in headers[0]]
        key = identifiers[0]
        for table in ("anterior", "actual"):
            if db.execute(f"SELECT count(*) != count(DISTINCT {key}) OR count(*) FILTER (WHERE trim({key})='') > 0 FROM {table}").fetchone()[0]:
                raise ValueError("Cada archivo requiere claves únicas y completas.")
        result = Path(folder) / "diferencias.csv"
        with result.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(["clave", "cambio", "campo", "anterior", "actual"])
            query = db.execute(f"SELECT a.*, b.* FROM anterior a FULL JOIN actual b ON a.{key}=b.{key}")
            n = len(identifiers)
            while rows := query.fetchmany(1024):
                for row in rows:
                    old, new = row[:n], row[n:]
                    kind = "alta" if old[0] is None else "baja" if new[0] is None else "modificación"
                    for name, before, after in zip(headers[0][1:], old[1:], new[1:]):
                        if before != after or kind != "modificación":
                            values = [old[0] or new[0], kind, name, before, after]
                            writer.writerow("'" + v if isinstance(v, str) and v.startswith(("=", "+", "-", "@", "\t", "\r")) else v for v in values)
        with result.open("rb") as stream:
            job.result.save(f"comparacion-{job.pk}.csv", File(stream), save=False)
