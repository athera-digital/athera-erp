import json

from odoo.tests import HttpCase, tagged

URL = "/athera/lead/intake"
PAYLOAD = {
    "company_name": "PT Contoh",
    "partner_name": "Budi",
    "contact_email": "budi@contoh.id",
    "contact_phone": "0812",
    "interest": "ERP",
    "message": "Halo",
    "consent_given": True,
}


@tagged("post_install", "-at_install")
class TestLeadIntake(HttpCase):
    def setUp(self):
        super().setUp()
        self.env["ir.config_parameter"].sudo().set_str("athera_lead_intake.key", "s3cret")

    def _post(self, params, key="s3cret"):
        body = json.dumps({"jsonrpc": "2.0", "method": "call", "params": params})
        headers = {"Content-Type": "application/json", "X-Athera-Intake-Key": key}
        res = self.url_open(URL, data=body, headers=headers)
        self.assertEqual(res.status_code, 200)
        return res.json()["result"]

    def test_creates_lead(self):
        result = self._post(PAYLOAD)
        lead = self.env["crm.lead"].browse(int(result["token"]))
        self.assertEqual(lead.type, "lead")
        self.assertEqual(lead.partner_name, "PT Contoh")
        self.assertEqual(lead.contact_name, "Budi")
        self.assertEqual(lead.email_from, "budi@contoh.id")
        self.assertIn("Minat: ERP", lead.description)
        self.assertIn("Halo", lead.description)
        self.assertFalse(lead.user_id, "website leads start unassigned, not on the public user")
        self.assertTrue(lead.athera_intake)
        self.assertEqual(lead.partner_id.name, "Budi")
        self.assertEqual(lead.partner_id.email, "budi@contoh.id")

    def test_reuses_contact_with_same_email(self):
        first = self.env["crm.lead"].browse(int(self._post(PAYLOAD)["token"]))
        second = self.env["crm.lead"].browse(int(self._post(PAYLOAD)["token"]))
        self.assertTrue(first.partner_id)
        self.assertEqual(second.partner_id, first.partner_id)

    def test_rejects_wrong_or_missing_key(self):
        count = self.env["crm.lead"].search_count([])
        self.assertEqual(self._post(PAYLOAD, key="wrong"), {"error": "forbidden"})
        self.assertEqual(self._post(PAYLOAD, key=""), {"error": "forbidden"})
        self.env["ir.config_parameter"].sudo().set_str("athera_lead_intake.key", False)
        self.assertEqual(self._post(PAYLOAD, key=""), {"error": "forbidden"})
        self.assertEqual(self.env["crm.lead"].search_count([]), count)

    def test_rejects_incomplete(self):
        self.assertEqual(self._post({**PAYLOAD, "consent_given": False}), {"error": "invalid"})
        self.assertEqual(self._post({**PAYLOAD, "contact_email": " "}), {"error": "invalid"})
