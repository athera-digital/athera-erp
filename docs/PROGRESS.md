# Progress

## Current
**Done:**
- 2026-12-09 `v0.2.2` deployed (run 48200021248, owner approved): base `athera-odoo:20.0-0.3.0`; `erp-odoo-1` healthy on `sha256:83aed4d8…b14c9f` (= pushed digest); `-u athera_base` on `athera_erp` → 20.0.1.1.0; `https://erp.athera-digital.com/web/login` → `<title>Athera</title>`, Athera logo + favicon 200. Checks before merge: `make lint` ✅, `make test` 0 failed / 0 errors of 16.
- 2026-12-08 Lead intake live (website v0.1.2 → `athera_lead_intake`, first lead id 1 visible under CRM → Leads). Fix: leads were assigned to the public user → created with `user_id` False; check: test asserts unassigned (failed before, `res.users(3,)`), `make test` 0 failed of 15, `make lint` ok.
- 2026-12-07 `athera_subscription` 20.0.1.0.0 + image + deploy/erp; `make lint` ✅, `make test` ✅ (12 tests, 0 failed/error, incl. full lifecycle scenario)
- VPS: `install.sh v0.1.0` (bootstrap image) → DB `athera_erp` initialised, 86 modules, IDR/ID/chart `id`; https://erp.athera-digital.com 200

**Next:**
1. Roll out `athera_insight` in `athera_erp`: install, set `athera_insight.tenant` + `athera_insight.sso_key` (= Insight `INSIGHT_SSO_KEY_<SLUG>`), add users to the group.

**Blockers / questions:**
- none

## History (last 3 sessions)
- 2026-12-07 Phase 5 build (athera-infra PROGRESS has the check table).
