import type { ReactNode } from 'react'

import { Badge } from '@/components/ui/badge'
import { cn } from '@/lib/utils'

export type StatusTone = 'neutral' | 'success' | 'warning' | 'danger' | 'info' | 'primary'

const TONE_CLASSES: Record<StatusTone, string> = {
  neutral: 'border-border bg-muted/60 text-muted-foreground',
  success: 'border-success/30 bg-success/10 text-success',
  warning: 'border-warning/30 bg-warning/10 text-warning',
  danger: 'border-destructive/30 bg-destructive/10 text-destructive',
  info: 'border-info/30 bg-info/10 text-info',
  primary: 'border-primary/30 bg-primary/10 text-primary',
}

export function StatusBadge({
  tone = 'neutral',
  pulse = false,
  children,
  className,
}: {
  tone?: StatusTone
  pulse?: boolean
  children: ReactNode
  className?: string
}) {
  return (
    <Badge variant="outline" className={cn('gap-1.5 font-medium', TONE_CLASSES[tone], className)}>
      <span
        aria-hidden="true"
        className={cn('size-1.5 shrink-0 rounded-full bg-current', pulse && 'animate-pulse')}
      />
      {children}
    </Badge>
  )
}
