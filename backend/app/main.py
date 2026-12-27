from contextlib import asynccontextmanager
import asyncio
from datetime import datetime, timezone, timedelta
from typing import Any
import os
import secrets
import hashlib

import httpx
from fastapi import FastAPI, Depends, Header, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

SUPABASE_URL = os.getenv("SUPABASE_URL", "").rstrip("/")
SUPABASE_ANON_KEY = os.getenv("SUPABASE_ANON_KEY", "")
SUPABASE_SERVICE_ROLE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")
INGEST_API_KEY = os.getenv("INGEST_API_KEY", "")
CORS_ORIGINS = [x.strip() for x in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",") if x.strip()]

app = FastAPI(title="VEXORIANT Industrial AI API", version="1.0.0", description="Industrial asset monitoring, telemetry, alerts and maintenance API.")
app.add_middleware(CORSMiddleware, allow_origins=CORS_ORIGINS, allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

class TelemetryIn(BaseModel):
    equipment_id: str
    temperature_c: float = Field(ge=-40, le=250)
    vibration_mm_s: float = Field(ge=0, le=100)
    current_a: float | None = Field(default=None, ge=0, le=10000)
    voltage_v: float | None = Field(default=None, ge=0, le=100000)
    pressure_bar: float | None = Field(default=None, ge=0, le=10000)
    recorded_at: datetime | None = None
    source: str = "gateway"

class EquipmentIn(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    asset_type: str = Field(min_length=2, max_length=60)
    plant_id: str | None = None
    location: str | None = None
    serial_number: str | None = None
    temperature_limit_c: float = 85
    vibration_limit_mm_s: float = 6

class WorkOrderIn(BaseModel):
    equipment_id: str
    title: str = Field(min_length=3, max_length=160)
    description: str | None = None
    priority: str = "medium"
    due_at: datetime | None = None
    assigned_to: str | None = None

class AlertRuleIn(BaseModel):
    equipment_id: str
    metric: str
    operator: str = ">"
    threshold: float
    severity: str = "warning"
    enabled: bool = True

def db_headers(token: str | None = None) -> dict[str, str]:
    if not SUPABASE_URL or not SUPABASE_SERVICE_ROLE_KEY:
        raise HTTPException(503, "Database is not configured. Set SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY.")
    return {"apikey": SUPABASE_SERVICE_ROLE_KEY, "Authorization": f"Bearer {SUPABASE_SERVICE_ROLE_KEY}", "Content-Type": "application/json", **({"Prefer":"return=representation"} if token == "write" else {})}

async def db_request(method: str, table: str, *, params: dict[str, str] | None = None, body: Any = None):
    async with httpx.AsyncClient(timeout=15) as client:
        response = await client.request(method, f"{SUPABASE_URL}/rest/v1/{table}", headers=db_headers("write" if method in ("POST","PATCH","DELETE") else None), params=params, json=body)
    if response.status_code >= 400:
        raise HTTPException(response.status_code, f"Database request failed: {response.text[:400]}")
    return response.json() if response.content else []

async def current_user(authorization: str | None = Header(default=None), x_api_key: str | None = Header(default=None)):
    if x_api_key:
        if not SUPABASE_URL or not SUPABASE_SERVICE_ROLE_KEY:
            raise HTTPException(503, "API key authentication is not configured.")
        key_hash = hashlib.sha256(x_api_key.encode("utf-8")).hexdigest()
        keys = await db_request("GET", "api_keys", params={"key_hash": f"eq.{key_hash}", "revoked_at": "is.null", "select": "id,user_id,expires_at", "limit": "1"})
        if not keys:
            raise HTTPException(401, "Invalid or revoked API key.")
        key = keys[0]
        if key.get("expires_at") and datetime.fromisoformat(key["expires_at"].replace("Z", "+00:00")) <= datetime.now(timezone.utc):
            raise HTTPException(401, "API key has expired.")
        profiles = await db_request("GET", "profiles", params={"id": f"eq.{key['user_id']}", "select": "id,role,plant_id,full_name", "limit": "1"})
        if not profiles:
            raise HTTPException(403, "API key owner profile is unavailable.")
        profile = profiles[0]
        await db_request("PATCH", "api_keys", params={"id": f"eq.{key['id']}"}, body={"last_used_at": datetime.now(timezone.utc).isoformat()})
        return {"id": profile["id"], "role": profile["role"], "plant_id": profile.get("plant_id"), "full_name": profile.get("full_name"), "auth_method": "api_key"}
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(401, "Sign in with a Supabase access token or send X-API-Key.")
    if not SUPABASE_URL or not SUPABASE_ANON_KEY:
        raise HTTPException(503, "Authentication is not configured.")
    token = authorization.split(" ", 1)[1]
    async with httpx.AsyncClient(timeout=10) as client:
        response = await client.get(f"{SUPABASE_URL}/auth/v1/user", headers={"apikey":SUPABASE_ANON_KEY,"Authorization":f"Bearer {token}"})
    if response.status_code != 200:
        raise HTTPException(401, "Invalid or expired access token.")
    user = response.json()
    profiles = await db_request("GET", "profiles", params={"id":f"eq.{user['id']}","select":"id,role,plant_id,full_name"})
    profile = profiles[0] if profiles else {"id":user["id"],"role":"operator","plant_id":None}
    return {"id":user["id"],"email":user.get("email"),"role":profile["role"],"plant_id":profile.get("plant_id"),"full_name":profile.get("full_name"),"auth_method":"supabase"}

async def ensure_asset_access(user: dict, equipment_id: str):
    if user["role"] in ("owner", "admin"):
        return
    if not user.get("plant_id"):
        raise HTTPException(403, "Your profile is not assigned to a plant.")
    rows = await db_request("GET", "equipment", params={"id":f"eq.{equipment_id}","plant_id":f"eq.{user['plant_id']}","select":"id"})
    if not rows:
        raise HTTPException(404, "Equipment not found in your assigned plant.")

async def scoped_equipment_ids(user: dict):
    if user["role"] in ("owner", "admin"):
        return None
    if not user.get("plant_id"):
        raise HTTPException(403, "Your profile is not assigned to a plant.")
    rows = await db_request("GET", "equipment", params={"plant_id":f"eq.{user['plant_id']}","select":"id"})
    return [row["id"] for row in rows]

def require_roles(*roles):
    async def dependency(user=Depends(current_user)):
        if user["role"] not in roles:
            raise HTTPException(403, "Your account role does not permit this action.")
        return user
    return dependency

@app.get("/")
async def root():
    return {"service":"VEXORIANT Industrial AI API","version":"1.0.0","docs":"/docs","health":"/health"}

@app.get("/api/health")
@app.get("/health")
async def health():
    return {"status":"ok","database_configured":bool(SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY),"auth_configured":bool(SUPABASE_URL and SUPABASE_ANON_KEY),"timestamp":datetime.now(timezone.utc).isoformat()}

class APIKeyIn(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    expires_in_days: int | None = Field(default=90, ge=1, le=365)

@app.get("/api/v1/keys")
async def list_api_keys(user=Depends(current_user)):
    if user.get("auth_method") != "supabase":
        raise HTTPException(403, "Sign in with your account to manage API keys.")
    return await db_request("GET", "api_keys", params={"user_id": f"eq.{user['id']}", "select": "id,name,key_prefix,last_four,last_used_at,expires_at,revoked_at,created_at", "order": "created_at.desc"})

@app.post("/api/v1/keys")
async def create_api_key(payload: APIKeyIn, user=Depends(current_user)):
    if user.get("auth_method") != "supabase":
        raise HTTPException(403, "Sign in with your account to create API keys.")
    raw_key = "vx_live_" + secrets.token_urlsafe(32)
    key_hash = hashlib.sha256(raw_key.encode("utf-8")).hexdigest()
    expires_at = (datetime.now(timezone.utc) + timedelta(days=payload.expires_in_days)).isoformat() if payload.expires_in_days else None
    rows = await db_request("POST", "api_keys", body={"user_id": user["id"], "name": payload.name, "key_prefix": raw_key[:15], "key_hash": key_hash, "last_four": raw_key[-4:], "expires_at": expires_at})
    saved = rows[0] if rows else {}
    return {"id": saved.get("id"), "name": payload.name, "api_key": raw_key, "key_prefix": raw_key[:15], "last_four": raw_key[-4:], "expires_at": expires_at, "warning": "Copy this key now. It will not be shown again."}

@app.delete("/api/v1/keys/{key_id}")
async def revoke_api_key(key_id: str, user=Depends(current_user)):
    if user.get("auth_method") != "supabase":
        raise HTTPException(403, "Sign in with your account to revoke API keys.")
    rows = await db_request("PATCH", "api_keys", params={"id": f"eq.{key_id}", "user_id": f"eq.{user['id']}", "revoked_at": "is.null"}, body={"revoked_at": datetime.now(timezone.utc).isoformat()})
    if not rows:
        raise HTTPException(404, "API key not found or already revoked.")
    return {"revoked": True, "id": key_id}

@app.get("/api/v1/me")
async def me(user=Depends(current_user)):
    return user

@app.get("/api/v1/plants")
async def list_plants(user=Depends(current_user)):
    if user["role"] in ("owner","admin"):
        return await db_request("GET","plants",params={"select":"*","order":"created_at.desc"})
    if not user.get("plant_id"): return []
    return await db_request("GET","plants",params={"id":f"eq.{user['plant_id']}","select":"*"})

class PlantIn(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    site_code: str | None = Field(default=None, max_length=40)
    timezone: str = "Asia/Kolkata"

@app.post("/api/v1/plants")
async def create_plant(payload: PlantIn, user=Depends(require_roles("owner","admin"))):
    rows=await db_request("POST","plants",body=payload.model_dump())
    return rows[0] if rows else payload.model_dump()

@app.get("/api/v1/equipment")
async def list_equipment(user=Depends(current_user), plant_id: str | None = None):
    filters={"select":"*","order":"created_at.desc"}
    if user["role"] not in ("owner","admin"):
        if not user.get("plant_id"): raise HTTPException(403,"Your profile is not assigned to a plant.")
        filters["plant_id"]=f"eq.{user['plant_id']}"
    elif plant_id:
        filters["plant_id"]=f"eq.{plant_id}"
    return await db_request("GET","equipment",params=filters)

@app.post("/api/v1/equipment")
async def create_equipment(payload: EquipmentIn, user=Depends(require_roles("owner","admin","engineer"))):
    data=payload.model_dump()
    if user["role"] not in ("owner","admin"):
        if not user.get("plant_id"): raise HTTPException(403,"Your profile is not assigned to a plant.")
        data["plant_id"]=user["plant_id"]
    else:
        data["plant_id"]=data.get("plant_id") or user.get("plant_id")
    data.update({"created_by":user["id"]})
    rows=await db_request("POST","equipment",body=data)
    return rows[0] if rows else data

@app.get("/api/v1/telemetry")
async def telemetry(equipment_id: str, since_hours: int = Query(default=24, ge=1, le=720), limit: int = Query(default=500, ge=1, le=5000), user=Depends(current_user)):
    await ensure_asset_access(user, equipment_id)
    since=(datetime.now(timezone.utc)-timedelta(hours=since_hours)).isoformat()
    return await db_request("GET","telemetry",params={"select":"*","equipment_id":f"eq.{equipment_id}","recorded_at":f"gte.{since}","order":"recorded_at.desc","limit":str(limit)})

@app.post("/api/v1/ingest/telemetry")
async def ingest_telemetry(payload: TelemetryIn, x_ingest_key: str | None = Header(default=None)):
    if not INGEST_API_KEY or not x_ingest_key or not secrets.compare_digest(INGEST_API_KEY,x_ingest_key):
        raise HTTPException(401,"Invalid sensor gateway key.")
    equipment=await db_request("GET","equipment",params={"id":f"eq.{payload.equipment_id}","select":"id,name,temperature_limit_c,vibration_limit_mm_s"})
    if not equipment: raise HTTPException(404,"Equipment not found.")
    item=payload.model_dump(mode="json")
    item["recorded_at"]=(payload.recorded_at or datetime.now(timezone.utc)).isoformat()
    inserted=await db_request("POST","telemetry",body=item)
    row=inserted[0] if inserted else item
    asset=equipment[0]
    temp_limit=asset.get("temperature_limit_c") or 85
    vib_limit=asset.get("vibration_limit_mm_s") or 6
    exceeded = payload.temperature_c >= temp_limit or payload.vibration_mm_s >= vib_limit
    severity = "critical" if payload.temperature_c >= temp_limit*1.1 or payload.vibration_mm_s >= vib_limit*1.25 else "warning"
    asset_status = "critical" if exceeded and severity == "critical" else "warning" if exceeded else "healthy"
    await db_request("PATCH","equipment",params={"id":f"eq.{payload.equipment_id}"},body={"status":asset_status,"updated_at":datetime.now(timezone.utc).isoformat()})
    alert_event = None
    if exceeded:
        # The database function serializes updates per asset and keeps one open
        # threshold alert per asset, even when a gateway sends rapid samples.
        alert_event = await db_request(
            "POST",
            "rpc/upsert_threshold_alert",
            body={
                "p_equipment_id": payload.equipment_id,
                "p_severity": severity,
                "p_title": f"Sensor threshold exceeded: {asset['name']}",
                "p_message": (
                    f"Temperature {payload.temperature_c}°C (limit {temp_limit}°C), "
                    f"vibration {payload.vibration_mm_s} mm/s (limit {vib_limit} mm/s)."
                ),
            },
        )
    return {"accepted":True,"equipment_status":asset_status,"telemetry":row,"alert":alert_event}

@app.get("/api/v1/alerts")
async def list_alerts(status: str | None = None, limit: int = Query(default=100, ge=1, le=500), user=Depends(current_user)):
    params={"select":"*,equipment(name,asset_type)","order":"created_at.desc","limit":str(limit)}
    if status: params["status"]=f"eq.{status}"
    asset_ids=await scoped_equipment_ids(user)
    if asset_ids is not None:
        if not asset_ids: return []
        params["equipment_id"]="in.("+",".join(asset_ids)+")"
    return await db_request("GET","alerts",params=params)

@app.patch("/api/v1/alerts/{alert_id}/acknowledge")
async def acknowledge_alert(alert_id: str, user=Depends(require_roles("owner","admin","engineer","technician","operator"))):
    existing=await db_request("GET","alerts",params={"id":f"eq.{alert_id}","select":"id,equipment_id"})
    if not existing: raise HTTPException(404,"Alert not found.")
    await ensure_asset_access(user, existing[0]["equipment_id"])
    rows=await db_request("PATCH","alerts",params={"id":f"eq.{alert_id}"},body={"status":"acknowledged","acknowledged_by":user["id"],"acknowledged_at":datetime.now(timezone.utc).isoformat()})
    if not rows: raise HTTPException(404,"Alert not found.")
    return rows[0]

@app.get("/api/v1/maintenance")
async def list_work_orders(status: str | None = None, user=Depends(current_user)):
    params={"select":"*,equipment(name)","order":"created_at.desc"}
    if status: params["status"]=f"eq.{status}"
    asset_ids=await scoped_equipment_ids(user)
    if asset_ids is not None:
        if not asset_ids: return []
        params["equipment_id"]="in.("+",".join(asset_ids)+")"
    return await db_request("GET","maintenance_work_orders",params=params)

@app.post("/api/v1/maintenance")
async def create_work_order(payload: WorkOrderIn, user=Depends(require_roles("owner","admin","engineer"))):
    await ensure_asset_access(user, payload.equipment_id)
    data=payload.model_dump(mode="json")
    data.update({"created_by":user["id"],"status":"open"})
    rows=await db_request("POST","maintenance_work_orders",body=data)
    return rows[0] if rows else data

@app.get("/api/v1/analytics/summary")
async def analytics_summary(user=Depends(current_user)):
    asset_ids=await scoped_equipment_ids(user)
    eq_params={"select":"id,status"}
    alert_params={"select":"id,severity,status","status":"eq.open"}
    if asset_ids is not None:
        if not asset_ids: return {"equipment_total":0,"alerts_open":0,"healthy":0,"warning":0,"critical":0}
        eq_params["id"]="in.("+",".join(asset_ids)+")"
        alert_params["equipment_id"]="in.("+",".join(asset_ids)+")"
    equipment=await db_request("GET","equipment",params=eq_params)
    alerts=await db_request("GET","alerts",params=alert_params)
    return {"equipment_total":len(equipment),"alerts_open":len(alerts),"healthy":sum(1 for e in equipment if e.get("status")=="healthy"),"warning":sum(1 for e in equipment if e.get("status")=="warning"),"critical":sum(1 for e in equipment if e.get("status")=="critical")}

@app.post("/api/v1/ai/anomaly-check")
async def anomaly_check(payload: TelemetryIn, user=Depends(current_user)):
    # Transparent baseline rule engine. Replace with a validated plant-trained model before operational decisions.
    equipment=await db_request("GET","equipment",params={"id":f"eq.{payload.equipment_id}","select":"name,temperature_limit_c,vibration_limit_mm_s"})
    if not equipment: raise HTTPException(404,"Equipment not found.")
    await ensure_asset_access(user, payload.equipment_id)
    asset=equipment[0]; tlim=asset.get("temperature_limit_c") or 85; vlim=asset.get("vibration_limit_mm_s") or 6
    t_ratio=payload.temperature_c/tlim; v_ratio=payload.vibration_mm_s/vlim
    risk=max(t_ratio,v_ratio)
    level="critical" if risk>=1.15 else "warning" if risk>=0.9 else "normal"
    return {"equipment":asset["name"],"anomaly":level!="normal","risk_level":level,"risk_index":round(min(1.5,risk),3),"explanation":"Risk index is the highest ratio of measured temperature or vibration to its configured limit.","recommendation":"Inspect asset and verify readings" if level=="critical" else "Review trend and plan condition check" if level=="warning" else "Continue monitoring","model_type":"transparent_threshold_baseline","production_prediction":False}

@app.get("/api/v1/alert-rules")
async def list_alert_rules(user=Depends(require_roles("owner","admin","engineer"))):
    params={"select":"*","order":"created_at.desc"}
    asset_ids=await scoped_equipment_ids(user)
    if asset_ids is not None:
        if not asset_ids: return []
        params["equipment_id"]="in.("+",".join(asset_ids)+")"
    return await db_request("GET","alert_rules",params=params)

@app.post("/api/v1/alert-rules")
async def create_alert_rule(payload: AlertRuleIn, user=Depends(require_roles("owner","admin","engineer"))):
    await ensure_asset_access(user, payload.equipment_id)
    return await db_request("POST","alert_rules",body=payload.model_dump())

@app.get("/api/v1/audit")
async def audit_log(limit: int = Query(default=100, ge=1, le=500), user=Depends(require_roles("owner","admin"))):
    return await db_request("GET","audit_logs",params={"select":"*","order":"created_at.desc","limit":str(limit)})

@app.get("/api/v1/monitoring/snapshot")
async def monitoring_snapshot(plant_id: str | None = None, user=Depends(current_user)):
    """Return each authorised asset with its newest stored sensor reading."""
    assets = await list_equipment(user, plant_id)
    semaphore = asyncio.Semaphore(8)

    async def asset_snapshot(asset: dict):
        # Bound concurrent database requests so large plants load faster
        # without opening an unbounded number of upstream connections.
        async with semaphore:
            readings = await db_request(
                "GET",
                "telemetry",
                params={
                    "select": "temperature_c,vibration_mm_s,current_a,voltage_v,pressure_bar,recorded_at,source",
                    "equipment_id": f"eq.{asset['id']}",
                    "order": "recorded_at.desc",
                    "limit": "1",
                },
            )
        return {**asset, "latest_telemetry": readings[0] if readings else None}

    return await asyncio.gather(*(asset_snapshot(asset) for asset in assets))
