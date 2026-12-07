from odoo.addons.account.tests.common import AccountTestInvoicingCommon


class SubscriptionCommon(AccountTestInvoicingCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env.user.group_ids |= cls.env.ref("athera_subscription.group_subscription_manager")
        cls.cron = cls.env.ref("athera_subscription.ir_cron_subscription_daily")
        cls.monthly = cls._license_product("Odoo Hosting Monthly", "subscription", 1_000_000, period="monthly")
        cls.maintenance = cls._license_product("Yearly Maintenance", "subscription", 2_000_000, period="yearly")
        cls.perpetual = cls._license_product(
            "Odoo License", "perpetual", 10_000_000, athera_maintenance_product_id=cls.maintenance.id
        )

    @classmethod
    def _license_product(cls, name, license_type, price, period=None, **extra):
        return cls.env["product.product"].create(
            {
                "name": name,
                "type": "service",
                "list_price": price,
                "athera_license_type": license_type,
                "athera_period": period,
                "property_account_income_id": cls.company_data["default_account_revenue"].id,
                "taxes_id": [],
                **extra,
            }
        )

    def _contract(self, products, start="2027-01-01"):
        return self.env["athera.subscription"].create(
            {
                "partner_id": self.partner_a.id,
                "start_date": start,
                "line_ids": [(0, 0, {"product_id": p.id}) for p in products],
            }
        )

    def _run_cron(self):
        # What the daily ir.cron runs. method_direct_trigger() uses its own transaction and the real clock,
        # so freeze_time cannot drive it; test_cron_record covers the record itself.
        self.env["athera.subscription"]._cron_daily()

    def _pay(self, invoice):
        wizard = self.env["account.payment.register"].with_context(active_model="account.move", active_ids=invoice.ids)
        wizard.create({})._create_payments()

    def _reminders(self, invoice):
        return self.env["mail.mail"].search(
            [("model", "=", "account.move"), ("res_id", "=", invoice.id), ("subject", "ilike", "payment reminder")]
        )
