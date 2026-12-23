import json
import zipfile

import numpy as np
import pytest

from app.cv.video_io import VideoMeta
from scripts import export_cvat_tracknet as cvat
from scripts import export_tracknet_dataset as tracknet


META = VideoMeta(30, 640, 360, 60)
XML = """<annotations><version>1.1</version><meta><task>
<id>12</id><source>match.mp4</source><size>60</size><mode>interpolation</mode>
<start_frame>0</start_frame><stop_frame>59</stop_frame><frame_filter/>
<original_size><width>640</width><height>360</height></original_size>
</task></meta>
<track label="ball" source="manual">
  <points frame="0" keyframe="1" outside="0" occluded="0" points="1,3"/>
  <points frame="1" keyframe="0" outside="0" occluded="0" points="2,3"/>
  <points frame="2" keyframe="1" outside="0" occluded="0" points="3.5,4"/>
  <points frame="3" keyframe="1" outside="1" occluded="0" points="4,5"/>
  <points frame="4" keyframe="1" outside="0" occluded="1" points="5,6"/>
</track>
<track label="ball" source="auto">
  <points frame="5" keyframe="1" outside="0" occluded="0" points="6,7"/>
</track>
<track label="hit" source="manual">
  <points frame="2" keyframe="1" outside="0" occluded="0" points="8,9"/>
</track></annotations>"""


@pytest.mark.parametrize(("old", "new"), [
    ("match.mp4", "different.mp4"), ("<size>60", "<size>61"), ("<width>640", "<width>320"),
    ("<start_frame>0", "<start_frame>1"), ("<stop_frame>59", "<stop_frame>58"),
    ("<frame_filter/>", "<frame_filter>step=2</frame_filter>"),
    ('frame="2"', 'frame="0"'), ('frame="2"', 'frame="60"'),
    ("3.5,4", "640,4"), ("3.5,4", "3,-1"), ("3.5,4", "nan,4"), ("3.5,4", "1,2;3,4"),
    ('source="manual"', 'source="auto"'), ("<annotations>", "<!DOCTYPE annotations><annotations>"),
])
def test_reject_incompatible_labels(tmp_path, old, new):
    path = tmp_path / "task.xml"
    path.write_text(XML.replace(old, new))
    with pytest.raises(ValueError):
        cvat.read_labels(path, tmp_path / "match.mp4", META)


@pytest.fixture
def inputs(tmp_path, monkeypatch):
    video = tmp_path / "match.mp4"
    video.write_bytes(b"train")
    other = tmp_path / "other.mp4"
    other.write_bytes(b"val")
    xml = tmp_path / "train.xml"
    xml.write_text(XML)
    archive = tmp_path / "val.zip"
    with zipfile.ZipFile(archive, "w") as zf:
        zf.writestr("annotations.xml", XML.replace("match.mp4", "other.mp4").replace("12", "13"))
    monkeypatch.setattr(cvat, "probe", lambda path: META)
    monkeypatch.setattr(tracknet, "probe", lambda path: META)
    monkeypatch.setattr(tracknet, "iter_frames", lambda path, **kwargs: enumerate(
        np.zeros((3, META.height, META.width, 3), dtype=np.uint8)))
    return [(video, xml)], [(other, archive)]


def test_manual_points_keep_pixel_coordinates_and_original_triplets(tmp_path, inputs):
    run = tmp_path / "run"
    cvat.export_run(run, *inputs)
    assert json.loads((run / "split.json").read_text()) == {"train": ["cvat_12"], "val": ["cvat_13"]}
    manifest = json.loads((run / "dataset/manifest.json").read_text())
    assert manifest["train_videos"] == ["cvat_12"]
    assert manifest["val_videos"] == ["cvat_13"]
    rows = manifest["samples"]
    assert [r["anchor_frame"] for r in rows] == [0, 2, 0, 2]
    assert rows[0]["frame_indices"] == [0, 0, 0]
    assert rows[1]["frame_indices"] == [0, 1, 2]
    assert rows[1]["labels_px"] == [[1, 3], None, [3.5, 4]]
    assert len(list(run.rglob("*.jpg"))) == 6
    with pytest.raises(ValueError, match="đã tồn tại"):
        cvat.export_run(run, *inputs)


def test_reject_repeated_task_or_identical_video(tmp_path, inputs):
    train, val = inputs
    run = tmp_path / "run"
    with pytest.raises(ValueError, match="Trùng"):
        cvat.export_run(run, train, train)
    val[0][0].write_bytes(train[0][0].read_bytes())
    with pytest.raises(ValueError, match="Trùng"):
        cvat.export_run(run, train, val)
    assert not run.exists()


def test_write_error_cannot_publish_incomplete_run(tmp_path, inputs, monkeypatch):
    monkeypatch.setattr(tracknet.cv2, "imwrite", lambda *args: False)
    run = tmp_path / "run"
    with pytest.raises(OSError, match="Failed to write"):
        cvat.export_run(run, *inputs)
    assert not run.exists()


def test_pickleiq_export_uses_same_triplets(tmp_path, inputs, monkeypatch):
    monkeypatch.setattr(tracknet, "_video_path", lambda vid: inputs[0][0][0])
    monkeypatch.setattr(tracknet, "_labeled_frames", lambda vid: {2: (3.5, 4)})
    rows = tracknet._export_video("original", tmp_path)
    assert rows[0]["labels_px"] == [None, None, [3.5, 4]]
    assert rows[0]["video_id"] == "original"
