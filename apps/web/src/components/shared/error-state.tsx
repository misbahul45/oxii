'use client'

import { AlertTriangle, RotateCcw } from 'lucide-react'
import Link from 'next/link'

import { Button } from '@/components/ui/button'
import { cn } from '@/lib/utils'

export function ErrorState({
  title = 'Something went wrong',
  description = 'The requested data could not be loaded. Try again in a moment.',
  onRetry,
  retryHref,
  retryLabel = 'Try again',
  className,
}: {
  title?: string
  description?: string
  onRetry?: () => void
  retryHref?: string
  retryLabel?: string
  className?: string
}) {
  return (
    <div
      role="alert"
      className={cn(
        'flex flex-col items-center justify-center gap-3 rounded-lg border border-destructive/25 bg-destructive/5 px-6 py-10 text-center',
        className,
      )}
    >
      <span className="flex size-10 items-center justify-center rounded-full bg-destructive/10 text-destructive">
        <AlertTriangle className="size-5" aria-hidden="true" />
      </span>
      <div className="space-y-1">
        <p className="text-sm font-medium">{title}</p>
        <p className="max-w-md text-sm text-muted-foreground">{description}</p>
      </div>
      {onRetry ? (
        <Button variant="outline" size="sm" onClick={onRetry}>
          <RotateCcw aria-hidden="true" />
          {retryLabel}
        </Button>
      ) : retryHref ? (
        <Button variant="outline" size="sm" asChild>
          <Link href={retryHref}>{retryLabel}</Link>
        </Button>
      ) : null}
    </div>
  )
}
