import os
import re
import secrets
from datetime import datetime, timezone
from contextlib import asynccontextmanager
from typing import Optional

import psycopg
from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr, Field, ConfigDict

APP_VERSION = "0.1.0"
DATABASE_URL = os.getenv("DATABASE_URL", "").strip()
ADMIN_TOKEN = os.getenv("ADMIN_TOKEN", "").strip()
origins = [x.strip() for x in os.getenv("APP_ALLOWED_ORIGINS", "https://omode25-cell.github.io,http://localhost:8000,http://127.0.0.1:8000").split(",") if x.strip()]

@asynccontextmanager
async def lifespan(app: FastAPI):
    ensure_schema()
    yield

app = FastAPI(title="Oyo Youth Appreciation API", version=APP_VERSION, lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization"],
)

class ParticipantIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    lga: Optional[str] = Field(default=None, max_length=80)
    interest: str = Field(min_length=2, max_length=120)
    message: Optional[str] = Field(default=None, max_length=1000)
    consent: bool
    privacy_notice_version: str = Field(min_length=3, max_length=30)
    website: Optional[str] = Field(default="", max_length=200)  # honeypot

class FeedbackIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    message: str = Field(min_length=5, max_length=1500)
    category: str = Field(default="general", max_length=40)
    consent: bool
    website: Optional[str] = Field(default="", max_length=200)

def db():
    if not DATABASE_URL:
        raise HTTPException(status_code=503, detail="Registration service is not configured yet.")
    return psycopg.connect(DATABASE_URL, connect_timeout=5)

def ensure_schema():
    if not DATABASE_URL:
        return
    with db() as conn:
        conn.execute("""
          CREATE TABLE IF NOT EXISTS participants (
            id BIGSERIAL PRIMARY KEY, name TEXT NOT NULL, email TEXT NOT NULL,
            lga TEXT, interest TEXT NOT NULL, message TEXT,
            consent BOOLEAN NOT NULL, privacy_notice_version TEXT NOT NULL,
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
          )
        """)
        conn.execute("""
          CREATE TABLE IF NOT EXISTS feedback (
            id BIGSERIAL PRIMARY KEY, category TEXT NOT NULL, message TEXT NOT NULL,
            consent BOOLEAN NOT NULL, status TEXT NOT NULL DEFAULT 'pending',
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
          )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS participants_created_at_idx ON participants(created_at DESC)")
        conn.execute("CREATE INDEX IF NOT EXISTS feedback_created_at_idx ON feedback(created_at DESC)")


def check_admin(authorization: Optional[str]):
    if not ADMIN_TOKEN:
        raise HTTPException(status_code=503, detail="Admin access is not configured.")
    expected = "Bearer " + ADMIN_TOKEN
    if not authorization or not secrets.compare_digest(authorization, expected):
        raise HTTPException(status_code=401, detail="Unauthorised")

@app.get("/api/v1/status")
def status():
    return {"status": "ok", "service": "oyo-youth-appreciation-api", "version": APP_VERSION,
            "database_configured": bool(DATABASE_URL)}

@app.post("/api/v1/participants", status_code=201)
def create_participant(payload: ParticipantIn, request: Request):
    if payload.website:
        return {"accepted": True}
    if not payload.consent:
        raise HTTPException(status_code=400, detail="Consent is required.")
    # Keep public collection deliberately minimal. No political affiliation is requested or inferred.
    try:
        with db() as conn:
            row = conn.execute(
                """INSERT INTO participants
                   (name,email,lga,interest,message,consent,privacy_notice_version)
                   VALUES (%s,%s,%s,%s,%s,%s,%s) RETURNING id, created_at""",
                (payload.name, str(payload.email).lower(), payload.lga, payload.interest,
                 payload.message, payload.consent, payload.privacy_notice_version),
            ).fetchone()
        return {"accepted": True, "id": row[0], "created_at": row[1].isoformat()}
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=503, detail="Could not save your registration. Please try again later.")

@app.post("/api/v1/feedback", status_code=201)
def create_feedback(payload: FeedbackIn):
    if payload.website:
        return {"accepted": True}
    if not payload.consent:
        raise HTTPException(status_code=400, detail="Consent is required.")
    try:
        with db() as conn:
            row = conn.execute(
                """INSERT INTO feedback (category,message,consent)
                   VALUES (%s,%s,%s) RETURNING id, created_at""",
                (payload.category, payload.message, payload.consent),
            ).fetchone()
        return {"accepted": True, "id": row[0], "created_at": row[1].isoformat()}
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=503, detail="Could not submit feedback. Please try again later.")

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
    except Exception:
        raise HTTPException(status_code=503, detail="Database is unavailable.")

@app.get("/api/v1/admin/feedback")
def admin_feedback(limit: int = 50, authorization: Optional[str] = Header(default=None)):
    check_admin(authorization)
    limit = max(1, min(limit, 200))
    try:
        with db() as conn:
            rows = conn.execute(
                "SELECT id,category,message,status,created_at FROM feedback ORDER BY created_at DESC LIMIT %s",
                (limit,),
            ).fetchall()
        return [{"id": r[0], "category": r[1], "message": r[2], "status": r[3],
                 "created_at": r[4].isoformat()} for r in rows]
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=503, detail="Database is unavailable.")


@app.get("/api/v1/health/ready")
def readiness():
    """Readiness probe: require both protected-admin configuration and a working database."""
    if not DATABASE_URL:
        raise HTTPException(status_code=503, detail="Database is not configured.")
    if not ADMIN_TOKEN:
        raise HTTPException(status_code=503, detail="Organiser access is not configured.")
    try:
        with db() as conn:
            conn.execute("SELECT 1").fetchone()
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=503, detail="Database readiness check failed.")
    return {"status": "ready", "database": "connected", "organiser_access": "configured"}
