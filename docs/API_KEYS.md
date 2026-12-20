# VEXORIANT API keys

The FastAPI backend supports personal API keys for server-to-server access.

## Create a key
1. Sign in to the VEXORIANT Industrial AI app.
2. Obtain a Supabase access token from the signed-in session.
3. Send a request to the backend:

```http
POST /api/v1/keys
Authorization: Bearer YOUR_SUPABASE_ACCESS_TOKEN
Content-Type: application/json

{"name":"My integration","expires_in_days":90}
```

The response contains `api_key` exactly once. Copy it into your server's secret manager. The database stores only its SHA-256 hash.

## Use a key
Send the key in the `X-API-Key` header to authenticated API routes:

```http
GET /api/v1/equipment
X-API-Key: vx_live_YOUR_SECRET
```

The API key inherits the owner's role and plant-level access restrictions. Do not put it in browser code, public repositories, screenshots, or client-side environment variables.

## Manage keys
- `GET /api/v1/keys` — list key metadata (never returns the secret).
- `POST /api/v1/keys` — create a key; requires a Supabase session.
- `DELETE /api/v1/keys/{id}` — revoke one of your keys; requires a Supabase session.

Keys default to 90-day expiry. Set `expires_in_days` to an integer from 1–365, or `null` for no expiry. Revoke and replace a key immediately if it is exposed.

## Database and deployment requirements
Apply `supabase/migrations/002_api_key_management.sql`. The private backend requires `SUPABASE_URL`, `SUPABASE_ANON_KEY`, and `SUPABASE_SERVICE_ROLE_KEY`. Never expose the service-role key in the frontend. Set `INGEST_API_KEY` separately for sensor-gateway ingestion.

## Free-tier note
The application code and API-key generation are free and open source. Hosting and database free plans have quotas, sleeping/pausing and resource limits. This does not provide free unlimited AI model inference.
