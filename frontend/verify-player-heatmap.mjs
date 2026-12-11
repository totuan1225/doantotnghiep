import assert from 'node:assert/strict'
import { buildHeatmapModel, heatColor } from './src/studio/playerHeatmapAdapter.js'

const data = { grid: { cols: 5, rows: 5 }, players: [
  { playerId: 1, bins: [[2, 2, 16]], observedSeconds: 16 },
  { playerId: 2, bins: [[2, 2, 8]], observedSeconds: 8 },
] }
const before = JSON.stringify(data)
const model = buildHeatmapModel(data)
assert.equal(model.maximum, 4)
assert.equal(model.players[0].raw[12], 16)
assert.equal(model.players[1].smooth[12] / model.maximum, .5)
assert.equal(model.players[0].smooth.reduce((a, b) => a + b), 16)
assert.equal(model.players[0].smooth[0], 0)
assert.equal(JSON.stringify(data), before)
assert.equal(heatColor(-1), heatColor(0))
assert.equal(heatColor(2), heatColor(1))
console.log('Player heatmap fixtures passed')
