# VEXORIANT Industrial AI — Future Platform Blueprint

**Product direction:** an industrial intelligence control tower that helps plant teams understand asset condition, anticipate maintenance needs, reduce energy waste and coordinate work — without pretending to replace certified safety systems.

## Product principles

1. **Truth before intelligence.** Every value carries its origin, timestamp, unit and quality state. Demo, estimated and measured values are never mixed.
2. **Human decision authority.** Recommendations support operators and engineers. They do not directly control PLCs, drives, breakers, robots or other machinery.
3. **Explainable by default.** Every alert and recommendation shows the measurement, configured limit, time window and reason.
4. **Plant isolation.** Every query, export, alert and background job is scoped to the user's authorised plant(s).
5. **Resilient at the edge.** Gateways buffer readings during connectivity loss and retry with idempotent event identifiers.
6. **Deployable in stages.** Core monitoring works before advanced ML, digital twins or external integrations are introduced.

## Future control-tower experience

### 1. Operations overview
- Plant selector with site status, connectivity and last successful ingestion.
- Asset health distribution, open critical alerts, overdue work orders and energy KPIs.
- A clear data-quality banner: Live, Delayed, Offline, Demo or No assets configured.
- Time-range controls and drill-down from plant → production line → asset → sensor.
- Saved views for operators, maintenance teams and plant leadership.

### 2. Asset digital thread
- Asset identity, manufacturer/model, serial number, installation date and criticality.
- Sensor inventory with unit, sampling interval, calibration date and quality state.
- Maintenance history, work orders, parts, downtime and operator notes.
- Document attachments for manuals, inspection reports and wiring diagrams.
- QR code asset lookup for technicians on mobile devices.

### 3. Condition intelligence
- Baseline rules first: threshold, rate-of-change, persistence and sensor-staleness checks.
- Explainable anomaly detection with confidence, evidence window and model version.
- Model evaluation by asset family using labelled historical failures.
- Drift, false-positive and false-negative monitoring before production promotion.
- Remaining-useful-life estimates only after validation against real maintenance outcomes.

### 4. Maintenance command center
- Work-order lifecycle: Open → Assigned → In progress → Blocked → Completed.
- Priority, due date, technician, checklist, downtime and completion evidence.
- Recurring preventive-maintenance schedules and escalation rules.
- Parts consumption and asset maintenance cost history.
- Mobile-first technician workflow with offline draft capture.

### 5. Energy and sustainability
- Meter hierarchy for plant, line and major assets.
- kWh, demand, power factor and energy-per-unit KPIs where source data exists.
- Peak-demand and abnormal-consumption alerts.
- Shift/day/month comparisons with transparent calculation definitions.
- Emissions estimates only when an explicit, versioned emissions factor is configured.

### 6. Fleet analytics
- Compare equivalent assets across plants using normalised operating context.
- Pareto views for downtime, alert causes and maintenance spend.
- Scheduled CSV/PDF reports and auditable exports.
- Natural-language questions may be added later, but answers must cite the underlying plant data and respect the same access controls.

## Target architecture

```text
Sensors / PLC read-only taps
        ↓
Site edge gateway (OPC UA / Modbus / MQTT adapters)
        ↓
Durable local buffer + validation + device identity
        ↓ TLS, signed credentials, replay protection
Ingestion API → event queue → validation / deduplication
        ↓
Time-series storage + relational asset / work-order data
        ↓
Rules engine → alerts → maintenance workflow
        ↓
Analytics / validated ML services
        ↓
Web control tower + technician mobile experience
```

### Platform layers

- **Experience:** React web app, responsive technician experience, accessible charts and role-specific workspaces.
- **API:** FastAPI with versioned contracts, pagination, idempotency, rate limits and structured errors.
- **Identity:** Supabase Auth; server-side role and plant membership checks on every protected operation.
- **Data:** PostgreSQL for assets, users, alerts and work orders; partitioned telemetry strategy as volume grows.
- **Ingestion:** per-gateway credentials, rotation, replay protection, schema validation and durable retry.
- **Intelligence:** versioned rules and model registry; inference metadata stored alongside every result.
- **Operations:** structured logs, metrics, tracing, backups, restore drills and incident runbooks.

## Delivery sequence

| Release | Focus | Exit criteria |
|---|---|---|
| R1 — Trustworthy core | Real asset register, live/stale/offline states, alert and work-order workflows | No simulated values shown as measured; plant-scope tests pass |
| R2 — Edge foundation | Gateway identity, buffered ingestion, deduplication, device health | Disconnect/reconnect and replay tests pass |
| R3 — Operational intelligence | Configurable rules, trend analysis, alert acknowledgement and escalation | Every alert is traceable to source readings and rule version |
| R4 — Maintenance | Assignments, checklists, preventive schedules and downtime | Full work-order lifecycle and audit trail work |
| R5 — Energy | Meter hierarchy, energy KPIs and reports | Units, formulas and source provenance are visible |
| R6 — Validated AI | Asset-family models, model registry, drift and evaluation | Independent validation and human approval before release |
| R7 — Multi-site scale | Fleet analytics, tenant controls, integrations and resilience | Security review, load tests, backup restore and incident drill pass |

## Security and industrial safety gates

- Keep Supabase service-role credentials, gateway secrets and signing keys server-side only.
- Use least-privilege roles and test cross-plant access denial for every endpoint.
- Add audit events for role changes, asset changes, rule changes, acknowledgements and work-order transitions.
- Use TLS, credential rotation, replay protection and rate limiting for gateway traffic.
- Treat sensor values as untrusted input; validate ranges, timestamps, units and device identity.
- Keep the platform read-only toward OT systems. No remote start/stop, setpoint writes, interlock bypass or safety-system commands.
- Do not label a threshold score as a trained prediction. Show model type, version, evaluation status and evidence.
- Require site engineering, cybersecurity and functional-safety review before any operational deployment.

## Current implementation boundary

The existing repository is a working foundation: React/Vite frontend, FastAPI backend, Supabase-backed identity and data model, telemetry ingestion endpoint, threshold-based anomaly baseline, alerts and maintenance APIs.

It is **not yet** a complete industrial deployment. The current dashboard has a demo simulation mode; real telemetry requires registered equipment and a configured read-only gateway. The current anomaly endpoint is a transparent threshold baseline, not a trained predictive-failure model. No physical sensor, PLC, gateway, safety certification or validated ML model is included.

The next engineering priority should be the R1 trust layer: eliminate ambiguity between demo and measured data, expose freshness and connectivity clearly, complete asset/alert/work-order workflows, and add automated plant-isolation tests before expanding into advanced AI.
