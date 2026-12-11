"""Apply video-reviewed corrections only to the exact candidate ranges reviewed.

Stored in Pass 1 label metadata, separate from human ground-truth labels. No
video IDs, timestamps, or fault policy are baked into automatic segmentation.
"""
from __future__ import annotations

import logging

from .. import db

log = logging.getLogger(__name__)
FIELDS = ('start_frame', 'end_frame', 'ball_end_frame', 'player_end_frame')


def _range(segment):
    return segment['start_frame'], segment['end_frame']


def _excluded_parts(sources, replacements, reason):
    """Inclusive source frames removed by a trim/split, excluding merge gaps."""
    kept = sorted(_range(segment) for segment in replacements)
    removed = []
    for start, end in sources:
        cursor = start
        for a, b in kept:
            if b < cursor:
                continue
            if a > end:
                break
            if a > cursor:
                removed.append(dict(start_frame=cursor, end_frame=a - 1, reason=reason))
            cursor = max(cursor, b + 1)
            if cursor > end:
                break
        if cursor <= end:
            removed.append(dict(start_frame=cursor, end_frame=end, reason=reason))
    return removed


def _covers_context(reader, start, end):
    """Require every processed frame; endpoint coverage cannot bridge a gap."""
    if reader is None:
        return False
    frames = {e.get('f') for e in reader.read_range(start, end)
              if type(e.get('f')) is int and start <= e['f'] <= end}
    return len(frames) == end - start + 1


def apply_reviews(segments: list[dict], labels: list[dict], *, excluded=None,
                  context_reader=None) -> list[dict]:
    """Split/merge/drop audited candidates; stale or invalid edits change nothing.

    Each label's edits are validated together before applying any of them.
    Extra fields (record_index, id) pass through for API/readiness callers.
    """
    result = [dict(s) for s in segments]
    for label in labels:
        meta = db.loads(label.get('meta'), {})
        if not isinstance(meta, dict) or meta.get('user_drawn'):
            continue
        review = meta.get('analysis_review')
        if not isinstance(review, dict) or review.get('version') != 1:
            continue
        try:
            if review.get('source') != 'agent_video_review' or not review.get('evidence'):
                raise ValueError('Missing review provenance')
            edits = review['edits']
            if not isinstance(edits, list) or not edits:
                raise ValueError('Missing edits')
            candidates = [s for s in result if s.get('window_id') == label['id']]
            remaining = list(result)
            additions, removed = [], []
            consumed = set()
            for edit in edits:
                sources = edit['source_spans']
                replacements = edit['segments']
                if (not isinstance(sources, list) or not sources or not isinstance(replacements, list)
                        or not isinstance(edit.get('reason'), str) or not edit['reason']):
                    raise ValueError('Invalid edit')
                pairs = []
                for pair in sources:
                    if (not isinstance(pair, list) or len(pair) != 2
                            or any(type(f) is not int for f in pair) or pair[0] >= pair[1]):
                        raise ValueError('Invalid source range')
                    pairs.append(tuple(pair))
                if len(set(pairs)) != len(pairs) or consumed.intersection(pairs):
                    raise ValueError('Repeated source range')
                matched = [s for s in candidates if _range(s) in pairs]
                if len(matched) != len(pairs) or {_range(s) for s in matched} != set(pairs):
                    raise ValueError('Reviewed source ranges are stale')
                # A merge may not swallow an unreviewed candidate between sources.
                lo = min(s['start_frame'] for s in matched)
                hi = max(s['end_frame'] for s in matched)
                if any(s not in matched and s['start_frame'] <= hi and s['end_frame'] >= lo
                       for s in candidates):
                    raise ValueError('Unreviewed candidate inside source range')
                context = edit.get('context_span')
                if context is not None:
                    # Auditing an early trim may reveal live frames beyond it.
                    # Outside the coarse window, verify actual Pass 2 coverage
                    # rather than trusting a range declared in review metadata.
                    if (not isinstance(context,list) or len(context)!=2
                            or any(type(f) is not int for f in context)
                            or not context[0] <= lo <= hi <= context[1]):
                        raise ValueError('Invalid audited extension context')
                    inside_window = (label.get('start_frame',lo) <= context[0]
                                     and context[1] <= label.get('end_frame',hi))
                    if not inside_window and not _covers_context(context_reader, *context):
                        raise ValueError('Audited extension has unprocessed frames')
                    lo,hi=context
                consumed.update(pairs)
                base = min(matched, key=_range)
                for index, replacement in enumerate(replacements):
                    if (not isinstance(replacement, dict)
                            or any(type(replacement.get(f)) is not int for f in FIELDS)):
                        raise ValueError('Invalid reviewed segment')
                    a, b, ball, player = (replacement[f] for f in FIELDS)
                    if not lo <= a < b <= hi or not a <= ball <= b or not a <= player <= b:
                        raise ValueError('Reviewed segment exceeds audited range')
                    new = {**base, **{f: replacement[f] for f in FIELDS}}
                    if 'id' in base:
                        new['id'] = base['id'] if index == 0 else f"{base['id']}_review{index}"
                    additions.append(new)
                for s in matched:
                    remaining.remove(s)
                # Cached feedback in a removed prefix or split gap is just as
                # invalid as feedback in an entirely dropped candidate.
                removed.extend(_excluded_parts(pairs, replacements, edit['reason']))
            proposed = sorted(remaining + additions, key=_range)
            # Check new segments against all untouched spans, including other windows.
            for s in additions:
                if any(other is not s and s['start_frame'] <= other['end_frame']
                       and other['start_frame'] <= s['end_frame'] for other in proposed):
                    raise ValueError('Reviewed segments overlap')
            result = proposed
            if excluded is not None:
                excluded.extend(removed)
        except (KeyError, TypeError, ValueError):
            log.warning('Ignoring invalid or stale analysis review for window %s', label.get('id'))
    return result
