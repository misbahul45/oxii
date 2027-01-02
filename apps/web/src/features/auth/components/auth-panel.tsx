import type { ReactNode } from 'react'

import { Card, CardContent, CardFooter } from '@/components/ui/card'

interface AuthPanelProps {
  title: string
  accent: string
  description: string
  children: ReactNode
  footer: ReactNode
}

export function AuthPanel({ title, accent, description, children, footer }: AuthPanelProps) {
  return (
    <>
      <div className="mb-6 text-center sm:mb-8">
        <h1 className="font-heading text-[clamp(2rem,7vw,3.25rem)] leading-[1.04] font-semibold tracking-[-0.06em] text-balance">
          {title} <span className="text-orange-600 dark:text-brand-orange">{accent}</span>
        </h1>
        <p className="mx-auto mt-3 max-w-sm text-sm leading-6 text-balance text-muted-foreground sm:text-base">
          {description}
        </p>
      </div>
      <div className="rounded-[22px] bg-border p-px focus-within:bg-linear-to-r focus-within:from-brand-orange focus-within:via-brand-amber focus-within:to-brand-peach">
        <Card className="gap-5 rounded-[21px] pt-5 shadow-[0_16px_60px_rgba(0,0,0,0.06)] ring-0 sm:gap-6 sm:pt-7 dark:shadow-[0_16px_60px_rgba(0,0,0,0.25)]">
          <CardContent className="px-5 [overflow-wrap:anywhere] sm:px-7">{children}</CardContent>
          <CardFooter className="flex-wrap justify-center gap-x-1.5 gap-y-1 bg-muted/30 text-sm text-muted-foreground">
            {footer}
          </CardFooter>
        </Card>
      </div>
    </>
  )
}
