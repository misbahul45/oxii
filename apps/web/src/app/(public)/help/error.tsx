'use client'

import Link from 'next/link'

import { Button } from '@/components/ui/button'

export default function HelpError({ retry }: { retry: () => void }) {
  return (
    <main className="mx-auto max-w-xl space-y-6 px-6 py-20">
      <div role="alert">
        <h1 className="text-2xl font-semibold">We couldn’t load the help page.</h1>
      </div>
      <div className="flex flex-wrap gap-3">
        <Button type="button" onClick={() => retry()}>
          Try again
        </Button>
        <Button asChild variant="outline">
          <Link href="/">Back to home</Link>
        </Button>
      </div>
    </main>
  )
}
