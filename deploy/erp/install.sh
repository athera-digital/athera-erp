#!/usr/bin/env bash
# One-time (idempotent) VPS bootstrap of the Athera ERP runtime. Run from a checkout as root:
#   sudo deploy/erp/install.sh <image tag>
# Creates the Postgres role + DB athera_erp, odoo.conf with a generated admin_passwd, installs the
# module set into the DB (first run only, with a generated admin login password), adds the deploy
# allowlist entry and starts the instance. Never prints secrets.
set -euo pipefail

tag=${1:?usage: install.sh <image tag>}
src=$(cd "$(dirname "$0")" && pwd)
dir=/srv/athera/internal/erp
creds=/home/athadmin/CREDENTIALS.md
odoo_uid=100   # user "odoo" in the official image
db=athera_erp
# Same list as MODULES in the Makefile; athera_base first so the company is Indonesian (IDR) before account.
modules=l10n_id,contacts,crm,sale_management,account,project,athera_subscription,athera_lead_intake,athera_helpdesk

[[ $EUID -eq 0 ]] || { echo "run as root" >&2; exit 1; }
install -d -m 755 "$dir"
install -d -m 700 -o "$odoo_uid" "$dir/data"
install -d -m 700 "$dir/secrets"
install -m 644 "$src/compose.yaml" "$dir/compose.yaml"

athera-db-role athera_erp "$db"
install -m 400 -o "$odoo_uid" /srv/athera/platform/postgres/roles/athera_erp.password "$dir/secrets/db_password"

if [[ ! -f $dir/odoo.conf ]]; then
  pw=$(openssl rand -base64 32 | tr -d '/+=\n' | cut -c1-32)
  (umask 077; sed "s/__ADMIN_PASSWD__/$pw/" "$src/odoo.conf.example" >"$dir/odoo.conf")
  chown "$odoo_uid" "$dir/odoo.conf"
  # shellcheck disable=SC2016  # literal Markdown backticks
  printf -- '- athera-erp master admin_passwd (%s): `%s`\n' "$(date +%F)" "$pw" >>"$creds"
  echo "odoo.conf created (admin_passwd in $creds)"
fi

grep -q '^erp ' /srv/athera/deploy-allowlist || echo "erp $dir" >>/srv/athera/deploy-allowlist

# No secrets here; must be readable by `deploy` (athera-deploy runs compose as that user).
printf 'IMAGE_TAG=%s\n' "$tag" >"$dir/.env"
chmod 644 "$dir/.env"

cd "$dir"
if [[ ! -f $dir/.initialized ]]; then
  docker compose run --rm odoo -d "$db" -i athera_base --stop-after-init
  docker compose run --rm odoo -d "$db" -i "$modules" --stop-after-init
  pw=$(openssl rand -base64 32 | tr -d '/+=\n' | cut -c1-24)
  # Replace Odoo's default admin/admin login. The password reaches the container as a short-lived
  # file (uid 100, 400), never on a command line or in the environment.
  install -m 400 -o "$odoo_uid" /dev/null "$dir/secrets/admin_login"
  printf '%s' "$pw" >"$dir/secrets/admin_login"
  docker compose run --rm -T -v "$dir/secrets/admin_login:/run/admin_login:ro" odoo odoo shell -d "$db" <<'PY'
env.ref("base.user_admin").password = open("/run/admin_login").read()
env.ref("base.main_company").name = "Athera Digital Solution"
env.cr.commit()
PY
  rm -f "$dir/secrets/admin_login"
  # shellcheck disable=SC2016  # literal Markdown backticks
  printf -- '- athera-erp login (%s): user `admin`, password `%s` (https://erp.athera-digital.com)\n' \
    "$(date +%F)" "$pw" >>"$creds"
  touch "$dir/.initialized"
  echo "database $db initialised (admin login in $creds)"
fi

docker compose up -d
echo "erp up with tag $tag"
