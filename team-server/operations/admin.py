from django.contrib import admin, messages
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.utils import timezone
from .models import StockOrder, Quote, DataReview

class WorkflowAdmin(admin.ModelAdmin):
    list_display = ("reference","status","author","created","reviewer","decided")
    list_filter = ("status","created")
    search_fields = ("reference","details")
    readonly_fields = ("status","author","reviewer","created","decided")
    actions = ("approve","reject")
    def has_delete_permission(self, request, obj=None):
        return False
    def has_change_permission(self, request, obj=None):
        return False
    def has_review_permission(self,request):
        return request.user.has_perm("operations.review_"+self.model._meta.model_name)
    def save_model(self,request,obj,form,change):
        obj.author = request.user
        super().save_model(request,obj,form,change)
    @transaction.atomic
    def decide(self,request,queryset,state):
        if not self.has_review_permission(request):
            raise PermissionDenied
        count = 0
        for record in queryset.filter(status="pendiente").exclude(author=request.user):
            changed = self.model.objects.filter(pk=record.pk,status="pendiente").update(status=state,reviewer=request.user,decided=timezone.now())
            if changed:
                self.log_change(request,record,"Decisión: "+state)
                count += 1
        self.message_user(request,f"Decisiones registradas: {count}",messages.INFO)
    @admin.action(permissions=["review"],description="Aprobar pendientes de otra persona")
    def approve(self,request,queryset):
        self.decide(request,queryset,"aprobada")
    @admin.action(permissions=["review"],description="Rechazar pendientes de otra persona")
    def reject(self,request,queryset):
        self.decide(request,queryset,"rechazada")

for model in (StockOrder,Quote,DataReview):
    admin.site.register(model,WorkflowAdmin)


from .models import InventoryBalance, InventoryMovement


class LedgerAdmin(admin.ModelAdmin):
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(InventoryBalance)
class BalanceAdmin(LedgerAdmin):
    list_display = ("warehouse", "sku", "quantity")
    list_filter = ("warehouse",)
    search_fields = ("sku",)


@admin.register(InventoryMovement)
class MovementAdmin(LedgerAdmin):
    list_display = ("reference", "sku", "source", "destination", "units", "author", "created")
    search_fields = ("sku", "reference")


from django.urls import reverse
from django.utils.html import format_html
from .models import FileComparison


@admin.register(FileComparison)
class ComparisonAdmin(LedgerAdmin):
    list_display = ("id", "created", "author", "status", "reviewer", "approved_at", "download_result")
    fields = ("previous", "current")
    actions = ("approve_export",)

    def has_approve_permission(self, request):
        return request.user.has_perm("operations.approve_filecomparison")

    @admin.action(permissions=["approve"], description="Autorizar exportación de expedientes revisados")
    def approve_export(self, request, queryset):
        count = queryset.filter(status="completada", reviewer__isnull=True).exclude(author=request.user).update(
            reviewer=request.user, approved_at=timezone.now())
        self.message_user(request, f"Exportaciones autorizadas: {count}")

    def has_add_permission(self, request):
        return request.user.has_perm("operations.add_filecomparison")

    def save_model(self, request, obj, form, change):
        obj.author = request.user
        super().save_model(request, obj, form, change)
        from .notifications import notify_worker
        transaction.on_commit(notify_worker)

    @admin.display(description="Resultado")
    def download_result(self, obj):
        if obj.status == "completada":
            return format_html('<a href="{}">Descargar diferencias</a>', reverse("comparison-result", args=[obj.pk]))
        return obj.error or "—"


from .models import Sale


@admin.register(Sale)
class SaleAdmin(LedgerAdmin):
    list_display = ("date", "branch", "product", "units", "price", "currency", "batch")
    list_filter = ("date", "branch", "currency")
    search_fields = ("product", "batch")

from . import catalog  # Register the StockPilot catalog.
