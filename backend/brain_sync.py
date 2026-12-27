"""Consent-based, non-stimulation brain synchrony research endpoints.

This module stores only session-level summary metrics. It does not ingest raw EEG,
diagnose users, or control any electrical stimulation device.
"""
from datetime import datetime, timezone
from typing import Optional
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field

router = APIRouter(prefix="/api/brain-sync", tags=["brain-synchrony"])

class SessionSummary(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    participant_a: str = Field(min_length=2, max_length=40)
    participant_b: str = Field(min_length=2, max_length=40)
    consent_a: bool
    consent_b: bool
    distance_m: float = Field(ge=0.1, le=20)
    orientation_degrees: float = Field(ge=0, le=180)
    lateral_offset_m: float = Field(ge=0, le=20)
    duration_minutes: int = Field(ge=1, le=240)
    shared_task: str = Field(min_length=2, max_length=80)
    attention_score: float = Field(ge=0, le=1)
    movement_score: float = Field(ge=0, le=1)
    eeg_quality_a: Optional[float] = Field(default=None, ge=0, le=1)
    eeg_quality_b: Optional[float] = Field(default=None, ge=0, le=1)
    synchrony_index: float = Field(ge=0, le=1)
    model_version: str = Field(default="proximity-sim-0.1", max_length=40)

@router.get("/health")
def brain_sync_health():
    return {
        "status": "available",
        "mode": "research-simulation",
        "raw_eeg_storage": False,
        "electrical_stimulation": False,
        "timestamp": datetime.now(timezone.utc).isoformat()
    }

@router.post("/sessions", status_code=201)
def save_session(payload: SessionSummary, request: Request):
    if not payload.consent_a or not payload.consent_b:
        raise HTTPException(status_code=400, detail="Separate consent from both participants is required.")
    db_factory = getattr(request.app.state, "payment_db", None)
    if db_factory is None:
        raise HTTPException(status_code=503, detail="Database connection is not configured.")
    try:
        with db_factory() as conn:
            conn.execute("""CREATE TABLE IF NOT EXISTS brain_sync_sessions (
                id BIGSERIAL PRIMARY KEY,
                participant_a_code TEXT NOT NULL,
                participant_b_code TEXT NOT NULL,
                distance_m DOUBLE PRECISION NOT NULL,
                orientation_degrees DOUBLE PRECISION NOT NULL,
                lateral_offset_m DOUBLE PRECISION NOT NULL,
                duration_minutes INTEGER NOT NULL,
                shared_task TEXT NOT NULL,
                attention_score DOUBLE PRECISION NOT NULL,
                movement_score DOUBLE PRECISION NOT NULL,
                eeg_quality_a DOUBLE PRECISION,
                eeg_quality_b DOUBLE PRECISION,
                synchrony_index DOUBLE PRECISION NOT NULL,
                model_version TEXT NOT NULL,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )""")
            row = conn.execute("""INSERT INTO brain_sync_sessions
                (participant_a_code, participant_b_code, distance_m, orientation_degrees,
                 lateral_offset_m, duration_minutes, shared_task, attention_score,
                 movement_score, eeg_quality_a, eeg_quality_b, synchrony_index, model_version)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                RETURNING id, created_at""",
                (payload.participant_a, payload.participant_b, payload.distance_m,
                 payload.orientation_degrees, payload.lateral_offset_m,
                 payload.duration_minutes, payload.shared_task, payload.attention_score,
                 payload.movement_score, payload.eeg_quality_a, payload.eeg_quality_b,
                 payload.synchrony_index, payload.model_version)).fetchone()
        return {"id": row[0], "created_at": row[1].isoformat(), "stored": True}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Could not save session summary.") from exc
