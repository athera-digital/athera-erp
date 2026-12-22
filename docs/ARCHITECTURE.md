# Architecture

## Overview
```
browser → Cloudflare → Traefik (file provider: erp.yml, Host erp.athera-digital.com)
        → athera-erp (Odoo 20, workers 2, cron 1) → platform PostgreSQL (DB athera_erp, role athera_erp)
```
Image `athera-erp` = `athera-odoo` base (official `odoo:20.0` + shared addons) + `addons/` (`athera_subscription`; glue `athera_subscription_helpdesk` auto-installs with `athera_helpdesk`: segment SLA).
Dedicated instance: `db_name`/`dbfilter` pinned to `athera_erp`.

## Services
| Service | Tech | Port | Notes |
|---|---|---|---|
| athera-erp | Odoo 20 | 8069 http, 8072 websocket (proxy network, alias `athera-erp`) | no host port; runtime `/srv/athera/internal/erp` |

Installed: athera_base, l10n_id (chart `id`, company currency IDR), contacts, crm, sale_management, account, project, athera_subscription.

## athera_subscription
| Model | Purpose |
|---|---|
| `product.template` (+`athera_license_type`, `athera_period`, `athera_maintenance_product_id`, `athera_app_url`) | subscription (monthly/quarterly/yearly) or perpetual license (+ optional yearly maintenance product, auto-added as a contract line) |
| `athera.subscription` / `athera.subscription.line` | contract: partner, lines (product, qty, price, period, next invoice date), state `draft → active → grace → suspended → terminated`, client instance |
| `athera.client.instance` | registry: slug (unique), mode, DB names, domains, modules, SFTP user, repo URL, status, `account_key_hash` (system group only) |

Daily cron `athera_subscription.ir_cron_subscription_daily` → `athera.subscription._cron_daily()`, per company:
1. one **draft** invoice per due contract (`active`/`grace`), covering every line due today; lines advance by their period (`once` = perpetual, invoiced once);
2. reminders (template `mail_template_payment_reminder`) for posted unpaid invoices 7 days before, on, and 1 day after the due date;
3. `active` + overdue invoice → `grace` (date stored); 14 days in grace → `suspended` (records only, no infra action);
   no overdue invoice left → `active` (also immediately on payment via `account.move._invoice_paid_hook`).

Groups: Subscriptions / User (create, edit, no delete), Manager (all + configuration). Multi-company restrictions on all three models.

## Client account API ("Akun Athera")
`POST /athera/account/v1` (JSON-RPC body `{"jsonrpc":"2.0","method":"call","params":{}}`), header `X-Athera-Account-Key: <key>`.
The instance is found by `sha256(key)` = `account_key_hash` (archived instances refused); the key itself is stored only in the
client's Odoo (`athera_account` in athera-odoo-shared); set/rotate both with `deploy/erp/account-key.sh <slug>`. Read-only result: `client` (name, email, phone, address, VAT),
`instance` (slug, mode, status, domains), `subscriptions` (non-draft, with lines: product, code, period, qty, price, subtotal,
`app_url`), `invoices` (posted customer invoices/credit notes of the client, newest 50). Wrong/missing key → `{"error": "forbidden"}`.

## Client instance registry API (for Phase 6 scripts)
External JSON-RPC at `https://erp.athera-digital.com/jsonrpc` (or XML-RPC `/xmlrpc/2/object`), DB `athera_erp`,
as a dedicated integration user in group *Subscriptions / User* (create it when Phase 6 wires this; use an API key as password):
```json
{"jsonrpc": "2.0", "method": "call", "params": {"service": "object", "method": "execute_kw",
 "args": ["athera_erp", <uid>, "<api key>", "athera.client.instance", "create",
          [{"slug": "acme", "mode": "shared", "db_names": "acme_prod", "domains": "acme.athera-digital.com",
            "sftp_user": "acme", "status": "active"}]]}}
```
Upsert by `search [["slug","=","acme"]]` then `write`. `uid` comes from `common.authenticate`.

## Data
Filestore `/srv/athera/internal/erp/data` (in restic backups); DB `athera_erp` in the platform cluster (`pg_dump` nightly).

## Deploy
Local: `make dev` / `make test` · Image: tag `v*` → GHCR `athera-erp:<tag>` → `athera-deploy erp <tag>` (repo variable `APP=erp`).
First install on the VPS (role, DB, odoo.conf, module install, admin password): `sudo deploy/erp/install.sh <tag>`.
