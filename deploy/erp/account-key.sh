#!/usr/bin/env bash
# account-key.sh — connect a client's "Akun Athera" page (athera_account) to Athera ERP.
# Usage: deploy/erp/account-key.sh <slug> [client-container] [client-db]
#        (defaults odoo-shared-odoo-1 <slug>_prod; run as athadmin, docker group)
# Generates a new random key: Athera ERP stores only its SHA-256 on athera.client.instance <slug>, the client DB
# stores the key in system parameter athera_account.key. The key is never printed. Re-run = rotate.
set -euo pipefail
SLUG=${1:?slug required}
CLIENT_CONTAINER=${2:-odoo-shared-odoo-1} CLIENT_DB=${3:-${SLUG}_prod}
[[ $SLUG =~ ^[a-z0-9]{2,30}$ ]] || { echo "account-key: bad slug" >&2; exit 1; }
key=$(openssl rand -hex 32)
hash=$(printf '%s' "$key" | sha256sum | cut -d' ' -f1)
shell() { docker exec -i "$1" /entrypoint.sh odoo shell -d "$2" --no-http --log-level=warn; }

echo "inst = env['athera.client.instance'].search([('slug', '=', '$SLUG')]); assert inst, 'no instance $SLUG'; inst.account_key_hash = '$hash'; env.cr.commit(); print('erp: hash set on', inst.slug)" |
  shell erp-odoo-1 athera_erp | grep '^erp:'
echo "assert env['ir.module.module'].search([('name', '=', 'athera_account'), ('state', '=', 'installed')]), 'athera_account not installed'; env['ir.config_parameter'].sudo().set_str('athera_account.key', '$key'); env.cr.commit(); print('client: key set in', env.cr.dbname)" |
  shell "$CLIENT_CONTAINER" "$CLIENT_DB" | grep '^client:'
