import logging

from dateutil.relativedelta import relativedelta

from odoo import api, fields, models

_logger = logging.getLogger(__name__)

# athera-digital.com privacy policy: website leads are kept at most 24 months (athera-erp DECISIONS 2026-12-26).
RETENTION_PARAM = "athera_lead_intake.retention_months"
RETENTION_MONTHS = 24


class CrmLead(models.Model):
    _inherit = "crm.lead"

    athera_intake = fields.Boolean(string="From Website Form", readonly=True, copy=False, index=True)

    @api.model
    def _cron_purge_intake_leads(self):
        """Delete website leads untouched for the retention period that did not become customers."""
        months = self.env["ir.config_parameter"].sudo().get_int(RETENTION_PARAM) or RETENTION_MONTHS
        cutoff = fields.Datetime.now() - relativedelta(months=months)
        leads = (
            self.sudo()
            .with_context(active_test=False)
            .search([("athera_intake", "=", True), ("write_date", "<", cutoff), ("won_status", "!=", "won")])
        )
        leads = leads.filtered(lambda lead: not lead._athera_is_customer())
        partners = leads.partner_id
        count = len(leads)
        leads.unlink()
        removed = 0
        for partner in partners:
            # The contact made from the form goes too, unless something else still uses it.
            if partner._athera_intake_only():
                try:
                    with self.env.cr.savepoint():
                        partner.unlink()
                    removed += 1
                except Exception:  # noqa: BLE001 - a link we cannot see (ondelete restrict): keep the contact
                    _logger.info("lead retention: contact %s kept (still referenced)", partner.id)
        _logger.info("lead retention (%s months): %s leads and %s contacts deleted", months, count, removed)

    def _athera_is_customer(self):
        partner = self.partner_id
        if not partner:
            return False
        commercial = partner.commercial_partner_id
        return "customer_rank" in commercial._fields and commercial.customer_rank > 0


class ResPartner(models.Model):
    _inherit = "res.partner"

    def _athera_intake_only(self):
        self.ensure_one()
        if self.user_ids or self.child_ids or self.parent_id:
            return False
        if "customer_rank" in self._fields and (self.customer_rank or self.supplier_rank):
            return False
        return not self.env["crm.lead"].with_context(active_test=False).search_count([("partner_id", "=", self.id)])
