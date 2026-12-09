import hashlib
import json

from odoo.tests import HttpCase, tagged

from .common import SubscriptionCommon

URL = "/athera/account/v1"
KEY = "client-key-acme"


@tagged("post_install", "-at_install")
class TestAccountApi(SubscriptionCommon, HttpCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.monthly.athera_app_url = "https://insight.example.com"
        cls.instance = cls.env["athera.client.instance"].create(
            {
                "slug": "acme",
                "partner_id": cls.partner_a.id,
                "domains": "acme.example.com\nerp.acme.co.id",
                "status": "active",
                "account_key_hash": hashlib.sha256(KEY.encode()).hexdigest(),
            }
        )

    def _post(self, key=KEY):
        body = json.dumps({"jsonrpc": "2.0", "method": "call", "params": {}})
        res = self.url_open(URL, data=body, headers={"Content-Type": "application/json", "X-Athera-Account-Key": key})
        self.assertEqual(res.status_code, 200)
        return res.json()["result"]

    def _invoice(self, partner, post=True):
        move = self.init_invoice("out_invoice", partner=partner, amounts=[500_000], invoice_date="2027-01-05")
        if post:
            move.action_post()
        return move

    def test_rejects_wrong_missing_or_archived(self):
        self.assertEqual(self._post("wrong"), {"error": "forbidden"})
        self.assertEqual(self._post(""), {"error": "forbidden"})
        self.instance.status = "archived"
        self.assertEqual(self._post(), {"error": "forbidden"})

    def test_returns_only_this_clients_data(self):
        active = self._contract(self.monthly)
        active.instance_id = self.instance
        active.action_activate()
        draft = self._contract(self.monthly)
        draft.instance_id = self.instance
        mine = self._invoice(self.partner_a)
        self._invoice(self.partner_a, post=False)
        self._invoice(self.partner_b)

        data = self._post()
        self.assertEqual(data["client"]["name"], self.partner_a.name)
        self.assertEqual(data["instance"]["slug"], "acme")
        self.assertEqual(data["instance"]["domains"], ["acme.example.com", "erp.acme.co.id"])
        self.assertEqual([s["name"] for s in data["subscriptions"]], [active.name])
        line = data["subscriptions"][0]["lines"][0]
        self.assertEqual(line["app_url"], "https://insight.example.com")
        self.assertEqual(line["period"], "monthly")
        self.assertEqual([i["name"] for i in data["invoices"]], [mine.name])
        self.assertEqual(data["invoices"][0]["payment_state"], "not_paid")
