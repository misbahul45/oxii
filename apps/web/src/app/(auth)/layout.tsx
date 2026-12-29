import Image from 'next/image'
import Link from 'next/link'
import type { ReactNode } from 'react'

import { Check } from 'lucide-react'

import { ThemeSwitcher } from '@/components/shared/theme-switcher'

import oxiiLogo from '../../../public/logo.png'

const assurances = [
  'Riwayat tugas dan kegagalan tetap terlihat.',
  'Tindakan kritis menunggu persetujuan manusia.',
  'Akses dibatasi per tenant dan per peran.',
] as const

export default function AuthLayout({ children }: { children: ReactNode }) {
  return (
    <div className="relative flex min-h-svh flex-col overflow-hidden">
      <div
        aria-hidden="true"
        className="pointer-events-none absolute inset-0 bg-linear-to-br from-brand-lemon/70 via-brand-peach/35 to-brand-amber/20 dark:from-[#292319] dark:via-[#302216] dark:to-[#201B17]"
      />
      <div
        aria-hidden="true"
        className="pointer-events-none absolute inset-0 bg-[radial-gradient(var(--foreground)_0.8px,transparent_0.8px)] bg-size-[26px_26px] opacity-[0.07]"
      />
      <div
        aria-hidden="true"
        className="pointer-events-none absolute -top-32 -right-28 size-96 rounded-full bg-brand-orange/20 blur-[100px]"
      />
      <div
        aria-hidden="true"
        className="pointer-events-none absolute -bottom-40 -left-28 size-96 rounded-full bg-brand-lemon/60 blur-[110px] dark:bg-brand-amber/10"
      />

      <header className="relative flex h-16 items-center justify-between px-5 sm:px-8">
        <Link
          href="/"
          aria-label="OXII beranda"
          className="inline-flex min-h-11 items-center rounded-lg"
        >
          <Image src={oxiiLogo} alt="" sizes="112px" className="h-auto w-28" />
        </Link>
        <ThemeSwitcher />
      </header>

      <main className="relative flex flex-1 items-center px-5 pt-2 pb-16 sm:px-8">
        <div className="mx-auto grid w-full max-w-5xl items-center gap-12 lg:grid-cols-[minmax(0,1fr)_minmax(0,25rem)] lg:gap-16">
          <section aria-label="Ringkasan OXII" className="hidden max-w-md lg:block">
            <p className="font-heading text-[clamp(2rem,3.6vw,2.75rem)] leading-[1.08] font-semibold tracking-[-0.035em] text-balance">
              Satu tempat untuk pekerjaan yang sedang berjalan.
            </p>

            <p className="mt-5 max-w-sm text-base leading-7 text-balance text-foreground/75">
              OXII menjalankan tugas, mencatat setiap langkah, dan menahan tindakan berisiko sampai
              kamu setujui.
            </p>

            <ul className="mt-8 space-y-3 text-sm leading-6 text-foreground/80">
              {assurances.map((assurance) => (
                <li key={assurance} className="flex gap-2.5">
                  <Check aria-hidden="true" className="mt-1 size-4 shrink-0 text-primary" />
                  <span>{assurance}</span>
                </li>
              ))}
            </ul>
          </section>

          <div className="mx-auto w-full max-w-md lg:mx-0 lg:max-w-none">{children}</div>
        </div>
      </main>
    </div>
  )
}
