import os
os.environ.setdefault("DJANGO_SETTINGS_MODULE","settings")
import django
django.setup()
from django.contrib.auth.models import Group, Permission
from operations.models import StockOrder, Quote, DataReview
for product, model in [("StockPilot",StockOrder),("Sales Desk",Quote),("Data Office",DataReview)]:
    for role, verbs in [("Consulta",["view"]),("Operación",["view","add"]),("Supervisión",["view","review"])]:
        group,_ = Group.objects.get_or_create(name=f"{product} · {role}")
        group.permissions.set(Permission.objects.filter(content_type__app_label="operations",codename__in=[v+"_"+model._meta.model_name for v in verbs]))
        if product == "StockPilot":
            codes = ["view_inventorybalance", "view_inventorymovement"]
            if role == "Operación":
                codes.append("add_inventorymovement")
            group.permissions.add(*Permission.objects.filter(content_type__app_label="operations", codename__in=codes))
        if product == "Data Office":
            codes = ["view_filecomparison"]
            if role == "Supervisión":
                codes.append("approve_filecomparison")
            if role == "Operación":
                codes.append("add_filecomparison")
            group.permissions.add(*Permission.objects.filter(content_type__app_label="operations", codename__in=codes))
        if product == "Sales Desk":
            group.permissions.add(Permission.objects.get(content_type__app_label="operations", codename="view_sale"))
