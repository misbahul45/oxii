import Image from 'next/image'
import Link from 'next/link'

import { ArrowLeft } from 'lucide-react'

import { Button } from '@/components/ui/button'

export function HelpPage() {
  return (
    <main className="mx-auto max-w-3xl px-4 pb-16 sm:px-8">
      <header className="flex flex-wrap items-center justify-between gap-4 border-b py-6">
        <Image src="/logo.png" width={96} height={24} alt="OXII" className="object-contain" />
        <Button asChild variant="outline">
          <Link href="/">
            <ArrowLeft aria-hidden="true" />
            Back to home
          </Link>
        </Button>
      </header>

      <h1 className="py-10 font-heading text-3xl font-semibold tracking-tight sm:text-4xl">
        Help and privacy
      </h1>
      <section className="space-y-3">
        <h2 className="text-xl font-semibold">Getting started</h2>
        <p className="leading-7 text-muted-foreground">
          To create an account, choose <strong>Get started</strong> on the home page when
          registration is available. Enter your email address and choose a password. If you already
          have an account, choose <strong>Sign in</strong> and use the email address you registered
          with.
        </p>
      </section>

      <section
        id="privacy"
        tabIndex={-1}
        aria-labelledby="privacy-heading"
        className="mt-8 scroll-mt-6 space-y-3 rounded-xl border bg-card p-5 text-card-foreground sm:p-8"
      >
        <h2 id="privacy-heading" className="text-xl font-semibold">
          Privacy and consent
        </h2>
        <p className="leading-7 text-muted-foreground">
          Before you enable an optional feature, check what data it uses, why it needs that data and
          which provider processes it. Your consent applies only to the stated purpose and provider.
          A new purpose or provider requires separate consent.
        </p>
        <p className="leading-7 text-muted-foreground">
          To withdraw consent, sign in and open your privacy settings. Under{' '}
          <strong>Optional processing</strong>, find the purpose you want to change. Review the
          effects of revoking consent before you choose <strong>Confirm revocation</strong>.
        </p>
      </section>
    </main>
  )
}
