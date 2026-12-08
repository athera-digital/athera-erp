# athera-erp

Athera's own ERP: Odoo Community 20 plus the `athera_subscription` module (brief §5).

## Stack
Odoo Community 20.0 (`athera-odoo:20.0-0.2.0` base, official `odoo:20.0-20261203`) · PostgreSQL 17 (platform cluster) · ruff 0.17.6.

## Commands (the only ones you need)
| Task | Command |
|---|---|
| First setup | `make setup` |
| Run locally | `make dev` |
| Lint / format | `make lint` |
| Tests | `make test` |
| Build images | `make build` |
| Start / stop stack | `make up` / `make down` |

## Folder map
- `addons/athera_subscription/` — the ERP module (models, security, data, views, tests)
- `deploy/erp/` — VPS runtime: compose, odoo.conf.example, install.sh
- `docs/` — PROGRESS, DECISIONS, ARCHITECTURE
- `.github/workflows/` — ci.yml, deploy.yml

## Project-specific rules
- Athera platform rules: `~/work/athera/CLAUDE.md` and `athera-infra/docs/DECISIONS.md` (one shared Postgres, no per-project DB service, Odoo 20 only).
- Odoo 20 API differs from older versions (`ir.access`, `res.groups.privilege`, `<list>`, `models.Constraint`): check the 20.0 image source before writing.
- Deploy = `deploy.yml` → forced command `athera-deploy <app> <tag>` on the VPS; set repo variable `APP` to enable.

## Environments
- Local: docker compose · Staging: `staging` branch → VPS staging · Production: tag `v*` → VPS prod (manual approval)
