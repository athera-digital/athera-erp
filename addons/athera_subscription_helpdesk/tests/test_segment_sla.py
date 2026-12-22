from datetime import datetime, timedelta

from freezegun import freeze_time

from odoo.tests import TransactionCase, tagged

# Monday 4 January 2027, 10:00 WIB (UTC+7) = 03:00 UTC.
MONDAY_10_WIB = datetime(2027, 1, 4, 3, 0)


@tagged("post_install", "-at_install")
class TestSegmentSla(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env.company.tz = "Asia/Jakarta"
        cls.team = cls.env.ref("athera_helpdesk.team_support")

    def ref(self, xmlid):
        return self.env.ref(f"athera_subscription_helpdesk.{xmlid}")

    def _client(self, segment):
        company = self.env["res.partner"].create({"name": f"PT {segment} Test", "is_company": True})
        contact = self.env["res.partner"].create({"name": f"Staf {segment}", "parent_id": company.id})
        self.env["athera.client.instance"].create({"slug": f"t{segment}", "partner_id": company.id, "segment": segment})
        return contact

    def _ticket(self, customer, priority="3", at=MONDAY_10_WIB):
        with freeze_time(at):
            ticket = self.env["athera.helpdesk.ticket"].create(
                {
                    "name": "Sistem tidak bisa diakses",
                    "team_id": self.team.id,
                    "partner_id": customer.id,
                    "priority": priority,
                }
            )
            self.env.cr.execute("UPDATE athera_helpdesk_ticket SET create_date = %s WHERE id = %s", (at, ticket.id))
            ticket.invalidate_recordset(["create_date"])
            ticket.sla_status_ids._start()
        # Stored deadlines have whole seconds (a 24:00 attendance ends at 23:59:59.999999).
        return {s.sla_id: s.deadline.replace(microsecond=0) for s in ticket.sla_status_ids}

    def test_corporate_first_response_30_min(self):
        deadlines = self._ticket(self._client("corporate"))
        self.assertEqual(
            deadlines,
            {
                self.ref("sla_corporate_first_response"): MONDAY_10_WIB + timedelta(minutes=30),
                self.ref("sla_corporate_critical_fix"): MONDAY_10_WIB + timedelta(hours=4),
            },
        )

    def test_corporate_round_the_clock(self):
        sunday_23_wib = datetime(2027, 1, 3, 16, 0)
        deadlines = self._ticket(self._client("corporate"), at=sunday_23_wib)
        self.assertEqual(deadlines[self.ref("sla_corporate_first_response")], sunday_23_wib + timedelta(minutes=30))
        self.assertEqual(deadlines[self.ref("sla_corporate_critical_fix")], sunday_23_wib + timedelta(hours=4))

    def test_umkm_working_hours(self):
        deadlines = self._ticket(self._client("umkm"))
        # 4 working hours from Mon 10:00 → Mon 14:00 WIB; 2 working days (16 h) → Wed 10:00 WIB.
        self.assertEqual(deadlines[self.ref("sla_umkm_first_response")], datetime(2027, 1, 4, 7, 0))
        self.assertEqual(deadlines[self.ref("sla_umkm_critical_fix")], datetime(2027, 1, 6, 3, 0))
        self.assertNotIn(self.ref("sla_corporate_first_response"), deadlines)

    def test_mid_working_hours(self):
        # Sat 17:00 WIB: 1 h left on Saturday, Sunday off → first response Mon 09:00 WIB, critical fix Mon 17:00 WIB.
        deadlines = self._ticket(self._client("mid"), at=datetime(2027, 1, 2, 10, 0))
        self.assertEqual(deadlines[self.ref("sla_mid_first_response")], datetime(2027, 1, 4, 2, 0))
        self.assertEqual(deadlines[self.ref("sla_mid_critical_fix")], datetime(2027, 1, 4, 10, 0))

    def test_non_critical_only_first_response(self):
        deadlines = self._ticket(self._client("corporate"), priority="1")
        self.assertEqual(list(deadlines), [self.ref("sla_corporate_first_response")])
