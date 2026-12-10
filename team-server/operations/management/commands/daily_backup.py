import logging
import os
import tempfile
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import boto3
from botocore.exceptions import ClientError
from django.core.management import BaseCommand, call_command

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = "Guarda una copia diaria en el bucket privado configurado y conserva siete días."

    def add_arguments(self, parser):
        parser.add_argument("--once", action="store_true")

    def handle(self, *args, once=False, **options):
        client = boto3.client("s3", endpoint_url=os.environ["BACKUP_ENDPOINT"],
                              region_name=os.environ["BACKUP_REGION"],
                              aws_access_key_id=os.environ["BACKUP_KEY"],
                              aws_secret_access_key=os.environ["BACKUP_SECRET"])
        bucket = os.environ["BACKUP_BUCKET"]
        while True:
            try:
                self.backup(client, bucket)
            except Exception:
                logger.exception("Falló la copia diaria del panel")
                if once:
                    raise
                time.sleep(600)
                continue
            if once:
                return
            time.sleep(3600)

    def backup(self, client, bucket):
        today = datetime.now(timezone.utc).date()
        prefix = "panel/daily/"
        key = f"{prefix}{today.isoformat()}.zip"
        try:
            client.head_object(Bucket=bucket, Key=key)
        except ClientError as error:
            if error.response["ResponseMetadata"]["HTTPStatusCode"] != 404:
                raise
            with tempfile.TemporaryDirectory() as folder:
                path = Path(folder) / "backup.zip"
                call_command("backup_team", path)
                client.upload_file(str(path), bucket, key)
                if client.head_object(Bucket=bucket, Key=key)["ContentLength"] != path.stat().st_size:
                    raise RuntimeError("Tamaño de copia inesperado")
            self.stdout.write(f"Copia diaria completada: {today}", ending="\n")
        for page in client.get_paginator("list_objects_v2").paginate(Bucket=bucket, Prefix=prefix):
            for item in page.get("Contents", []):
                name = item["Key"].removeprefix(prefix)
                try:
                    date = datetime.strptime(name, "%Y-%m-%d.zip").date()
                except ValueError:
                    continue
                if date <= today - timedelta(days=7):
                    client.delete_object(Bucket=bucket, Key=item["Key"])
