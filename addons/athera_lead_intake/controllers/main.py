import hmac

from odoo import http
from odoo.http import request

KEY_PARAM = "athera_lead_intake.key"
KEY_HEADER = "X-Athera-Intake-Key"

# Extra form fields copied into the lead description, with their labels.
DETAILS = [
    ("vertical_target", "Industri"),
    ("company_size", "Ukuran perusahaan"),
    ("interest", "Minat"),
    ("current_system", "Sistem saat ini"),
    ("source", "Sumber"),
    ("consent_text", "Persetujuan"),
]


class LeadIntake(http.Controller):
    @http.route("/athera/lead/intake", type="jsonrpc", auth="public", methods=["POST"], csrf=False)
    def intake(self, **data):
        # Only the website (server side) knows the shared key; without a configured key nothing gets in.
        env = request.env(su=True)
        key = env["ir.config_parameter"].get_str(KEY_PARAM)
        given = request.httprequest.headers.get(KEY_HEADER, "")
        if not key or not hmac.compare_digest(key.encode(), given.encode()):
            return {"error": "forbidden"}

        company = (data.get("company_name") or "").strip()
        contact = (data.get("partner_name") or "").strip()
        email = (data.get("contact_email") or "").strip()
        if not (company and contact and email and data.get("consent_given")):
            return {"error": "invalid"}

        details = [f"{label}: {data[field]}" for field, label in DETAILS if data.get(field)]
        message = (data.get("message") or "").strip()
        description = "\n".join(details + ([f"\n{message}"] if message else []))

        lead = env["crm.lead"].create(
            {
                "type": "lead",
                "athera_intake": True,
                # The request runs as the public user, which would otherwise become the salesperson.
                "user_id": False,
                "name": f"Website: {company}",
                "partner_name": company,
                "contact_name": contact,
                "email_from": email,
                "phone": (data.get("contact_phone") or "").strip(),
                "description": description.replace("\n", "<br/>"),
            }
        )
        # Link a Contact: reuse the one with the same email, otherwise create it from the lead (name, email, phone).
        lead._handle_partner_assignment(force_partner_id=lead._find_matching_partner().id)
        return {"token": str(lead.id)}
