from odoo import api, fields, models

SEGMENTS = [("umkm", "UMKM"), ("mid", "Menengah"), ("corporate", "Korporat")]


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
    segment = fields.Selection(
        SEGMENTS,
        required=True,
        default="umkm",
        tracking=True,
        help="Sets the client's segment tag (support SLA) and the Korporat price list on new contracts.",
    )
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

    @api.model_create_multi
    def create(self, vals_list):
        instances = super().create(vals_list)
        instances._sync_segment_tag()
        return instances

    def write(self, vals):
        res = super().write(vals)
        if {"segment", "partner_id"} & set(vals):
            self._sync_segment_tag()
        return res

    def _sync_segment_tag(self):
        """Give the client's company exactly one segment tag: the one of its instance's segment."""
        tags = {code: self.env.ref(f"athera_subscription.partner_category_segment_{code}") for code, _ in SEGMENTS}
        all_tags = self.env["res.partner.category"].browse([tag.id for tag in tags.values()])
        for instance in self.filtered("partner_id"):
            partner = instance.partner_id.commercial_partner_id
            wanted = tags[instance.segment]
            if partner.category_id & all_tags != wanted:
                partner.category_id = partner.category_id - all_tags | wanted
