"""Optional PayPal Checkout. Credentials and capture verification stay on the server."""
import base64
import json
import os
from decimal import Decimal, InvalidOperation
from urllib.error import URLError
from urllib.parse import urlencode, urlparse
from urllib.request import Request, urlopen

from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST

from .models import StoreOrder


def enabled():
    return bool(os.getenv("PAYPAL_CLIENT_ID") and os.getenv("PAYPAL_CLIENT_SECRET")
                and os.getenv("PAYPAL_MODE") in {"sandbox", "live"})


def api(path, body=None, *, auth, request_id=None, form=False):
    host = "api-m.paypal.com" if os.environ["PAYPAL_MODE"] == "live" else "api-m.sandbox.paypal.com"
    headers = {"Authorization":auth, "Accept":"application/json"}
    payload = None
    if body is not None:
        headers["Content-Type"] = "application/x-www-form-urlencoded" if form else "application/json"
        payload = (urlencode(body) if form else json.dumps(body)).encode()
    if request_id:
        headers["PayPal-Request-Id"] = request_id
    with urlopen(Request("https://" + host + path, data=payload, headers=headers), timeout=12) as result:
        return json.load(result)


def bearer():
    secret = os.environ["PAYPAL_CLIENT_ID"] + ":" + os.environ["PAYPAL_CLIENT_SECRET"]
    auth = "Basic " + base64.b64encode(secret.encode()).decode()
    return "Bearer " + api("/v1/oauth2/token", {"grant_type":"client_credentials"}, auth=auth, form=True)["access_token"]


@require_POST
def checkout(request, reference):
    order = get_object_or_404(StoreOrder, reference=reference)
    if not enabled() or order.status != "pendiente":
        return redirect("store-receipt", reference=reference)
    receipt_url = request.build_absolute_uri(reverse("store-receipt", args=[reference]))
    body = {
        "intent":"CAPTURE",
        "purchase_units":[{"reference_id":str(reference), "amount":{"currency_code":order.currency, "value":str(order.total)}}],
        "payment_source":{"paypal":{"experience_context":{
            "return_url":receipt_url, "cancel_url":receipt_url, "shipping_preference":"NO_SHIPPING",
            "user_action":"PAY_NOW"}}},
    }
    try:
        auth = bearer()
        if order.payment_id:
            response = api("/v2/checkout/orders/" + order.payment_id, auth=auth)
        else:
            response = api("/v2/checkout/orders", body, auth=auth, request_id=str(reference))
            StoreOrder.objects.filter(pk=order.pk, status="pendiente", payment_id="").update(payment_id=response["id"])
            order.refresh_from_db(fields=["status", "payment_id"])
            if order.status != "pendiente" or order.payment_id != response["id"]:
                return redirect("store-receipt", reference=reference)
        if response.get("status") in {"APPROVED", "COMPLETED"}:
            return redirect("store-receipt", reference=reference)
        for link in response.get("links", []):
            target = urlparse(link["href"])
            if link["rel"] in {"payer-action","approve"} and target.scheme == "https" and target.hostname in {"www.paypal.com","www.sandbox.paypal.com"}:
                return redirect(link["href"])
    except (KeyError, ValueError, OSError, URLError):
        pass
    messages.error(request, "PayPal no pudo abrir este pago. El pedido sigue disponible.")
    return redirect("store-receipt", reference=reference)


def verified_capture(data, order):
    if data.get("id") != order.payment_id or data.get("status") != "COMPLETED":
        return None
    units = data.get("purchase_units", [])
    if len(units) != 1 or units[0].get("reference_id") != str(order.reference):
        return None
    captures = units[0].get("payments", {}).get("captures", [])
    if len(captures) != 1:
        return None
    capture = captures[0]
    amount = capture.get("amount", {})
    if (capture.get("status") == "COMPLETED" and amount.get("currency_code") == order.currency
            and Decimal(amount["value"]) == order.total):
        return capture.get("id")
    return None


@never_cache
@require_POST
def finish(request, reference):
    order = get_object_or_404(StoreOrder, reference=reference)
    if not enabled() or not order.payment_id or order.status != "pendiente":
        return redirect("store-receipt", reference=reference)
    try:
        auth = bearer()
        path = "/v2/checkout/orders/" + order.payment_id
        data = api(path, auth=auth)
        if data.get("status") == "APPROVED":
            api(path + "/capture", {}, auth=auth, request_id="cap-" + order.reference.hex)
            data = api(path, auth=auth)
        captured = verified_capture(data, order)
        if captured:
            StoreOrder.objects.filter(pk=order.pk,status="pendiente",payment_id=order.payment_id).update(
                status="pagado", decided=timezone.now(), capture_id=captured)
        else:
            messages.info(request, "Todavía no hay un pago completado en PayPal.")
    except (KeyError, ValueError, InvalidOperation, OSError, URLError):
        messages.error(request, "No se pudo verificar el pago. Puedes volver a comprobarlo desde este pedido.")
    return redirect("store-receipt", reference=reference)
