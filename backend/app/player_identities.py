"""Clip-local, user-confirmed identity references. No model inference here."""
from __future__ import annotations

from pathlib import Path

import cv2
from fastapi import HTTPException

from . import db


def get_confirmation(video_id: str) -> dict | None:
    with db.connect() as con:
        row = con.execute("SELECT * FROM player_identity_confirmations WHERE video_id=?", (video_id,)).fetchone()
    if row is None:
        return None
    return {"status": row["status"], "reference_frame": row["reference_frame"],
            "players": db.loads(row["players_json"], []), "updated_at": row["updated_at"]}


def require_confirmation(video_id: str) -> None:
    confirmation = get_confirmation(video_id)
    if confirmation and confirmation["status"] != "confirmed":
        from .auto_player_profiles import get
        if get(video_id) is not None:
            return
        raise HTTPException(409, "Hãy xác nhận danh tính P1–P4 trước khi phân tích clip.")


def reference_image(video: dict, frame: int):
    if not 0 <= frame < int(video.get("frame_count") or 0):
        raise HTTPException(422, "Khung hình nằm ngoài clip.")
    if not Path(video["path"]).is_file():
        raise HTTPException(409, "Video chưa có trên máy phân tích này.")
    cap = cv2.VideoCapture(video["path"])
    try:
        cap.set(cv2.CAP_PROP_POS_FRAMES, frame)
        ok, image = cap.read()
        if not ok:
            raise HTTPException(422, "Không đọc được khung hình đã chọn.")
        return image
    finally:
        cap.release()
