import secrets
import time
from html import escape

from odoo import http
from odoo.http import request

from ..token import build_token, is_valid_key

PAGE = """<!DOCTYPE html>
<html lang="id"><head><meta charset="utf-8"><meta name="referrer" content="no-referrer">
<title>Athera Onboarding</title></head>
<body style="font-family: system-ui, sans-serif; padding: 2rem">
<form id="sso" method="post" action="{action}">
<input type="hidden" name="token" value="{token}">
<p>Membuka Athera Onboarding…</p>
<button type="submit">Lanjutkan</button>
</form>
<script>document.getElementById("sso").submit();</script>
</body></html>"""


class AtheraOnboardingSso(http.Controller):
    @http.route("/athera_onboarding/open", type="http", auth="user", methods=["GET"])
    def open(self, **kwargs):
        user = request.env.user
        if not user.has_group("athera_onboarding_sso.group_onboarding_consultant"):
            return request.make_response("Forbidden", status=403)
        params = request.env["ir.config_parameter"].sudo()
        url = (params.get_str("athera_onboarding.url") or "").rstrip("/")
        key = (params.get_str("athera_onboarding.sso_key") or "").strip()
        if not url.startswith("https://") and not url.startswith("http://localhost"):
            url = ""
        if not (url and is_valid_key(key)):
            return request.make_response("Athera Onboarding is not configured for this database.", status=503)
        pm = user.has_group("athera_onboarding_sso.group_onboarding_pm")
        token = build_token(key, user.id, user.name, time.time(), secrets.token_hex(16), pm=pm)
        html = PAGE.format(action=escape(f"{url}/sso"), token=escape(token))
        return request.make_response(
            html,
            headers=[
                ("Content-Type", "text/html; charset=utf-8"),
                ("Cache-Control", "no-store"),
                ("Referrer-Policy", "no-referrer"),
            ],
        )
