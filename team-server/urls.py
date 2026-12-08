from operations.views import low_inventory, comparison_result, movement, movement_api
from django.contrib import admin
from django.urls import path
admin.site.site_header = "Operaciones de empresa"
admin.site.site_title = "Panel de equipo"
admin.site.index_title = "Operaciones y administración"
urlpatterns = [path("api/stock/alerts/", low_inventory, name="stock-alerts"), path("comparaciones/<int:pk>/resultado/", comparison_result, name="comparison-result"), path("api/stock/movements/", movement_api), path("stock/movimiento/", movement, name="stock-movement"), path("",admin.site.urls)]
