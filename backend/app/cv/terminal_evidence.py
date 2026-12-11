"""Negative evidence for a detector's alleged terminal double bounce.

Never rewrites a hit/bounce or invents a point outcome. Old overlays without
this additive evidence retain their existing interpretation until rebuilt.
"""
from __future__ import annotations


def annotate_terminal_evidence(entries: list[dict], fps: float) -> int:
    from ..rallyanalysis.active_play import _confirmed_net_crossings

    ordered = sorted(entries, key=lambda e: e['f'])
    observed = [e for e in ordered if e.get('obs') is not False and not e.get('interp')]
    crossings, _ = _confirmed_net_crossings(observed, fps)
    last = None
    changed = 0
    for entry in ordered:
        event = entry.get('evt') or {}
        if event.get('kind') == 'hit':
            last = None
        elif event.get('kind') == 'bounce':
            if last is not None and event.get('side') and event.get('side') == last['evt'].get('side'):
                gap = (entry['f'] - last['f']) / fps
                reason = None
                if .15 <= gap <= 2.5:
                    if (entry.get('obs') is False or last.get('obs') is False
                            or entry.get('interp') or last.get('interp')):
                        reason = 'double_bounce_uses_predicted_world'
                    elif any(entry['f'] + .15*fps < f <= entry['f'] + 1.6*fps for f in crossings):
                        reason = 'observed_return_after_double_bounce'
                if reason and event.get('source') != 'manual':
                    event['terminal_evidence'] = {'valid': False, 'reason': reason, 'version': 1}
                    changed += 1
            last = entry
    return changed
