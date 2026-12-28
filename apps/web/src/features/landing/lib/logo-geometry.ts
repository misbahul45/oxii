type LogoBounds = {
  left: number
  top: number
  width: number
  height: number
}

type LogoJourney = {
  source: LogoBounds
  target: LogoBounds
}

export function measureLogoJourney(
  source: LogoBounds | null,
  target: LogoBounds | null,
): LogoJourney | null {
  if (!source || !target) return null

  const usable = [source, target].every(
    ({ left, top, width, height }) =>
      [left, top, width, height].every(Number.isFinite) && width > 0 && height > 0,
  )
  return usable ? { source, target } : null
}

export function positionLogo({ source, target }: LogoJourney, progress: number) {
  const position = Math.max(0, Math.min(1, progress))
  return {
    x: source.left * (1 - position) + target.left * position,
    y: source.top * (1 - position) + target.top * position,
    scale: (source.width * (1 - position) + target.width * position) / source.width,
  }
}
