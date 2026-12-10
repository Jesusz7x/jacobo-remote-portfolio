from django import forms
from django.contrib.auth.decorators import permission_required
from django.core.exceptions import ValidationError
from django.shortcuts import render, redirect
from django.contrib import messages

from .inventory import post_movement


class MovementForm(forms.Form):
    reference = forms.CharField(label="Referencia única", max_length=100)
    sku = forms.CharField(label="SKU", max_length=100)
    source = forms.CharField(label="Almacén de salida", required=False, max_length=80)
    destination = forms.CharField(label="Almacén de llegada", required=False, max_length=80)
    units = forms.IntegerField(label="Unidades", min_value=1, max_value=2147483647)


@permission_required("operations.add_inventorymovement", raise_exception=True)
def movement(request):
    form = MovementForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        try:
            record = post_movement(author=request.user, **form.cleaned_data)
        except ValidationError as error:
            form.add_error(None, error)
        else:
            messages.success(request, f"Movimiento registrado: {record.reference}")
            return redirect("stock-movement")
    return render(request, "operations/movement.html", {"form": form})


@permission_required("operations.add_inventorymovement", raise_exception=True)
def movement_api(request):
    import json
    from django.http import JsonResponse, HttpResponseNotAllowed

    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])
    if request.content_type != "application/json":
        return JsonResponse({"error": "Envía JSON."}, status=415)
    try:
        payload = json.loads(request.body)
    except (ValueError, UnicodeDecodeError):
        payload = None
    if not isinstance(payload, dict):
        return JsonResponse({"error": "Documento JSON inválido."}, status=400)
    form = MovementForm(payload)
    if not form.is_valid():
        return JsonResponse({"errors": form.errors.get_json_data()}, status=400)
    try:
        record = post_movement(author=request.user, **form.cleaned_data)
    except ValidationError as error:
        return JsonResponse({"error": error.messages[0]}, status=409)
    return JsonResponse({"id": record.pk, "reference": record.reference})


@permission_required("operations.view_filecomparison", raise_exception=True)
def comparison_result(request, pk):
    from django.http import FileResponse, Http404
    from django.shortcuts import get_object_or_404
    from .models import FileComparison
    job = get_object_or_404(FileComparison, pk=pk, status="completada")
    if not job.approved_at and not request.user.has_perm("operations.approve_filecomparison"):
        from django.core.exceptions import PermissionDenied
        raise PermissionDenied
    if not job.result:
        raise Http404
    return FileResponse(job.result.open("rb"), as_attachment=True, filename=f"diferencias-{pk}.csv")


@permission_required("operations.view_inventorybalance", raise_exception=True)
def low_inventory(request):
    import json
    import os
    from urllib.error import URLError
    from urllib.request import urlopen
    from django.http import JsonResponse

    try:
        threshold = int(request.GET.get("threshold", "5"))
        if not 0 <= threshold <= 2147483647:
            raise ValueError()
    except ValueError:
        return JsonResponse({"error": "Indica un umbral entero válido."}, status=400)

    origin = os.getenv("TEAM_STOCK_REPORTS")
    if origin:
        try:
            with urlopen(f"{origin}/alerts?threshold={threshold}", timeout=5) as response:
                return JsonResponse(json.load(response))
        except (URLError, TimeoutError):
            return JsonResponse({"error": "Servicio de alertas temporalmente inaccesible."}, status=503)
    from .models import InventoryBalance
    balances = list(InventoryBalance.objects.filter(quantity__lte=threshold)
                    .order_by("quantity", "warehouse", "sku").values("warehouse", "sku", "quantity")[:501])
    return JsonResponse({"rows": balances[:500], "truncated": len(balances) > 500})


@permission_required("operations.view_product", raise_exception=True)
def product_photo(request, pk):
    from django.http import FileResponse, Http404
    from django.shortcuts import get_object_or_404
    from .models import Product
    product = get_object_or_404(Product, pk=pk)
    if not product.photo:
        raise Http404
    response = FileResponse(product.photo.open("rb"), content_type="image/webp")
    response["Cache-Control"] = "private, no-store"
    return response
