"""Phase 5 done-check: subscription product -> contract -> cron -> draft invoice -> paid -> overdue -> grace
-> suspended (-> paid again -> active)."""

from freezegun import freeze_time

from odoo.tests import tagged

from .common import SubscriptionCommon


@tagged("post_install", "-at_install")
class TestScenario(SubscriptionCommon):
    def test_full_lifecycle(self):
        with freeze_time("2027-01-01"):
            sub = self._contract(self.monthly)
            self.assertEqual(sub.state, "draft")
            sub.action_activate()
            self.assertEqual(sub.state, "active")

            self._run_cron()
            invoice1 = sub.invoice_ids
            self.assertEqual(len(invoice1), 1)
            self.assertEqual(invoice1.state, "draft")
            self.assertEqual(invoice1.amount_total, 1_000_000)
            self.assertEqual(str(sub.next_invoice_date), "2027-02-01")

            invoice1.action_post()
            self._pay(invoice1)
            self.assertIn(invoice1.payment_state, ("paid", "in_payment"))
            self.assertEqual(sub.state, "active")

        with freeze_time("2027-02-01"):
            self._run_cron()
            invoice2 = sub.invoice_ids - invoice1
            self.assertEqual(len(invoice2), 1)
            invoice2.action_post()
            self.assertEqual(str(invoice2.invoice_date_due), "2027-02-01")
            self._run_cron()  # due today: reminder, still active
            self.assertEqual(sub.state, "active")
            self.assertIn("is due today", self._reminders(invoice2).body_html)

        with freeze_time("2027-02-02"):
            self._run_cron()
            self.assertEqual(sub.state, "grace")
            self.assertEqual(str(sub.grace_start_date), "2027-02-02")
            self.assertTrue(any("is overdue" in m.body_html for m in self._reminders(invoice2)))

        with freeze_time("2027-02-15"):
            self._run_cron()
            self.assertEqual(sub.state, "grace", "13 days in grace: not suspended yet")

        with freeze_time("2027-02-16"):
            self._run_cron()
            self.assertEqual(sub.state, "suspended", "14 days in grace: suspended")
            self._pay(invoice2)
            self.assertEqual(sub.state, "active")
            self.assertFalse(sub.grace_start_date)
