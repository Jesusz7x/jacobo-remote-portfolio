import uuid

from django import forms
from django.contrib import admin, messages
from django.contrib.auth.decorators import permission_required
from django.core.files.storage import default_storage
from django.db import transaction
from django.http import FileResponse, Http404, HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST

from .payments import enabled as paypal_enabled
from .models import Product, StoreLine, StoreOrder


class BuyerForm(forms.Form):
    customer = forms.CharField(label="Tu nombre", max_length=160)
    email = forms.EmailField(label="Correo de contacto")


def catalog(request):
    items = Product.objects.filter(active=True, published=True).exclude(digital_file="")
    query = request.GET.get("q", "").strip()[:180]
    if query:
        items = items.filter(name__icontains=query)
    from django.core.paginator import Paginator
    page = Paginator(items, 24).get_page(request.GET.get("page"))
    return render(request, "store/catalog.html", {"page": page, "query": query})


def photo(request, pk):
    item = get_object_or_404(Product, pk=pk, active=True, published=True)
    if not item.photo:
        raise Http404
    return FileResponse(item.photo.open("rb"), content_type="image/webp")


@require_POST
def change_cart(request, pk):
    cart = list(request.session.get("cart", []))
    if request.POST.get("action") == "remove":
        cart = [value for value in cart if value != pk]
    else:
        item = get_object_or_404(Product, pk=pk, active=True, published=True)
        if pk not in cart:
            if len(cart) >= 40 or Product.objects.filter(pk__in=cart, active=True, published=True).exclude(currency=item.currency).exists():
                messages.error(request, "Cada pedido admite hasta 40 productos y una sola moneda.")
            else:
                cart.append(pk)
    request.session["cart"] = cart
    request.session.pop("checkout_reference", None)
    return redirect("store-cart")


@never_cache
def cart(request):
    ids = request.session.get("cart", [])
    available = Product.objects.filter(pk__in=ids, published=True, active=True).exclude(digital_file="")
    form = BuyerForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        token = request.session.get("checkout_reference")
        if not token or request.POST.get("reference") != token:
            return HttpResponseBadRequest("Actualiza el carrito antes de confirmar.")
        with transaction.atomic():
            items = list(available.select_for_update().order_by("pk"))
            prices = [[item.pk, str(item.price), item.currency] for item in items]
            if not items or len(items) != len(ids) or prices != request.session.get("checkout_prices") or len({p.currency for p in items}) != 1:
                messages.error(request, "El catálogo ha cambiado. Revisa de nuevo los artículos y el total.")
                return redirect("store-cart")
            order, created = StoreOrder.objects.get_or_create(reference=token, defaults={
                **form.cleaned_data, "currency": items[0].currency, "total": sum(i.price for i in items)})
            if created and order.total == 0:
                order.status = "pagado"
                order.decided = timezone.now()
                order.save(update_fields=["status", "decided"])
            if created:
                StoreLine.objects.bulk_create([StoreLine(order=order, sku=i.sku, name=i.name, price=i.price,
                                                          digital_file=i.digital_file.name) for i in items])
        request.session["cart"] = []
        request.session.pop("checkout_reference", None)
        return redirect("store-receipt", reference=order.reference)
    items = list(available.order_by("pk"))
    request.session["cart"] = [item.pk for item in items]
    request.session.setdefault("checkout_reference", str(uuid.uuid4()))
    request.session["checkout_prices"] = [[item.pk, str(item.price), item.currency] for item in items]
    return render(request, "store/cart.html", {"items": items, "form": form, "total": sum(i.price for i in items),
                                               "reference": request.session["checkout_reference"]})


@never_cache
def receipt(request, reference):
    order = get_object_or_404(StoreOrder, reference=reference)
    response = render(request, "store/receipt.html", {"order": order, "paypal": paypal_enabled()})
    response["Referrer-Policy"] = "no-referrer"
    response["X-Robots-Tag"] = "noindex, nofollow"
    return response


@never_cache
def download(request, reference, pk):
    line = get_object_or_404(StoreLine, order__reference=reference, order__status="pagado", pk=pk)
    return FileResponse(default_storage.open(line.digital_file, "rb"), as_attachment=True,
                        filename=line.download_name, content_type="application/octet-stream")


class LineInline(admin.TabularInline):
    model = StoreLine
    fields = readonly_fields = ("sku", "name", "price")
    extra = 0
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(StoreOrder)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("reference", "created", "customer", "total", "currency", "status")
    list_filter = ("status", "currency", "created")
    search_fields = ("reference", "customer", "email")
    readonly_fields = ("reference", "customer", "email", "currency", "total", "status", "created", "reviewer", "decided", "payment_id", "capture_id")
    inlines = [LineInline]
    actions = ["confirm_payment", "cancel_order"]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def has_settle_permission(self, request):
        return request.user.has_perm("operations.settle_storeorder")

    def change_status(self, request, queryset, status):
        count = queryset.filter(status="pendiente", payment_id="").update(status=status, reviewer=request.user, decided=timezone.now())
        self.message_user(request, f"Pedidos actualizados: {count}")

    @admin.action(permissions=["settle"], description="Confirmar pago recibido y habilitar descargas")
    def confirm_payment(self, request, queryset):
        self.change_status(request, queryset, "pagado")

    @admin.action(permissions=["settle"], description="Cancelar pedidos pendientes")
    def cancel_order(self, request, queryset):
        self.change_status(request, queryset, "cancelado")


@permission_required("operations.view_storeorder", raise_exception=True)
def dashboard(request):
    from django.db.models import Count, Sum
    from django.utils.timezone import localdate
    from datetime import timedelta

    since = localdate() - timedelta(days=29)
    payments = StoreOrder.objects.filter(status="pagado", decided__date__gte=since)
    summary = payments.values("currency").annotate(amount=Sum("total"), orders=Count("pk")).order_by("currency")
    return render(request, "store/dashboard.html", {
        "revenue":summary, "since":since,
        "pending":StoreOrder.objects.filter(status="pendiente").count(),
        "recent":StoreOrder.objects.all()[:12],
        "listed":Product.objects.filter(active=True, published=True).count(),
    })
