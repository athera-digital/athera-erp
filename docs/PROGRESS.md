# Progress

## Current
**Done:**
- 2026-12-16 `athera_onboarding_sso` 20.0.1.0.0 (Phase 2 step 2.4, athera-onboarding): menu *Onboarding* for group *Athera Onboarding Consultant* → `/athera_onboarding/open` auto-POSTs a 60 s token `aot1` to `athera_onboarding.url` + `/sso`. Checks: `make lint` ok; tests 0 failed / 0 errors of 23 (+5) — run on `athera-erp:v0.3.0` with `./addons` mounted, because `make build` locally cannot pull `athera-odoo:20.0-0.3.0` from GHCR (401, no login in this shell; CI logs in); e2e token → athera-onboarding `/sso` 303 + session. Not released yet.
- 2026-12-09 `v0.3.0` deployed (run 48256399677, owner approved): `erp-odoo-1` healthy on `athera-erp:v0.3.0`; `-u athera_subscription` on `athera_erp` → 20.0.1.1.0; ATH-INSIGHT App Link = https://insight.athera-digital.com; `deploy/erp/account-key.sh bct` → hash set on instance bct. E2E (2026-12-09): `odoo shell` in `bct_prod` calls `fetch_account` with the stored key → https://erp.athera-digital.com returns PT BCT, instance bct, `SUB/2026/0003` active with ATH-ERP/INSIGHT/ANALYTICS at 0 (Insight link https://insight.athera-digital.com), 0 posted invoices; page template renders (contract, `Rp 0`, Insight link); wrong key → "belum terhubung"; menu group = Administrator only; anonymous `GET /athera_account` → 303 login.
- 2026-12-09 `athera_subscription` 20.0.1.1.0 (code, bct Phase 5): client account API `POST /athera/account/v1` (per-instance key, SHA-256 hash on `athera.client.instance`), product field `athera_app_url`. Checks: `make lint` all passed; `make test` 0 failed / 0 errors of 18 (+2: wrong/missing/archived key refused; only own active contracts + posted invoices returned). Not released yet.
- 2026-12-09 `athera_insight` rollout verified in production: installed 20.0.1.0.0 + configured in `athera_erp` (tenant `athera`) and `demo_prod` (tenant `demo`) since 2026-12-08 (insight `odoo-sso.sh`); SSO key hash = Insight `INSIGHT_SSO_KEY_<SLUG>` for both; 1 user in the group per DB. E2E: token built in `odoo shell` per DB → `POST https://insight.athera-digital.com/sso` → 303 `/sales` + `insight_session` cookie, `/sales` `/receivables` `/pnl` render dashboards, replay → `/login?error=sso`.
- 2026-12-09 `v0.2.2` deployed (run 48200021248, owner approved): base `athera-odoo:20.0-0.3.0`; `erp-odoo-1` healthy on `sha256:83aed4d8…b14c9f` (= pushed digest); `-u athera_base` on `athera_erp` → 20.0.1.1.0; `https://erp.athera-digital.com/web/login` → `<title>Athera</title>`, Athera logo + favicon 200. Checks before merge: `make lint` ✅, `make test` 0 failed / 0 errors of 16.
- 2026-12-08 Lead intake live (website v0.1.2 → `athera_lead_intake`, first lead id 1 visible under CRM → Leads). Fix: leads were assigned to the public user → created with `user_id` False; check: test asserts unassigned (failed before, `res.users(3,)`), `make test` 0 failed of 15, `make lint` ok.
- 2026-12-07 `athera_subscription` 20.0.1.0.0 + image + deploy/erp; `make lint` ✅, `make test` ✅ (12 tests, 0 failed/error, incl. full lifecycle scenario)
- VPS: `install.sh v0.1.0` (bootstrap image) → DB `athera_erp` initialised, 86 modules, IDR/ID/chart `id`; https://erp.athera-digital.com 200

- 2026-12-17 `athera_onboarding_sso` 20.0.1.1.0 (PM group + `pm` claim): `make lint` ok; tests on local image `athera-erp:v0.4.0` with the addons mounted (base `20.0-0.3.0` not pullable without GHCR login here) → 0 failed, 0 error(s) of 25. After deploy: `-u athera_onboarding_sso` on `athera_erp`, then give PM users the group (Settings → Users).

**Next:**
1. Release with athera-onboarding step 2.10: tag, `-i athera_onboarding_sso` on `athera_erp`, set param `athera_onboarding.sso_key` (= app `ONBOARDING_SSO_KEY`), add consultants to the group.

**Blockers / questions:**
- none

## History (last 3 sessions)
- 2026-12-07 Phase 5 build (athera-infra PROGRESS has the check table).
