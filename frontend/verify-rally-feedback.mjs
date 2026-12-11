import assert from 'node:assert/strict'
import { feedbackPlayerLabel, groupRallyFeedback } from './src/studio/rallyFeedback.js'
import { filterExcludedFeedback, matchTipToRallySegment, normalizeAnalysisResult } from './src/pickleiq/processingAdapter.js'

assert.equal(feedbackPlayerLabel({ playerId: 4, playerLabel: 'Player 3' }), 'P4', 'physical ID wins over a stale display label')
assert.equal(feedbackPlayerLabel({ playerId: '2' }), 'P2')
assert.equal(feedbackPlayerLabel({ playerLabel: 'Player 3' }), 'P3')
assert.equal(feedbackPlayerLabel({ playerLabel: 'P1–P2' }), 'P1–P2')
assert.equal(feedbackPlayerLabel({ playerLabel: 'Player 3 / Player 4' }), 'P3–P4')
for (const tip of [{}, { playerLabel: 'near' }, { playerId: 17 }, { playerLabel: 'Player 12' }]) {
  assert.equal(feedbackPlayerLabel(tip), 'Chưa xác định VĐV', 'camera side and local track numbers cannot invent a player')
}
const segments = [{ startSeconds: 10, endSeconds: 20 }, { startSeconds: 30, endSeconds: 40 }]
const report = normalizeAnalysisResult({ tips: [
  { contact_id: 'return', timestamp_s: 8, player_id: 4 },
  { contact_id: 'same', timestamp_s: 12, player_id: 4 },
  { contact_id: 'same', timestamp_s: 13, player_id: 3 },
  { contact_id: 'second', timestamp_s: 34, player_id: 1 },
  { contact_id: 'outside', timestamp_s: 50 },
] })
const filtered = filterExcludedFeedback(report.timestampFeedback, [{ start_frame: 0, end_frame: 269 }], 30)
const annotated = filtered.map(tip => ({ ...tip, rallyNumber: matchTipToRallySegment(segments, tip.sourceTimestampSeconds)?.rallyNumber ?? null }))
const result = groupRallyFeedback(annotated, segments.length)
assert.deepEqual(result.groups.map(tips => tips.map(t => t.id)), [['same', 'same-2'], ['second']])
assert.deepEqual(result.groups[0].map(feedbackPlayerLabel), ['P4', 'P3'])
assert.deepEqual(result.unmatched.map(t => t.id), ['outside'], 'unmatched feedback remains accessible')
assert.equal([...result.groups.flat(), ...result.unmatched].length, filtered.length)
assert.deepEqual(groupRallyFeedback([], 2), { groups: [[], []], unmatched: [] })
assert.deepEqual(groupRallyFeedback(annotated, 0).unmatched, annotated)
console.log('Rally feedback fixtures passed:identity,groups,excluded prefix,unique tips,unmatched and empty reports.')
