import Link from 'next/link'
import type { ReactNode } from 'react'

import { ThemeSwitcher } from '@/components/shared/theme-switcher'

export default function AuthLayout({ children }: { children: ReactNode }) {
  return (
    <div className="flex min-h-svh flex-col bg-muted/30">
      <header className="flex h-16 items-center justify-between px-4 sm:px-6">
        <Link
          href="/"
          className="font-heading text-lg font-semibold tracking-tight"
          aria-label="OXII home"
        >
          oxii<span className="text-primary">.</span>
        </Link>
        <ThemeSwitcher />
      </header>
      <main className="flex flex-1 items-center justify-center px-4 py-10">{children}</main>
    </div>
  )
}
