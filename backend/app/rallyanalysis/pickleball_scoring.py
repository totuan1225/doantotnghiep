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
