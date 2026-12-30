'use client'

import { Button } from '@/components/ui/button'

export default function Error({ reset }: { reset: () => void }) {
  return (
    <div className="flex flex-col items-start gap-3 p-6">
      <p className="text-destructive">Unable to load member removal page.</p>
      <Button type="button" variant="outline" onClick={reset}>
        Try again
      </Button>
    </div>
  )
}
