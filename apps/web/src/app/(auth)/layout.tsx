import Image from 'next/image'
import Link from 'next/link'
import type { ReactNode } from 'react'

import { ShieldCheck } from 'lucide-react'

import { ThemeSwitcher } from '@/components/shared/theme-switcher'
import { AuthWorkflowCarousel } from '@/features/auth/components/auth-workflow-carousel'

import oxiiLogo from '../../../public/logo.png'

const cardReset = [
  '[&_[data-slot=card]]:gap-6',
  '[&_[data-slot=card]]:rounded-none',
  '[&_[data-slot=card]]:border-0',
  '[&_[data-slot=card]]:bg-transparent',
  '[&_[data-slot=card]]:p-0',
  '[&_[data-slot=card]]:shadow-none',
  '[&_[data-slot=card]]:ring-0',
  '[&_[data-slot=card-header]]:px-0',
  '[&_[data-slot=card-content]]:px-0',
  '[&_[data-slot=card-footer]]:justify-center',
  '[&_[data-slot=card-footer]]:border-0',
  '[&_[data-slot=card-footer]]:bg-transparent',
  '[&_[data-slot=card-footer]]:px-0',
].join(' ')

export default function AuthLayout({ children }: { children: ReactNode }) {
  return (
    <div className="relative isolate flex min-h-svh flex-col overflow-hidden">
      <div
        aria-hidden="true"
        className="pointer-events-none absolute inset-0 -z-10 bg-[radial-gradient(var(--foreground)_0.7px,transparent_0.7px)] bg-size-[28px_28px] opacity-[0.035]"
      />
      <div
        aria-hidden="true"
        className="pointer-events-none absolute -top-40 -right-40 -z-10 size-[500px] rounded-full bg-brand-orange/10 blur-[130px]"
      />
      <div
        aria-hidden="true"
        className="pointer-events-none absolute -bottom-48 -left-40 -z-10 size-[500px] rounded-full bg-brand-amber/20 blur-[140px] dark:bg-brand-amber/10"
      />

      <header className="flex h-[68px] shrink-0 items-center justify-between px-5 sm:h-[76px] sm:px-8 lg:px-10">
        <Link
          href="/"
          aria-label="OXII beranda"
          className="inline-flex min-h-11 items-center rounded-lg transition-opacity hover:opacity-75 focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-4"
        >
          <Image src={oxiiLogo} alt="OXII" priority sizes="112px" className="h-auto w-24 sm:w-28" />
        </Link>

        <div className="flex items-center gap-3">
          <div className="hidden items-center gap-2 rounded-full border border-border/60 bg-background/60 px-3 py-1.5 text-[11px] font-medium text-muted-foreground sm:flex">
            <span className="size-1.5 rounded-full bg-success" />
            Ruang kerja pintar
          </div>
          <ThemeSwitcher />
        </div>
      </header>

      <main className="flex flex-1 px-0 sm:px-5 lg:px-8">
        <div className="mx-auto grid w-full grid-cols-1 border-y border-border/60 lg:grid-cols-2">
          <section className="order-2 flex min-w-0 flex-col items-center justify-center border-t border-border/60 px-4 py-8 sm:px-8 lg:order-1 lg:border-t-0 lg:border-r lg:py-6">
            <div className="mb-4 text-center">
              <h2 className="text-xl font-bold sm:text-2xl">Bagaimana OXII membantumu?</h2>
              <p className="mt-1 text-sm text-muted-foreground">
                Kamu cukup bertanya, OXII yang mengatur pengerjaannya.
              </p>
            </div>
            <AuthWorkflowCarousel />
          </section>

          <section className="order-1 flex min-w-0 items-center justify-center px-5 py-9 sm:px-9 sm:py-12 lg:order-2">
            <div className={`w-full max-w-md ${cardReset}`}>{children}</div>
          </section>
        </div>
      </main>

      <footer className="flex min-h-12 shrink-0 flex-wrap items-center justify-between gap-3 px-5 py-3 text-[11px] text-muted-foreground sm:px-8 lg:px-10">
        <span>© {new Date().getFullYear()} OXII</span>
        <span className="flex items-center gap-2">
          <ShieldCheck className="size-3.5 text-success" />
          Ruang kerjamu terlindungi
        </span>
      </footer>
    </div>
  )
}
