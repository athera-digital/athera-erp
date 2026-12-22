from dateutil.relativedelta import relativedelta

from odoo import Command, api, fields, models
from odoo.exceptions import UserError

from .product_template import PERIODS

GRACE_DAYS = 14
PERIOD_DELTA = {
    "monthly": relativedelta(months=1),
    "quarterly": relativedelta(months=3),
    "yearly": relativedelta(years=1),
}
# days until the invoice due date -> reminder kind (brief §5: 7 days before, on the due date, at overdue)
REMINDERS = {7: "upcoming", 0: "due", -1: "overdue"}
UNPAID = ("not_paid", "partial")


class AtheraSubscription(models.Model):
    _name = "athera.subscription"
    _description = "Subscription Contract"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "id desc"

    name = fields.Char(required=True, readonly=True, copy=False, default="New")
    partner_id = fields.Many2one("res.partner", string="Customer", required=True, tracking=True)
    company_id = fields.Many2one("res.company", required=True, default=lambda self: self.env.company)
    currency_id = fields.Many2one(related="company_id.currency_id")
    line_ids = fields.One2many("athera.subscription.line", "subscription_id", string="Lines", copy=True)
    start_date = fields.Date(required=True, default=fields.Date.context_today, tracking=True)
    next_invoice_date = fields.Date(compute="_compute_next_invoice_date", store=True)
    state = fields.Selection(
        [
            ("draft", "Draft"),
            ("active", "Active"),
            ("grace", "Grace"),
            ("suspended", "Suspended"),
            ("terminated", "Terminated"),
        ],
        required=True,
        default="draft",
        copy=False,
        tracking=True,
    )
    grace_start_date = fields.Date(readonly=True, copy=False)
    notes = fields.Html()
    instance_id = fields.Many2one("athera.client.instance", string="Client Instance", tracking=True)
    pricelist_id = fields.Many2one(
        "product.pricelist",
        string="Price List",
        compute="_compute_pricelist_id",
        store=True,
        readonly=False,
        tracking=True,
        help="Prices of new lines. Korporat is set for corporate instances; the quoted price can still be typed in.",
    )
    invoice_ids = fields.One2many("account.move", "athera_subscription_id", string="Invoices")
    invoice_count = fields.Integer(compute="_compute_invoice_count")
    amount_total = fields.Monetary(compute="_compute_amount_total", string="Total per Invoice Run")

    @api.depends("line_ids.next_invoice_date")
    def _compute_next_invoice_date(self):
        for sub in self:
            dates = sub.line_ids.filtered("next_invoice_date").mapped("next_invoice_date")
            sub.next_invoice_date = min(dates) if dates else False

    @api.depends("instance_id.segment")
    def _compute_pricelist_id(self):
        corporate = self.env.ref("athera_subscription.pricelist_corporate", raise_if_not_found=False)
        for sub in self:
            # Other segments keep what was chosen by hand.
            sub.pricelist_id = corporate if sub.instance_id.segment == "corporate" else sub.pricelist_id

    def _compute_invoice_count(self):
        for sub in self:
            sub.invoice_count = len(sub.invoice_ids)

    @api.depends("line_ids.price_subtotal")
    def _compute_amount_total(self):
        for sub in self:
            sub.amount_total = sum(sub.line_ids.mapped("price_subtotal"))

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("name", "New") == "New":
                vals["name"] = self.env["ir.sequence"].next_by_code("athera.subscription") or "New"
        return super().create(vals_list)

    # ---- actions -------------------------------------------------------------------------------------------

    def action_activate(self):
        for sub in self:
            if sub.state != "draft":
                raise UserError(self.env._("Only draft contracts can be activated."))
            if not sub.line_ids:
                raise UserError(self.env._("Add at least one line before activating %s.", sub.name))
            sub.line_ids.filtered(lambda line: not line.next_invoice_date).next_invoice_date = sub.start_date
        self.state = "active"

    def action_terminate(self):
        self.state = "terminated"

    def action_view_invoices(self):
        self.ensure_one()
        action = self.env["ir.actions.act_window"]._for_xml_id("account.action_move_out_invoice_type")
        action["domain"] = [("athera_subscription_id", "=", self.id)]
        action["context"] = {"default_move_type": "out_invoice", "create": False}
        return action

    # ---- daily cron ----------------------------------------------------------------------------------------

    @api.model
    def _cron_daily(self):
        # The cron user only sees its own companies: process every company explicitly.
        running = self.sudo().search([("state", "in", ("active", "grace", "suspended"))])
        for company in running.company_id:
            subs = running.filtered(lambda s, c=company: s.company_id == c).with_company(company)
            today = fields.Date.context_today(subs)
            subs._create_invoices(today)
            subs._send_reminders(today)
            subs._update_states(today)

    def _create_invoices(self, today):
        """One draft invoice per due contract, covering every line due on or before ``today``."""
        moves = self.env["account.move"]
        for sub in self.filtered(lambda s: s.state in ("active", "grace")):
            lines = sub.line_ids.filtered(lambda line: line.next_invoice_date and line.next_invoice_date <= today)
            if not lines:
                continue
            moves |= self.env["account.move"].create(
                {
                    "move_type": "out_invoice",
                    "partner_id": sub.partner_id.id,
                    "company_id": sub.company_id.id,
                    "invoice_date": today,
                    "invoice_origin": sub.name,
                    "athera_subscription_id": sub.id,
                    "invoice_line_ids": [Command.create(line._prepare_invoice_line()) for line in lines],
                }
            )
            for line in lines:
                line.next_invoice_date = line._next_date()
        return moves

    def _unpaid_invoices(self):
        return self.invoice_ids.filtered(
            lambda m: m.state == "posted" and m.move_type == "out_invoice" and m.payment_state in UNPAID
        )

    def _overdue_invoices(self, today):
        return self._unpaid_invoices().filtered(lambda m: m.invoice_date_due and m.invoice_date_due < today)

    def _send_reminders(self, today):
        template = self.env.ref("athera_subscription.mail_template_payment_reminder")
        for invoice in self._unpaid_invoices():
            kind = REMINDERS.get((invoice.invoice_date_due - today).days)
            if kind:
                template.with_context(reminder_kind=kind).send_mail(invoice.id)

    def _update_states(self, today):
        for sub in self:
            overdue = sub._overdue_invoices(today)
            if sub.state == "active" and overdue:
                sub.write({"state": "grace", "grace_start_date": today})
            elif sub.state == "grace" and overdue and sub.grace_start_date + relativedelta(days=GRACE_DAYS) <= today:
                # Records only: no infrastructure action yet (DECISIONS B, Subscription).
                sub.state = "suspended"
        self._update_payment_state()

    def _update_payment_state(self):
        """Back to active once no overdue invoice is left (called by the cron and on payment)."""
        today = fields.Date.context_today(self)
        for sub in self.filtered(lambda s: s.state in ("grace", "suspended")):
            if not sub._overdue_invoices(today):
                sub.write({"state": "active", "grace_start_date": False})


class AtheraSubscriptionLine(models.Model):
    _name = "athera.subscription.line"
    _description = "Subscription Line"

    subscription_id = fields.Many2one("athera.subscription", required=True, ondelete="cascade", index=True)
    company_id = fields.Many2one(related="subscription_id.company_id", store=True)
    currency_id = fields.Many2one(related="subscription_id.currency_id")
    product_id = fields.Many2one("product.product", required=True, domain=[("athera_license_type", "!=", False)])
    quantity = fields.Float(default=1.0, required=True)
    price_unit = fields.Float(
        string="Unit Price",
        compute="_compute_from_product",
        store=True,
        readonly=False,
        precompute=True,
        digits="Product Price",
    )
    period = fields.Selection(
        [*PERIODS, ("once", "One-time")],
        compute="_compute_from_product",
        store=True,
        readonly=False,
        precompute=True,
        required=True,
    )
    next_invoice_date = fields.Date()
    price_subtotal = fields.Monetary(compute="_compute_price_subtotal", string="Subtotal")

    @api.depends("product_id")
    def _compute_from_product(self):
        for line in self:
            tmpl = line.product_id.product_tmpl_id
            pricelist = line.subscription_id.pricelist_id
            line.price_unit = (
                pricelist._get_product_price(line.product_id, line.quantity or 1.0)
                if pricelist
                else line.product_id.lst_price
            )
            line.period = "once" if tmpl.athera_license_type == "perpetual" else tmpl.athera_period or "monthly"

    @api.depends("quantity", "price_unit")
    def _compute_price_subtotal(self):
        for line in self:
            line.price_subtotal = line.quantity * line.price_unit

    @api.model_create_multi
    def create(self, vals_list):
        lines = super().create(vals_list)
        # A perpetual license brings its yearly maintenance product along, once per contract.
        for line in lines:
            maintenance = line.product_id.athera_maintenance_product_id
            if maintenance and maintenance not in line.subscription_id.line_ids.product_id:
                self.create({"subscription_id": line.subscription_id.id, "product_id": maintenance.id})
        return lines

    def _next_date(self):
        self.ensure_one()
        if self.period == "once":
            return False
        return self.next_invoice_date + PERIOD_DELTA[self.period]

    def _prepare_invoice_line(self):
        self.ensure_one()
        start = self.next_invoice_date
        name = self.product_id.display_name
        if self.period != "once":
            end = start + PERIOD_DELTA[self.period] - relativedelta(days=1)
            name = f"{name} ({start} – {end})"
        return {
            "product_id": self.product_id.id,
            "name": name,
            "quantity": self.quantity,
            "price_unit": self.price_unit,
        }
