import Image from 'next/image'
import Link from 'next/link'

import { ArrowUp } from 'lucide-react'

import { Button } from '@/components/ui/button'
import { SignOutButton } from '@/features/auth/components/sign-out-button'

import { landingLinks, landingRoutes } from '../lib/landing-links'

import { landingStyles } from '../lib/landing-styles'

interface LandingFooterProps {
  hasSession: boolean
}

export function LandingFooter({ hasSession }: LandingFooterProps) {
  return (
    <footer
      className="
        border-t border-border
        bg-card/40
      "
    >
      <div className={`py-12 lg:py-16 ${landingStyles.container}`}>
        <div
          className="
            flex flex-col justify-between
            gap-10 lg:flex-row
            lg:items-start
          "
        >
          <div className="min-w-0">
            <a href="#top" aria-label="OXII home" className="inline-flex">
              <Image
                src="/logo.png"
                width={128}
                height={32}
                alt="OXII"
                className="h-8 w-32 object-contain"
              />
            </a>

            <p
              className="
                mt-5 max-w-xs
                text-sm leading-6
                text-muted-foreground
              "
            >
              An AI-powered workspace for everyday business operations.
            </p>
          </div>

          <nav
            aria-label="Footer navigation"
            className="
              flex min-w-0 flex-wrap
              items-center gap-x-7 gap-y-4
              text-sm font-medium
            "
          >
            {landingLinks.map(({ href, label }) => (
              <a key={href} href={href} className={landingStyles.navigationLink}>
                {label}
              </a>
            ))}

            {hasSession ? (
              <>
                <Link href={landingRoutes.settings} className={landingStyles.navigationLink}>
                  Settings
                </Link>

                <SignOutButton />
              </>
            ) : (
              <Link href={landingRoutes.login} className={landingStyles.navigationLink}>
                Sign in
              </Link>
            )}
          </nav>
        </div>

        <div data-divider="" aria-hidden="true" className="mt-12 h-px w-full bg-border" />

        <div
          className="
            flex items-center
            justify-between gap-4 pt-6
          "
        >
          <small
            className="
              text-xs text-muted-foreground
              sm:text-sm
            "
          >
            © {new Date().getFullYear()} OXII. All rights reserved.
          </small>

          <Button
            asChild
            variant="outline"
            size="icon"
            className="
              size-11 shrink-0
              rounded-full bg-transparent
              shadow-none transition-all
              hover:-translate-y-1
              hover:bg-primary
              hover:text-primary-foreground
            "
          >
            <a href="#top" aria-label="Back to top">
              <ArrowUp className="size-4" />
            </a>
          </Button>
        </div>
      </div>
    </footer>
  )
}
