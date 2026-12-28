import { useId, type ReactNode } from 'react'
import { cn } from '@/lib/utils'

interface AnimatedBorderProps {
  children: ReactNode
  className?: string
  contentClassName?: string
  radius?: number
}

export function AnimatedBorder({
  children,
  className,
  contentClassName,
  radius = 24,
}: AnimatedBorderProps) {
  const id = useId().replace(/[^a-zA-Z0-9_-]/g, '')

  const gradientId = `oxii-border-${id}`

  return (
    <div
      data-border=""
      className={cn('relative isolate rounded-3xl border border-border', className)}
    >
      <svg
        aria-hidden="true"
        width="100%"
        height="100%"
        className="
          pointer-events-none
          absolute inset-0 z-20
          size-full overflow-visible
        "
      >
        <defs>
          <linearGradient id={gradientId} x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stopColor="var(--brand-orange)" stopOpacity="0.85" />

            <stop offset="40%" stopColor="var(--brand-amber)" stopOpacity="0.65" />

            <stop offset="75%" stopColor="var(--brand-peach)" stopOpacity="0.4" />

            <stop offset="100%" stopColor="var(--brand-orange)" stopOpacity="0.8" />
          </linearGradient>
        </defs>

        <rect
          data-border-path=""
          x="0"
          y="0"
          width="100%"
          height="100%"
          rx={radius}
          ry={radius}
          fill="none"
          stroke={`url(#${gradientId})`}
          strokeWidth="1.25"
          strokeLinecap="round"
          pathLength="1"
          strokeDasharray="1"
          strokeDashoffset="0"
          vectorEffect="non-scaling-stroke"
        />
      </svg>

      <div className={cn('relative z-10', contentClassName)}>{children}</div>
    </div>
  )
}
