"""Overlay metadata persistence. All annotation the frontend draws is stored
as JSON chunks keyed by (video, source, chunk_index) — the original video is
never edited or copied; visuals are regenerated from this metadata on
demand. Chunks cover CHUNK_FRAMES frames so the player only fetches what is
near the playhead."""
from __future__ import annotations

from bisect import bisect_left, bisect_right
from collections import defaultdict

from .. import db

CHUNK_FRAMES = 900  # 30 s at 30 fps


def chunk_index(frame: int) -> int:
    return frame // CHUNK_FRAMES


def clear(video_id: str, source: str) -> None:
    with db.connect() as con:
        con.execute("DELETE FROM overlays WHERE video_id=? AND source=?", (video_id, source))


def write_entries(video_id: str, source: str, entries: list[dict]) -> None:
    """Entries must each carry an 'f' frame field. Merges with any chunk
    already stored (used for incremental streaming during Pass 1)."""
    by_chunk: dict[int, list[dict]] = defaultdict(list)
    for e in entries:
        by_chunk[chunk_index(e["f"])].append(e)
    with db.connect() as con:
        for ci, ents in by_chunk.items():
            row = con.execute(
                "SELECT payload FROM overlays WHERE video_id=? AND source=? AND chunk_index=?",
                (video_id, source, ci),
            ).fetchone()
            existing = db.loads(row["payload"], []) if row else []
            merged = {e["f"]: e for e in existing}
            merged.update({e["f"]: e for e in ents})
            payload = db.dumps([merged[f] for f in sorted(merged)])
            con.execute(
                "INSERT OR REPLACE INTO overlays (video_id, source, chunk_index, payload)"
                " VALUES (?,?,?,?)",
                (video_id, source, ci, payload),
            )


class OverlayReader:
    """In-memory chunk cache for multiple ``read_range`` calls on one
    ``(video_id, source)`` without re-opening SQLite or re-parsing chunk JSON."""

    def __init__(self, video_id: str, source: str):
        self.video_id = video_id
        self.source = source
        self._chunks: dict[int, tuple[list[int], list[dict]]] = {}

    def _load_missing(self, c0: int, c1: int) -> None:
        missing = [ci for ci in range(c0, c1 + 1) if ci not in self._chunks]
        if not missing:
            return
        min_ci, max_ci = missing[0], missing[-1]
        with db.connect() as con:
            rows = con.execute(
                "SELECT chunk_index, payload FROM overlays WHERE video_id=? AND source=?"
                " AND chunk_index BETWEEN ? AND ? ORDER BY chunk_index",
                (self.video_id, self.source, min_ci, max_ci),
            ).fetchall()
        loaded: dict[int, tuple[list[int], list[dict]]] = {}
        for r in rows:
            ents = db.loads(r["payload"], [])
            if ents and any(ents[i]["f"] > ents[i + 1]["f"] for i in range(len(ents) - 1)):
                ents = sorted(ents, key=lambda e: e["f"])
            loaded[int(r["chunk_index"])] = ([e["f"] for e in ents], ents)
        for ci in missing:
            self._chunks[ci] = loaded.get(ci, ([], []))

    def read_range(self, start_frame: int, end_frame: int) -> list[dict]:
        if end_frame < start_frame:
            return []
        c0, c1 = chunk_index(start_frame), chunk_index(end_frame)
        self._load_missing(c0, c1)
        out: list[dict] = []
        for ci in range(c0, c1 + 1):
            frames, ents = self._chunks.get(ci, ([], []))
            if not frames:
                continue
            lo = bisect_left(frames, start_frame)
            hi = bisect_right(frames, end_frame)
            if lo < hi:
                out.extend(ents[lo:hi])
        return out


def read_range(video_id: str, source: str, start_frame: int, end_frame: int) -> list[dict]:
    c0, c1 = chunk_index(start_frame), chunk_index(end_frame)
    with db.connect() as con:
        rows = con.execute(
            "SELECT payload FROM overlays WHERE video_id=? AND source=?"
            " AND chunk_index BETWEEN ? AND ? ORDER BY chunk_index",
            (video_id, source, c0, c1),
        ).fetchall()
    out: list[dict] = []
    for r in rows:
        out.extend(e for e in db.loads(r["payload"], [])
                   if start_frame <= e["f"] <= end_frame)
    return out
