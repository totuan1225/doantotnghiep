// Attribution comes from the report, never from court side or card position.
export function feedbackPlayerLabel(tip) {
  const id = Number(tip?.playerId)
  if (Number.isInteger(id) && id >= 1 && id <= 4) return `P${id}`
  const label = typeof tip?.playerLabel === 'string' ? tip.playerLabel.trim() : ''
  const pattern = /\b(?:Player|P|VĐV)\s*([1-4])\b/gi
  const matches = [...label.matchAll(pattern)]
  const remainder = label.replace(pattern, '').replace(/[\s–—,;/+&-]/g, '')
  if (matches.length && !remainder) {
    return [...new Set(matches.map(match => `P${match[1]}`))].join('–')
  }
  return 'Chưa xác định VĐV'
}

export function groupRallyFeedback(tips, count) {
  const groups = Array.from({ length: Math.max(0, count) }, () => [])
  const unmatched = []
  for (const tip of Array.isArray(tips) ? tips : []) {
    if (!tip || typeof tip !== 'object') continue
    const number = Number(tip.rallyNumber)
    if (Number.isInteger(number) && number >= 1 && number <= groups.length) groups[number - 1].push(tip)
    else unmatched.push(tip)
  }
  return { groups, unmatched }
}
