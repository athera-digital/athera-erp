import hashlib

from odoo import http
from odoo.http import request

KEY_HEADER = "X-Athera-Account-Key"
INVOICE_LIMIT = 50


class ClientAccount(http.Controller):
    """Read-only account data for one client instance ("Akun Athera" page in the client's Odoo).

    The client's Odoo sends its per-instance key; the instance is found by the key's SHA-256 hash and only that
    instance's customer data is returned."""

    @http.route("/athera/account/v1", type="jsonrpc", auth="public", methods=["POST"], csrf=False)
    def account(self):
        env = request.env(su=True)
        key = request.httprequest.headers.get(KEY_HEADER, "")
        instance = env["athera.client.instance"]
        if key:
            digest = hashlib.sha256(key.encode()).hexdigest()
            instance = instance.search([("account_key_hash", "=", digest), ("status", "!=", "archived")], limit=1)
        if not instance or not instance.partner_id:
            return {"error": "forbidden"}

        partner = instance.partner_id.commercial_partner_id
        subscriptions = instance.subscription_ids.filtered(lambda s: s.state != "draft")
        invoices = env["account.move"].search(
            [
                ("commercial_partner_id", "=", partner.id),
                ("move_type", "in", ("out_invoice", "out_refund")),
                ("state", "=", "posted"),
            ],
            order="invoice_date desc, id desc",
            limit=INVOICE_LIMIT,
        )
        return {
            "client": {
                "name": partner.name,
                "email": partner.email or "",
                "phone": partner.phone or "",
                "address": partner._display_address(without_name=True).strip(),
                "vat": partner.vat or "",
            },
            "instance": {
                "slug": instance.slug,
                "mode": instance.mode,
                "status": instance.status,
                "domains": (instance.domains or "").split(),
            },
            "subscriptions": [
                {
                    "name": sub.name,
                    "state": sub.state,
                    "start_date": str(sub.start_date),
                    "next_invoice_date": str(sub.next_invoice_date or ""),
                    "currency": sub.currency_id.name,
                    "amount_total": sub.amount_total,
                    "lines": [
                        {
                            "product": line.product_id.name,
                            "code": line.product_id.default_code or "",
                            "period": line.period,
                            "quantity": line.quantity,
                            "price_unit": line.price_unit,
                            "subtotal": line.price_subtotal,
                            "app_url": line.product_id.athera_app_url or "",
                        }
                        for line in sub.line_ids
                    ],
                }
                for sub in subscriptions
            ],
            "invoices": [
                {
                    "name": move.name,
                    "type": move.move_type,
                    "date": str(move.invoice_date or ""),
                    "due_date": str(move.invoice_date_due or ""),
                    "currency": move.currency_id.name,
                    "amount_total": move.amount_total,
                    "amount_residual": move.amount_residual,
                    "payment_state": move.payment_state,
                }
                for move in invoices
            ],
        }
