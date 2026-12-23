"""Standard Pickleball side-out scoring engine for doubles/singles rallies.

Computes official match score from a sequence of rally outcomes while preserving
team identity across court side switches.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable


@dataclass(frozen=True)
class PickleballScoreState:
    """Immutable snapshot of a Pickleball match score."""

    team_a_score: int
    team_b_score: int
    serving_team: str  # 'team_a' | 'team_b'
    server_number: int  # 1 or 2 (always 1 in singles; starts at 2 in doubles)
    status: str  # 'verified' | 'partial' | 'unknown'
    determined_rallies: int
    total_rallies: int


def compute_pickleball_score(
    rally_winners: Iterable[str | None],
    *,
    initial_serving_team: str = 'team_a',
    match_type: str = 'doubles',
    initial_team_a_score: int = 0,
    initial_team_b_score: int = 0,
    initial_server_number: int | None = None,
    mode: str = 'side_out',
) -> PickleballScoreState:
    """Compute Pickleball side-out score from ordered rally winners.

    Rules implemented:
    - Doubles starts on server 2 (0-0-2) so the first side-out happens after
      one fault by the initial serving team.
    - Only the serving team scores a point on a won rally.
    - When the receiving team wins a rally:
      - In doubles, if server_number == 1, advance to server_number == 2.
      - Otherwise (server_number == 2 or singles), side-out to the other team
        with server_number = 1.
    - If any rally has an unknown winner (None), scoring stops being exact
      and status becomes 'partial' (or 'unknown' if no rallies were determined).
    """
    winners = list(rally_winners)
    total = len(winners)
    if total == 0:
        return PickleballScoreState(
            team_a_score=initial_team_a_score,
            team_b_score=initial_team_b_score,
            serving_team=initial_serving_team,
            server_number=2 if match_type == 'doubles' else 1,
            status='unknown',
            determined_rallies=0,
            total_rallies=0,
        )

    score_a = initial_team_a_score
    score_b = initial_team_b_score
    serving = initial_serving_team
    server_num = 1 if match_type == 'singles' else (
        initial_server_number if initial_server_number in (1, 2) else 2
    )
    determined = 0
    broken_chain = False

    for winner in winners:
        if winner not in ('team_a', 'team_b'):
            broken_chain = True
            continue
        determined += 1
        if mode == 'rally':
            if winner == 'team_a':
                score_a += 1
            else:
                score_b += 1
            if serving and winner != serving:
                serving = winner
                server_num = 1
            continue
        if broken_chain:
            # Cannot reliably advance side-out state after an unknown rally.
            continue

        if winner == serving:
            if serving == 'team_a':
                score_a += 1
            else:
                score_b += 1
        else:
            if match_type == 'doubles' and server_num == 1:
                server_num = 2
            else:
                serving = 'team_b' if serving == 'team_a' else 'team_a'
                server_num = 1

    if determined == 0:
        status = 'unknown'
    elif broken_chain or determined < total:
        status = 'partial'
    else:
        status = 'verified'

    return PickleballScoreState(
        team_a_score=score_a,
        team_b_score=score_b,
        serving_team=serving,
        server_number=server_num,
        status=status,
        determined_rallies=determined,
        total_rallies=total,
    )


def apply_clip_score(summary, settings, reviews, *, entries=None, fps=30, calibration=None, terminals=()):
    """Use the same current rally evidence for win counts and consecutive points."""
    summary['pickleball_score_settings'] = settings
    settings = settings or dict(mode='side_out', starting_server=None, server_number=2,
                                start_score_a=0, start_score_b=0)
    rows = summary['rally_metrics']
    for row in rows:
        for field in ('serve', 'score_conflict', 'outcome_sources', 'score_after'):
            row.pop(field, None)
    teams = ('team_a', 'team_b')
    evidence = {str(o['rally_id']): o for o in summary['outcome_evidence'] if o.get('winner') in teams}
    for review in reviews:
        rid = str(review['rally_id'])
        if review['winner_team'] in teams:
            evidence[rid] = dict(rally_id=rid, winner=review['winner_team'],
                                 source='human_reviewed_gemini_candidate')
    if (rows and entries and summary.get('match_type') == 'doubles'
            and settings['mode'] == 'side_out' and (calibration or {}).get('status') == 'passed'
            and all(len(summary[t].get('players', [])) == 2 for t in teams)):
        from .outcome_resolver import resolve
        barriers, extras = resolve(summary, evidence, entries, fps, calibration, terminals)
        timeline = sorted(rows + extras, key=lambda r: r['start_frame'])
        result = reconcile_doubles(timeline, evidence, settings, summary['rally_coverage'], barriers)
        through_turn = result['through_rally']
        result.update(total_turns=len(timeline), through_turn=through_turn,
                      total_rallies=len(rows), outside_turns=extras,
                      through_frame=timeline[through_turn-1]['end_frame'] if through_turn else None,
                      inferred=any(evidence.get(str(r['rally_id']), {}).get('source')
                                   in ('serve_transition', 'service_sequence')
                                   for r in timeline[:through_turn]))
        result['through_rally'] = sum(not str(r['rally_id']).startswith('outside:')
                                     for r in timeline[:result['through_turn']])
        summary['pickleball_score'] = result
    else:
        winners = [(evidence.get(str(r['rally_id'])) or {}).get('winner') for r in rows]
        _prefix_score(summary, settings, teams, winners)
    current = [evidence.get(str(row['rally_id'])) for row in rows]
    summary['outcome_evidence'] = [o for o in current if o]
    winners = [o['winner'] if o else None for o in current]
    known = len(summary['outcome_evidence'])
    inferred = sum(o.get('source') in ('service_sequence', 'serve_transition')
                   for o in summary['outcome_evidence'])
    total = len(rows)
    for row, winner in zip(rows, winners):
        row['outcome_status'] = 'supported' if winner else 'unknown'
    for team in teams:
        summary[team]['score'] = winners.count(team) if known else None
    summary.update(determined_rallies=known, unknown_rallies=total - known)
    summary['metric_quality']['outcomes'].update(
        confirmed=known-inferred, inferred=inferred, total=total,
        status='supported' if known and known == total else 'partial' if known else 'unknown')
    summary['pickleball_score']['determined_rallies'] = known


def _prefix_score(summary, settings, teams, winners):
    rows = summary['rally_metrics']
    total = len(rows)

    coverage = summary['rally_coverage']
    gaps = [c['start_frame'] for c in coverage.get('candidates', [])
            if c.get('status') != 'excluded_non_play']
    covered = not gaps and coverage.get('status') in ('no_unassigned_activity_detected', 'reviewed')
    gap = min(gaps, default=None)
    missing = settings['mode'] == 'side_out' and settings['starting_server'] not in teams
    through = 0
    reason = None
    if missing:
        reason = 'starting_server'
    else:
        for row, winner in zip(rows, winners):
            if gap is not None and gap <= row['end_frame']:
                reason = 'coverage'
                break
            if not winner:
                reason = 'winner'
                break
            through += 1
        if not reason and not covered:
            reason = 'coverage'

    state = compute_pickleball_score(
        winners[:through], initial_serving_team=settings['starting_server'] or 'team_a',
        match_type=summary.get('match_type') or 'doubles',
        initial_team_a_score=settings['start_score_a'], initial_team_b_score=settings['start_score_b'],
        initial_server_number=settings['server_number'], mode=settings['mode'])
    summary['pickleball_score'] = dict(
        team_a=state.team_a_score if through else None,
        team_b=state.team_b_score if through else None,
        serving_team=state.serving_team if through else settings['starting_server'],
        server_number=state.server_number if through else settings['server_number'],
        status='unknown' if not through else 'partial' if reason else 'verified',
        mode=settings['mode'], total_rallies=total,
        through_rally=through, stop_reason=reason, settings_required=missing,
        coverage_complete=covered)


def _advance(state, winner, observed):
    a, b, serving, number, player, court = state
    if observed:
        if (serving != observed['team'] or (player and player != observed['player_id'])
                or (court and court != observed['court'])):
            return
        player, court = observed['player_id'], observed['court']
    if winner == serving:
        change = {'left': 'right', 'right': 'left'}
        return (a + int(winner == 'team_a'), b + int(winner == 'team_b'),
                serving, number, player, change.get(court))
    if number == 1:
        return (a, b, serving, 2, None, {'left': 'right', 'right': 'left'}.get(court))
    return (a, b, winner, 1, None, 'right')


def reconcile_doubles(rows, evidence, settings, coverage, barriers):
    """Forward legal states and backward pruning, bounded at a real timeline gap."""
    first = rows[0].get('serve') or {}
    initial = settings['starting_server'] or (first.get('team') if first.get('player_id') else None)
    numbers = (settings['server_number'],) if settings['starting_server'] else (1, 2)
    states = {(settings['start_score_a'], settings['start_score_b'], initial, n, None, None)
              for n in numbers}
    gap = barriers[0]['frame'] if barriers else None
    covered = not barriers and coverage.get('status') in ('reviewed', 'no_unassigned_activity_detected')
    reason = None if initial else 'starting_server'
    layers = []
    for i, row in enumerate(rows):
        if reason:
            break
        if gap is not None and gap <= row['end_frame'] and not (
                barriers[0].get('source') == 'confirmed_play'
                and str(row['rally_id']) in evidence
                and i + 1 < len(rows)
                and str(rows[i + 1]['rally_id']) in evidence):
            reason = 'coverage'
            break
        if row.get('score_conflict'):
            reason = 'conflict'
            break
        rid = str(row['rally_id'])
        observation = row.get('serve') or {}
        observed = observation if observation.get('player_id') else None
        choices = (evidence[rid]['winner'],) if rid in evidence else ('team_a', 'team_b')
        edges = []
        for state in states:
            for winner in choices:
                after = _advance(state, winner, observed)
                if after:
                    edges.append((state, winner, after))
        if not edges:
            reason = 'conflict'
            row['score_conflict'] = True
            # A disagreement at serve i also invalidates the preceding transition.
            if layers:
                layers.pop()
            break
        if len(edges) > 4096:
            reason = 'winner'
            break
        layers.append(edges)
        states = {edge[2] for edge in edges}

    valid = None
    for i in reversed(range(len(layers))):
        row = rows[i]
        edges = [e for e in layers[i] if valid is None or e[2] in valid]
        valid = {e[0] for e in edges}
        winners = {e[1] for e in edges}
        rid = str(row['rally_id'])
        if len(winners) == 1 and rid not in evidence:
            proof = dict(rally_id=rid, winner=next(iter(winners)), source='service_sequence')
            evidence[rid] = proof
            row['outcome_sources'].append(proof)
        after = {e[2] for e in edges}
        scores = {(a, b) for a, b, *_ in after}
        if len(scores) == 1:
            a, b = next(iter(scores))
            teams = {s[2] for s in after}
            nums = {s[3] for s in after}
            row['score_after'] = dict(team_a=a, team_b=b,
                serving_team=next(iter(teams)) if len(teams) == 1 else None,
                server_number=next(iter(nums)) if len(nums) == 1 else None)
    through = max((i+1 for i, row in enumerate(rows) if row.get('score_after')), default=0)
    last = rows[through-1]['score_after'] if through else {}
    if through < len(layers):
        reason = 'winner'
    unresolved_barriers = [g for g in barriers if not (
        g.get('source') == 'confirmed_play' and
        any(r['end_frame'] < g['frame'] and str(r['rally_id']) in evidence for r in rows) and
        any(r['start_frame'] > g['frame'] and str(r['rally_id']) in evidence for r in rows))]
    covered = not unresolved_barriers and coverage.get('status') in ('reviewed', 'no_unassigned_activity_detected')
    if not reason and not covered:
        reason = 'coverage'
    blocked = rows[through] if through < len(rows) else None
    return dict(version='serve_sequence_v1', mode='side_out', total_rallies=len(rows),
                team_a=last.get('team_a'), team_b=last.get('team_b'),
                serving_team=last.get('serving_team'), server_number=last.get('server_number'),
                starting_server=initial, settings_required=not initial, coverage_complete=covered,
                through_rally=through, stop_reason=reason, barriers=barriers,
                stop_frame=gap if reason == 'coverage' else blocked['start_frame'] if blocked else None,
                status='unknown' if not through else 'partial' if reason else 'verified')
