import runpy
from pathlib import Path
from django.contrib.auth.models import User,Group
from django.test import TestCase
from .models import StockOrder, Quote, DataReview

class PermissionsTest(TestCase):
    def test_all_workflows(self):
        runpy.run_path(str(Path(__file__).resolve().parents[1]/"roles.py"))
        for label, model, payload in [
            ("StockPilot",StockOrder,{"sku":"ABC","units":"2"}),
            ("Sales Desk",Quote,{"client":"Cliente","amount":"15.00","currency":"USD"}),
            ("Data Office",DataReview,{"dataset":"Ventas","findings":"Revisado"})]:
            root="/operations/"+model._meta.model_name+"/"
            self.client.logout()
            self.assertEqual(self.client.get(root).status_code,302)
            def account(role):
                u=User.objects.create_user(username=label+role,is_staff=True)
                u.groups.add(Group.objects.get(name=label+" · "+role))
                return u
            reader,operator,reviewer=[account(r) for r in ("Consulta","Operación","Supervisión")]
            self.client.force_login(reader)
            self.assertEqual(self.client.post(root+"add/",payload).status_code,403)
            self.client.force_login(operator)
            self.client.post(root+"add/",dict(payload,reference="REQ",details="Detalle"))
            record=model.objects.get()
            action={"action":"approve","_selected_action":[record.pk],"index":"0"}
            self.client.post(root,action)
            record.refresh_from_db()
            self.assertEqual(record.status,"pendiente")
            operator.groups.add(Group.objects.get(name=label+" · Supervisión"))
            self.client.post(root,action)
            record.refresh_from_db()
            self.assertEqual(record.status,"pendiente")
            self.client.force_login(reviewer)
            self.client.post(root,action)
            record.refresh_from_db()
            self.assertEqual(record.status,"aprobada")
            self.assertEqual(record.reviewer,reviewer)
            self.client.post(root,dict(action,action="reject"))
            record.refresh_from_db()
            self.assertEqual(record.status,"aprobada")
