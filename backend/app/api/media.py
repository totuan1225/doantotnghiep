"""Upload, video streaming (range requests), job status, reprocess."""
from __future__ import annotations

import logging
import mimetypes
import os
import re
import shutil
from pathlib import Path

import anyio
from fastapi import APIRouter, Form, HTTPException, Request, UploadFile
from fastapi.responses import JSONResponse, RedirectResponse, Response, StreamingResponse
from pydantic import BaseModel

from .. import db, pipeline, player_identities, results_export, self_stop, storage_s3, auto_player_profiles
from ..config import RUN_PROCESSING, STORAGE_BACKEND, VIDEO_DIR
from ..cv.mp4_faststart import ensure_faststart
from ..cv.video_io import probe
from ..jobs import gemini_runner, runner

log = logging.getLogger("api.media")

router = APIRouter()


class VideoUpdateIn(BaseModel):
    match_type: str | None = None
    coaching_focus: str | None = None


# Allowed values per PATCHable videos column. None is always allowed (unset).
_VIDEO_FIELD_VALUES = {
    "match_type": ("auto", "singles", "doubles"),
    "coaching_focus": ("form", "positioning"),
}


def _write_upload_and_probe(src_file, dest: Path, safe_name: str):
    with dest.open("wb") as f:
        shutil.copyfileobj(src_file, f)
    try:
        ensure_faststart(dest)
    except Exception as exc:
        log.warning("faststart skipped for %s: %s", safe_name, exc)
    return probe(str(dest))


@router.post("/videos")
def upload_video(file: UploadFile, request: Request, match_type: str = Form("auto"),
                       confirm_players: bool = Form(False), automatic_players: bool = Form(False)):
    # Capacity per side is 1 for singles (1 player per side), 2 for doubles.
    # When 'auto', Pass 1 will auto-detect match type from on-court player counts.
    if match_type not in _VIDEO_FIELD_VALUES["match_type"]:
        raise HTTPException(400, f"match_type must be one of {' | '.join(_VIDEO_FIELD_VALUES['match_type'])}")
    if confirm_players and automatic_players:
        raise HTTPException(422,'Chỉ chọn một chế độ nhận diện người chơi.')
    if confirm_players and (not RUN_PROCESSING or STORAGE_BACKEND != "local"):
        raise HTTPException(409, "Xác nhận Player trước phân tích hiện cần backend xử lý local; chưa hỗ trợ worker cloud.")
    # The anchor is drawn on a full-resolution frame, so the clip must live on
    # THIS machine (same reason as the guard above) — see player_identities.reference_image.
    video_id = db.new_id()
    user_id = request.state.user["id"]
    safe_name = os.path.basename(file.filename or "video.mp4")
    s3_key = None

    if STORAGE_BACKEND == "s3":
        # Written straight to the scratch path Pass 1 will read from — the
        # same file serves both as the S3 upload source and, since it's
        # already local, Pass 1 doesn't need to download anything back down
        # for this video (see pipeline._ensure_local_video).
        dest = storage_s3.scratch_path(video_id)
        try:
            meta = _write_upload_and_probe(file.file, dest, safe_name)
        except ValueError as exc:
            dest.unlink(missing_ok=True)
            raise HTTPException(400, str(exc)) from exc
        try:
            s3_key = storage_s3.upload_video(dest, video_id, user_id=user_id)
        except RuntimeError as exc:
            dest.unlink(missing_ok=True)
            raise HTTPException(500, str(exc)) from exc
    else:
        dest_dir = VIDEO_DIR / video_id
        dest_dir.mkdir(parents=True, exist_ok=True)
        dest = dest_dir / safe_name
        try:
            meta = _write_upload_and_probe(file.file, dest, safe_name)
        except ValueError as exc:
            shutil.rmtree(dest_dir, ignore_errors=True)
            raise HTTPException(400, str(exc)) from exc

    with db.connect() as con:
        con.execute(
            "INSERT INTO videos (id, filename, path, s3_key, fps, width, height, frame_count,"
            " uploaded_at, match_type, user_id)"
            " VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (video_id, safe_name, str(dest), s3_key, meta.fps, meta.width, meta.height,
             meta.frame_count, db.now(), match_type, user_id),
        )
        if confirm_players:
            con.execute("INSERT INTO player_identity_confirmations(video_id,status,updated_at) VALUES (?,'pending',?)",
                        (video_id, db.now()))
        elif automatic_players:
            from ..auto_player_profiles import begin
            begin(video_id,match_type,con=con)
    if confirm_players:
        job = {"job_id": None, "awaiting_player_confirmation": True}
    elif RUN_PROCESSING:
        # Immediately kick off Pass 1 in the background — the user goes
        # straight to the labeling UI while this runs.
        job = pipeline.start_processing(video_id)
    else:
        # This container only uploads/displays/syncs — the S3 write above
        # (unconditional, happens regardless of RUN_PROCESSING) is what
        # wakes the EC2 worker; see pipeline.seed_cloud_placeholder for why
        # this isn't a runner.submit call.
        pipeline.seed_cloud_placeholder(video_id)
        job = {"job_id": None, "queued_for_cloud": True}
    return {"id": video_id, "filename": safe_name, "fps": meta.fps,
            "width": meta.width, "height": meta.height,
            "frame_count": meta.frame_count, "match_type": match_type, **job}


@router.get("/videos")
def list_videos(request: Request):
    with db.connect() as con:
        user = request.state.user
        if user["role"] == "ADMIN":
            rows = con.execute("SELECT * FROM videos ORDER BY uploaded_at DESC").fetchall()
        else:
            rows = con.execute(
                "SELECT * FROM videos WHERE user_id=? ORDER BY uploaded_at DESC",
                (user["id"],),
            ).fetchall()
    return db.rows_to_dicts(rows)


@router.get("/videos/{video_id}")
def get_video(video_id: str):
    with db.connect() as con:
        row = con.execute("SELECT * FROM videos WHERE id=?", (video_id,)).fetchone()
        if row is None:
            raise HTTPException(404, "video not found")
        jobs = con.execute(
            "SELECT * FROM jobs WHERE video_id=? ORDER BY created_at DESC", (video_id,)
        ).fetchall()
    positions = {**runner.queue_positions(), **gemini_runner.queue_positions()}
    out_jobs = []
    for j in db.rows_to_dicts(jobs):
        j["queue_ahead"] = positions.get(j["id"]) if j["status"] == "queued" else None
        out_jobs.append(j)
    # Normalized player-detection exclusion polygons so the overlay can draw them.
    from ..cv.exclusions import zones_as_lists
    # RUN_PROCESSING=0: jobs rows here are informational mirrors of cloud
    # state (see pipeline.seed_cloud_placeholder/mirror_cloud_chain_status),
    # not real jobs.JobRunner entries — cancelling them locally would no-op
    # silently. The frontend uses this to hide the Cancel button for them.
    return {**dict(row), "jobs": out_jobs, "exclusion_zones": zones_as_lists(),
            "player_identity": player_identities.get_confirmation(video_id),
            "player_identity_profile": auto_player_profiles.get(video_id),
            "run_processing": RUN_PROCESSING}


@router.post('/videos/{video_id}/start-automatic')
def start_automatic(video_id: str):
    if not RUN_PROCESSING:
        raise HTTPException(409,'Tiếp tục clip đang chờ hiện cần backend xử lý local.')
    return pipeline.start_processing(video_id,first_only=True,automatic=True)


@router.patch("/videos/{video_id}")
def update_video(video_id: str, body: VideoUpdateIn):
    """Per-clip metadata that isn't produced by a pass — match_type (used by
    the coaching layer to defend against player-identity mis-tracking on
    singles clips) and coaching_focus (which metric family coaching reports
    evaluate — see rallyanalysis/coaching.py). Partial update: only fields
    present in the request body are written, so PATCHing one field never
    clears another."""
    fields = body.model_dump(exclude_unset=True)
    if not fields:
        raise HTTPException(400, "no fields to update")
    for name, value in fields.items():
        allowed = _VIDEO_FIELD_VALUES[name]
        if value is not None and value not in allowed:
            raise HTTPException(400, f"{name} must be one of {' | '.join(allowed)}")
    with db.connect() as con:
        row = con.execute("SELECT match_type FROM videos WHERE id=?", (video_id,)).fetchone()
        if row is None:
            raise HTTPException(404, "video not found")
        # The confirmation endpoint pins match_type together with the anchor:
        # changing it afterwards would make Pass 2 cap a different number of
        # players than the P1–P4 mapping the user drew.
        if "match_type" in fields and fields["match_type"] != row["match_type"]:
            confirmed = con.execute(
                "SELECT 1 FROM player_identity_confirmations WHERE video_id=? AND status='confirmed'",
                (video_id,)).fetchone()
            automatic = con.execute("SELECT 1 FROM player_identity_profiles WHERE video_id=? AND status='ready'",
                                    (video_id,)).fetchone()
            if confirmed or automatic:
                raise HTTPException(
                    409, "Clip đã xác nhận P1–P4 theo thể thức này. Không tự đổi thể thức sau khi xác nhận.")
        sets = ", ".join(f"{name}=?" for name in fields)
        con.execute(f"UPDATE videos SET {sets} WHERE id=?", (*fields.values(), video_id))
    return {"id": video_id, **fields}


@router.delete("/videos/{video_id}")
def delete_video(video_id: str):
    """Kills and fully removes a video: cancels any job for it on THIS
    container's own runner, wipes every DB row keyed to it (see
    db.VIDEO_SCOPED_TABLES), and deletes its S3 data.

    In the hybrid RUN_PROCESSING=0 setup, this container and the EC2 worker
    each run their own separate JobRunner — runner.cancel_video here can
    only ever stop a job THIS container started (true when RUN_PROCESSING=1,
    a no-op otherwise). To actually stop a job running ON THE WORKER, an S3
    kill-request marker is written first — cloud_ingest._tick_kill_requests
    picks it up on its next ~20s poll, cancels it there, deletes the
    worker's own local rows for this video, and finishes the S3 cleanup
    (video file + results). That's why the video/results S3 objects are
    deliberately NOT deleted from here when STORAGE_BACKEND=s3 — deleting
    them before the worker has actually stopped would just orphan a job
    still writing to files that no longer exist; the worker does that step
    itself, after it confirms the cancel. Local DB rows ARE deleted
    immediately either way, so the clip disappears from Past Clips right
    away regardless of how long the worker takes to notice."""
    with db.connect() as con:
        row = con.execute("SELECT path, s3_key FROM videos WHERE id=?", (video_id,)).fetchone()
        if row is None:
            raise HTTPException(404, "video not found")
        runner.cancel_video(video_id)
        gemini_runner.cancel_video(video_id)
        db.delete_video_rows(video_id, con=con)

    if STORAGE_BACKEND == "s3":
        storage_s3.upload_kill_request(video_id)
        storage_s3.cleanup_scratch(video_id)
    else:
        path = Path(row["path"])
        shutil.rmtree(path.parent, ignore_errors=True)
    return {"deleted": video_id}


@router.post("/videos/{video_id}/reprocess")
def reprocess(video_id: str, which: str = "pass2"):
    if which not in ("pass1", "pass2"):
        raise HTTPException(400, "which must be pass1 or pass2")
    if not RUN_PROCESSING:
        # This container has no mechanism to ask the cloud worker to
        # reprocess (no equivalent of the S3-upload trigger for "redo this
        # video") — refuse loudly rather than silently running it here,
        # which is exactly what RUN_PROCESSING=0 exists to prevent.
        raise HTTPException(
            400, "reprocess is not available on this container (RUN_PROCESSING=0) — "
                 "there is currently no way to trigger cloud reprocessing from here")
    with db.connect() as con:
        if con.execute("SELECT 1 FROM videos WHERE id=?", (video_id,)).fetchone() is None:
            raise HTTPException(404, "video not found")
    return pipeline.reprocess(video_id, which)


@router.post("/videos/{video_id}/sync-from-cloud")
def sync_from_cloud(video_id: str):
    """Manual trigger (UI button) — checks S3 for this video's exported
    cloud-processing results (see results_export.py, pipeline._finish_chain)
    and merges whatever is there into the local DB. Safe to call repeatedly:
    merge_video_results upserts, it never blind-inserts.

    Only meaningful on a RUN_PROCESSING=0 (UI-only) container: a
    RUN_PROCESSING=1 container either ran this itself (nothing to sync — its
    own DB already has the answer) or is the EC2 worker that WROTE the
    results in the first place. Rejecting the mismatch here, rather than
    just no-op'ing, avoids a subtler problem: mirror_cloud_chain_status
    below writes synthetic jobs rows to fake "active" status for a container
    that never runs jobs — on a container that DOES run real jobs via
    jobs.JobRunner, those synthetic rows would sit alongside/shadow the real
    ones for the same video and confuse Workspace.jsx's newest-row-per-kind
    display logic."""
    if STORAGE_BACKEND != "s3":
        raise HTTPException(400, "sync-from-cloud only applies when STORAGE_BACKEND=s3")
    if RUN_PROCESSING:
        raise HTTPException(
            400, "sync-from-cloud only applies on a RUN_PROCESSING=0 (UI-only) container")
    with db.connect() as con:
        if con.execute("SELECT 1 FROM videos WHERE id=?", (video_id,)).fetchone() is None:
            raise HTTPException(404, "video not found")
    try:
        payload = storage_s3.download_results(video_id)
    except RuntimeError as exc:
        raise HTTPException(502, str(exc)) from exc
    if payload is None:
        return {"found": False, "video_id": video_id,
                "message": "no cloud results yet — it may still be processing, or hasn't "
                           "started"}
    summary = results_export.merge_video_results(video_id, payload)
    pipeline.mirror_cloud_chain_status(video_id, summary["chain_status"])
    return {"found": True, **summary}


# video_id -> {window_index: etag} already merged. In-memory only, on
# purpose (see poll_cloud_windows docstring) — this is a cheap "don't
# re-download what we've already applied" cursor, not a durability
# guarantee; a process restart just means the next poll re-merges
# already-seen windows once, which merge_window_results makes harmless.
_merged_window_etags: dict[str, dict[int, str]] = {}


@router.post("/videos/{video_id}/poll-cloud-windows")
def poll_cloud_windows(video_id: str):
    """Lightweight incremental pull for live Pass 2 visibility while cloud
    processing is still in flight (see cv/pass2.py's per-window upload and
    results_export.merge_window_results). Meant to be called on a short
    interval (frontend uses the same ~3s tick it already polls job status
    on) while a video's cloud job looks active; distinct from
    sync-from-cloud, which merges the one final full export at chain end.

    Tracked by S3 object etag rather than "highest index seen": a
    reprocessed run's Pass 2 reuses the same window_N.json keys with new
    content, so an index-only watermark would wrongly skip re-merging a
    window that changed.

    Also pulls the live Pass 1 progress snapshot (see storage_s3.
    upload_progress / cv/pass1.py) if one exists — Pass 1 has no per-window
    checkpoints of its own, so without this the local UI shows nothing but
    "waiting for cloud worker" for however long Pass 1 takes, even though
    it's actively running.

    Only meaningful on a RUN_PROCESSING=0 (UI-only) container — same
    reasoning as sync-from-cloud's docstring: on a container that runs jobs
    for real, the synthetic activity nudges below (mark_cloud_pass2_active,
    mirror_cloud_progress) would collide with genuine jobs.JobRunner rows
    for the same video."""
    if STORAGE_BACKEND != "s3":
        raise HTTPException(400, "poll-cloud-windows only applies when STORAGE_BACKEND=s3")
    if RUN_PROCESSING:
        raise HTTPException(
            400, "poll-cloud-windows only applies on a RUN_PROCESSING=0 (UI-only) container")
    with db.connect() as con:
        if con.execute("SELECT 1 FROM videos WHERE id=?", (video_id,)).fetchone() is None:
            raise HTTPException(404, "video not found")

    try:
        progress_payload = storage_s3.download_progress(video_id)
    except RuntimeError as exc:
        raise HTTPException(502, str(exc)) from exc
    if progress_payload is not None:
        pipeline.mirror_cloud_progress(video_id, progress_payload)

    try:
        objects = storage_s3.list_window_objects(video_id)
    except RuntimeError as exc:
        raise HTTPException(502, str(exc)) from exc

    seen = _merged_window_etags.setdefault(video_id, {})
    merged = []
    for obj in objects:
        idx, etag = obj["index"], obj["etag"]
        if seen.get(idx) == etag:
            continue
        payload = storage_s3.download_window_results(video_id, idx)
        if payload is None:
            continue
        merged.append(results_export.merge_window_results(video_id, payload))
        seen[idx] = etag
    if merged:
        pipeline.mark_cloud_pass2_active(video_id, merged[-1]["window_index"],
                                          merged[-1]["total_windows"])
    return {"video_id": video_id, "new_windows": merged,
            "pass1_progress": progress_payload}


@router.post("/jobs/{job_id}/cancel")
def cancel_job(job_id: str):
    return {"cancelled": runner.cancel(job_id) or gemini_runner.cancel(job_id)}


@router.post("/videos/{video_id}/cancel")
def cancel_video_jobs(video_id: str):
    return {"cancelled": runner.cancel_video(video_id) + gemini_runner.cancel_video(video_id)}


class SelfStopIn(BaseModel):
    enabled: bool


@router.get("/self-stop")
def get_self_stop():
    """Current state of the EC2 self-stop-on-empty-queue toggle (see
    self_stop.py) — testing/ops control, unrelated to manual start/stop."""
    return {"enabled": self_stop.get_enabled()}


@router.post("/self-stop")
def set_self_stop(body: SelfStopIn):
    self_stop.set_enabled(body.enabled)
    if STORAGE_BACKEND == "s3":
        # Mirrors to S3 so the separate EC2 worker instance (which never sees
        # this container's local filesystem directly) picks it up on its next
        # cloud_ingest poll — see cloud_ingest._sync_self_stop.
        try:
            storage_s3.upload_self_stop_state(body.enabled)
        except Exception:
            log.exception("failed to sync self-stop toggle to S3 (non-fatal)")
    return {"enabled": body.enabled}


@router.get("/videos/{video_id}/thumbnail")
async def get_thumbnail(video_id: str):
    """Return a JPEG thumbnail for the video (extracted from the middle frame).
    Generated on first request, then cached as thumb.jpg next to the video."""
    import subprocess
    with db.connect() as con:
        row = con.execute("SELECT path FROM videos WHERE id=?", (video_id,)).fetchone()
    if row is None:
        raise HTTPException(404, "video not found")
    video_path = Path(row["path"])
    if not video_path.exists():
        raise HTTPException(404, "video file missing on disk")
    thumb_path = video_path.parent / "thumb.jpg"
    if not thumb_path.exists():
        try:
            await anyio.to_thread.run_sync(
                lambda: subprocess.run(
                    ["ffmpeg", "-y", "-ss", "2", "-i", str(video_path),
                     "-vframes", "1", "-q:v", "4", "-vf", "scale=640:-2",
                     str(thumb_path)],
                    capture_output=True, timeout=15,
                )
            )
        except Exception as exc:
            log.warning("thumbnail generation failed for %s: %s", video_id, exc)
            raise HTTPException(500, "failed to generate thumbnail") from exc
    if not thumb_path.exists():
        raise HTTPException(500, "thumbnail not generated")
    from fastapi.responses import FileResponse
    return FileResponse(
        thumb_path, media_type="image/jpeg",
        headers={"Cache-Control": "public, max-age=86400"},
    )


_RANGE_RE = re.compile(r"^bytes=(\d*)-(\d*)$")
_CHUNK = 256 * 1024


def _parse_byte_range(range_header: str, size: int) -> tuple[int, int] | None:
    """Parse an HTTP ``Range`` header into an inclusive ``(start, end)`` tuple,
    or return ``None`` when the header is syntactically invalid or unsatisfiable."""
    m = _RANGE_RE.match(range_header.strip())
    if not m:
        return None
    start_s, end_s = m.group(1), m.group(2)
    if not start_s and not end_s:
        return None
    if size <= 0:
        return None
    if not start_s:
        suffix_len = int(end_s)
        if suffix_len <= 0:
            return None
        start = max(0, size - suffix_len)
        end = size - 1
        return start, end
    start = int(start_s)
    end = min(int(end_s), size - 1) if end_s else size - 1
    if start >= size or end < start:
        return None
    return start, end


@router.get("/videos/{video_id}/stream")
@router.head("/videos/{video_id}/stream")
async def stream_video(video_id: str, request: Request):
    with db.connect() as con:
        row = con.execute("SELECT path, s3_key, filename FROM videos WHERE id=?", (video_id,)).fetchone()
    if row is None:
        raise HTTPException(404, "video not found")

    if STORAGE_BACKEND == "s3":
        # 302 to a presigned S3 URL rather than proxying bytes through this
        # instance: the <video> tag's src is a plain URL (VideoPlayer.jsx),
        # so the browser follows the redirect transparently — including
        # subsequent Range requests, which S3 supports natively, so scrubbing
        # still works with no frontend changes.
        if not row["s3_key"]:
            raise HTTPException(404, "video has no S3 object recorded")
        url = storage_s3.generate_presigned_url(row["s3_key"])
        return RedirectResponse(url, status_code=302)

    from ..paths import resolve_video_path
    path = resolve_video_path(row["path"], video_id, row["filename"])
    if not path.exists():
        raise HTTPException(404, "video file missing on disk")
    size = path.stat().st_size
    media_type = mimetypes.guess_type(str(path))[0] or "video/mp4"

    range_header = request.headers.get("range")
    start, end = 0, max(0, size - 1)
    status = 200
    if range_header:
        parsed = _parse_byte_range(range_header, size)
        if parsed is None:
            return Response(
                status_code=416,
                headers={"Content-Range": f"bytes */{size}", "Accept-Ranges": "bytes"},
            )
        start, end = parsed
        status = 206

    length = max(0, end - start + 1) if size > 0 else 0
    headers = {
        "Accept-Ranges": "bytes",
        "Cache-Control": "no-transform",
        "Content-Length": str(length),
        "Content-Type": media_type,
    }
    if status == 206:
        headers["Content-Range"] = f"bytes {start}-{end}/{size}"

    if request.method == "HEAD":
        return Response(status_code=status, headers=headers)

    async def iter_file():
        with path.open("rb") as f:
            f.seek(start)
            remaining = length
            while remaining > 0:
                if await request.is_disconnected():
                    break
                data = await anyio.to_thread.run_sync(f.read, min(_CHUNK, remaining))
                if not data:
                    break
                remaining -= len(data)
                yield data

    return StreamingResponse(iter_file(), status_code=status, headers=headers)


@router.get("/videos/{video_id}/export-match")
def export_match_endpoint(video_id: str, request: Request, download: bool = False):
    """Xuất toàn bộ kết quả phân tích trận đấu ra định dạng JSON chuẩn giải đấu / iSports."""
    import json
    from ..match_export import build_isports_match_json

    try:
        base_url = str(request.base_url).rstrip("/")
        data = build_isports_match_json(video_id, host_base_url=base_url)
        headers: dict[str, str] = {}
        if download:
            filename = f"match_{video_id[:8]}.json"
            headers["Content-Disposition"] = f'attachment; filename="{filename}"'
        # Format đẹp sẵn indent=2
        json_str = json.dumps(data, ensure_ascii=False, indent=2)
        return Response(content=json_str, media_type="application/json", headers=headers)
    except ValueError as exc:
        raise HTTPException(404, str(exc)) from exc
    except Exception as exc:
        log.exception("export-match failed for %s", video_id)
        raise HTTPException(500, f"Export match failed: {exc}") from exc

