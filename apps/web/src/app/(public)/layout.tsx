'use client'

import { ArrowRight } from 'lucide-react'
import Link from 'next/link'
import type { ReactNode } from 'react'

import { ThemeSwitcher } from '@/components/shared/theme-switcher'
import { Button } from '@/components/ui/button'

import { useSession } from '@/lib/auth/session'

export default function PublicLayout({ children }: { children: ReactNode }) {
  const { user } = useSession()

  return (
    <div className="flex min-h-svh flex-col">
      <header className="border-b">
        <div className="mx-auto flex h-16 w-full max-w-6xl items-center justify-between px-4 sm:px-6">
          <Link
            href="/"
            className="font-heading text-lg font-semibold tracking-tight"
            aria-label="OXII home"
          >
            oxii<span className="text-primary">.</span>
          </Link>
          <nav className="flex items-center gap-1" aria-label="Primary">
            <ThemeSwitcher />
            <Button variant="ghost" size="sm" asChild>
              <Link href="/login">Sign in</Link>
            </Button>
            {user ? (
              <Button
                size="sm" asChild
                className="hidden md:block"
                aria-label="Open dashboard"
              >
                Open app
                <ArrowRight aria-hidden="true" />
              </Button>
            ) : (
              <Button size="sm" asChild>
                <Link href="/login">Sign in</Link>
              </Button>
            )}
          </nav>
        </div>
      </header>
      <div className="flex flex-1 flex-col">{children}</div>
      <footer className="border-t">
        <div className="mx-auto flex w-full max-w-6xl flex-col items-start justify-between gap-2 px-4 py-6 text-sm text-muted-foreground sm:flex-row sm:items-center sm:px-6">
          <p>
            OXII — Orchestrated eXecution &amp; Iterative Intelligence
          </p>
          {user ? (
            <>
              <Link
                href="/settings"
                className="underline-offset-4 hover:underline"
              >
                Settings
              </Link>
              <span className="mx-2">|</span>
              <Button
                variant="ghost"
                size="sm"
                onClick={() => window.fetch('/api/auth/logout', { method: 'POST' })}
              >
                Sign out
              </Button>
            </>
          ) : (
            <Link href="/login" className="underline-offset-4 hover:underline">
              Sign in to your workspace
            </Link>
          )}
        </div>
      </footer>
    </div>
  )
}