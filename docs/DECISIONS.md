# Decisions

One line per decision. Claude reads this before asking questions and must not re-open these unless asked.
Platform-wide decisions live in `athera-infra/docs/DECISIONS.md`.

| Date | Decision | Reason |
|---|---|---|
| 2026-12-07 | Stack: Odoo Community 20.0, image `FROM ghcr.io/athera-digital/athera-odoo:20.0-0.1.0` (digest-pinned), addons in `/mnt/extra-addons` | athera-infra DECISIONS B |
| 2026-12-07 | Odoo 20 security syntax: `ir.access` CSV (`id,name,model_id,group_id/id,operation,domain`; group-less rows = restrictions) and `res.groups.privilege`; replaces `ir.model.access`/`ir.rule` | read from the 20.0 image (`base/models/ir_access.py`, `project/security`) |
| 2026-12-07 | Contract lines carry their own period and next invoice date; the contract's next invoice date is the earliest line date; one draft invoice per contract per cron run | lines may mix monthly/yearly/one-time |
| 2026-12-07 | Perpetual license = period `once`; its maintenance product is added automatically as a yearly line and billed from the contract start | spec §5 "optional yearly maintenance product" |
| 2026-12-07 | Grace starts the day after the due date (first cron run with an overdue unpaid invoice); suspended on day 14 of grace; payment → active immediately (`_invoice_paid_hook`) and on the next cron | spec §5 |
| 2026-12-07 | Draft and suspended contracts get no new invoices; grace contracts still do | suspension means service stopped |
| 2026-12-07 | Cron searches with sudo and runs per company (`with_company`) | the cron user only sees its own companies |
| 2026-12-07 | Tests call `_cron_daily()` directly under `freeze_time`; `method_direct_trigger()` uses its own transaction and real clock, covered by a separate test | verified: triggered cron ignored frozen time |
| 2026-12-07 | Install order: `athera_base` first (country ID, currency IDR), then `l10n_id,contacts,crm,sale_management,account,project,athera_subscription` | chart `id` + IDR on a fresh DB |
| 2026-12-07 | Default `admin/admin` login replaced by install.sh with a generated password (~/CREDENTIALS.md); company renamed "Athera Digital Solution" | hard rule 3 |
| 2026-12-07 | Release image tag = git tag (`v0.1.0`) | deploy.yml default |
| 2026-12-08 | Base image `athera-odoo:20.0-0.2.0` (adds the shared addon `athera_insight`, SSO to Athera Insight) | Insight deploy |
| 2026-12-08 | Website leads land as CRM *leads* (Settings → CRM → Leads on in `athera_erp`), unassigned (`user_id` False), qualified by the team before the Pipeline | Owner, action 28 test |
| 2026-12-08 | Website lead → Contact matched by email on any existing contact (incl. companies); a reused contact overwrites the lead's contact name | Owner accepted after test, no change |
| 2026-12-15 | All Athera modules: `"license": "Other proprietary"`, `"author": "PT Athera Digital Solution"` (was LGPL-3) | Owner: Athera modules are closed-source and may be sold separately (infra DECISIONS F, T5) |
| 2026-12-16 | Addon `athera_onboarding_sso`: consultant SSO to athera-onboarding (token `aot1`, own key param `athera_onboarding.sso_key`), separate from `athera_insight` | athera-onboarding DECISIONS 2026-12-16 |
| 2026-12-17 | `athera_onboarding_sso` 20.0.1.1.0: group *Athera Onboarding PM* (implies the consultant group); the token carries `pm: true` only for its members, absent otherwise (consultant tokens and the fixed vector unchanged); PM fixed vector shared with athera-onboarding | athera-onboarding Phase 3 step 3.4 (PM approval via ERP group, owner "ok default") |
| 2026-12-22 | Segment SLA lives in glue `athera_subscription_helpdesk` (auto-install with `athera_helpdesk`); segment → one partner tag on the client company; Korporat = CE pricelist with *Lisensi Korporat* 5,000,000 fixed, *Server khusus* price typed per contract; corporate SLA uses a 24 h calendar for both policies; critical = priority Urgent | PHASE6 C defaults 3–4; keeps `athera_subscription` free of the helpdesk dependency |
| 2026-12-26 | `athera_lead_intake` 20.0.1.1.0: website leads (flag `athera_intake`, set by the intake; existing `Website: …` leads flagged on upgrade) are deleted by a daily cron when untouched for 24 months (system parameter `athera_lead_intake.retention_months`) and not won / not a customer (`customer_rank`); the contact made from the form goes too unless still used; logs counts only | Security audit 2026-12-26 item 24 + athera-digital.com privacy policy (leads kept at most 24 months); owner "ya lakukan default" |
