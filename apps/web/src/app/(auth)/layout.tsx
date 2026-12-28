import Image from 'next/image'
import Link from 'next/link'
import type { ReactNode } from 'react'

import { ThemeSwitcher } from '@/components/shared/theme-switcher'
import oxiiLogo from '../../../public/logo.png'

export default function AuthLayout({ children }: { children: ReactNode }) {
  return (
    <div className="flex min-h-svh flex-col bg-muted/30">
      <header className="flex h-16 items-center justify-between px-4 sm:px-6">
        <Link href="/" className="inline-flex min-h-11 items-center" aria-label="OXII home">
          <Image src={oxiiLogo} alt="" sizes="112px" className="h-auto w-28" />
        </Link>
        <ThemeSwitcher />
      </header>
      <main className="flex flex-1 items-center justify-center px-4 py-10">{children}</main>
    </div>
  )
}
