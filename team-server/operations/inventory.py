from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import F

from .models import InventoryBalance, InventoryMovement


@transaction.atomic
def post_movement(*, reference, sku, source, destination, units, author):
    source, destination = source.strip().upper(), destination.strip().upper()
    details = dict(sku=sku.strip().upper(), source=source, destination=destination,
                   units=units, author=author)
    if source == destination or units < 1 or not details["sku"] or not reference.strip():
        raise ValidationError("Revisa la referencia, el SKU, los almacenes y las unidades.")
    movement, created = InventoryMovement.objects.get_or_create(
        reference=reference.strip(), defaults=details
    )
    if not created:
        if any(getattr(movement, key) != value for key, value in details.items()):
            raise ValidationError("Esta referencia ya corresponde a otro movimiento.")
        return movement

    # Lock both warehouses in the same order for opposing transfers.
    balances = InventoryBalance.objects.filter(sku=details["sku"])
    for warehouse in sorted(filter(None, (source, destination))):
        balances.select_for_update().get_or_create(warehouse=warehouse, sku=details["sku"])
    if source:
        updated = balances.filter(warehouse=source, quantity__gte=units).update(
            quantity=F("quantity") - units
        )
        if not updated:
            raise ValidationError("Saldo insuficiente en el almacén de salida.")
    if destination:
        balances.filter(warehouse=destination).update(quantity=F("quantity") + units)
    return movement
