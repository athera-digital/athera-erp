from odoo.tests import tagged

from .common import SubscriptionCommon


@tagged("post_install", "-at_install")
class TestCorporate(SubscriptionCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.tags = {
            code: cls.env.ref(f"athera_subscription.partner_category_segment_{code}")
            for code in ("umkm", "mid", "corporate")
        }
        cls.korporat = cls.env.ref("athera_subscription.pricelist_corporate")
        cls.corp_license = cls.env.ref("athera_subscription.product_corporate_license")
        cls.server = cls.env.ref("athera_subscription.product_dedicated_server")
        cls.client = cls.env["res.partner"].create({"name": "PT Korporat Test", "is_company": True})
        cls.contact = cls.env["res.partner"].create({"name": "Budi", "parent_id": cls.client.id})

    def _instance(self, segment, partner=None):
        return self.env["athera.client.instance"].create(
            {"slug": f"t{segment}", "partner_id": (partner or self.client).id, "segment": segment}
        )

    def _segment_tags(self, partner):
        return partner.category_id & self.env["res.partner.category"].browse([t.id for t in self.tags.values()])

    def test_segment_tag_on_company(self):
        instance = self._instance("mid", self.contact)
        self.assertEqual(self._segment_tags(self.client), self.tags["mid"], "tag goes on the company, not the contact")
        self.assertFalse(self._segment_tags(self.contact))
        other = self.env["res.partner.category"].create({"name": "VIP"})
        self.client.category_id |= other
        instance.segment = "corporate"
        self.assertEqual(self._segment_tags(self.client), self.tags["corporate"], "exactly one segment tag")
        self.assertIn(other, self.client.category_id, "other tags are kept")

    def test_default_segment_umkm(self):
        instance = self.env["athera.client.instance"].create({"slug": "tdefault", "partner_id": self.client.id})
        self.assertEqual(instance.segment, "umkm")
        self.assertEqual(self._segment_tags(self.client), self.tags["umkm"])

    def test_corporate_contract_prices(self):
        instance = self._instance("corporate")
        sub = self.env["athera.subscription"].create(
            {
                "partner_id": self.client.id,
                "instance_id": instance.id,
                "start_date": "2027-01-01",
                "line_ids": [(0, 0, {"product_id": self.corp_license.id}), (0, 0, {"product_id": self.server.id})],
            }
        )
        self.assertEqual(sub.pricelist_id, self.korporat)
        license_line, server_line = sub.line_ids.sorted("id")
        self.assertEqual(license_line.price_unit, 5_000_000, "Korporat base price F B4")
        self.assertEqual(license_line.period, "monthly")
        self.assertEqual(server_line.price_unit, 0, "server cost is typed per contract")
        server_line.price_unit = 3_250_000
        self.assertEqual(sub.amount_total, 8_250_000)

    def test_other_segment_keeps_list_price(self):
        sub = self._contract([self.monthly])
        sub.instance_id = self._instance("umkm")
        self.assertFalse(sub.pricelist_id)
        self.assertEqual(sub.line_ids.price_unit, 1_000_000)
