import Image from 'next/image'
import Link from 'next/link'
import type { ReactNode } from 'react'
import { ArrowLeft } from 'lucide-react'
import { ThemeSwitcher } from '@/components/shared/theme-switcher'
import { HeroBackground, IntegrationOrbit } from '@/components/shared/hero-backdrop'
import oxiiLogo from '../../../public/logo.png'

export default function AuthLayout({ children }: { children: ReactNode }) {
  return (
    <div
      data-oxii-hero=""
      className="relative isolate flex min-h-dvh flex-col overflow-clip bg-background text-foreground"
    >
      <HeroBackground />
      <header className="relative mx-auto flex h-16 w-full max-w-7xl items-center justify-between gap-2 px-4 sm:h-20 sm:px-8">
        <Link href="/" aria-label="OXII beranda">
          <Image src={oxiiLogo} alt="OXII" priority sizes="104px" className="h-auto w-21 sm:w-26" />
        </Link>
        <div className="flex items-center gap-3 sm:gap-6">
          <ThemeSwitcher />
          <Link
            href="/"
            className="inline-flex min-h-10 items-center gap-1.5 rounded-xl px-2 text-sm font-medium text-muted-foreground transition-colors hover:bg-card hover:text-foreground"
          >
            <ArrowLeft size={18} />
            Kembali ke situs
          </Link>
        </div>
      </header>
      <main className="relative grid flex-1 place-items-center px-4 py-6 sm:py-10 lg:pb-20">
        <div className="pointer-events-none absolute inset-0 mx-auto max-w-[1920px] [@media(max-height:760px)]:[&_svg[data-orbit-svg]]:opacity-20">
          <IntegrationOrbit active={false} />
        </div>
        <div
          data-hero-center=""
          data-orbit-protected=""
          className="relative w-full max-w-[460px] min-w-0"
        >
          {children}
        </div>
      </main>
    </div>
  )
}
