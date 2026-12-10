from decimal import Decimal
from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models

class Request(models.Model):
    reference = models.CharField("referencia",max_length=100,unique=True)
    details = models.TextField("detalle")
    author = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,related_name="+",verbose_name="solicitante")
    status = models.CharField("estado",max_length=12,default="pendiente",choices=[("pendiente","Pendiente"),("aprobada","Aprobada"),("rechazada","Rechazada")])
    reviewer = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,null=True,related_name="+",verbose_name="responsable de decisión")
    decided = models.DateTimeField("fecha de decisión",null=True)
    created = models.DateTimeField("creación",auto_now_add=True)
    class Meta:
        abstract = True
    def __str__(self):
        return self.reference

class StockOrder(Request):
    sku = models.CharField("SKU",max_length=100)
    units = models.PositiveIntegerField("unidades solicitadas",validators=[MinValueValidator(1)])
    class Meta:
        verbose_name = "StockPilot · solicitud de reposición"
        verbose_name_plural = "StockPilot · reposiciones"
        permissions = [("review_stockorder","Decidir reposiciones")]

class Quote(Request):
    client = models.CharField("cliente",max_length=160)
    amount = models.DecimalField("importe",max_digits=16,decimal_places=2,validators=[MinValueValidator(Decimal("0.01"))])
    currency = models.CharField("moneda",max_length=3,choices=[("USD","USD"),("EUR","EUR")])
    class Meta:
        verbose_name = "Sales Desk · presupuesto"
        verbose_name_plural = "Sales Desk · presupuestos"
        permissions = [("review_quote","Decidir presupuestos")]

class DataReview(Request):
    dataset = models.CharField("conjunto de datos",max_length=200)
    findings = models.TextField("hallazgos y controles")
    class Meta:
        verbose_name = "Data Office · revisión de calidad"
        verbose_name_plural = "Data Office · revisiones de calidad"
        permissions = [("review_datareview","Decidir revisiones de calidad")]


class InventoryBalance(models.Model):
    warehouse = models.CharField("almacén", max_length=80)
    sku = models.CharField("SKU", max_length=100)
    quantity = models.PositiveBigIntegerField("existencias", default=0)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["warehouse", "sku"], name="unique_warehouse_sku")
        ]
        verbose_name_plural = "StockPilot · existencias"


class InventoryMovement(models.Model):
    reference = models.CharField("referencia única", max_length=100, unique=True)
    sku = models.CharField("SKU", max_length=100)
    source = models.CharField("almacén de salida", max_length=80, blank=True)
    destination = models.CharField("almacén de llegada", max_length=80, blank=True)
    units = models.PositiveIntegerField("unidades", validators=[MinValueValidator(1)])
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = "StockPilot · movimientos"


class FileComparison(models.Model):
    previous = models.FileField("catálogo anterior", upload_to="comparaciones/%Y/%m/")
    current = models.FileField("catálogo actual", upload_to="comparaciones/%Y/%m/")
    result = models.FileField("resultado", upload_to="resultados/%Y/%m/", blank=True)
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created = models.DateTimeField(auto_now_add=True)
    status = models.CharField("estado", max_length=16, default="pendiente")
    error = models.TextField("detalle", blank=True)

    reviewer = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.PROTECT, related_name="+")
    approved_at = models.DateTimeField(null=True)

    class Meta:
        permissions = [("approve_filecomparison", "Autorizar exportación de diferencias")]
        verbose_name_plural = "Data Office · comparaciones de archivos"


class Sale(models.Model):
    batch = models.CharField("lote", max_length=100)
    line = models.PositiveIntegerField("fila")
    date = models.DateField("fecha")
    branch = models.CharField("sucursal", max_length=160)
    product = models.CharField("producto", max_length=200)
    units = models.PositiveIntegerField("cantidad")
    price = models.DecimalField("precio", max_digits=16, decimal_places=2)
    currency = models.CharField("moneda", max_length=3)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["batch", "line"], name="unique_sale_line")]
        verbose_name_plural = "Sales Desk · ventas importadas"


class Product(models.Model):
    sku = models.CharField("SKU", max_length=100, unique=True)
    name = models.CharField("nombre", max_length=180)
    category = models.CharField("categoría", max_length=100, blank=True)
    description = models.TextField("descripción", blank=True)
    price = models.DecimalField("precio de venta", max_digits=14, decimal_places=2,
                                validators=[MinValueValidator(Decimal("0"))])
    currency = models.CharField("moneda", max_length=3, default="USD",
                                choices=[(v, v) for v in ("USD", "EUR", "MXN", "GTQ", "HNL", "CRC", "COP")])
    photo = models.ImageField("foto", upload_to="productos/%Y/%m/", blank=True)
    digital_file = models.FileField("archivo para el comprador", upload_to="entregas/%Y/%m/", blank=True)
    published = models.BooleanField("publicado en la tienda", default=False)
    active = models.BooleanField("activo", default=True)
    updated = models.DateTimeField("última actualización", auto_now=True)

    class Meta:
        ordering = ["name", "sku"]
        verbose_name = "producto"
        verbose_name_plural = "StockPilot · catálogo de productos"

    def __str__(self):
        return f"{self.sku} · {self.name}"


class StoreOrder(models.Model):
    import uuid
    reference = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    payment_id = models.CharField("pedido PayPal", max_length=80, blank=True)
    capture_id = models.CharField("transacción PayPal", max_length=80, blank=True)
    customer = models.CharField("cliente", max_length=160)
    email = models.EmailField("correo del cliente")
    currency = models.CharField("moneda", max_length=3)
    total = models.DecimalField("total", max_digits=18, decimal_places=2)
    status = models.CharField("estado", max_length=12, default="pendiente",
                              choices=[("pendiente", "Pendiente de pago"), ("pagado", "Pagado"), ("cancelado", "Cancelado")])
    created = models.DateTimeField("fecha", auto_now_add=True)
    reviewer = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.PROTECT)
    decided = models.DateTimeField(null=True)

    class Meta:
        ordering = ["-created"]
        verbose_name_plural = "StockPilot · pedidos de tienda"
        permissions = [("settle_storeorder", "Confirmar pago o cancelar pedidos")]

    def __str__(self):
        return str(self.reference)


class StoreLine(models.Model):
    order = models.ForeignKey(StoreOrder, on_delete=models.CASCADE, related_name="lines")
    sku = models.CharField(max_length=100)
    name = models.CharField("producto", max_length=180)
    price = models.DecimalField("precio", max_digits=14, decimal_places=2)
    digital_file = models.CharField(max_length=500, blank=True)

    @property
    def download_name(self):
        from pathlib import PurePosixPath
        return PurePosixPath(self.digital_file).name
