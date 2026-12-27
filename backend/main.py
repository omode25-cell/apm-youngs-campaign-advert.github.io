import os
import secrets
import uuid
from contextlib import asynccontextmanager, contextmanager
from typing import Optional

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import Response
import requests
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from psycopg_pool import ConnectionPool
from reports import build_summary_pdf

APP_VERSION = "0.2.0"
# Use the Supabase Postgres connection string (prefer the Supabase Session Pooler URL
# for hosted services). DATABASE_URL remains a backwards-compatible fallback.
DATABASE_URL = (os.getenv("SUPABASE_DB_URL", "").strip() or os.getenv("DATABASE_URL", "").strip())
ADMIN_TOKEN = os.getenv("ADMIN_TOKEN", "").strip()
SUPABASE_URL = os.getenv("SUPABASE_URL", "").strip().rstrip("/")
SUPABASE_ANON_KEY = os.getenv("SUPABASE_ANON_KEY", "").strip()
DB_POOL_MIN_SIZE = max(1, int(os.getenv("DB_POOL_MIN_SIZE", "1")))
DB_POOL_MAX_SIZE = max(DB_POOL_MIN_SIZE, int(os.getenv("DB_POOL_MAX_SIZE", "5")))
DB_POOL_TIMEOUT = max(1.0, float(os.getenv("DB_POOL_TIMEOUT", "5")))
DB_CONNECT_TIMEOUT = max(1, int(os.getenv("DB_CONNECT_TIMEOUT", "5")))
ALLOWED_ORIGINS = [x.strip() for x in os.getenv(
    "APP_ALLOWED_ORIGINS",
    "https://oyogovandheryouths.com.ng,https://www.oyogovandheryouths.com.ng,https://omode25-cell.github.io,http://localhost:8000,http://127.0.0.1:8000"
).split(",") if x.strip()]
pool: Optional[ConnectionPool] = None


@contextmanager
def db():
    if pool is None:
        raise HTTPException(status_code=503, detail="Registration service is not configured yet.")
    try:
        with pool.connection(timeout=DB_POOL_TIMEOUT) as connection:
            yield connection
    except TimeoutError as exc:
        raise HTTPException(status_code=503, detail="Service is busy. Please retry shortly.") from exc


def ensure_schema():
    if pool is None:
        return
    with db() as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS participants (
            id BIGSERIAL PRIMARY KEY, name TEXT NOT NULL, email TEXT NOT NULL,
            lga TEXT, interest TEXT NOT NULL, message TEXT, consent BOOLEAN NOT NULL,
            privacy_notice_version TEXT NOT NULL, created_at TIMESTAMPTZ NOT NULL DEFAULT NOW())""")
        conn.execute("""CREATE TABLE IF NOT EXISTS feedback (
            id BIGSERIAL PRIMARY KEY, category TEXT NOT NULL, message TEXT NOT NULL,
            consent BOOLEAN NOT NULL, status TEXT NOT NULL DEFAULT 'pending',
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW())""")
        conn.execute("CREATE INDEX IF NOT EXISTS participants_created_at_idx ON participants(created_at DESC)")
        conn.execute("CREATE INDEX IF NOT EXISTS feedback_created_at_idx ON feedback(created_at DESC)")
        conn.execute("CREATE INDEX IF NOT EXISTS feedback_status_created_at_idx ON feedback(status, created_at DESC)")
        conn.execute("""CREATE TABLE IF NOT EXISTS meta_social_snapshots (
            id BIGSERIAL PRIMARY KEY, payload JSONB NOT NULL,
            checked_at TIMESTAMPTZ NOT NULL DEFAULT NOW(), data_as_of TIMESTAMPTZ
        )""")
        conn.execute("CREATE INDEX IF NOT EXISTS meta_social_snapshots_checked_at_idx ON meta_social_snapshots(checked_at DESC)")
        conn.execute("""CREATE TABLE IF NOT EXISTS payment_transactions (
            reference TEXT PRIMARY KEY, provider TEXT NOT NULL, email TEXT NOT NULL,
            amount_minor BIGINT NOT NULL CHECK (amount_minor > 0), currency TEXT NOT NULL DEFAULT 'NGN',
            purpose TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'pending'
                CHECK (status IN ('pending','succeeded','failed','reversed')),
            checkout_url TEXT NOT NULL, idempotency_key TEXT NOT NULL UNIQUE,
            provider_transaction_id TEXT, created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
            updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(), verified_at TIMESTAMPTZ
        )""")
        conn.execute("""CREATE TABLE IF NOT EXISTS payment_ledger_entries (
            id BIGSERIAL PRIMARY KEY, reference TEXT NOT NULL REFERENCES payment_transactions(reference),
            account_code TEXT NOT NULL, entry_type TEXT NOT NULL CHECK (entry_type IN ('debit','credit')),
            amount_minor BIGINT NOT NULL CHECK (amount_minor > 0), currency TEXT NOT NULL,
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
            UNIQUE(reference, account_code, entry_type)
        )""")
        conn.execute("CREATE INDEX IF NOT EXISTS payment_transactions_created_idx ON payment_transactions(created_at DESC)")

        conn.execute("""CREATE TABLE IF NOT EXISTS user_roles (
            user_id UUID PRIMARY KEY, role TEXT NOT NULL CHECK (role IN
            ('member','field_agent','coordinator','reviewer','administrator')),
            lga TEXT, active BOOLEAN NOT NULL DEFAULT TRUE,
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(), updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW())""")
        conn.execute("""CREATE TABLE IF NOT EXISTS field_updates (
            id BIGSERIAL PRIMARY KEY, agent_id UUID NOT NULL REFERENCES user_roles(user_id),
            category TEXT NOT NULL, lga TEXT NOT NULL, ward TEXT, message TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'submitted' CHECK (status IN ('submitted','reviewed','resolved','rejected')),
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW())""")
        conn.execute("CREATE INDEX IF NOT EXISTS field_updates_created_at_idx ON field_updates(created_at DESC)")
        conn.execute("CREATE INDEX IF NOT EXISTS field_updates_agent_idx ON field_updates(agent_id, created_at DESC)")
        conn.execute("""CREATE TABLE IF NOT EXISTS march_checklist (
            item_key TEXT NOT NULL, area TEXT NOT NULL, route_id TEXT NOT NULL DEFAULT 'central',
            checked BOOLEAN NOT NULL DEFAULT FALSE, note TEXT NOT NULL DEFAULT '',
            updated_by UUID NOT NULL, updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
            PRIMARY KEY(item_key, route_id))""")
        conn.execute("""CREATE TABLE IF NOT EXISTS march_route_status (
            route_id TEXT PRIMARY KEY, status TEXT NOT NULL DEFAULT 'pending'
                CHECK(status IN ('pending','staging','live','paused','complete','issue')),
            note TEXT NOT NULL DEFAULT '', updated_by UUID NOT NULL,
            updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW())""")
        conn.execute("""CREATE TABLE IF NOT EXISTS march_incidents (
            id BIGSERIAL PRIMARY KEY, route_id TEXT NOT NULL DEFAULT 'central',
            category TEXT NOT NULL, severity TEXT NOT NULL CHECK(severity IN ('low','medium','high','critical')),
            message TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'open'
                CHECK(status IN ('open','acknowledged','resolved')),
            created_by UUID NOT NULL, created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
            updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW())""")
        conn.execute("CREATE INDEX IF NOT EXISTS march_incidents_created_idx ON march_incidents(created_at DESC)")


@asynccontextmanager
async def lifespan(app: FastAPI):
    global pool
    if DATABASE_URL:
        pool = ConnectionPool(
            conninfo=DATABASE_URL, min_size=DB_POOL_MIN_SIZE, max_size=DB_POOL_MAX_SIZE,
            timeout=DB_POOL_TIMEOUT, max_waiting=max(10, DB_POOL_MAX_SIZE * 4),
            kwargs={"connect_timeout": DB_CONNECT_TIMEOUT, "application_name": "oyo-youth-connect-api"},
            open=False,
        )
        pool.open(wait=True, timeout=DB_POOL_TIMEOUT + DB_CONNECT_TIMEOUT)
        ensure_schema()
    try:
        yield
    finally:
        if pool is not None:
            pool.close()
            pool = None


from payments import router as payments_router

app = FastAPI(title="Oyo Youth Connect API", version=APP_VERSION, lifespan=lifespan)
app.include_router(payments_router)
app.state.payment_db = db
app.add_middleware(CORSMiddleware, allow_origins=ALLOWED_ORIGINS, allow_credentials=False,
                   allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
                   allow_headers=["Content-Type", "Authorization", "Idempotency-Key", "X-Request-ID"])


@app.middleware("http")
async def request_metadata(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID", "").strip()[:100] or str(uuid.uuid4())
    request.state.request_id = request_id
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    response.headers["Cache-Control"] = "no-store"
    return response


class ParticipantIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    lga: Optional[str] = Field(default=None, max_length=80)
    interest: str = Field(min_length=2, max_length=120)
    message: Optional[str] = Field(default=None, max_length=1000)
    consent: bool
    privacy_notice_version: str = Field(min_length=3, max_length=30)
    website: Optional[str] = Field(default="", max_length=200)


class FeedbackIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    message: str = Field(min_length=5, max_length=1500)
    category: str = Field(default="general", max_length=40)
    consent: bool
    website: Optional[str] = Field(default="", max_length=200)


def check_admin(authorization: Optional[str]):
    if not ADMIN_TOKEN:
        raise HTTPException(status_code=503, detail="Admin access is not configured.")
    expected = "Bearer " + ADMIN_TOKEN
    if not authorization or not secrets.compare_digest(authorization, expected):
        raise HTTPException(status_code=401, detail="Unauthorised")



class FieldUpdateIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    category: str = Field(min_length=2, max_length=60)
    lga: str = Field(min_length=2, max_length=80)
    ward: Optional[str] = Field(default=None, max_length=100)
    message: str = Field(min_length=5, max_length=2000)


class RoleAssignmentIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    user_id: str = Field(min_length=36, max_length=36)
    role: str = Field(pattern="^(member|field_agent|coordinator|reviewer|administrator)$")
    lga: Optional[str] = Field(default=None, max_length=80)


def require_supabase_user(authorization: Optional[str]):
    if not SUPABASE_URL or not SUPABASE_ANON_KEY:
        raise HTTPException(status_code=503, detail="Supabase authentication is not configured.")
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="A valid Supabase access token is required.")
    token = authorization[7:].strip()
    if not token or len(token) > 8192:
        raise HTTPException(status_code=401, detail="Invalid access token.")
    try:
        response = requests.get(SUPABASE_URL + "/auth/v1/user",
            headers={"apikey": SUPABASE_ANON_KEY, "Authorization": "Bearer " + token},
            timeout=(4, 8))
        if response.status_code != 200:
            raise HTTPException(status_code=401, detail="Supabase session is invalid or expired.")
        user = response.json()
        if not isinstance(user, dict) or not user.get("id"):
            raise HTTPException(status_code=401, detail="Supabase session is invalid.")
        return user
    except requests.RequestException as exc:
        raise HTTPException(status_code=503, detail="Authentication provider is temporarily unavailable.") from exc


def require_role(authorization: Optional[str], allowed_roles):
    user = require_supabase_user(authorization)
    try:
        with db() as conn:
            row = conn.execute("SELECT role,lga,active FROM user_roles WHERE user_id=%s",
                               (user["id"],)).fetchone()
        if not row or not row[2] or row[0] not in allowed_roles:
            raise HTTPException(status_code=403, detail="Your account is not authorised for this action.")
        return user, row
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Could not verify account permissions.") from exc


@app.get("/api/v1/status")
def status():
    return {"status": "ok", "service": "oyo-youth-connect-api", "version": APP_VERSION,
            "database_configured": bool(DATABASE_URL), "supabase_auth_configured": bool(SUPABASE_URL and SUPABASE_ANON_KEY),
            "database_pool": {"enabled": pool is not None,
                "min_size": DB_POOL_MIN_SIZE if pool is not None else 0,
                "max_size_per_instance": DB_POOL_MAX_SIZE if pool is not None else 0}}


@app.get("/api/v1/public/meta/hashtags")
def public_meta_hashtags():
    """Return the latest aggregated Meta snapshot; never expose tokens or individual commenters."""
    if pool is None:
        raise HTTPException(status_code=503, detail="Social reporting database is not configured.")
    try:
        with db() as conn:
            row = conn.execute(
                "SELECT payload, checked_at, data_as_of FROM meta_social_snapshots ORDER BY checked_at DESC LIMIT 1"
            ).fetchone()
        if not row:
            return {"status": "pending", "source": "meta_graph_api", "checked_at": None,
                    "data_as_of": None, "data": None}
        payload = row[0]
        if isinstance(payload, str):
            import json
            payload = json.loads(payload)
        return {"status": "connected", "source": "meta_graph_api",
                "checked_at": row[1].isoformat() if row[1] else None,
                "data_as_of": row[2].isoformat() if row[2] else None, "data": payload}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Social report is temporarily unavailable.") from exc


@app.get("/api/v1/health/live")
def liveness():
    return {"status": "alive"}


@app.post("/api/v1/participants", status_code=201)
def create_participant(payload: ParticipantIn, request: Request):
    if payload.website:
        return {"accepted": True}
    if not payload.consent:
        raise HTTPException(status_code=400, detail="Consent is required.")
    try:
        with db() as conn:
            row = conn.execute("""INSERT INTO participants
                (name,email,lga,interest,message,consent,privacy_notice_version)
                VALUES (%s,%s,%s,%s,%s,%s,%s) RETURNING id, created_at""",
                (payload.name, str(payload.email).lower(), payload.lga, payload.interest,
                 payload.message, payload.consent, payload.privacy_notice_version)).fetchone()
        return {"accepted": True, "id": row[0], "created_at": row[1].isoformat(),
                "request_id": request.state.request_id}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Could not save your registration. Please try again later.") from exc


@app.post("/api/v1/feedback", status_code=201)
def create_feedback(payload: FeedbackIn, request: Request):
    if payload.website:
        return {"accepted": True}
    if not payload.consent:
        raise HTTPException(status_code=400, detail="Consent is required.")
    try:
        with db() as conn:
            row = conn.execute("""INSERT INTO feedback (category,message,consent)
                VALUES (%s,%s,%s) RETURNING id, created_at""",
                (payload.category, payload.message, payload.consent)).fetchone()
        return {"accepted": True, "id": row[0], "created_at": row[1].isoformat(),
                "request_id": request.state.request_id}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Could not submit feedback. Please try again later.") from exc


@app.get("/api/v1/admin/overview")
def admin_overview(authorization: Optional[str] = Header(default=None)):
    check_admin(authorization)
    try:
        with db() as conn:
            participants = conn.execute("SELECT COUNT(*) FROM participants").fetchone()[0]
            feedback = conn.execute("SELECT COUNT(*) FROM feedback").fetchone()[0]
            pending = conn.execute("SELECT COUNT(*) FROM feedback WHERE status='pending'").fetchone()[0]
        return {"participants": participants, "feedback": feedback, "pending_feedback": pending}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Database is unavailable.") from exc


@app.get("/api/v1/admin/feedback")
def admin_feedback(limit: int = 50, authorization: Optional[str] = Header(default=None)):
    check_admin(authorization)
    limit = max(1, min(limit, 200))
    try:
        with db() as conn:
            rows = conn.execute("SELECT id,category,message,status,created_at FROM feedback ORDER BY created_at DESC LIMIT %s",
                                (limit,)).fetchall()
        return [{"id": r[0], "category": r[1], "message": r[2], "status": r[3],
                 "created_at": r[4].isoformat()} for r in rows]
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Database is unavailable.") from exc


@app.get("/api/v1/health/ready")
def readiness():
    if not DATABASE_URL:
        raise HTTPException(status_code=503, detail="Database is not configured.")
    if not ADMIN_TOKEN:
        raise HTTPException(status_code=503, detail="Organiser access is not configured.")
    if not (SUPABASE_URL and SUPABASE_ANON_KEY):
        raise HTTPException(status_code=503, detail="Supabase authentication is not configured.")
    try:
        with db() as conn:
            conn.execute("SELECT 1").fetchone()
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Database readiness check failed.") from exc
    return {"status": "ready", "database": "connected", "organiser_access": "configured", "supabase_auth": "configured",
            "pool": {"min_size": DB_POOL_MIN_SIZE, "max_size_per_instance": DB_POOL_MAX_SIZE}}




@app.get("/api/v1/auth/me")
def auth_me(authorization: Optional[str] = Header(default=None)):
    user = require_supabase_user(authorization)
    if pool is None:
        raise HTTPException(status_code=503, detail="Role database is not configured.")
    with db() as conn:
        row = conn.execute("SELECT role,lga,active FROM user_roles WHERE user_id=%s",
                           (user["id"],)).fetchone()
    return {"user_id": user["id"], "email": user.get("email"),
            "role": row[0] if row else "unassigned", "lga": row[1] if row else None,
            "active": bool(row[2]) if row else False}


@app.post("/api/v1/admin/roles", status_code=201)
def assign_role(payload: RoleAssignmentIn, authorization: Optional[str] = Header(default=None)):
    check_admin(authorization)
    try:
        with db() as conn:
            conn.execute("""INSERT INTO user_roles(user_id,role,lga,active)
                VALUES (%s,%s,%s,TRUE)
                ON CONFLICT(user_id) DO UPDATE SET role=EXCLUDED.role,lga=EXCLUDED.lga,
                active=TRUE,updated_at=NOW()""", (payload.user_id,payload.role,payload.lga))
        return {"accepted": True, "user_id": payload.user_id, "role": payload.role}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Could not assign account role.") from exc


@app.post("/api/v1/field/updates", status_code=201)
def create_field_update(payload: FieldUpdateIn, authorization: Optional[str] = Header(default=None)):
    user, role = require_role(authorization, {"field_agent","coordinator","administrator"})
    if role[1] and payload.lga.casefold() != role[1].casefold() and role[0] == "field_agent":
        raise HTTPException(status_code=403, detail="Field agents may submit updates only for their assigned LGA.")
    try:
        with db() as conn:
            row = conn.execute("""INSERT INTO field_updates(agent_id,category,lga,ward,message)
                VALUES (%s,%s,%s,%s,%s) RETURNING id,created_at""",
                (user["id"],payload.category,payload.lga,payload.ward,payload.message)).fetchone()
        return {"accepted": True, "id": row[0], "created_at": row[1].isoformat()}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Could not save field update.") from exc


@app.get("/api/v1/field/updates")
def list_field_updates(limit: int = 50, authorization: Optional[str] = Header(default=None)):
    user, role = require_role(authorization, {"field_agent","coordinator","reviewer","administrator"})
    limit = max(1,min(limit,200))
    try:
        with db() as conn:
            if role[0] == "field_agent":
                rows = conn.execute("""SELECT id,category,lga,ward,message,status,created_at
                    FROM field_updates WHERE agent_id=%s ORDER BY created_at DESC LIMIT %s""",
                    (user["id"],limit)).fetchall()
            else:
                rows = conn.execute("""SELECT id,category,lga,ward,message,status,created_at
                    FROM field_updates ORDER BY created_at DESC LIMIT %s""",(limit,)).fetchall()
        return [{"id":r[0],"category":r[1],"lga":r[2],"ward":r[3],"message":r[4],
                 "status":r[5],"created_at":r[6].isoformat()} for r in rows]
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Could not retrieve field updates.") from exc


@app.get("/api/v1/admin/reports/summary.pdf")
def download_summary_report(authorization: Optional[str] = Header(default=None)):
    """Download a privacy-preserving PDF summary; no participant names or emails."""
    check_admin(authorization)
    try:
        with db() as conn:
            participant_total = conn.execute(
                "SELECT COUNT(*) FROM participants"
            ).fetchone()[0]
            feedback_total = conn.execute(
                "SELECT COUNT(*) FROM feedback"
            ).fetchone()[0]
            interest_rows = conn.execute(
                "SELECT interest, COUNT(*) FROM participants GROUP BY interest ORDER BY COUNT(*) DESC LIMIT 20"
            ).fetchall()
            feedback_rows = conn.execute(
                "SELECT category, COUNT(*) FROM feedback GROUP BY category ORDER BY COUNT(*) DESC LIMIT 20"
            ).fetchall()
            weekly_rows = conn.execute(
                """SELECT DATE_TRUNC('week', created_at)::date AS week_start, COUNT(*)
                   FROM participants GROUP BY week_start ORDER BY week_start DESC LIMIT 12"""
            ).fetchall()
        pdf = build_summary_pdf(
            participant_total=participant_total,
            feedback_total=feedback_total,
            interests=interest_rows,
            feedback_categories=feedback_rows,
            weekly_registrations=weekly_rows,
        )
        return Response(
            content=pdf,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="oyo-youth-community-summary.pdf"',
                     "Cache-Control": "no-store"},
        )
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Could not generate the report.") from exc


# Live March media library. Browser uploads go directly to the Supabase Storage
# bucket under an authenticated user's UUID folder; this API owns metadata and moderation.
class MediaPostIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    object_path: str = Field(min_length=8, max_length=500)
    media_type: str = Field(pattern="^(photo|video)$")
    content_type: str = Field(min_length=3, max_length=100)
    caption: str = Field(default="", max_length=1200)
    consent: bool


class MediaCaptionIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    caption: str = Field(max_length=1200)


class MediaModerationIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    status: str = Field(pattern="^(published|hidden|rejected)$")


class LiveStreamIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    url: str = Field(default="", max_length=2000)


def media_row(row):
    return {"id": row[0], "user_id": str(row[1]), "object_path": row[2],
            "media_type": row[3], "content_type": row[4], "caption": row[5],
            "alt_text": row[6], "status": row[7], "created_at": row[8].isoformat()}

def public_media_row(row):
    """Public feed projection: never expose internal account UUIDs or moderation state."""
    return {"id": row[0], "object_path": row[2], "media_type": row[3],
            "content_type": row[4], "caption": row[5], "alt_text": row[6],
            "created_at": row[8].isoformat()}


@app.get("/api/v1/media/live")
def get_live_stream():
    try:
        with db() as conn:
            row = conn.execute("SELECT setting_value FROM media_settings WHERE setting_key='live_stream_url'").fetchone()
        return {"url": row[0] if row else ""}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Live stream settings are unavailable.") from exc


@app.put("/api/v1/media/live")
def set_live_stream(payload: LiveStreamIn, authorization: Optional[str] = Header(default=None)):
    user, role = require_role(authorization, {"coordinator", "administrator"})
    url = payload.url.strip()
    if url:
        from urllib.parse import urlparse
        parsed = urlparse(url)
        if parsed.scheme != "https" or parsed.hostname not in {
            "youtube.com", "www.youtube.com", "m.youtube.com", "youtu.be",
            "vimeo.com", "www.vimeo.com", "player.vimeo.com",
            "facebook.com", "www.facebook.com", "m.facebook.com", "fb.watch"
        }:
            raise HTTPException(status_code=400, detail="Use a supported HTTPS YouTube, Vimeo or Facebook URL.")
    try:
        with db() as conn:
            conn.execute("""INSERT INTO media_settings(setting_key,setting_value,updated_by)
                VALUES ('live_stream_url',%s,%s)
                ON CONFLICT(setting_key) DO UPDATE SET setting_value=EXCLUDED.setting_value,
                updated_by=EXCLUDED.updated_by,updated_at=NOW()""", (url, user["id"]))
        return {"saved": True, "url": url}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Could not save the live stream link.") from exc


@app.get("/api/v1/media/feed")
def media_feed(limit: int = 12, before_id: Optional[int] = None):
    limit = max(1, min(limit, 30))
    try:
        with db() as conn:
            if before_id is None:
                rows = conn.execute("""SELECT id,user_id,object_path,media_type,content_type,caption,
                    alt_text,status,created_at FROM media_posts
                    WHERE status='published' ORDER BY id DESC LIMIT %s""", (limit,)).fetchall()
            else:
                rows = conn.execute("""SELECT id,user_id,object_path,media_type,content_type,caption,
                    alt_text,status,created_at FROM media_posts
                    WHERE status='published' AND id < %s ORDER BY id DESC LIMIT %s""",
                    (before_id, limit)).fetchall()
        items = [public_media_row(r) for r in rows]
        return {"items": items, "next_cursor": items[-1]["id"] if len(items) == limit else None}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Community media feed is unavailable.") from exc


@app.get("/api/v1/media/mine")
def my_media(authorization: Optional[str] = Header(default=None)):
    user = require_supabase_user(authorization)
    try:
        with db() as conn:
            rows = conn.execute("""SELECT id,user_id,object_path,media_type,content_type,caption,
                alt_text,status,created_at FROM media_posts WHERE user_id=%s ORDER BY id DESC LIMIT 200""",
                (user["id"],)).fetchall()
        return {"items": [media_row(r) for r in rows]}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Your media dashboard is unavailable.") from exc


@app.post("/api/v1/media/posts", status_code=201)
def create_media_post(payload: MediaPostIn, authorization: Optional[str] = Header(default=None)):
    user = require_supabase_user(authorization)
    if not payload.consent:
        raise HTTPException(status_code=400, detail="Content-sharing consent is required.")
    if not payload.object_path.startswith(str(user["id"]) + "/") or ".." in payload.object_path:
        raise HTTPException(status_code=400, detail="The upload path must belong to your account.")
    allowed = {"image/jpeg", "image/png", "image/webp", "image/gif",
               "video/mp4", "video/webm", "video/quicktime"}
    if payload.content_type not in allowed:
        raise HTTPException(status_code=400, detail="Unsupported media type.")
    expected = "video" if payload.content_type.startswith("video/") else "photo"
    if payload.media_type != expected:
        raise HTTPException(status_code=400, detail="Media type does not match the uploaded file.")
    try:
        with db() as conn:
            row = conn.execute("""INSERT INTO media_posts(user_id,object_path,media_type,content_type,caption,status)
                VALUES (%s,%s,%s,%s,%s,'pending')
                RETURNING id,user_id,object_path,media_type,content_type,caption,alt_text,status,created_at""",
                (user["id"], payload.object_path, payload.media_type, payload.content_type, payload.caption)).fetchone()
        return {"accepted": True, "item": media_row(row)}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Could not save the uploaded media record.") from exc


@app.patch("/api/v1/media/posts/{post_id}")
def update_media_post(post_id: int, payload: MediaCaptionIn,
                      authorization: Optional[str] = Header(default=None)):
    user = require_supabase_user(authorization)
    try:
        with db() as conn:
            row = conn.execute("""UPDATE media_posts SET caption=%s,updated_at=NOW()
                WHERE id=%s AND user_id=%s AND status IN ('pending','published')
                RETURNING id""", (payload.caption, post_id, user["id"])).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Media post not found or cannot be edited.")
        return {"updated": True, "id": post_id}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Could not update your media post.") from exc


@app.delete("/api/v1/media/posts/{post_id}")
def delete_media_post(post_id: int, authorization: Optional[str] = Header(default=None)):
    user = require_supabase_user(authorization)
    try:
        with db() as conn:
            row = conn.execute("""DELETE FROM media_posts WHERE id=%s AND user_id=%s
                RETURNING object_path""", (post_id, user["id"])).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Media post not found.")
        return {"deleted": True, "object_path": row[0]}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Could not remove your media post.") from exc


@app.get("/api/v1/admin/media/pending")
def pending_media(authorization: Optional[str] = Header(default=None)):
    require_role(authorization, {"reviewer", "coordinator", "administrator"})
    try:
        with db() as conn:
            rows = conn.execute("""SELECT id,user_id,object_path,media_type,content_type,caption,
                alt_text,status,created_at FROM media_posts WHERE status='pending' ORDER BY id ASC LIMIT 200""").fetchall()
        return {"items": [media_row(r) for r in rows]}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Moderation queue is unavailable.") from exc


@app.patch("/api/v1/admin/media/{post_id}")
def moderate_media(post_id: int, payload: MediaModerationIn,
                   authorization: Optional[str] = Header(default=None)):
    require_role(authorization, {"reviewer", "coordinator", "administrator"})
    try:
        with db() as conn:
            row = conn.execute("""UPDATE media_posts SET status=%s,updated_at=NOW()
                WHERE id=%s RETURNING id""", (payload.status, post_id)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Media post not found.")
        return {"updated": True, "id": post_id, "status": payload.status}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Could not update moderation status.") from exc


# March-day operations: authenticated, role-gated operational coordination.
class MarchChecklistIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    item_key: str = Field(min_length=2, max_length=100)
    area: str = Field(pattern="^(route|central)$")
    route_id: str = Field(default="central", pattern="^(route-a|route-b|route-c|central)$")
    checked: bool
    note: str = Field(default="", max_length=500)

class MarchRouteStatusIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    route_id: str = Field(pattern="^(route-a|route-b|route-c)$")
    status: str = Field(pattern="^(pending|staging|live|paused|complete|issue)$")
    note: str = Field(default="", max_length=500)

class MarchIncidentIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    route_id: str = Field(default="central", pattern="^(route-a|route-b|route-c|central)$")
    category: str = Field(min_length=2, max_length=50)
    severity: str = Field(pattern="^(low|medium|high|critical)$")
    message: str = Field(min_length=5, max_length=1200)

@app.get("/api/v1/march/ops")
def march_ops_snapshot(authorization: Optional[str] = Header(default=None)):
    user, role = require_role(authorization, {"field_agent","coordinator","reviewer","administrator"})
    try:
        with db() as conn:
            checks = conn.execute("""SELECT item_key,area,route_id,checked,note,updated_at
                FROM march_checklist ORDER BY route_id,area,item_key""").fetchall()
            routes = conn.execute("""SELECT route_id,status,note,updated_at
                FROM march_route_status ORDER BY route_id""").fetchall()
            if role[0] == "field_agent":
                incidents = conn.execute("""SELECT id,route_id,category,severity,message,status,created_at
                    FROM march_incidents WHERE created_by=%s ORDER BY created_at DESC LIMIT 30""",(user["id"],)).fetchall()
            else:
                incidents = conn.execute("""SELECT id,route_id,category,severity,message,status,created_at
                    FROM march_incidents ORDER BY created_at DESC LIMIT 100""").fetchall()
        return {
            "checklist":[{"item_key":r[0],"area":r[1],"route_id":r[2],"checked":r[3],"note":r[4],"updated_at":r[5].isoformat()} for r in checks],
            "routes":[{"route_id":r[0],"status":r[1],"note":r[2],"updated_at":r[3].isoformat()} for r in routes],
            "incidents":[{"id":r[0],"route_id":r[1],"category":r[2],"severity":r[3],"message":r[4],"status":r[5],"created_at":r[6].isoformat()} for r in incidents],
            "role":role[0],"lga":role[1]
        }
    except HTTPException: raise
    except Exception as exc: raise HTTPException(status_code=503,detail="March operations are unavailable.") from exc

@app.put("/api/v1/march/ops/checklist")
def march_update_checklist(payload: MarchChecklistIn, authorization: Optional[str] = Header(default=None)):
    user, role = require_role(authorization, {"field_agent","coordinator","reviewer","administrator"})
    if payload.area != ("central" if payload.route_id == "central" else "route"):
        raise HTTPException(status_code=400, detail="Checklist area does not match the selected route.")
    if role[0] == "field_agent" and payload.route_id == "central":
        raise HTTPException(status_code=403,detail="Field agents cannot change central production checks.")
    try:
        with db() as conn:
            conn.execute("""INSERT INTO march_checklist(item_key,area,route_id,checked,note,updated_by)
                VALUES(%s,%s,%s,%s,%s,%s)
                ON CONFLICT(item_key,route_id) DO UPDATE SET area=EXCLUDED.area,checked=EXCLUDED.checked,
                note=EXCLUDED.note,updated_by=EXCLUDED.updated_by,updated_at=NOW()""",
                (payload.item_key,payload.area,payload.route_id,payload.checked,payload.note,user["id"]))
        return {"saved":True,"item_key":payload.item_key,"route_id":payload.route_id,"checked":payload.checked}
    except HTTPException: raise
    except Exception as exc: raise HTTPException(status_code=503,detail="Checklist update could not be saved.") from exc

@app.put("/api/v1/march/ops/routes")
def march_update_route(payload: MarchRouteStatusIn, authorization: Optional[str] = Header(default=None)):
    user, role = require_role(authorization, {"coordinator","administrator"})
    try:
        with db() as conn:
            conn.execute("""INSERT INTO march_route_status(route_id,status,note,updated_by)
                VALUES(%s,%s,%s,%s) ON CONFLICT(route_id) DO UPDATE SET status=EXCLUDED.status,
                note=EXCLUDED.note,updated_by=EXCLUDED.updated_by,updated_at=NOW()""",
                (payload.route_id,payload.status,payload.note,user["id"]))
        return {"saved":True,"route_id":payload.route_id,"status":payload.status}
    except HTTPException: raise
    except Exception as exc: raise HTTPException(status_code=503,detail="Route status could not be saved.") from exc

@app.post("/api/v1/march/ops/incidents",status_code=201)
def march_create_incident(payload: MarchIncidentIn, authorization: Optional[str] = Header(default=None)):
    user, role = require_role(authorization, {"field_agent","coordinator","reviewer","administrator"})
    try:
        with db() as conn:
            row=conn.execute("""INSERT INTO march_incidents(route_id,category,severity,message,created_by)
                VALUES(%s,%s,%s,%s,%s) RETURNING id,created_at""",
                (payload.route_id,payload.category,payload.severity,payload.message,user["id"])).fetchone()
        return {"accepted":True,"id":row[0],"created_at":row[1].isoformat()}
    except HTTPException: raise
    except Exception as exc: raise HTTPException(status_code=503,detail="Incident report could not be saved.") from exc

@app.patch("/api/v1/march/ops/incidents/{incident_id}")
def march_update_incident(incident_id:int, status:str, authorization: Optional[str] = Header(default=None)):
    user, role = require_role(authorization, {"coordinator","reviewer","administrator"})
    if status not in {"acknowledged","resolved","open"}:
        raise HTTPException(status_code=400,detail="Invalid incident status.")
    try:
        with db() as conn:
            cur=conn.execute("""UPDATE march_incidents SET status=%s,updated_at=NOW()
                WHERE id=%s RETURNING id""",(status,incident_id))
            if not cur.fetchone(): raise HTTPException(status_code=404,detail="Incident not found.")
        return {"updated":True,"id":incident_id,"status":status}
    except HTTPException: raise
    except Exception as exc: raise HTTPException(status_code=503,detail="Incident status could not be updated.") from exc
