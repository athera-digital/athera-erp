from dateutil.relativedelta import relativedelta

from odoo import fields
from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestLeadRetention(TransactionCase):
    def _lead(self, email, months_old, **vals):
        partner = self.env["res.partner"].create({"name": email, "email": email})
        lead = self.env["crm.lead"].create(
            {"name": f"Website: {email}", "type": "lead", "athera_intake": True, "partner_id": partner.id, **vals}
        )
        lead.flush_recordset()
        stamp = fields.Datetime.now() - relativedelta(months=months_old)
        self.env.cr.execute("UPDATE crm_lead SET write_date = %s WHERE id = %s", (stamp, lead.id))
        lead.invalidate_recordset()
        return lead, partner

    def test_purges_old_keeps_recent_and_converted(self):
        old, old_partner = self._lead("old@contoh.id", 25)
        lost, _ = self._lead("lost@contoh.id", 25)
        lost.action_archive()
        self.env.cr.execute(
            "UPDATE crm_lead SET write_date = %s WHERE id = %s",
            (fields.Datetime.now() - relativedelta(months=25), lost.id),
        )
        recent, recent_partner = self._lead("recent@contoh.id", 23)
        won_stage = self.env["crm.stage"].search([("is_won", "=", True)], limit=1)
        won, _ = self._lead("won@contoh.id", 25)
        won.write({"stage_id": won_stage.id, "probability": 100})
        self.env.cr.execute(
            "UPDATE crm_lead SET write_date = %s WHERE id = %s",
            (fields.Datetime.now() - relativedelta(months=25), won.id),
        )
        customer, customer_partner = self._lead("customer@contoh.id", 25)
        if "customer_rank" in customer_partner._fields:
            customer_partner.customer_rank = 1
        manual = self.env["crm.lead"].create({"name": "Manual", "type": "lead"})
        manual.flush_recordset()
        self.env.cr.execute(
            "UPDATE crm_lead SET write_date = %s WHERE id = %s",
            (fields.Datetime.now() - relativedelta(months=30), manual.id),
        )
        self.env.invalidate_all()

        self.env["crm.lead"]._cron_purge_intake_leads()

        self.assertFalse(old.exists(), "old website lead is deleted")
        self.assertFalse(old_partner.exists(), "its contact made from the form goes too")
        self.assertFalse(lost.exists(), "archived (lost) old leads are deleted as well")
        self.assertTrue(recent.exists() and recent_partner.exists(), "lead younger than 24 months is kept")
        self.assertTrue(won.exists(), "won lead is kept")
        if "customer_rank" in customer_partner._fields:
            self.assertTrue(customer.exists(), "lead of a customer is kept")
        self.assertTrue(manual.exists(), "leads not from the website form are not touched")

    def test_retention_months_parameter(self):
        lead, _ = self._lead("param@contoh.id", 13)
        self.env["crm.lead"]._cron_purge_intake_leads()
        self.assertTrue(lead.exists())
        self.env["ir.config_parameter"].sudo().set_int("athera_lead_intake.retention_months", 12)
        self.env["crm.lead"]._cron_purge_intake_leads()
        self.assertFalse(lead.exists())

    def test_contact_in_use_is_kept(self):
        lead, partner = self._lead("shared@contoh.id", 25)
        self.env["crm.lead"].create({"name": "Other", "partner_id": partner.id})
        self.env["crm.lead"]._cron_purge_intake_leads()
        self.assertFalse(lead.exists())
        self.assertTrue(partner.exists(), "a contact used by another lead stays")
