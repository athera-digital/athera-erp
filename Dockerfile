# athera-erp: Athera's own ERP = athera-odoo base image + athera_subscription.
FROM ghcr.io/athera-digital/athera-odoo:20.0-0.2.0@sha256:8c5e8479b2f780bcbe775d864d76152381b5b0a5e82b5ee63c88ae437529c0ad

LABEL org.opencontainers.image.source="https://github.com/athera-digital/athera-erp"

COPY addons /mnt/extra-addons
COPY odoo.conf /etc/odoo/odoo.conf
