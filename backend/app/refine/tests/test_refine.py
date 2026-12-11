"""Orchestrator behaviour: splits, end snap, output contract (spec 4-6)."""
from __future__ import annotations

import numpy as np
from dataclasses import replace

from ..classifiers import RulesClassifier
from ..config import RefineConfig
from ..io_loaders import Pass1Window, TrackingData
from ..refine import refine_window
from .synth import FPS, serve_rally_scene, toss_scene, two_rally_scene


def test_possession_splits_high_live_probability_without_losing_next_serve(monkeypatch):
    from .. import refine as module
    from ..features import compute_features
    from ..serve_gate import score_serve
    td, contact, _ = serve_rally_scene(rally_s=12,tail_s=2)
    gate=score_serve(compute_features(td,CFG),contact+.8,contact+5.5,CFG,
                     search_from=contact-1)
    td.held_by=np.zeros(td.n,np.int32)
    td.held_by[240:300]=1  # measured possession at 8–10 seconds
    class AlwaysLive:
        def predict_proba(self,feats):return np.full(len(feats.t),.95)
    def serve(_feats,start,end,_cfg,**kwargs):
        return replace(gate,contact_t=3. if start<8 else 10.5)
    monkeypatch.setattr(module,'score_serve',serve)
    monkeypatch.setattr(module,'snap_end',lambda _,a,b,c:(b,'falling_edge'))
    result=refine_window(Pass1Window('both',0,td.n-1),td,CFG,AlwaysLive())
    rallies=[r for r in result.records if r['verdict']=='rally']
    assert len(rallies)==2
    assert rallies[0]['refined_end_frame']<240
    assert 300<=rallies[1]['refined_start_frame']<=315
    assert rallies[1]['refined_end_frame']>=td.n-2

CFG = RefineConfig()

RECORD_KEYS = {
    "pass1_window_id", "pass1_start", "pass1_end",
    "pass1_start_frame", "pass1_end_frame",
    "verdict", "rejection_reason",
    "refined_start", "refined_end", "refined_start_frame", "refined_end_frame",
    "confidence", "splits", "diagnostics",
}
CONFIDENCE_KEYS = {"mean_p_live", "serve_gate_score", "net_crossings_per_10s"}


def test_split_window_emits_two_records_same_id():
    td, spans = two_rally_scene()
    w = Pass1Window("w-split", int((spans[0][0] - 1) * FPS),
                    int((spans[1][1] + 1) * FPS))
    dbg = refine_window(w, td, CFG, RulesClassifier(CFG))
    rallies = [r for r in dbg.records if r["verdict"] == "rally"]
    assert len(rallies) == 2
    assert all(r["pass1_window_id"] == "w-split" for r in rallies)
    assert all(len(r["splits"]) == 2 for r in rallies)
    # records don't overlap and are ordered
    assert rallies[0]["refined_end"] <= rallies[1]["refined_start"]


def test_missing_ball_tail_does_not_prove_a_terminal_bounce():
    td, t_contact, t_last_bounce = serve_rally_scene(tail_s=4.0)
    w = Pass1Window("w-end", int((t_contact - 1) * FPS), td.n - 1)
    dbg = refine_window(w, td, CFG, RulesClassifier(CFG))
    rallies = [r for r in dbg.records if r["verdict"] == "rally"]
    assert len(rallies) == 1
    # This fixture has no observations after the bounce. It cannot establish
    # rest, a fault, or the end of a point; preserve the classifier boundary.
    assert rallies[0]['diagnostics']['snap_end_kind'] == 'live_falling_edge'
    assert rallies[0]['refined_end'] > t_last_bounce + CFG.post_roll_s + 1
    # start anchored at serve contact minus pre-roll
    assert abs(rallies[0]["refined_start"] - (t_contact - CFG.pre_roll_s)) < 0.6


def test_output_contract():
    td, t_contact, _ = serve_rally_scene()
    w = Pass1Window("w-contract", int((t_contact - 1) * FPS), td.n - 1)
    dbg = refine_window(w, td, CFG, RulesClassifier(CFG))
    for r in dbg.records:
        assert set(r) == RECORD_KEYS
        assert set(r["confidence"]) == CONFIDENCE_KEYS
        assert r["verdict"] in ("rally", "rejected")
        if r["verdict"] == "rally":
            assert r["rejection_reason"] is None
            assert isinstance(r["refined_start_frame"], int)
            assert r["refined_start"] < r["refined_end"]
        else:
            assert r["rejection_reason"] is not None
            if r["rejection_reason"] == "too_short":
                # carries the refined (trimmed) span it was measured against,
                # so the UI can show raw-vs-trimmed duration for a drop
                assert r["refined_start"] is not None and r["refined_end"] is not None
                assert r["refined_start"] < r["refined_end"]
            else:
                assert r["refined_start"] is None and r["refined_end"] is None


def test_rejected_window_carries_reason():
    td = toss_scene()
    w = Pass1Window("w-toss", 20, td.n - 20)
    dbg = refine_window(w, td, CFG, RulesClassifier(CFG))
    assert dbg.records
    for r in dbg.records:
        assert r["verdict"] == "rejected"
        assert r["rejection_reason"] in (
            "no_serve", "low_live_ratio", "too_short", "no_tracking_data")


def _uncovered(duration_s: float, fps: float = FPS) -> TrackingData:
    """Pass 1 window with NO matching pass2 overlay at all (present=False
    throughout) — e.g. Pass 2 was interrupted, or Pass 1 was rerun without a
    matching Pass 2 pass. Distinct from `synth.blank()`, which is genuinely
    tracked-but-empty (present=True)."""
    n = int(round(duration_s * fps))
    return TrackingData(
        fps=fps, f0=0, present=np.zeros(n, bool),
        ball_xy=np.full((n, 2), np.nan), ball_conf=np.zeros(n),
        ball_interp=np.zeros(n, bool), ball_height=np.full(n, np.nan),
        players={}, pspeed=np.zeros(n), bounce=np.zeros(n, bool),
        hit=np.zeros(n, bool), evt_xy=np.full((n, 2), np.nan),
        video_id="synthetic",
    )


def test_uncovered_window_flagged_not_scored_as_dead():
    """Windows with no real tracking data must not be silently scored as a
    fixed, content-independent P(live) indistinguishable from dead play —
    they should be called out with their own rejection reason instead."""
    for duration_s in (7.6, 2.7, 6.9):
        td = _uncovered(duration_s)
        w = Pass1Window("w-uncovered", 0, td.n - 1)
        dbg = refine_window(w, td, CFG, RulesClassifier(CFG))
        assert len(dbg.records) == 1
        assert dbg.records[0]["rejection_reason"] == "no_tracking_data"
