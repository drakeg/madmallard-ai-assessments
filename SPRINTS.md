# Sprint plan

Cadence: two-week sprints. Each sprint ends with demo, test evidence, review and backlog refinement.

## Sprint 0 — Foundation (completed; security review continues in Sprint 1)
- [x] Create repository, architecture, product scope and contributor guidance
- [x] Docker Compose, health endpoint, initial dashboard and CI
- [ ] Verify Docker environment on LAN and record smoke-test evidence
- [x] Adopt centralized README badges and CI badge validation
- [ ] Threat model and data retention review

## Sprint 1 — Customers and assessments (in progress)
- [x] Preserve PostgreSQL 17 volume compatibility and disable automatic database major upgrades
- [ ] Rehearse logical backup and restore into an isolated target-version volume
- [x] PostgreSQL Compose service with persistent volume
- [x] API-key-protected customer and assessment CRUD foundation
- [x] Require scope and authorization reference when creating an assessment
- [ ] Authenticated operator GUI, migrations, audit history and role-based access
- Customer records, authorized scope, assessment lifecycle, role-based access, migrations and tests
- Acceptance: authenticated operator can create, list, close and export assessments with audit history

- [ ] P0: organization-scoped branding settings, unified shell/login, tenant isolation and branding preview; verify two organizations cannot access each other's settings or records.
- [ ] Review upstream licenses and redistribution/attribution obligations before bundling each engine.

## Sprint 2 — Time Leak
- ActivityWatch local import/aggregation, opt-in consent, redaction, time-sink scoring
- Acceptance: deterministic top-five findings from approved sample data with provenance

## Sprint 3 — AI Visibility
- Elmo adapter, reproducible prompts, competitor cohorts, citations, scheduled snapshots
- Acceptance: compare model-specific visibility across two dates without inventing rankings

## Sprint 4 — Lead Response
- Browser Use adapter for explicitly authorized sandbox journeys, seeded identities, response-time measurement
- Acceptance: seven-day test campaign with idempotent runs, evidence and cleanup

## Sprint 5 — Commercial operations
- Branded client portal, PDF reports, proposals, emails, custom domain configuration and export templates
- PDF proposals, pricing templates, client approval, monthly monitoring, alerts, billing handoff
- Acceptance: human-approved report and recurring monitoring workflow

## Sprint 6 — Hardening and release
- RBAC, encryption, backups/restore drills, observability, accessibility, security audit and versioned release

## Sprint 1 implementation increment
- [x] Operator workspace preview using existing API key: customer creation, assessment creation, listing, closure and history.
- [x] Branded HTML administrative record export API and workspace download control.
- [ ] Browser end-to-end verification, individual database-backed accounts, role delegation and native PDF findings reports.
