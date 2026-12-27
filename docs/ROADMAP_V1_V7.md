# VEXORIANT Industrial AI — V1 to V7

> This document tracks the current foundation. The forward-looking product vision and release exit criteria live in [FUTURE_PLATFORM.md](FUTURE_PLATFORM.md). Proposed capabilities are not represented as shipped features.

## V1 — Core platform
- Industrial dashboard, equipment register, plant workspace and responsive layout.
- Supabase Auth foundation, user profiles and role model.
- FastAPI health, identity, equipment and analytics endpoints.
- PostgreSQL schema and audit-log foundation.

## V2 — IoT and telemetry
- Authenticated gateway ingestion endpoint using a separate device key.
- Validated temperature, vibration, current, voltage and pressure readings.
- Time-series indexes and equipment threshold configuration.
- Alert creation when configured limits are crossed.

## V3 — AI and condition intelligence
- Baseline anomaly/risk endpoint with an explanation and explicit model metadata.
- Current baseline is transparent threshold analysis, not a trained failure model.
- Production ML work: collect labelled site data, train/evaluate per asset family, monitor drift, version models and validate false-positive/false-negative rates.
- Remaining useful life estimates are intentionally not claimed until validated data supports them.

## V4 — Maintenance operations
- Maintenance work-order schema and create/list APIs.
- Assignment, due dates, priority and status lifecycle.
- Future UI work: technician board, parts usage, downtime and completion notes.

## V5 — Analytics and reporting
- KPI summary endpoint and telemetry history API.
- Database supports historical charts and equipment comparisons.
- Future UI work: date filters, PDF reports, scheduled exports and energy/downtime KPIs.

## V6 — Alerts and integrations
- Alert list, acknowledge endpoint, configurable alert-rule schema and API.
- Device ingestion is protected by a separate gateway secret.
- Future integrations: email/SMS/WhatsApp providers, MQTT broker, OPC-UA/Modbus gateway and webhooks.

## V7 — Production readiness
- Multi-plant schema, user roles, RLS policies and audit-log table.
- Separate frontend and backend deployment, environment-based secrets and health check.
- Before production: enforce plant-scoped authorization on every API query, add automated tests, rate limits, observability, backups, retention policy, secrets rotation, incident response and security review.

## Deployment architecture
- Frontend: existing Vite/React app on Vercel.
- API: FastAPI container (Render blueprint included; other Docker hosts supported).
- Database/Auth: Supabase Postgres + Supabase Auth.
- Sensor devices: gateway posts to `POST /api/v1/ingest/telemetry` with `X-Ingest-Key`.
- Browser: calls API with a Supabase access token; only the Supabase anon key belongs in frontend environment variables.

## Required secrets
Backend: `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, `INGEST_API_KEY`, `CORS_ORIGINS`.
Frontend: `VITE_API_URL`, `VITE_SUPABASE_URL`, `VITE_SUPABASE_ANON_KEY`.

Never commit real secrets. The Supabase service-role key and sensor ingest key must remain server-side.
