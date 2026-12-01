"""Pure-Python lossless ISO-BMFF (MP4 / MOV) ``faststart`` relocator.

Moves the ``moov`` atom before the first ``mdat`` atom and adjusts ``stco`` /
``co64`` chunk offsets in-place via an atomic temp file + ``os.replace``.
No re-encoding, no frame or timestamp alteration, no external ``ffmpeg``
binary required. Files that already have ``moov`` before ``mdat`` return
``False`` after inspecting only the top-level box headers (~16-64 bytes).
"""
from __future__ import annotations

import logging
import os
import shutil
import struct
import tempfile
from pathlib import Path

log = logging.getLogger("cv.mp4_faststart")

_MP4_EXTS = {".mp4", ".mov", ".m4v", ".3gp"}
_CONTAINER_BOXES = frozenset({
    b"moov", b"trak", b"edts", b"mdia", b"minf", b"dinf", b"stbl", b"udta",
})
_COPY_CHUNK = 1024 * 1024


def _iter_top_boxes(f, file_size: int) -> list[tuple[bytes, int, int]]:
    """Return top-level ``(box_type, offset, size)`` tuples."""
    boxes: list[tuple[bytes, int, int]] = []
    pos = 0
    while pos + 8 <= file_size:
        f.seek(pos)
        hdr = f.read(8)
        if len(hdr) < 8:
            break
        size, btype = struct.unpack(">I4s", hdr)
        if size == 1:
            ext = f.read(8)
            if len(ext) < 8:
                break
            size = struct.unpack(">Q", ext)[0]
            if size < 16:
                raise ValueError(f"invalid 64-bit box size {size} at {pos}")
        elif size == 0:
            size = file_size - pos
        elif size < 8:
            raise ValueError(f"invalid box size {size} at {pos}")
        if pos + size > file_size:
            raise ValueError(f"truncated box {btype!r} at {pos}: {pos + size} > {file_size}")
        boxes.append((btype, pos, size))
        pos += size
    return boxes


def _patch_moov_offsets(buf: bytearray, start: int, end: int, delta: int,
                        shift_from: int, shift_to: int) -> None:
    """Recursively shift ``stco`` / ``co64`` chunk offsets in [shift_from, shift_to)."""
    pos = start
    while pos + 8 <= end:
        size, btype = struct.unpack_from(">I4s", buf, pos)
        hdr_len = 8
        if size == 1:
            if pos + 16 > end:
                break
            size = struct.unpack_from(">Q", buf, pos + 8)[0]
            hdr_len = 16
        elif size == 0:
            size = end - pos
        if size < hdr_len or pos + size > end:
            break

        payload_start = pos + hdr_len
        box_end = pos + size

        if btype == b"stco" and payload_start + 8 <= box_end:
            count = struct.unpack_from(">I", buf, payload_start + 4)[0]
            table_start = payload_start + 8
            if table_start + 4 * count <= box_end:
                for i in range(count):
                    off_pos = table_start + 4 * i
                    val = struct.unpack_from(">I", buf, off_pos)[0]
                    if shift_from <= val < shift_to:
                        new_val = val + delta
                        if new_val > 0xFFFFFFFF:
                            raise OverflowError("stco 32-bit offset overflow during faststart")
                        struct.pack_into(">I", buf, off_pos, new_val)
        elif btype == b"co64" and payload_start + 8 <= box_end:
            count = struct.unpack_from(">I", buf, payload_start + 4)[0]
            table_start = payload_start + 8
            if table_start + 8 * count <= box_end:
                for i in range(count):
                    off_pos = table_start + 8 * i
                    val = struct.unpack_from(">Q", buf, off_pos)[0]
                    if shift_from <= val < shift_to:
                        struct.pack_into(">Q", buf, off_pos, val + delta)
        elif btype in _CONTAINER_BOXES:
            _patch_moov_offsets(buf, payload_start, box_end, delta, shift_from, shift_to)
        elif btype == b"meta" and payload_start + 4 <= box_end:
            # ISO 14496-12 FullBox: 4-byte version/flags before children (QuickTime omits version if 1st child len).
            child_size = struct.unpack_from(">I", buf, payload_start + 4)[0] if payload_start + 8 <= box_end else 0
            meta_children = payload_start + 4 if child_size >= 8 else payload_start
            _patch_moov_offsets(buf, meta_children, box_end, delta, shift_from, shift_to)

        pos = box_end


def needs_faststart(path: str | Path) -> bool:
    """True when ``path`` is an MP4/MOV whose ``moov`` box sits after ``mdat``."""
    p = Path(path)
    if p.suffix.lower() not in _MP4_EXTS or not p.is_file():
        return False
    size = p.stat().st_size
    if size < 16:
        return False
    try:
        with p.open("rb") as f:
            boxes = _iter_top_boxes(f, size)
    except ValueError:
        return False
    if not boxes or boxes[0][0] != b"ftyp":
        return False
    first_mdat = next((off for btype, off, _ in boxes if btype == b"mdat"), None)
    moov_offs = [off for btype, off, _ in boxes if btype == b"moov"]
    return first_mdat is not None and len(moov_offs) == 1 and moov_offs[0] > first_mdat


def _copy_span(src_f, dst_f, start: int, length: int) -> None:
    if length <= 0:
        return
    src_f.seek(start)
    remaining = length
    while remaining > 0:
        chunk = src_f.read(min(_COPY_CHUNK, remaining))
        if not chunk:
            raise EOFError("unexpected EOF while relocating MP4 data")
        dst_f.write(chunk)
        remaining -= len(chunk)


def ensure_faststart(path: str | Path) -> bool:
    """Relocate trailing ``moov`` atom to sit before first ``mdat`` atomically.

    Returns ``True`` if the file was rewritten to faststart layout, ``False`` if
    already faststart or not a relocatable single-moov MP4/MOV container.
    Never modifies the original file unless the full replacement write
    succeeds cleanly.
    """
    p = Path(path)
    if p.suffix.lower() not in _MP4_EXTS or not p.is_file():
        return False
    size = p.stat().st_size
    if size < 16:
        return False

    try:
        with p.open("rb") as f:
            boxes = _iter_top_boxes(f, size)
    except ValueError as exc:
        log.debug("skip faststart for %s: %s", p.name, exc)
        return False

    if not boxes or boxes[0][0] != b"ftyp":
        return False
    mdat_boxes = [(off, bsize) for btype, off, bsize in boxes if btype == b"mdat"]
    moov_boxes = [(off, bsize) for btype, off, bsize in boxes if btype == b"moov"]
    if not mdat_boxes or len(moov_boxes) != 1:
        return False

    first_mdat_off = mdat_boxes[0][0]
    moov_off, moov_size = moov_boxes[0]
    if moov_off < first_mdat_off:
        return False

    # Read moov into memory and update chunk offsets in [first_mdat_off, moov_off).
    with p.open("rb") as f:
        f.seek(moov_off)
        moov_buf = bytearray(f.read(moov_size))
    if len(moov_buf) != moov_size:
        raise EOFError(f"short read on moov atom in {p}")

    _patch_moov_offsets(
        moov_buf, 0, len(moov_buf),
        delta=moov_size,
        shift_from=first_mdat_off,
        shift_to=moov_off,
    )

    fd, tmp_name = tempfile.mkstemp(prefix=f".{p.stem}_fs_", suffix=p.suffix, dir=str(p.parent))
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "wb") as out_f, p.open("rb") as in_f:
            _copy_span(in_f, out_f, 0, first_mdat_off)
            out_f.write(moov_buf)
            _copy_span(in_f, out_f, first_mdat_off, moov_off - first_mdat_off)
            moov_end = moov_off + moov_size
            _copy_span(in_f, out_f, moov_end, size - moov_end)
            out_f.flush()
            os.fsync(out_f.fileno())
        if tmp_path.stat().st_size != size:
            raise IOError("faststart temp size mismatch")
        shutil.copymode(str(p), str(tmp_path))
        os.replace(str(tmp_path), str(p))
        log.info("faststart relocated moov (%d KB) to offset %d for %s",
                 moov_size // 1024, first_mdat_off, p.name)
        return True
    except Exception:
        tmp_path.unlink(missing_ok=True)
        raise
