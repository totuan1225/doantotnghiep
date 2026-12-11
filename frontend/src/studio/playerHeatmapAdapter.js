// Smoothing is presentation only. Counts, percentages and coverage stay raw.
export function buildHeatmapModel(data) {
  const { cols, rows } = data.grid
  const players = data.players.map(player => {
    const raw = new Float64Array(cols * rows)
    for (const [x, y, seconds] of player.bins) raw[y * cols + x] = seconds
    const smooth = new Float64Array(cols * rows)
    for (let y = 0; y < rows; y++) for (let x = 0; x < cols; x++) {
      const seconds = raw[y * cols + x]
      if (!seconds) continue
      for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) {
        if (x + dx < 0 || x + dx >= cols || y + dy < 0 || y + dy >= rows) continue
        smooth[(y + dy) * cols + x + dx] += seconds * (dx === 0 ? 2 : 1) * (dy === 0 ? 2 : 1) / 16
      }
    }
    return { ...player, raw, smooth }
  })
  let maximum = 0
  for (const player of players) for (const value of player.smooth) maximum = Math.max(maximum, value)
  return { ...data, players, maximum }
}

const HEAT_COLORS = [[32, 80, 255], [0, 220, 255], [20, 245, 55], [255, 235, 0], [255, 35, 15]]

function colorChannels(value) {
  const t = Math.max(0, Math.min(1, value)) * (HEAT_COLORS.length - 1)
  const i = Math.min(HEAT_COLORS.length - 2, Math.floor(t)), fraction = t - i
  return HEAT_COLORS[i].map((channel, j) => Math.round(channel + fraction * (HEAT_COLORS[i + 1][j] - channel)))
}

export function heatColor(value) {
  return `rgb(${colorChannels(value).join(',')})`
}

export function createHeatmapImage(model, player) {
  if (!player || !model.maximum) return null
  const { cols, rows } = model.grid
  const scale = 12
  const canvas = document.createElement('canvas')
  canvas.width = cols * scale
  canvas.height = rows * scale
  const context = canvas.getContext('2d')
  if (!context) return null
  const image = context.createImageData(canvas.width, canvas.height)
  const sample = (x, y) => x < 0 || y < 0 || x >= cols || y >= rows ? 0 : player.smooth[y * cols + x]
  // Interpolate density, then colorize. Blurring colored cells mixes red into
  // nearby blue and turns warm centers dull; the shared scale must stay intact.
  for (let py = 0; py < canvas.height; py++) {
    const gy = (py + .5) / scale - .5, y = Math.floor(gy), fy = gy - y
    for (let px = 0; px < canvas.width; px++) {
      const gx = (px + .5) / scale - .5, x = Math.floor(gx), fx = gx - x
      const value = ((sample(x, y) * (1 - fx) + sample(x + 1, y) * fx) * (1 - fy)
        + (sample(x, y + 1) * (1 - fx) + sample(x + 1, y + 1) * fx) * fy) / model.maximum
      if (value <= 0) continue
      const offset = (py * canvas.width + px) * 4
      image.data.set(colorChannels(value), offset)
      image.data[offset + 3] = Math.round(255 * Math.min(1, value * 6))
    }
  }
  context.putImageData(image, 0, 0)
  return canvas.toDataURL('image/png')
}
