"""Reject pre-serve retrieval without erasing short serves or sparse tracking."""
import json

import pytest

from ... import db
from ...api import annotate
from ...cv import overlays
from ...refine import config
from .. import readiness
from ..active_play import is_supported_rally_span, player_end_frame, trim_active_play_spans


def track(start=0, fps=30, crossing=False):
    entries = []
    for i in range(61):
        y = 2 + (9 * i / 60 if crossing else .5 * i / 60)
        entries.append({"f": start + round(i * fps / 30), "world": [3, y],
                        "ball": [300, 100 + y * 20, None, .9], "obs": True})
    return entries


@pytest.mark.parametrize("fps", [30, 60])
def test_weak_waiting_is_removed_but_next_live_exchange_survives(fps):
    wait = track(fps=fps)
    # Retrieval: bounce precedes a detector hit; this is not a serve attempt.
    wait[30]["evt"] = {"kind": "bounce", "in": True}
    wait[45]["evt"] = {"kind": "hit", "in": True}
    assert trim_active_play_spans(wait, 0, 3 * fps, fps, mean_p_live=.52) == []
    live = track(fps=fps, crossing=True)
    assert trim_active_play_spans(live, 0, 3 * fps, fps, mean_p_live=.52)


def test_interpolated_flight_cannot_validate_a_waiting_interval():
    entries = track()
    entries.extend({"f": f, "world": [3, 10], "ball": [300, 300, None, 0],
                    "obs": False, "interp": True} for f in range(70, 85))
    assert not is_supported_rally_span(entries, 0, 90, 30, .52)


@pytest.mark.parametrize("confidence", [None, .8])
def test_unknown_or_strong_live_score_preserves_existing_result(confidence):
    assert trim_active_play_spans(track(), 0, 90, mean_p_live=confidence)


@pytest.mark.parametrize("entries", [[], track()[:4], [{"f": f, "world": [3, 2]} for f in range(60)]])
def test_missing_sparse_or_legacy_ball_samples_do_not_prove_waiting(entries):
    assert trim_active_play_spans(entries, 0, 90, mean_p_live=.52)


def test_serve_fault_before_net_is_kept():
    entries = track()
    for i, entry in enumerate(entries):
        y = .5 + 3 * i / 60
        entry["world"] = [3, y]
        entry["ball"] = [300, 100 + y * 20, None, .9]
    entries[0]["evt"] = {"kind": "hit", "in": True}
    entries[-1]["evt"] = {"kind": "bounce", "in": True}
    assert trim_active_play_spans(entries, 0, 90, mean_p_live=.52)


def test_missing_ball_at_end_does_not_cut_live_rally():
    assert trim_active_play_spans(track(crossing=True), 0, 150, mean_p_live=.52)[-1][1] == 150
    assert player_end_frame(track(crossing=True), 0, 150, 30)==150


def test_confirmed_out_bounce_stops_players_before_playback_tail():
    # Terminal out bounce is observed, followed by dead ball; not just the
    # final successful detector sample of a live rally.
    def flight(a,b,x0,y0,x1,y1,px0,py0,px1,py1):
        return [{'f':f,'world':[x0+(x1-x0)*(f-a)/(b-a),y0+(y1-y0)*(f-a)/(b-a)],
                 'ball':[px0+(px1-px0)*(f-a)/(b-a),py0+(py1-py0)*(f-a)/(b-a),3,.9],
                 'obs':True} for f in range(a,b+1)]
    entries=flight(10,50,3.,2.,3.,10.,900,200,900,600)
    entries+=flight(51,80,3.,10.,7.5,10.,900,600,1600,600)
    entries[-1]['evt']={'kind':'bounce','in':False,'side':'near'}
    entries+=flight(81,110,7.5,10.,8.,10.,1600,600,1620,600)
    assert player_end_frame(entries,0,120,30)==80


@pytest.fixture
def stored_candidates(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "test.db")
    db.init_db()
    monkeypatch.setattr(config, "load_config", lambda *_: config.RefineConfig(out_dir=str(tmp_path)))
    with db.connect() as con:
        con.execute("INSERT INTO videos(id,filename,path,fps,uploaded_at) VALUES (?,?,?,?,?)",
                    ("wait-test", "synthetic.mp4", "/synthetic.mp4", 30, db.now()))
        con.execute("INSERT INTO rally_labels(id,video_id,source,start_frame,end_frame) VALUES (?,?,?,?,?)",
                    ("window", "wait-test", "pass1", 0, 300))
    records = [{"pass1_window_id": "window", "pass1_start_frame": 0, "pass1_end_frame": 300,
                "refined_start_frame": start, "refined_end_frame": start + 90,
                "verdict": "rally", "confidence": {"mean_p_live": .52}}
               for start in (0, 150)]
    path = tmp_path / "wait-test.json"
    path.write_text(json.dumps({"records": records}), encoding="utf-8")
    overlays.write_entries("wait-test", "pass2", track() + track(150, crossing=True))
    return records, path


def test_api_readiness_agree_and_surviving_contact_ids_stay_stable(stored_candidates):
    records, _ = stored_candidates
    api_result = annotate.get_refined("wait-test")
    assert len(api_result["rallies"]) == 1
    assert api_result['rallies'][0]['player_end_frame']==api_result['rallies'][0]['end_frame']
    assert api_result['windows'][0]['segments'][0]['player_end_frame']==api_result['rallies'][0]['player_end_frame']
    assert api_result["excluded_rallies"] == [
        {"start_frame": 0, "end_frame": 90, "reason": "no_live_play_evidence"}]
    ready = readiness._get_rallies("wait-test")
    assert [r["id"] for r in ready] == ["window_s1"]
    assert [(r["start_frame"], r["end_frame"]) for r in ready] == [
        (r["start_frame"], r["end_frame"]) for r in api_result["rallies"]]


def test_all_waiting_does_not_resurrect_raw_pass1_window(stored_candidates):
    records, path = stored_candidates
    path.write_text(json.dumps({"records": records[:1]}), encoding="utf-8")
    assert readiness._get_rallies("wait-test") == []
    response = annotate.get_refined("wait-test")
    assert response["rallies"] == []
    assert response["windows"][0]["rejection_reason"] == "no_live_play_evidence"


def test_user_drawn_and_human_labels_are_not_rejected(stored_candidates):
    with db.connect() as con:
        con.execute("UPDATE rally_labels SET meta=? WHERE id='window'", ('{"user_drawn":true}',))
    assert len(annotate.get_refined("wait-test")["rallies"]) == 2
    assert any(r["start_frame"] == 0 for r in readiness._get_rallies("wait-test"))
    with db.connect() as con:
        con.execute("INSERT INTO rally_labels(id,video_id,source,start_frame,end_frame) VALUES (?,?,?,?,?)",
                    ("human", "wait-test", "human", 10, 80))
    assert [r["id"] for r in readiness._get_rallies("wait-test")] == ["human"]


def test_existing_zero_kept_refiner_fallback_is_preserved(stored_candidates):
    records, path = stored_candidates
    for record in records:
        record["verdict"] = "rejected"
        record["rejection_reason"] = "no_serve"
    path.write_text(json.dumps({"records": records}), encoding="utf-8")
    assert [r["id"] for r in readiness._get_rallies("wait-test")] == ["window"]


def test_mixed_record_excludes_only_wait_not_the_later_valid_serve(stored_candidates):
    records, path = stored_candidates
    records[0]["refined_end_frame"] = 390
    path.write_text(json.dumps({"records": records[:1]}), encoding="utf-8")
    serve = track(210)
    for i, entry in enumerate(serve):
        y = .5 + 3 * i / 60
        entry["world"] = [3, y]
        entry["ball"] = [300, 100 + y * 20, None, .9]
    serve[0]["evt"] = {"kind": "hit", "in": True}
    serve[-1]["evt"] = {"kind": "bounce", "in": True}
    overlays.clear("wait-test", "pass2")
    overlays.write_entries("wait-test", "pass2", track() + serve)
    response = annotate.get_refined("wait-test")
    assert len(response["rallies"]) == 1
    assert len(response["excluded_rallies"]) == 1
    assert response["excluded_rallies"][0]["end_frame"] < response["rallies"][0]["start_frame"]
    assert response["windows"][0]["ai_verdict"] == "rally"
    assert [r["id"] for r in readiness._get_rallies("wait-test")] == ["window_s1"]
