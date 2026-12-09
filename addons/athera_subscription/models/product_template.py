from odoo import fields, models

PERIODS = [("monthly", "Monthly"), ("quarterly", "Quarterly"), ("yearly", "Yearly")]


class ProductTemplate(models.Model):
    _inherit = "product.template"

    athera_license_type = fields.Selection(
        [("subscription", "Subscription"), ("perpetual", "Perpetual license")],
        string="License Type",
        help="Subscription: billed every period. Perpetual: one-time license, optionally with a yearly maintenance "
        "product.",
    )
    athera_period = fields.Selection(PERIODS, string="Billing Period", default="monthly")
    athera_maintenance_product_id = fields.Many2one(
        "product.product",
        string="Yearly Maintenance Product",
        domain=[("athera_license_type", "=", "subscription")],
        help="Added as a yearly line next to a perpetual license on new contracts.",
    )
    athera_app_url = fields.Char(string="App Link", help="Shown next to this product on the client's account page.")
