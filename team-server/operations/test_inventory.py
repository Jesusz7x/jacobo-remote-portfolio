from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest import skipUnless

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import connection, connections
from django.test import TransactionTestCase

from .inventory import post_movement
from .models import InventoryBalance, InventoryMovement


class InventoryTests(TransactionTestCase):
    def setUp(self):
        self.actor = get_user_model().objects.create_user("operador")
        self.entry = dict(reference="entrada", sku="cafe", source="", destination="central",
                          units=2, author=self.actor)
        post_movement(**self.entry)

    def test_transfer_retry_and_rejection(self):
        transfer = dict(self.entry, reference="traslado", source="central", destination="norte")
        first = post_movement(**transfer)
        self.assertEqual(post_movement(**transfer), first)
        with self.assertRaises(ValidationError):
            post_movement(**dict(transfer, units=1))
        with self.assertRaises(ValidationError):
            post_movement(**dict(transfer, reference="otro"))
        self.assertEqual(dict(InventoryBalance.objects.values_list("warehouse", "quantity")),
                         {"CENTRAL": 0, "NORTE": 2})
        self.assertEqual(InventoryMovement.objects.count(), 2)
        self.assertEqual(first.author, self.actor)

    @skipUnless(connection.vendor == "postgresql", "Requiere PostgreSQL")
    def test_concurrent_issues(self):
        barrier = Barrier(2)
        def issue(reference):
            try:
                barrier.wait(timeout=10)
                post_movement(**dict(self.entry, reference=reference, source="central", destination=""))
                return True
            except ValidationError:
                return False
            finally:
                connections.close_all()
        with ThreadPoolExecutor(max_workers=2) as workers:
            self.assertCountEqual(workers.map(issue, ["venta-a", "venta-b"]), [True, False])
        self.assertEqual(InventoryBalance.objects.get().quantity, 0)
