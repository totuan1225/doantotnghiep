"""Build a TrackNet dataset from reviewed CVAT for video 1.1 task exports."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.config import DATA_DIR  # noqa: E402
from app.cv.ball_tracknet import INPUT_H, INPUT_W  # noqa: E402
from app.cv.video_io import VideoMeta, probe  # noqa: E402
from scripts.export_tracknet_dataset import export_labeled_video  # noqa: E402


def _read_xml(path: Path) -> ET.Element:
    # Read only the annotation document, never extract archive paths to disk.
    limit = 64 * 1024 * 1024
    if zipfile.is_zipfile(path):
        with zipfile.ZipFile(path) as archive:
            if archive.namelist().count("annotations.xml") != 1:
                raise ValueError("Cần đúng một annotations.xml trong ZIP của task.")
            with archive.open("annotations.xml") as stream:
                raw = stream.read(limit + 1)
    else:
        with path.open("rb") as stream:
            raw = stream.read(limit + 1)
    if len(raw) > limit:
        raise ValueError("XML vượt giới hạn 64 MiB.")
    xml = raw.decode("utf-8-sig")
    if "<!DOCTYPE" in xml or "\x00" in xml:
        raise ValueError("Chỉ nhận XML UTF-8 không có DTD.")
    return ET.fromstring(xml)


def read_labels(path: Path, video: Path, meta: VideoMeta) -> tuple[str, dict[int, tuple[float, float]]]:
    root = _read_xml(path)
    task = root.find("meta/task")
    if (root.tag != "annotations" or root.findtext("version") != "1.1" or task is None
            or task.findtext("mode") != "interpolation"):
        raise ValueError("Hãy xuất một task theo định dạng CVAT for video 1.1.")
    task_id = task.findtext("id", "")
    if not re.fullmatch(r"[1-9][0-9]*", task_id):
        raise ValueError("Mã task không hợp lệ.")
    expected = {
        "source": video.name, "size": str(meta.frame_count),
        "original_size/width": str(meta.width), "original_size/height": str(meta.height),
        "start_frame": "0", "stop_frame": str(meta.frame_count - 1),
    }
    for field, value in expected.items():
        if task.findtext(field) != value:
            raise ValueError(f"Task {task_id} không khớp video gốc tại {field}.")
    if task.findtext("frame_filter", "").strip() not in ("", "step=1"):
        raise ValueError("Chỉ nhận task giữ nguyên từng frame.")

    labels = {}
    for track in root.findall("track"):
        if track.get("label") != "ball" or track.get("source") != "manual":
            continue
        for point in track.findall("points"):
            if (point.get("keyframe"), point.get("outside"), point.get("occluded")) != ("1", "0", "0"):
                continue
            frame = int(point.get("frame", ""))
            x, y = map(float, point.get("points", "").split(","))
            if not (0 <= frame < meta.frame_count and 0 <= x < meta.width and 0 <= y < meta.height):
                raise ValueError(f"Task {task_id}, frame {frame} hoặc tâm bóng ngoài giới hạn.")
            if frame in labels:
                raise ValueError(f"Task {task_id} có nhiều tâm bóng ở frame {frame}.")
            labels[frame] = (x, y)
    if not labels:
        raise ValueError(f"Task {task_id} không có mốc ball thủ công nhìn thấy được.")
    return f"cvat_{task_id}", dict(sorted(labels.items()))


def export_run(run: Path, train: list, val: list) -> None:
    if run.exists():
        raise ValueError("Lần chạy đã tồn tại. Hãy chọn tên khác.")
    run.parent.mkdir(parents=True, exist_ok=True)
    split = {"train": [], "val": []}
    samples = []
    videos = set()
    tasks = set()
    with tempfile.TemporaryDirectory(dir=run.parent) as tmp:
        dataset = Path(tmp) / "dataset"
        for group, pairs in (("train", train), ("val", val)):
            for video, annotation in pairs:
                vid, labels = read_labels(annotation, video, probe(str(video)))
                with video.open("rb") as stream:
                    digest = hashlib.file_digest(stream, "sha256").digest()
                if vid in tasks or digest in videos:
                    raise ValueError(f"Trùng task hoặc video tại {vid}.")
                tasks.add(vid)
                videos.add(digest)
                rows = export_labeled_video(vid, video, labels, dataset)
                if len(rows) != len(labels):
                    raise ValueError(f"Không đọc được đủ frame cho {vid}.")
                split[group].append(vid)
                samples.extend(rows)
                print(f"{group} {vid} · {len(rows)} mẫu")
        manifest = {
            "input_w": INPUT_W, "input_h": INPUT_H, "samples": samples,
            "train_videos": split["train"], "val_videos": split["val"],
        }
        (dataset / "manifest.json").write_text(json.dumps(manifest, indent=2))
        (Path(tmp) / "split.json").write_text(json.dumps(split, indent=2))
        Path(tmp).rename(run)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run")
    for group in ("train", "val"):
        parser.add_argument("--" + group, nargs=2, action="append", type=Path,
                            metavar=("VIDEO", "XML_OR_ZIP"), required=True)
    args = parser.parse_args()
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]*", args.run):
        parser.error("Tên lần chạy không hợp lệ.")
    run = DATA_DIR / "training" / args.run
    try:
        export_run(run, args.train, args.val)
    except (ValueError, OSError, ET.ParseError, zipfile.BadZipFile) as exc:
        parser.error(str(exc))
    print(run / "dataset" / "manifest.json")


if __name__ == "__main__":
    main()
