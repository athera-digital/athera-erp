# Standard contract — CI and Claude only ever call these targets.
.PHONY: setup dev lint test build up down logs

IMAGE ?= ghcr.io/athera-digital/athera-erp
TAG ?= dev
# Production module set (deploy/erp/install.sh installs the same list).
MODULES := athera_base,l10n_id,contacts,crm,sale_management,account,project,athera_subscription,athera_lead_intake,athera_helpdesk
RUFF := docker run --rm -v "$(CURDIR)":/src -w /src ghcr.io/astral-sh/ruff:0.17.6
COMPOSE := IMAGE=$(IMAGE) TAG=$(TAG) docker compose --profile local

setup:   ## nothing to install on the host: everything runs in containers
	@echo "n/a"

dev: build   ## local Odoo on http://127.0.0.1:8069 (db "dev")
	$(COMPOSE) run --rm --service-ports odoo -d dev -i athera_base --stop-after-init
	$(COMPOSE) run --rm --service-ports odoo -d dev -i $(MODULES) --dev=reload,xml

lint:    ## ruff lint + format check
	$(RUFF) check .
	$(RUFF) format --check .

test: build   ## install the Athera addons in a throwaway DB and run their tests
	$(COMPOSE) run --rm odoo -d test -i athera_subscription,athera_lead_intake,athera_onboarding_sso,athera_subscription_helpdesk --test-enable --test-tags /athera_subscription,/athera_lead_intake,/athera_onboarding_sso,/athera_subscription_helpdesk \
		--log-level=test --stop-after-init; \
		rc=$$?; $(COMPOSE) down -v; exit $$rc

build:   ## build the athera-erp image
	docker build -t $(IMAGE):$(TAG) .

up:
	$(COMPOSE) up -d

down:
	$(COMPOSE) down -v

logs:
	$(COMPOSE) logs -f
