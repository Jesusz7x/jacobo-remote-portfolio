import tempfile
from io import BytesIO

from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from .models import Product, StoreOrder


class StoreTests(TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.media = override_settings(MEDIA_ROOT=folder.name)
        self.media.enable()
        self.addCleanup(self.media.disable)
        self.manager = get_user_model().objects.create_superuser("operator", password="testing")
        self.item = Product.objects.create(sku="CURSO", name="Curso", price=15, published=True,
                                           digital_file=ContentFile(b"curso", name="curso.txt"))

    def order(self):
        self.client.post(reverse("store-update", args=[self.item.pk]))
        page = self.client.get(reverse("store-cart"))
        self.assertContains(page, "Curso")
        return self.client.post(reverse("store-cart"), {
            "reference": page.context["reference"], "customer":"Cliente de prueba", "email":"buyer@example.org"})

    def test_payment_gates_download_and_preserves_price(self):
        response = self.order()
        order = StoreOrder.objects.get()
        self.assertRedirects(response, reverse("store-receipt", args=[order.reference]))
        url = reverse("store-download", args=[order.reference, order.lines.get().pk])
        self.assertEqual(self.client.get(url).status_code, 404)
        self.item.price = 40
        self.item.save()
        self.client.force_login(self.manager)
        self.client.post(reverse("admin:operations_storeorder_changelist"),
                         {"action":"confirm_payment", "_selected_action": str(order.pk)})
        order.refresh_from_db()
        self.assertEqual((order.total,order.reviewer),(15,self.manager))
        self.client.logout()
        self.assertEqual(b"".join(self.client.get(url).streaming_content), b"curso")

    def test_free_delivery(self):
        self.item.price = 0
        self.item.save()
        self.order()
        self.assertEqual(StoreOrder.objects.get().status, "pagado")

    def test_admin_upload_and_publication(self):
        self.client.force_login(self.manager)
        picture = BytesIO()
        Image.new("RGB", (16, 24)).save(picture, "PNG")
        result = self.client.post(reverse("admin:operations_product_add"), {
            "sku":" libro ", "name":"Libro", "price":"2.99", "currency":"USD", "active":"on",
            "published":"on", "photo":SimpleUploadedFile("libro.png", picture.getvalue(), "image/png"),
            "digital_file":SimpleUploadedFile("libro.txt", b"libro", "text/plain")})
        self.assertEqual(result.status_code, 302)
        product = Product.objects.get(sku="LIBRO")
        self.client.logout()
        self.assertContains(self.client.get(reverse("store-home")), "Libro")
        self.assertEqual(self.client.get(reverse("store-photo",args=[product.pk]))["Content-Type"], "image/webp")
        product.published=False
        product.save()
        self.assertNotContains(self.client.get(reverse("store-home")), "Libro")

    def test_paypal_capture_must_match_the_saved_order(self):
        from unittest.mock import patch
        from .payments import verified_capture
        self.order()
        order = StoreOrder.objects.get()
        order.payment_id = "PAYPAL-ORDER"
        order.save(update_fields=["payment_id"])
        capture = {"id":"CAPTURE-123", "status":"COMPLETED", "amount":{"currency_code":"USD","value":"14.00"}}
        provider = {"id":order.payment_id,"status":"COMPLETED","purchase_units":[
            {"reference_id":str(order.reference), "payments":{"captures":[capture]}}]}
        self.assertIsNone(verified_capture(provider, order))
        capture["amount"]["value"] = "15.00"
        capture["amount"]["currency_code"] = "EUR"
        self.assertIsNone(verified_capture(provider, order))
        capture["amount"]["currency_code"] = "USD"
        with patch("operations.payments.enabled", return_value=True), patch("operations.payments.bearer", return_value="Bearer test"), patch("operations.payments.api", return_value=provider):
            self.client.post(reverse("store-verify", args=[order.reference]))
        order.refresh_from_db()
        self.assertEqual((order.status, order.capture_id), ("pagado", "CAPTURE-123"))
