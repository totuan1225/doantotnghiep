const TEAM_A = 'team_a'
const TEAM_B = 'team_b'

export function scoreDetectedRallies(summary, settings = {}) {
  const rallyRows = Array.isArray(summary?.rallyMetrics) ? summary.rallyMetrics : []
  const evidenceByRally = new Map(
    (Array.isArray(summary?.outcomeEvidence) ? summary.outcomeEvidence : [])
      .filter((item) => item?.rally_id && [TEAM_A, TEAM_B].includes(item.winner))
      .map((item) => [String(item.rally_id), item.winner]),
  )
  const winners = rallyRows.map((row) => evidenceByRally.get(String(row?.rally_id)) || null)
  const mode = settings.mode === 'rally' ? 'rally' : 'side_out'
  const matchType = summary?.matchType === 'singles' ? 'singles' : 'doubles'
  const startingServer = [TEAM_A, TEAM_B].includes(settings.startingServer) ? settings.startingServer : null
  const initialServerNumber = Number(settings.serverNumber) === 1 ? 1 : 2
  let scoreA = Math.max(0, Number(settings.startScoreA) || 0)
  let scoreB = Math.max(0, Number(settings.startScoreB) || 0)
  let serving = startingServer
  let serverNumber = matchType === 'singles' ? 1 : initialServerNumber
  let processed = 0
  let firstUnknownIndex = -1

  for (let index = 0; index < winners.length; index += 1) {
    const winner = winners[index]
    if (!winner) {
      if (firstUnknownIndex < 0) firstUnknownIndex = index
      if (mode === 'side_out') break
      continue
    }
    processed += 1

    if (mode === 'rally') {
      if (winner === TEAM_A) scoreA += 1
      else scoreB += 1
      if (serving && winner !== serving) {
        serving = winner
        serverNumber = 1
      }
      continue
    }

    if (!serving) continue
    if (winner === serving) {
      if (serving === TEAM_A) scoreA += 1
      else scoreB += 1
    } else if (matchType === 'doubles' && serverNumber === 1) {
      serverNumber = 2
    } else {
      serving = winner
      serverNumber = 1
    }
  }

  const resultNeedsServe = mode === 'side_out' && !startingServer
  const hasUnknown = firstUnknownIndex >= 0
  const fullDetectedCoverage = winners.length > 0 && !hasUnknown
  const audit = summary?.rallyCoverage
  const fullClipCoverage = audit?.status === 'no_unassigned_activity_detected'
  const hasCalculatedScore = processed > 0

  return {
    mode,
    teamAScore: resultNeedsServe || !hasCalculatedScore ? null : scoreA,
    teamBScore: resultNeedsServe || !hasCalculatedScore ? null : scoreB,
    servingTeam: serving,
    serverNumber,
    rallyCount: winners.length,
    processedRallies: mode === 'side_out' && hasUnknown ? firstUnknownIndex : processed,
    determinedRallies: winners.filter(Boolean).length,
    firstUnknownIndex,
    fullDetectedCoverage,
    fullClipCoverage,
    needsStartingServer: resultNeedsServe,
    hasCalculatedScore,
  }
}
