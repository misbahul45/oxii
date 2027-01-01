import Image from 'next/image'
import Link from 'next/link'
import type { ReactNode } from 'react'
import { ArrowLeft } from 'lucide-react'
import { ThemeSwitcher } from '@/components/shared/theme-switcher'
import { AuthStory } from '@/features/auth/components/auth-story'
import oxiiLogo from '../../../public/logo.png'

export default function AuthLayout({ children }: { children: ReactNode }) {
  return (
    <div className="oxii-shell min-h-svh bg-muted">
      <header className="border-b bg-background">
        <div className="mx-auto flex h-16 max-w-[1152px] items-center justify-between gap-3 px-5 sm:h-20 sm:px-6">
          <Link href="/" aria-label="OXII beranda">
            <Image
              src={oxiiLogo}
              alt="OXII"
              priority
              sizes="94px"
              className="h-auto w-22 dark:rounded-md dark:bg-white dark:p-1"
            />
          </Link>
          <div className="flex items-center gap-3 sm:gap-6">
            <ThemeSwitcher />
            <Link href="/" className="inline-flex items-center gap-2 text-sm font-semibold">
              <ArrowLeft size={18} />
              Kembali ke situs
            </Link>
          </div>
        </div>
      </header>
      <main className="mx-auto grid w-full max-w-[1296px] items-start gap-8 px-4 py-8 sm:px-6 sm:py-16 lg:grid-cols-[minmax(0,604px)_minmax(0,512px)] lg:justify-between lg:gap-14 lg:pr-11">
        <AuthStory />
        <section className="mx-auto w-full max-w-lg min-w-0 lg:my-auto lg:pb-12 [&_[data-slot=card-content]]:px-0 [&_[data-slot=card-footer]]:border-0 [&_[data-slot=card-footer]]:bg-transparent [&_[data-slot=card-footer]]:px-0 [&_[data-slot=card-header]]:px-0 [&_[data-slot=card]]:gap-6 [&_[data-slot=card]]:rounded-lg [&_[data-slot=card]]:border [&_[data-slot=card]]:bg-card [&_[data-slot=card]]:p-6 [&_[data-slot=card]]:shadow-none [&_[data-slot=card]]:ring-0 sm:[&_[data-slot=card]]:p-10">
          {children}
        </section>
      </main>
    </div>
  )
}
