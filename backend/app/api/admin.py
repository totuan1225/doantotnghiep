"""Administrator operations. Return explicit public columns, never secrets or paths."""
from __future__ import annotations

import json
import shutil
import threading
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from .. import config, db
from ..jobs import gemini_runner, runner
from .deps import require_role

router = APIRouter(prefix="/admin", dependencies=[Depends(require_role("ADMIN"))])
_actions_lock = threading.Lock()
USER_COLUMNS = "u.id,u.name,u.email,u.role,u.status,u.created_at"
VIDEO_COLUMNS = "v.id,v.filename,v.user_id,v.uploaded_at,v.fps,v.frame_count,v.width,v.height,v.match_type"


def _audit(con, actor, action, target, reason, details):
    con.execute("INSERT INTO admin_audit(id,actor_id,action,target_id,reason,details_json,created_at) VALUES (?,?,?,?,?,?,?)",
                (db.new_id(), actor["id"], action, target, reason,
                 json.dumps(details, ensure_ascii=False), db.now()))


def _page(con, sql, params, page, page_size, order):
    total = con.execute(f"SELECT COUNT(*) FROM ({sql})", params).fetchone()[0]
    rows = con.execute(f"{sql} ORDER BY {order} LIMIT ? OFFSET ?",
                       (*params, page_size, (page - 1) * page_size)).fetchall()
    return {"items": db.rows_to_dicts(rows), "total": total, "page": page, "page_size": page_size}


class AccountChange(BaseModel):
    role: Literal["LEARNER", "COACH", "ADMIN"] | None = None
    status: Literal["active", "disabled"] | None = None
    reason: str = Field(min_length=3, max_length=500)


class JobAction(BaseModel):
    reason: str = Field(min_length=3, max_length=500)


@router.get("/overview")
def overview():
    with db.connect() as con:
        users = dict(con.execute("SELECT role,COUNT(*) FROM users GROUP BY role").fetchall())
        jobs = dict(con.execute("SELECT status,COUNT(*) FROM jobs GROUP BY status").fetchall())
        videos = con.execute("SELECT COUNT(*) FROM videos").fetchone()[0]
        disabled = con.execute("SELECT COUNT(*) FROM users WHERE status='disabled'").fetchone()[0]
    return {"users": users, "disabled_users": disabled, "videos": videos, "jobs": jobs,
            "run_processing": config.RUN_PROCESSING}


@router.get("/users")
def users(q: str = Query("", max_length=200), role: Literal["", "LEARNER", "COACH", "ADMIN"] = "",
          status: Literal["", "active", "disabled"] = "", page: int = Query(1, ge=1),
          page_size: int = Query(20, ge=1, le=100)):
    with db.connect() as con:
        return _page(con, f"SELECT {USER_COLUMNS},(SELECT COUNT(*) FROM videos v WHERE v.user_id=u.id) video_count "
                     "FROM users u WHERE (u.name LIKE ? OR u.email LIKE ?) "
                     "AND (?='' OR u.role=?) AND (?='' OR u.status=?)",
                     (f"%{q}%", f"%{q}%", role, role, status, status), page, page_size, "u.created_at DESC,u.id")


@router.get("/users/{user_id}")
def user_detail(user_id: str):
    with db.connect() as con:
        row = con.execute(f"SELECT {USER_COLUMNS} FROM users u WHERE u.id=?", (user_id,)).fetchone()
        if not row:
            raise HTTPException(404, "Không tìm thấy tài khoản")
        video_count = con.execute("SELECT COUNT(*) FROM videos WHERE user_id=?", (user_id,)).fetchone()[0]
    return {**dict(row), "video_count": video_count}


@router.patch("/users/{user_id}")
def update_user(user_id: str, body: AccountChange, actor: dict = Depends(require_role("ADMIN"))):
    reason = body.reason.strip()
    if len(reason) < 3 or (body.role is None and body.status is None):
        raise HTTPException(422, "Cần thay đổi vai trò/trạng thái và nhập lý do ít nhất 3 ký tự")
    with db.connect() as con:
        con.execute("BEGIN IMMEDIATE")
        row = con.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
        if not row:
            raise HTTPException(404, "Không tìm thấy tài khoản")
        role, status = body.role or row["role"], body.status or row["status"]
        if user_id == actor["id"] and (role != "ADMIN" or status != "active"):
            raise HTTPException(409, "Bạn không thể tự khóa hoặc hạ quyền tài khoản của mình")
        if row["role"] == "ADMIN" and row["status"] == "active" and (role != "ADMIN" or status != "active"):
            count = con.execute("SELECT COUNT(*) FROM users WHERE role='ADMIN' AND status='active'").fetchone()[0]
            if count <= 1:
                raise HTTPException(409, "Phải giữ ít nhất một quản trị viên hoạt động")
        if role == row["role"] and status == row["status"]:
            raise HTTPException(409, "Chưa có thay đổi để lưu")
        con.execute("UPDATE users SET role=?,status=?,auth_version=auth_version+1 WHERE id=?", (role, status, user_id))
        _audit(con, actor, "account.update", user_id, reason,
               {"before": {"role": row["role"], "status": row["status"]}, "after": {"role": role, "status": status}})
    return user_detail(user_id)


@router.get("/videos")
def videos(q: str = Query("", max_length=200), owner: str = Query("", max_length=200),
           status: Literal["", "queued", "running", "done", "error", "cancelled", "unprocessed"] = "",
           since: float | None = Query(None, ge=0), until: float | None = Query(None, ge=0),
           page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100)):
    if since is not None and until is not None and since > until:
        raise HTTPException(422, "Ngày bắt đầu phải trước ngày kết thúc")
    with db.connect() as con:
        sql = f"SELECT {VIDEO_COLUMNS},u.name owner_name,u.email owner_email,"
        sql += (
                     "(SELECT status FROM jobs j WHERE j.video_id=v.id ORDER BY created_at DESC,rowid DESC LIMIT 1) status "
                     "FROM videos v LEFT JOIN users u ON u.id=v.user_id WHERE v.filename LIKE ? "
                     "AND (?='' OR v.user_id=?) AND (? IS NULL OR v.uploaded_at>=?) AND (? IS NULL OR v.uploaded_at<=?)")
        return _page(con, f"SELECT * FROM ({sql}) WHERE (?='' OR COALESCE(status,'unprocessed')=?)",
                     (f"%{q}%", owner, owner, since, since, until, until, status, status), page, page_size, "uploaded_at DESC,id")


@router.get("/videos/{video_id}")
def video_detail(video_id: str):
    with db.connect() as con:
        row = con.execute(f"SELECT {VIDEO_COLUMNS},u.name owner_name,u.email owner_email FROM videos v "
                          "LEFT JOIN users u ON u.id=v.user_id WHERE v.id=?", (video_id,)).fetchone()
        if not row:
            raise HTTPException(404, "Không tìm thấy video")
    return dict(row)


@router.get("/jobs")
def jobs(status: Literal["", "queued", "running", "done", "error", "cancelled"] = "",
         video_id: str = Query("", max_length=200), page: int = Query(1, ge=1),
         page_size: int = Query(20, ge=1, le=100)):
    with db.connect() as con:
        result = _page(con, "SELECT j.id,j.video_id,j.kind,j.status,j.progress,j.created_at,j.updated_at,v.filename "
                       "FROM jobs j LEFT JOIN videos v ON v.id=j.video_id "
                       "WHERE (?='' OR j.status=?) AND (?='' OR j.video_id=?)",
                       (status, status, video_id, video_id), page, page_size, "j.created_at DESC,j.id")
    positions = runner.queue_positions()
    for row in result["items"]:
        row["queue_ahead"] = positions.get(row["id"])
    return result


@router.post("/jobs/{job_id}/{action}")
def job_action(job_id: str, action: Literal["cancel", "retry"], body: JobAction,
               actor: dict = Depends(require_role("ADMIN"))):
    if len(body.reason.strip()) < 3:
        raise HTTPException(422, "Nhập lý do ít nhất 3 ký tự")
    if not config.RUN_PROCESSING:
        raise HTTPException(409, "Máy chủ này chỉ đồng bộ từ cloud; không điều khiển được worker từ xa")
    with _actions_lock:
        with db.connect() as con:
            job = con.execute("SELECT * FROM jobs WHERE id=?", (job_id,)).fetchone()
            if not job:
                raise HTTPException(404, "Không tìm thấy tác vụ")
            if action == "cancel":
                if job["status"] not in ("queued", "running"):
                    raise HTTPException(409, "Tác vụ đã kết thúc")
                if not (runner.cancel(job_id) or gemini_runner.cancel(job_id)):
                    raise HTTPException(409, "Tác vụ không thuộc worker hiện tại hoặc đã kết thúc")
                result = {"cancel_requested": True}
            else:
                if job["status"] not in ("error", "cancelled") or job["kind"] not in ("pass1", "pass2"):
                    raise HTTPException(409, "Chỉ thử lại Pass 1/Pass 2 lỗi hoặc đã hủy")
                if con.execute("SELECT 1 FROM jobs WHERE video_id=? AND status IN ('queued','running')", (job["video_id"],)).fetchone():
                    raise HTTPException(409, "Video đang có tác vụ chờ hoặc đang xử lý")
                video = con.execute("SELECT 1 FROM videos WHERE id=?", (job["video_id"],)).fetchone()
                if not video:
                    raise HTTPException(404, "Video không còn tồn tại")
                from .. import pipeline
                result = pipeline.reprocess(job["video_id"], job["kind"])
            _audit(con, actor, f"job.{action}", job_id, body.reason.strip(), result)
    return result


@router.get("/audit")
def audit(q: str = Query("", max_length=200), page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100)):
    with db.connect() as con:
        return _page(con, "SELECT a.*,u.name actor_name FROM admin_audit a LEFT JOIN users u ON u.id=a.actor_id "
                     "WHERE a.action LIKE ? OR a.target_id LIKE ? OR a.reason LIKE ? OR u.name LIKE ?",
                     (f"%{q}%",) * 4, page, page_size, "a.created_at DESC,a.id")


@router.get("/system")
def system():
    usage = shutil.disk_usage(config.DATA_DIR)
    return {"api": "online", "storage": config.STORAGE_BACKEND, "run_processing": config.RUN_PROCESSING,
            "worker_alive": runner._thread.is_alive(), "disk_total": usage.total, "disk_free": usage.free,
            "modules": [
                {"name": "Phân tích video PickleIQ", "status": "available"},
                {"name": "LMS · khóa học, quiz, lịch học, thanh toán", "status": "not_integrated"},
                {"name": "Webcam · pickleball_coach", "status": "not_integrated"},
                {"name": "Phân loại cú đánh · pickle-pal", "status": "not_integrated"},
                {"name": "Chiến thuật, highlight & TTS · pickleball-ai-coach", "status": "not_integrated"},
            ]}
