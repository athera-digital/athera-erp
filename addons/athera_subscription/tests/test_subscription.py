from freezegun import freeze_time

from odoo.exceptions import AccessError, UserError
from odoo.tests import new_test_user, tagged

from .common import SubscriptionCommon


@tagged("post_install", "-at_install")
class TestSubscription(SubscriptionCommon):
    def test_cron_record(self):
        self.assertEqual(self.cron.code, "model._cron_daily()")
        self.assertEqual((self.cron.interval_number, self.cron.interval_type), (1, "days"))
        self.assertTrue(self.cron.active)
        self.assertTrue(self.cron.method_direct_trigger())  # runs in its own transaction without error

    def test_activate_requires_lines(self):
        sub = self.env["athera.subscription"].create({"partner_id": self.partner_a.id})
        self.assertTrue(sub.name.startswith("SUB/"))
        with self.assertRaises(UserError):
            sub.action_activate()

    def test_draft_and_terminated_are_not_invoiced(self):
        with freeze_time("2027-01-01"):
            draft = self._contract(self.monthly)
            terminated = self._contract(self.monthly)
            terminated.action_activate()
            terminated.action_terminate()
            self._run_cron()
            self.assertFalse(draft.invoice_ids | terminated.invoice_ids)

    def test_perpetual_license_with_yearly_maintenance(self):
        with freeze_time("2027-01-01"):
            sub = self._contract(self.perpetual)
            license_line, maintenance_line = sub.line_ids.sorted("id")
            self.assertEqual(license_line.period, "once")
            self.assertEqual(maintenance_line.product_id, self.maintenance)
            self.assertEqual(maintenance_line.period, "yearly")
            sub.action_activate()
            self._run_cron()
            self.assertEqual(sub.invoice_ids.amount_total, 12_000_000)
            self.assertFalse(license_line.next_invoice_date)
            self.assertEqual(str(maintenance_line.next_invoice_date), "2028-01-01")
            self._run_cron()  # nothing due any more today
            self.assertEqual(len(sub.invoice_ids), 1)

    def test_quarterly_period_and_line_label(self):
        quarterly = self._license_product("Support Quarterly", "subscription", 3_000_000, period="quarterly")
        with freeze_time("2027-01-01"):
            sub = self._contract(quarterly)
            sub.action_activate()
            self._run_cron()
            self.assertEqual(str(sub.next_invoice_date), "2027-04-01")
            self.assertIn("(2027-01-01 – 2027-03-31)", sub.invoice_ids.invoice_line_ids.name)

    def test_reminder_seven_days_before_due(self):
        with freeze_time("2027-01-01"):
            sub = self._contract(self.monthly)
            sub.action_activate()
            self._run_cron()
            invoice = sub.invoice_ids
            invoice.invoice_payment_term_id = self.env.ref("account.account_payment_term_30days")
            invoice.action_post()
            self.assertEqual(str(invoice.invoice_date_due), "2027-01-31")
        with freeze_time("2027-01-23"):
            self._run_cron()
            self.assertFalse(self._reminders(invoice))
        with freeze_time("2027-01-24"):
            self._run_cron()
            self.assertIn("is due on", self._reminders(invoice).body_html)
            self.assertEqual(sub.state, "active")

    def test_payment_hook_reactivates(self):
        with freeze_time("2027-01-01"):
            sub = self._contract(self.monthly)
            sub.action_activate()
            self._run_cron()
            sub.invoice_ids.action_post()
        with freeze_time("2027-01-02"):
            self._run_cron()
            self.assertEqual(sub.state, "grace")
            self._pay(sub.invoice_ids)  # no cron run needed
            self.assertEqual(sub.state, "active")

    def test_user_group_cannot_delete(self):
        user = new_test_user(self.env, "sub_user", groups="athera_subscription.group_subscription_user")
        sub = self._contract(self.monthly).with_user(user)
        sub.notes = "<p>editable</p>"
        with self.assertRaises(AccessError):
            sub.unlink()

    def test_instance_registry(self):
        instance = self.env["athera.client.instance"].create({"slug": "acme", "db_names": "acme_prod"})
        sub = self._contract(self.monthly)
        sub.instance_id = instance
        self.assertEqual(instance.subscription_ids, sub)
        self.assertEqual(instance.status, "provisioning")
