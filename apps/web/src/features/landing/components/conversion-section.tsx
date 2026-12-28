import Link from 'next/link'
import { ArrowUpRight } from 'lucide-react'

import { cn } from '@/lib/utils'
import { Button } from '@/components/ui/button'

import { landingStyles } from '../lib/landing-styles'
import { getLandingAction } from '../lib/landing-links'

import { AnimatedBorder } from './animated-border'

interface ConversionSectionProps {
  hasSession: boolean
}

export function ConversionSection({ hasSession }: ConversionSectionProps) {
  const action = getLandingAction(hasSession)

  return (
    <section
      aria-labelledby="conversion-title"
      className={cn(landingStyles.container, 'pb-24 lg:pb-32')}
    >
      <AnimatedBorder
        radius={32}
        className="
          overflow-hidden rounded-[32px]
          bg-linear-to-br
          from-brand-lemon/75
          via-brand-peach/45
          to-brand-amber/25
          dark:from-[#292319]
          dark:via-[#302216]
          dark:to-[#201B17]
        "
      >
        <div
          aria-hidden="true"
          className="
            pointer-events-none absolute inset-0
            bg-[radial-gradient(var(--foreground)_0.8px,transparent_0.8px)]
            bg-size-[26px_26px]
            opacity-[0.075]
          "
        />

        <div
          data-parallax="25"
          aria-hidden="true"
          className="
            pointer-events-none
            absolute -top-36 -right-32
            size-96 rounded-full
            bg-brand-orange/20
            blur-[100px]
          "
        />

        <div
          data-parallax="-20"
          aria-hidden="true"
          className="
            pointer-events-none
            absolute -bottom-40 -left-32
            size-96 rounded-full
            bg-brand-lemon/60
            blur-[110px]
            dark:bg-brand-amber/10
          "
        />

        <div
          data-reveal=""
          className="
            relative mx-auto flex
            max-w-3xl flex-col
            items-center px-6
            py-20 text-center
            sm:px-10 lg:py-28
          "
        >
          <h2
            id="conversion-title"
            className="
              font-heading
              text-[clamp(2.5rem,5vw,5rem)]
              leading-[1.03]
              font-semibold
              tracking-[-0.06em]
              text-balance
            "
          >
            Make your next
            <br className="hidden sm:block" /> business move.
          </h2>

          <p
            className="
              mt-6 max-w-lg
              text-base leading-7
              text-balance
              text-foreground/75
              sm:text-lg
            "
          >
            Bring your daily operations together and turn business insights into decisions you can
            act on.
          </p>

          <Button
            asChild
            size="lg"
            className="
              group mt-9 h-14
              max-w-full rounded-full
              bg-foreground px-8
              text-base font-semibold
              text-background shadow-lg
              transition-all duration-300
              hover:-translate-y-1
              hover:bg-primary
              hover:text-primary-foreground
            "
          >
            <Link href={action.href}>
              {action.label}
              <ArrowUpRight
                aria-hidden="true"
                className="
                  size-5 transition-transform
                  group-hover:translate-x-0.5
                  group-hover:-translate-y-0.5
                "
              />
            </Link>
          </Button>
        </div>
      </AnimatedBorder>
    </section>
  )
}
