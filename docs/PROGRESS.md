# Progress

## Current
**Done:**
- 2026-12-08 Lead intake live (website v0.1.2 → `athera_lead_intake`, first lead id 1 visible under CRM → Leads). Fix: leads were assigned to the public user → created with `user_id` False; check: test asserts unassigned (failed before, `res.users(3,)`), `make test` 0 failed of 15, `make lint` ok.
- 2026-12-07 `athera_subscription` 20.0.1.0.0 + image + deploy/erp; `make lint` ✅, `make test` ✅ (12 tests, 0 failed/error, incl. full lifecycle scenario)
- VPS: `install.sh v0.1.0` (bootstrap image) → DB `athera_erp` initialised, 86 modules, IDR/ID/chart `id`; https://erp.athera-digital.com 200

**Next:**
1. Release `v0.1.0` (GHCR) and deploy with `athera-deploy erp v0.1.0`.

**Blockers / questions:**
- none

## History (last 3 sessions)
- 2026-12-07 Phase 5 build (athera-infra PROGRESS has the check table).
