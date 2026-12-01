"""Tests for lossless MP4 faststart relocation, HTTP Range parsing, and OverlayReader."""
from __future__ import annotations

import shutil
import struct
import tempfile
from pathlib import Path

from fastapi.testclient import TestClient

from app import db
from app.api.media import _parse_byte_range
from app.cv import overlays
from app.cv.mp4_faststart import ensure_faststart, needs_faststart
from app.main import app


def _box(tag: bytes, payload: bytes) -> bytes:
    return struct.pack(">I4s", 8 + len(payload), tag) + payload


def _build_synthetic_mp4(*, faststart: bool, use_co64: bool = False) -> tuple[bytes, int]:
    """Construct a minimal valid MP4 container skeleton with stco or co64 offsets."""
    ftyp = _box(b"ftyp", b"isom\x00\x00\x02\x00isomavc1mp41")
    mdat_payload = b"SAMPLE_CHUNK_0_XYZ" + b"SAMPLE_CHUNK_1_ABC"
    mdat = _box(b"mdat", mdat_payload)

    def make_moov(chunk0_off: int, chunk1_off: int) -> bytes:
        if use_co64:
            chunk_box = _box(b"co64", struct.pack(">I I Q Q", 0, 2, chunk0_off, chunk1_off))
        else:
            chunk_box = _box(b"stco", struct.pack(">I I I I", 0, 2, chunk0_off, chunk1_off))
        stbl = _box(b"stbl", chunk_box)
        minf = _box(b"minf", stbl)
        mdia = _box(b"mdia", minf)
        trak = _box(b"trak", mdia)
        return _box(b"moov", trak)

    placeholder_moov = make_moov(0, 0)
    if faststart:
        mdat_start = len(ftyp) + len(placeholder_moov)
        moov = make_moov(mdat_start + 8, mdat_start + 8 + 18)
        return ftyp + moov + mdat, len(moov)
    mdat_start = len(ftyp)
    moov = make_moov(mdat_start + 8, mdat_start + 8 + 18)
    return ftyp + mdat + moov, len(moov)


def _extract_chunk_offsets(raw: bytes, use_co64: bool) -> tuple[int, int]:
    tag = b"co64" if use_co64 else b"stco"
    idx = raw.index(tag)
    if use_co64:
        return struct.unpack_from(">Q Q", raw, idx + 12)
    return struct.unpack_from(">I I", raw, idx + 12)


def test_faststart_relocates_stco_and_is_idempotent():
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "tail.mp4"
        raw, moov_sz = _build_synthetic_mp4(faststart=False, use_co64=False)
        p.write_bytes(raw)

        assert needs_faststart(p) is True
        assert ensure_faststart(p) is True
        assert needs_faststart(p) is False
        assert ensure_faststart(p) is False

        out = p.read_bytes()
        assert len(out) == len(raw)
        assert out.index(b"moov") < out.index(b"mdat")
        c0, c1 = _extract_chunk_offsets(out, use_co64=False)
        assert out[c0:c0 + 18] == b"SAMPLE_CHUNK_0_XYZ"
        assert out[c1:c1 + 18] == b"SAMPLE_CHUNK_1_ABC"
        assert moov_sz > 0


def test_faststart_relocates_co64():
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "tail64.mp4"
        raw, _ = _build_synthetic_mp4(faststart=False, use_co64=True)
        p.write_bytes(raw)
        assert ensure_faststart(p) is True
        out = p.read_bytes()
        c0, c1 = _extract_chunk_offsets(out, use_co64=True)
        assert out[c0:c0 + 18] == b"SAMPLE_CHUNK_0_XYZ"
        assert out[c1:c1 + 18] == b"SAMPLE_CHUNK_1_ABC"


def test_faststart_skips_non_mp4():
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "clip.mkv"
        p.write_bytes(b"\x1a\x45\xdf\xa3" + b"\x00" * 32)
        assert needs_faststart(p) is False
        assert ensure_faststart(p) is False


def test_parse_byte_range():
    assert _parse_byte_range("bytes=0-", 1000) == (0, 999)
    assert _parse_byte_range("bytes=100-199", 1000) == (100, 199)
    assert _parse_byte_range("bytes=900-9999", 1000) == (900, 999)
    assert _parse_byte_range("bytes=-250", 1000) == (750, 999)
    assert _parse_byte_range("bytes=-5000", 1000) == (0, 999)
    assert _parse_byte_range("bytes=1000-", 1000) is None
    assert _parse_byte_range("bytes=200-100", 1000) is None
    assert _parse_byte_range("bytes=-", 1000) is None
    assert _parse_byte_range("items=0-5", 1000) is None


def test_stream_head_suffix_and_416():
    vid = db.new_id()
    td = tempfile.mkdtemp(prefix="piq_stream_")
    fpath = Path(td) / "sample.mp4"
    payload = bytes(range(256)) * 4  # 1024 bytes
    fpath.write_bytes(payload)
    try:
        with db.connect() as con:
            con.execute(
                "INSERT INTO videos (id, filename, path, fps, width, height, frame_count, uploaded_at)"
                " VALUES (?,?,?,?,?,?,?,?)",
                (vid, "sample.mp4", str(fpath), 30.0, 640, 360, 30, db.now()),
            )
        client = TestClient(app)

        r_head = client.head(f"/api/videos/{vid}/stream")
        assert r_head.status_code == 200
        assert r_head.headers["accept-ranges"] == "bytes"
        assert r_head.headers["content-length"] == "1024"
        assert r_head.content == b""

        r_suf = client.get(f"/api/videos/{vid}/stream", headers={"Range": "bytes=-10"})
        assert r_suf.status_code == 206
        assert r_suf.headers["content-range"] == "bytes 1014-1023/1024"
        assert r_suf.content == payload[-10:]

        r_416 = client.get(f"/api/videos/{vid}/stream", headers={"Range": "bytes=2000-"})
        assert r_416.status_code == 416
        assert r_416.headers["content-range"] == "bytes */1024"
    finally:
        with db.connect() as con:
            con.execute("DELETE FROM videos WHERE id=?", (vid,))
        shutil.rmtree(td, ignore_errors=True)


def test_overlay_reader_matches_read_range():
    vid = db.new_id()
    try:
        entries = [{"f": f, "v": f * 2} for f in (10, 50, 899, 900, 901, 1799, 1805)]
        overlays.write_entries(vid, "pass2", entries)
        reader = overlays.OverlayReader(vid, "pass2")
        for a, b in ((0, 60), (890, 905), (900, 1800), (0, 2000), (1200, 1100)):
            assert reader.read_range(a, b) == overlays.read_range(vid, "pass2", a, b)
    finally:
        overlays.clear(vid, "pass2")


if __name__ == "__main__":
    test_faststart_relocates_stco_and_is_idempotent()
    test_faststart_relocates_co64()
    test_faststart_skips_non_mp4()
    test_parse_byte_range()
    test_stream_head_suffix_and_416()
    test_overlay_reader_matches_read_range()
    print("test_mp4_faststart: ALL 6 PASSED")
