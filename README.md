# VEXORIANT Industrial AI

**Smart Industries. Predictive Intelligence.**

An industrial asset-monitoring platform with a React dashboard, FastAPI backend foundation and Supabase/PostgreSQL data model.

## Live website
**[Open VEXORIANT Industrial AI](https://vexoriant-industrial-ai.vercel.app)**

GitHub repository: [dhayanithin2007/vexoriant-industrial-ai](https://github.com/dhayanithin2007/vexoriant-industrial-ai)

## Product direction
The long-term product blueprint is documented in [docs/FUTURE_PLATFORM.md](docs/FUTURE_PLATFORM.md): a trustworthy industrial control tower for asset intelligence, maintenance, energy and multi-site operations.

## V1–V7 roadmap
See [docs/ROADMAP_V1_V7.md](docs/ROADMAP_V1_V7.md) for the current implementation stages. The future platform blueprint separates shipped foundations from proposed capabilities.

| Version | Scope |
|---|---|
| V1 | Core dashboard, plant/equipment foundation, auth and API |
| V2 | Sensor ingestion and time-series telemetry |
| V3 | Anomaly detection and condition intelligence |
| V4 | Maintenance work orders and assignments |
| V5 | Analytics, history and reporting foundations |
| V6 | Alert rules, acknowledgement and integrations |
| V7 | Multi-plant roles, audit foundation and production hardening |

## Frontend
```bash
npm install
cp .env.example .env
npm run dev
```
Set `VITE_API_URL` to the deployed FastAPI base URL. The current dashboard still includes a local simulated-data mode; the API client in `src/lib/api.ts` is the integration layer for authenticated pages.

## Backend
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
# Copy .env.example to .env and set the secrets
uvicorn app.main:app --reload --port 8000
```
API docs: `http://localhost:8000/docs`; health check: `http://localhost:8000/health`.

## Database and authentication
1. Create a Supabase project.
2. Run [supabase/migrations/001_initial_schema.sql](supabase/migrations/001_initial_schema.sql) in the Supabase SQL editor.
3. Set backend environment variables from [backend/.env.example](backend/.env.example).
4. Set frontend variables from [.env.example](.env.example).
5. Create the first user in Supabase Auth and assign an appropriate role/plant in `public.profiles`.

## Sensor ingestion
Send JSON to `POST /api/v1/ingest/telemetry` with header `X-Ingest-Key: YOUR_INGEST_API_KEY`:
```json
{
  "equipment_id": "SUPABASE_EQUIPMENT_UUID",
  "temperature_c": 72.5,
  "vibration_mm_s": 2.4,
  "current_a": 11.8,
  "voltage_v": 415,
  "source": "edge-gateway"
}
```

## Deployment
- Frontend: Vercel (Vite build: `npm run build`, output: `dist`).
- Backend: Docker host. A Render blueprint is provided at `backend/render.yaml`.
- Database/Auth: Supabase.
- Configure `CORS_ORIGINS` with the exact frontend domain.

## Important limitations and safety
- Existing browser dashboard telemetry is simulated until the UI is connected to a real sensor gateway/API.
- The current anomaly endpoint is an explainable threshold baseline, **not a trained predictive-failure model**. Do not use it for safety-critical decisions.
- Do not connect industrial control actions or write commands to PLCs from this dashboard. Use read-only monitoring and a safety-reviewed OT gateway.
- The backend service-role key and ingestion key must never be exposed in frontend code or committed to Git.
- Before production, complete plant-scope authorization tests, rate limiting, automated tests, monitoring, backup/restore drills, retention policy and a security review.


## Live telemetry activation

The dashboard now has an authenticated monitoring-snapshot integration. When the FastAPI service, Supabase database and a signed-in user are configured, the frontend requests the latest stored reading for each authorised asset every 5 seconds. If the backend or sensor data is unavailable, the interface explicitly stays in DEMO SIMULATION mode instead of presenting generated values as real sensor readings.

### Required deployment configuration
1. Create a Supabase project and run supabase/migrations/001_initial_schema.sql in its SQL Editor.
2. Deploy the FastAPI service using backend/render.yaml from the repository. Configure SUPABASE_URL, SUPABASE_ANON_KEY, SUPABASE_SERVICE_ROLE_KEY, INGEST_API_KEY and CORS_ORIGINS as private service environment variables.
3. In Vercel project settings, add VITE_API_URL (the deployed API base URL), VITE_SUPABASE_URL and VITE_SUPABASE_ANON_KEY for Production and Preview, then redeploy.
4. Create the first Supabase Auth account, create a plant and equipment records, then assign the account a role and plant in public.profiles.
5. Connect a read-only sensor gateway to POST /api/v1/ingest/telemetry using the private X-Ingest-Key. Send validated readings with the equipment UUID and timestamp.

The API health endpoint reports whether database and authentication configuration is present. The dashboard switches to live sensor mode only after it receives stored telemetry through the authenticated snapshot endpoint. No physical sensor, PLC or gateway is included in this repository, so real-world readings begin only after that equipment is installed and configured.

The 5-second refresh is near-real-time polling, not a hard real-time control system. This platform is for read-only monitoring; never use it to issue safety-critical PLC commands. The anomaly check remains a transparent threshold baseline, not a trained predictive-failure model.


## API key management
Personal API keys can be created, listed and revoked through the authenticated backend. Keys are returned only once and stored as SHA-256 hashes. See [docs/API_KEYS.md](docs/API_KEYS.md) for the setup and request examples.
