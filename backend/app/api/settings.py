"""LLM Settings, OpenAI-compatible gateway, and local User Profile endpoints."""
from __future__ import annotations

from contextlib import closing
import sqlite3

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from .. import db, llm_client

router = APIRouter()

DEFAULT_PROFILE = {
    "display_name": "Vận Động Viên PickleIQ",
    "club": "CLB Pickleball Local",
    "dominant_hand": "right",
    "skill_level": "DUPR 3.5+",
    "preferred_mode": "doubles",
    "bio": "Theo dõi kỹ thuật di chuyển, bám vùng bếp (NVZ) và phối hợp đồng đội qua video.",
}


class UserProfilePayload(BaseModel):
    display_name: str | None = None
    club: str | None = None
    dominant_hand: str | None = None
    skill_level: str | None = None
    preferred_mode: str | None = None
    bio: str | None = None


def _sanitize_profile(row: dict | None) -> dict:
    src = row or {}
    return {
        "display_name": (src.get("display_name") or "").strip() or DEFAULT_PROFILE["display_name"],
        "club": (src.get("club") or "").strip() or DEFAULT_PROFILE["club"],
        "dominant_hand": src.get("dominant_hand") if src.get("dominant_hand") in ("right", "left") else DEFAULT_PROFILE["dominant_hand"],
        "skill_level": (src.get("skill_level") or "").strip() or DEFAULT_PROFILE["skill_level"],
        "preferred_mode": src.get("preferred_mode") if src.get("preferred_mode") in ("doubles", "singles") else DEFAULT_PROFILE["preferred_mode"],
        "bio": (src.get("bio") if src.get("bio") is not None else DEFAULT_PROFILE["bio"]).strip(),
    }


@router.get("/profile")
def get_user_profile(request: Request):
    try:
        with closing(db.connect()) as con, con:
            row = con.execute("SELECT * FROM account_profiles WHERE user_id = ?",
                              (request.state.user["id"],)).fetchone()
            return _sanitize_profile(dict(row) if row is not None else None)
    except sqlite3.OperationalError:
        return dict(DEFAULT_PROFILE)


@router.put("/profile")
def update_user_profile(payload: UserProfilePayload, request: Request):
    current = get_user_profile(request)
    data = payload.model_dump()
    next_prof = _sanitize_profile({
        "display_name": data["display_name"] if data["display_name"] is not None else current["display_name"],
        "club": data["club"] if data["club"] is not None else current["club"],
        "dominant_hand": data["dominant_hand"] if data["dominant_hand"] is not None else current["dominant_hand"],
        "skill_level": data["skill_level"] if data["skill_level"] is not None else current["skill_level"],
        "preferred_mode": data["preferred_mode"] if data["preferred_mode"] is not None else current["preferred_mode"],
        "bio": data["bio"] if data["bio"] is not None else current["bio"],
    })
    db.init_db()
    with closing(db.connect()) as con, con:
        con.execute(
            """
            INSERT INTO account_profiles
            (user_id, display_name, club, dominant_hand, skill_level, preferred_mode, bio, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
              display_name=excluded.display_name, club=excluded.club,
              dominant_hand=excluded.dominant_hand, skill_level=excluded.skill_level,
              preferred_mode=excluded.preferred_mode, bio=excluded.bio,
              updated_at=excluded.updated_at
            """,
            (
                request.state.user["id"],
                next_prof["display_name"],
                next_prof["club"],
                next_prof["dominant_hand"],
                next_prof["skill_level"],
                next_prof["preferred_mode"],
                next_prof["bio"],
                db.now(),
            ),
        )
    return next_prof


class LLMSettingsPayload(BaseModel):
    provider: str | None = None
    base_url: str | None = None
    api_key: str | None = None
    model: str | None = None
    coaching_model: str | None = None
    report_model: str | None = None
    vision_enabled: bool | None = None
    language: str | None = None
    allowed_models: list[str] | None = None


class LLMTestPayload(BaseModel):
    provider: str | None = None
    base_url: str | None = None
    api_key: str | None = None
    model: str | None = None


@router.get("/llm/settings")
def get_llm_settings():
    return llm_client.sanitize_llm_config(llm_client.get_effective_llm_config())


@router.put("/llm/settings")
def update_llm_settings(payload: LLMSettingsPayload):
    try:
        return llm_client.save_llm_settings(payload.model_dump())
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc


@router.delete("/llm/settings/key")
def delete_llm_api_key():
    return llm_client.clear_saved_api_key()


@router.post("/llm/settings/test")
def test_llm_settings(payload: LLMTestPayload | None = None):
    try:
        return llm_client.test_llm_connection(payload.model_dump() if payload else {})
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    except llm_client.LLMCallError as exc:
        raise HTTPException(exc.status_code, exc.message) from exc


@router.post("/llm/models/discover")
def discover_llm_models(payload: LLMTestPayload | None = None):
    try:
        return llm_client.discover_openai_models(payload.model_dump() if payload else {})
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    except llm_client.LLMCallError as exc:
        raise HTTPException(exc.status_code, exc.message) from exc
