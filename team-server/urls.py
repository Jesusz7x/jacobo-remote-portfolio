from operations import payments, store
from operations.views import product_photo, low_inventory, comparison_result, movement, movement_api
from django.contrib import admin
from django.urls import path
admin.site.site_header = "Operaciones de empresa"
admin.site.site_title = "Panel de equipo"
admin.site.index_title = "Operaciones y administración"
urlpatterns = [path("stock/productos/<int:pk>/foto/", product_photo, name="product-photo"), path("api/stock/alerts/", low_inventory, name="stock-alerts"), path("comparaciones/<int:pk>/resultado/", comparison_result, name="comparison-result"), path("api/stock/movements/", movement_api), path("stock/movimiento/", movement, name="stock-movement"), path("",admin.site.urls)]

urlpatterns = [
    path("stock/administracion/", admin.site.admin_view(store.dashboard), name="store-dashboard"),
    path("tienda/pedido/<uuid:reference>/pagar/", payments.checkout, name="store-pay"),
    path("tienda/pedido/<uuid:reference>/verificar/", payments.finish, name="store-verify"),
    path("tienda/", store.catalog, name="store-home"),
    path("tienda/foto/<int:pk>/", store.photo, name="store-photo"),
    path("tienda/carrito/", store.cart, name="store-cart"),
    path("tienda/carrito/<int:pk>/", store.change_cart, name="store-update"),
    path("tienda/pedido/<uuid:reference>/", store.receipt, name="store-receipt"),
    path("tienda/pedido/<uuid:reference>/descarga/<int:pk>/", store.download, name="store-download"),
] + urlpatterns
