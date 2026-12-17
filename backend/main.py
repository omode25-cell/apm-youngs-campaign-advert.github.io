import os
import secrets
import uuid
from contextlib import asynccontextmanager, contextmanager
from typing import Optional

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from psycopg_pool import ConnectionPool
from reports import build_summary_pdf

APP_VERSION = "0.2.0"
DATABASE_URL = os.getenv("DATABASE_URL", "").strip()
ADMIN_TOKEN = os.getenv("ADMIN_TOKEN", "").strip()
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


app = FastAPI(title="Oyo Youth Connect API", version=APP_VERSION, lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=ALLOWED_ORIGINS, allow_credentials=False,
                   allow_methods=["GET", "POST", "OPTIONS"],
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


@app.get("/api/v1/status")
def status():
    return {"status": "ok", "service": "oyo-youth-connect-api", "version": APP_VERSION,
            "database_configured": bool(DATABASE_URL),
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
    try:
        with db() as conn:
            conn.execute("SELECT 1").fetchone()
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Database readiness check failed.") from exc
    return {"status": "ready", "database": "connected", "organiser_access": "configured",
            "pool": {"min_size": DB_POOL_MIN_SIZE, "max_size_per_instance": DB_POOL_MAX_SIZE}}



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
