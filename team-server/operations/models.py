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
