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
