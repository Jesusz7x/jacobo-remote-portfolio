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
