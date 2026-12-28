# athera-erp: Athera's own ERP = athera-odoo base image + athera_subscription.
FROM ghcr.io/athera-digital/athera-odoo:20.0-0.23.0@sha256:2f8ab79bf4d0653e064b9696bd293e4a956fb1f4b9e31d44853085d5acaf541b

LABEL org.opencontainers.image.source="https://github.com/athera-digital/athera-erp"

COPY addons /mnt/extra-addons
COPY odoo.conf /etc/odoo/odoo.conf
