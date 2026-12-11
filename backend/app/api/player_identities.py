"""Confirm physical P1..P4 once before local Studio processing starts."""
from __future__ import annotations

import math

import cv2
from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import Response
from pydantic import BaseModel, ConfigDict, Field

from .. import db, player_identities

router = APIRouter()


class PlayerAnchorIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    player_id: int = Field(ge=1, le=4)
    box: tuple[float, float, float, float]


class ConfirmationIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    reference_frame: int = Field(ge=0)
    match_type: str
    players: list[PlayerAnchorIn] = Field(min_length=2, max_length=4)


def _video(video_id: str) -> dict:
    with db.connect() as con:
        row = con.execute("SELECT * FROM videos WHERE id=?", (video_id,)).fetchone()
    if row is None:
        raise HTTPException(404, "video not found")
    return dict(row)


@router.get("/videos/{video_id}/player-identities")
def get_player_identities(video_id: str):
    _video(video_id)
    return player_identities.get_confirmation(video_id) or {"status": "unconfirmed", "players": []}


@router.get('/videos/{video_id}/match-type-suggestion')
def suggest_match_type(video_id: str):
    video=_video(video_id)
    # Explicit uploads and immutable confirmations already know the format.
    if video.get('match_type') in ('singles','doubles'):
        return {'status':'selected','match_type':video['match_type'],'sampled_frames':0}
    from ..cv.match_type_preview import suggest
    return suggest(video)


@router.get("/videos/{video_id}/player-identities/frame")
def get_reference_frame(video_id: str, frame: int = Query(ge=0)):
    image = player_identities.reference_image(_video(video_id), frame)
    ok, encoded = cv2.imencode(".jpg", image, [cv2.IMWRITE_JPEG_QUALITY, 94])
    if not ok:
        raise HTTPException(500, "Không xuất được ảnh khung hình.")
    return Response(encoded.tobytes(), media_type="image/jpeg", headers={"Cache-Control": "private, no-store"})


def validate_confirmation(body: ConfirmationIn) -> list[dict]:
    """Shared validation for first confirmation and the offline legacy repair."""
    count = {"singles": 2, "doubles": 4}.get(body.match_type)
    if count is None or len(body.players) != count:
        raise HTTPException(422, "Hãy chọn đúng 2 người cho đánh đơn hoặc 4 người cho đánh đôi.")
    players = sorted((p.model_dump(mode="json") for p in body.players), key=lambda p: p["player_id"])
    if [p["player_id"] for p in players] != list(range(1, count + 1)):
        raise HTTPException(422, "Mỗi Player phải được xác nhận đúng một lần.")
    for i, p in enumerate(players):
        x1, y1, x2, y2 = p["box"]
        if (not all(math.isfinite(v) and 0 <= v <= 1 for v in p["box"])
                or x2 - x1 < .015 or y2 - y1 < .025):
            raise HTTPException(422, "Khoanh đủ thân người trong khung hình, không để vùng chọn quá nhỏ.")
        # Two slots cannot name the same physical box. Slight neighbouring
        # overlap is allowed; a mostly covered person needs a clearer frame.
        for other in players[:i]:
            a, b, c, d = other["box"]
            intersection = max(0, min(x2, c) - max(x1, a)) * max(0, min(y2, d) - max(y1, b))
            if intersection > .55 * min((x2 - x1) * (y2 - y1), (c - a) * (d - b)):
                raise HTTPException(422, "Hai Player đang khoanh cùng người hoặc che nhau quá nhiều; hãy chọn khung rõ hơn.")
    return players


@router.put("/videos/{video_id}/player-identities")
def confirm_player_identities(video_id: str, body: ConfirmationIn):
    video = _video(video_id)
    players = validate_confirmation(body)
    # A clip with no row yet (legacy /testing upload, or a Studio clip whose
    # pending row was lost) may still be anchored as long as nothing has run
    # for it — the job/result guards below are what keep the anchor immutable
    # in practice, not the presence of the pending row itself.
    current = player_identities.get_confirmation(video_id)
    if current and current["status"] == "confirmed":
        if (current["reference_frame"] == body.reference_frame and current["players"] == players
                and video["match_type"] == body.match_type):
            return current
        raise HTTPException(409, "Danh tính clip đã được xác nhận. Không tự thay mapping đã dùng để phân tích.")
    # Validate image decoding and crop sizes before storing the immutable anchor.
    image = player_identities.reference_image(video, body.reference_frame)
    h, w = image.shape[:2]
    if any((p["box"][2] - p["box"][0]) * w < 8 or (p["box"][3] - p["box"][1]) * h < 16 for p in players):
        raise HTTPException(422, "Người được chọn quá nhỏ; hãy khoanh đủ đầu và chân.")
    with db.connect() as con:
        con.execute("BEGIN IMMEDIATE")
        if con.execute("SELECT 1 FROM jobs WHERE video_id=? AND status IN ('queued','running')", (video_id,)).fetchone():
            raise HTTPException(409, "Clip đang xử lý; chưa thể xác nhận lại danh tính.")
        if (con.execute("SELECT 1 FROM overlays WHERE video_id=? AND source='pass2' LIMIT 1", (video_id,)).fetchone()
                or con.execute("SELECT 1 FROM coaching_reports WHERE video_id=? LIMIT 1", (video_id,)).fetchone()):
            raise HTTPException(409, "Clip đã có kết quả phân tích. Hãy tải một bản clip mới để xác nhận trước khi chạy.")
        # Immutable compare-and-set also handles simultaneous confirm requests.
        existing = con.execute("SELECT status FROM player_identity_confirmations WHERE video_id=?", (video_id,)).fetchone()
        if existing and existing["status"] == "confirmed":
            raise HTTPException(409, "Danh tính clip vừa được xác nhận ở một yêu cầu khác; hãy tải lại.")
        con.execute("INSERT INTO player_identity_confirmations(video_id,status,reference_frame,players_json,updated_at)"
                    " VALUES (?,'confirmed',?,?,?) ON CONFLICT(video_id) DO UPDATE SET"
                    " status='confirmed',reference_frame=excluded.reference_frame,players_json=excluded.players_json,updated_at=excluded.updated_at",
                    (video_id, body.reference_frame, db.dumps(players), db.now()))
        con.execute("UPDATE videos SET match_type=? WHERE id=?", (body.match_type, video_id))
    return player_identities.get_confirmation(video_id)
