from django.contrib import admin
from django.urls import path
admin.site.site_header = "Operaciones de empresa"
admin.site.site_title = "Panel de equipo"
admin.site.index_title = "Operaciones y administración"
urlpatterns = [path("",admin.site.urls)]
