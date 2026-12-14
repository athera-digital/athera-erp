# athera-erp: Athera's own ERP = athera-odoo base image + athera_subscription.
FROM ghcr.io/athera-digital/athera-odoo:20.0-0.7.0@sha256:7d9df051b76d571fe4073853eb0a06c09b3168193affa45ab192bc275da30fe3

LABEL org.opencontainers.image.source="https://github.com/athera-digital/athera-erp"

COPY addons /mnt/extra-addons
COPY odoo.conf /etc/odoo/odoo.conf
