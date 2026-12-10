from io import BytesIO
from uuid import uuid4

from django import forms
from django.contrib import admin
from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.db.models import OuterRef, Subquery, Sum
from django.urls import reverse
from django.utils.html import format_html
from PIL import Image, ImageOps

from .models import InventoryBalance, Product


class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = "__all__"
        widgets = {"digital_file": forms.FileInput(), "photo": forms.FileInput(attrs={"accept": "image/jpeg,image/png,image/webp"})}
        help_texts = {"photo": "JPG, PNG o WebP de hasta 5 MB. Puedes sustituir la imagen al editar.",
                      "sku": "Usa el mismo código que en el libro de inventario."}

    def clean(self):
        data = super().clean()
        if data.get("published") and not data.get("digital_file"):
            self.add_error("digital_file", "Adjunta el archivo que se entregará al confirmar el pago.")
        file = self.files.get("digital_file")
        if file and file.size > 25 * 1024 * 1024:
            self.add_error("digital_file", "El máximo por descarga digital es de 25 MB.")
        return data

    def clean_sku(self):
        value = self.cleaned_data["sku"].strip().upper()
        if len(value) > 100:
            raise ValidationError("El SKU admite hasta 100 caracteres.")
        return value

    def clean_photo(self):
        uploaded = self.files.get(self.add_prefix("photo"))
        if uploaded is None:
            return self.cleaned_data.get("photo")
        if uploaded.size > 5 * 1024 * 1024:
            raise ValidationError("La foto supera los 5 MB.")
        try:
            uploaded.seek(0)
            with Image.open(uploaded) as source:
                if source.format not in {"JPEG", "PNG", "WEBP"} or source.width * source.height > 16_000_000:
                    raise ValidationError("Usa JPG, PNG o WebP con un máximo de 16 megapíxeles.")
                image = ImageOps.exif_transpose(source).convert("RGBA")
                image.thumbnail((1200, 1200))
                image.info.clear()
                output = BytesIO()
                image.save(output, format="WEBP", quality=82)
        except (OSError, Image.DecompressionBombError) as error:
            raise ValidationError("No se pudo leer la imagen.") from error
        return ContentFile(output.getvalue(), name=uuid4().hex + ".webp")


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    form = ProductForm
    list_display = ("name", "preview", "sku", "category", "price", "currency", "stock", "published", "active")
    list_filter = ("published", "active", "category", "currency")
    search_fields = ("sku", "name", "category")
    fields = ("sku", "name", "category", "description", ("price", "currency"), "active", "preview", "photo", "digital_file", "published")
    readonly_fields = ("preview",)

    def get_readonly_fields(self, request, obj=None):
        return ("preview", "sku") if obj else ("preview",)

    def get_queryset(self, request):
        totals = InventoryBalance.objects.filter(sku=OuterRef("sku")).values("sku").annotate(
            total=Sum("quantity")).values("total")
        return super().get_queryset(request).annotate(on_hand=Subquery(totals))

    @admin.display(description="Existencias")
    def stock(self, obj):
        return obj.on_hand or 0

    @admin.display(description="Foto")
    def preview(self, obj):
        if obj and obj.photo:
            return format_html('<img src="{}" alt="{}" width="64" height="64" loading="lazy" style="object-fit:contain">',
                               reverse("product-photo", args=[obj.pk]), obj.name)
        return "—"

    def has_delete_permission(self, request, obj=None):
        return False
