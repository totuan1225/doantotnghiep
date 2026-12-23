"""Local deductions require consecutive serves, not just two similar poses."""


def transition(first, second):
    if not first or not second or not first.get('player_id') or not second.get('player_id'):
        return None
    if first['team'] != second['team']:
        return second['team'] if second['court'] == 'right' else None
    if first['player_id'] != second['player_id']:
        if first['court'] == second['court']:
            return None
        return 'team_a' if first['team'] == 'team_b' else 'team_b'
    if first['court'] != second['court']:
        return first['team']
    return None
