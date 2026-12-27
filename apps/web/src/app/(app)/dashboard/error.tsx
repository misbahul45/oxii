'use client'

import { Button } from '@/components/ui/button'

export default function Error() {
  return (
    <div className="p-6">
      <p className="text-red-600">Failed to load dashboard</p>
      <Button onClick={() => window.history.back()}>
        Go Back
      </Button>
    </div>
  )
}
