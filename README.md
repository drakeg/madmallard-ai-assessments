# Mad Mallard AI Assessments

[![License](https://img.shields.io/github/license/drakeg/madmallard-ai-assessments)](https://github.com/drakeg/madmallard-ai-assessments/blob/main/LICENSE)


<!-- madmallard-badges:start -->
[![Docker](https://img.shields.io/badge/Docker-2496ED?logo=docker&logoColor=white)](https://docs.docker.com/) [![Docker Compose](https://img.shields.io/badge/Docker%20Compose-2496ED?logo=docker&logoColor=white)](https://docs.docker.com/compose/) [![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/) [![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)](https://www.python.org/) [![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1?logo=postgresql&logoColor=white)](https://www.postgresql.org/)

[![ci](https://github.com/drakeg/madmallard-ai-assessments/actions/workflows/ci.yml/badge.svg)](https://github.com/drakeg/madmallard-ai-assessments/actions/workflows/ci.yml) [![Issues](https://img.shields.io/github/issues/drakeg/madmallard-ai-assessments)](https://github.com/drakeg/madmallard-ai-assessments/issues) [![Pull requests](https://img.shields.io/github/issues-pr/drakeg/madmallard-ai-assessments)](https://github.com/drakeg/madmallard-ai-assessments/pulls)
<!-- madmallard-badges:end -->

Self-hosted, consent-first business assessment platform for Mad Mallard Solutions.

## Modules
1. **Time Leak** — import approved ActivityWatch summaries, rank time sinks, recommend automation.
2. **AI Visibility** — collect repeatable Elmo brand/competitor observations, with source and model metadata.
3. **Lead Response** — authorized Browser Use synthetic journeys and response-time evidence.

## Offer catalog
The `/api/offers` endpoint exposes proposed assessment prices and optional monitoring prices as **unvalidated hypotheses**, not customer commitments. No billing or automated assessment execution is enabled.

## Operator API (Sprint 1)
Create a strong `OPERATOR_API_KEY` in `.env` before starting Docker Compose. The endpoints `POST /api/customers`, `GET /api/customers`, `POST /api/assessments`, `GET /api/assessments` and `POST /api/assessments/{id}/close` require `X-Operator-Key`. The API stores a customer, an explicitly authorized scope and authorization reference; it does **not** run automated tests or collect customer data.

PostgreSQL persists to a named Docker volume; do not run `docker compose down -v` on a populated deployment. This is still a prototype: single operator key, no per-customer RBAC or migrations. Keep on a trusted LAN/VPN only.

## Quick start
```sh
cp .env.example .env
docker compose up --build -d
curl http://localhost:8096/health
```
Web UI: `http://<your-mac-lan-ip>:8096/` (LAN-bound by default; use firewall/VPN as appropriate).

## Scope
Sprint 0 is a functional foundation, **not** a production-ready autonomous assessment engine. Do not conduct mystery-shop submissions, collect employee activity, or scrape third-party systems without written authorization. See `docs/SECURITY.md`.

## Development
```sh
python3 -m pip install -r requirements-dev.txt
python3 -m pytest -q
```
See [SPRINTS.md](SPRINTS.md), [BACKLOG.md](BACKLOG.md), [AGENTS.md](AGENTS.md), [CONTRIBUTING.md](CONTRIBUTING.md), [RELEASES.md](RELEASES.md).

## Database upgrade safety
Keep PostgreSQL 17 for existing volumes. Before a major upgrade, create a logical backup with `pg_dump`, restore into a separate target-version volume, verify records and application workflows, and retain the original volume for rollback. Never run `docker compose down -v` against existing data. Automated PostgreSQL major upgrades are disabled pending migration verification.

## Installation branding (preview)
Open `/branding` to configure the public company name and accent color using the operator key. Settings persist in the database. This preview is for one organization per installation; do not use it as a shared multi-tenant service. Use HTTPS before transmitting operator credentials over an untrusted network. Logos, custom domains, branded reports and tenant isolation are future work.

## Operator workspace preview
Open `/operator` to unlock customer and assessment management with the existing operator key. Create customers, create consent-scoped assessments, view history and close assessments. The key stays in page memory and is cleared on lock/reload. Use HTTPS on untrusted networks. This is not yet individual account authentication or tenant isolation.

## Assessment record exports
Authorized operators can GET `/api/assessments/{id}/export` with the operator key to download a branded printable HTML administrative record. It contains scope, consent reference, status and recorded history, not assessment findings. Handle exports as confidential customer data.

From `/operator`, unlock the workspace and select **Download record** beside an assessment. The browser downloads the protected HTML record without putting the operator key in the URL. Treat the downloaded file as confidential.
