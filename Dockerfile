# athera-erp: Athera's own ERP = athera-odoo base image + athera_subscription.
FROM ghcr.io/athera-digital/athera-odoo:20.0-0.1.0@sha256:5ff7baf87c78d15b4b8b9a820e064c29e9c6d58d45761c3f0bd219046bcf6546

LABEL org.opencontainers.image.source="https://github.com/athera-digital/athera-erp"

COPY addons /mnt/extra-addons
COPY odoo.conf /etc/odoo/odoo.conf
