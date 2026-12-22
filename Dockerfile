# athera-erp: Athera's own ERP = athera-odoo base image + athera_subscription.
FROM ghcr.io/athera-digital/athera-odoo:20.0-0.21.0@sha256:0500983d5d5dfd73d686d49429c3855648b5ed94579ccaff41901acc48ee111e

LABEL org.opencontainers.image.source="https://github.com/athera-digital/athera-erp"

COPY addons /mnt/extra-addons
COPY odoo.conf /etc/odoo/odoo.conf
