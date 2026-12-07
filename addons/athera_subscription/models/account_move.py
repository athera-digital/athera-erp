from odoo import fields, models


class AccountMove(models.Model):
    _inherit = "account.move"

    athera_subscription_id = fields.Many2one("athera.subscription", string="Subscription", index="btree_not_null")

    def _invoice_paid_hook(self):
        res = super()._invoice_paid_hook()
        self.athera_subscription_id._update_payment_state()
        return res
