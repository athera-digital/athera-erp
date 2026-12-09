from odoo import fields, models


class AtheraClientInstance(models.Model):
    """Registry of client Odoo instances. Phase 6 scripts write here over JSON-RPC/XML-RPC
    (model ``athera.client.instance``, unique key ``slug``); see docs/ARCHITECTURE.md."""

    _name = "athera.client.instance"
    _description = "Client Instance"
    _inherit = ["mail.thread"]
    _rec_name = "slug"
    _order = "slug"

    slug = fields.Char(required=True, tracking=True, help="Lowercase client key, e.g. 'acme' (DB acme_prod).")
    partner_id = fields.Many2one("res.partner", string="Client", tracking=True)
    mode = fields.Selection([("shared", "Shared"), ("dedicated", "Dedicated")], required=True, default="shared")
    db_names = fields.Char(string="Databases", help="Comma-separated, e.g. 'acme_prod, acme_stg'.")
    domains = fields.Text(help="One hostname per line.")
    modules = fields.Text(help="Installed shared/custom modules.")
    sftp_user = fields.Char(string="SFTP User")
    repo_url = fields.Char(string="Repository URL")
    status = fields.Selection(
        [("provisioning", "Provisioning"), ("active", "Active"), ("suspended", "Suspended"), ("archived", "Archived")],
        required=True,
        default="provisioning",
        tracking=True,
    )
    subscription_ids = fields.One2many("athera.subscription", "instance_id", string="Subscriptions")
    company_id = fields.Many2one("res.company", required=True, default=lambda self: self.env.company)
    # SHA-256 hex of the client's account-page key (the key itself lives only in the client's Odoo).
    account_key_hash = fields.Char(copy=False, index="btree_not_null", groups="base.group_system")

    _slug_unique = models.Constraint("UNIQUE(slug)", "The instance slug must be unique.")
