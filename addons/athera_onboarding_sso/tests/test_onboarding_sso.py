import base64
import hashlib
import hmac
import json
import re
from html import unescape

from odoo.tests import BaseCase, HttpCase, new_test_user, tagged

from ..token import build_token

KEY = "0123456789abcdef" * 4
# Same vector as athera-onboarding src/lib/sso.test.ts: change both or neither.
VECTOR = (
    "aot1.eyJhdWQiOiJhdGhlcmEtb25ib2FyZGluZyIsImV4cCI6MTc2NTAwMDA2MCwiaWF0IjoxNzY1MDAwMDAwLCJpc3MiOiJhdGhlcmEtZXJw"
    "IiwianRpIjoiMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAiLCJuYW1lIjoiQnVkaSBTYW50b3NvXHUwMGU5Iiwic3ViIjo3LCJ2"
    "IjoxfQ.YV-MP0BCaP1r4OnWZSM9d7MbizDHfiPcd_DUv0_zrjM"
)
PM_VECTOR = (
    "aot1.eyJhdWQiOiJhdGhlcmEtb25ib2FyZGluZyIsImV4cCI6MTc2NTAwMDA2MCwiaWF0IjoxNzY1MDAwMDAwLCJpc3MiOiJhdGhlcmEtZXJw"
    "IiwianRpIjoiMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTEiLCJuYW1lIjoiU2FyaSBQTSIsInBtIjp0cnVlLCJzdWIiOjksInYi"
    "OjF9.s3Q9gzH8VhnOBZvcGTX1jgrj_xk_HctQlhUlHfl3izo"
)


def decode(token):
    prefix, body, sig = token.split(".")
    expected = hmac.new(KEY.encode(), f"{prefix}.{body}".encode(), hashlib.sha256).digest()
    assert base64.urlsafe_b64decode(sig + "=" * (-len(sig) % 4)) == expected
    return json.loads(base64.urlsafe_b64decode(body + "=" * (-len(body) % 4)))


@tagged("post_install", "-at_install")
class TestToken(BaseCase):
    def test_fixed_vector(self):
        self.assertEqual(build_token(KEY, 7, "Budi  Santosoé", 1765000000, "0" * 32), VECTOR)

    def test_fixed_pm_vector(self):
        self.assertEqual(build_token(KEY, 9, "Sari PM", 1765000000, "1" * 32, pm=True), PM_VECTOR)

    def test_rejects_bad_key(self):
        with self.assertRaises(ValueError):
            build_token("short", 1, "x", 0, "0" * 32)


@tagged("post_install", "-at_install")
class TestOpen(HttpCase):
    def setUp(self):
        super().setUp()
        self.env["ir.config_parameter"].sudo().set_str("athera_onboarding.sso_key", KEY)
        self.user = new_test_user(
            self.env, login="consultant", groups="base.group_user,athera_onboarding_sso.group_onboarding_consultant"
        )
        new_test_user(self.env, login="plain", groups="base.group_user")
        self.pm = new_test_user(
            self.env, login="pm", groups="base.group_user,athera_onboarding_sso.group_onboarding_pm"
        )

    def token_claims(self, login):
        self.authenticate(login, login)
        response = self.url_open("/athera_onboarding/open")
        self.assertEqual(response.status_code, 200)
        return decode(unescape(re.search(r'name="token" value="([^"]+)"', response.text).group(1)))

    def test_consultant_gets_auto_post_form_with_token(self):
        self.authenticate("consultant", "consultant")
        response = self.url_open("/athera_onboarding/open")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["Cache-Control"], "no-store")
        self.assertIn('action="https://onboarding.athera-digital.com/sso"', response.text)
        claims = decode(unescape(re.search(r'name="token" value="([^"]+)"', response.text).group(1)))
        self.assertEqual(claims["aud"], "athera-onboarding")
        self.assertEqual(claims["sub"], self.user.id)
        self.assertEqual(claims["exp"] - claims["iat"], 60)
        self.assertNotIn("login", claims)
        self.assertNotIn("pm", claims)

    def test_pm_token_says_pm_and_pm_is_a_consultant(self):
        self.assertTrue(self.pm.has_group("athera_onboarding_sso.group_onboarding_consultant"))
        claims = self.token_claims("pm")
        self.assertIs(claims["pm"], True)
        self.assertEqual(claims["sub"], self.pm.id)

    def test_user_without_group_is_refused(self):
        self.authenticate("plain", "plain")
        self.assertEqual(self.url_open("/athera_onboarding/open").status_code, 403)

    def test_unconfigured_database_is_refused(self):
        self.env["ir.config_parameter"].sudo().set_str("athera_onboarding.sso_key", "")
        self.authenticate("consultant", "consultant")
        self.assertEqual(self.url_open("/athera_onboarding/open").status_code, 503)
