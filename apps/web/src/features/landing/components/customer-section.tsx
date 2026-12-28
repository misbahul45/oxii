import { ArrowRight, Coffee, ShoppingBag, Store } from 'lucide-react'

import { cn } from '@/lib/utils'

import { Button } from '@/components/ui/button'

import { landingStyles } from '../lib/landing-styles'

const customers = [
  {
    name: 'Food & beverage',
    icon: Coffee,
    before: 'Keep ingredients available during busy hours. ',
    highlight: 'Identify supplies that need restocking',
    after: ' and review purchasing suggestions before placing an order.',
    color: 'bg-brand-orange/15 text-orange-700 dark:text-brand-orange',
  },
  {
    name: 'Online sellers',
    icon: ShoppingBag,
    before: 'Bring sales and product activity together. ',
    highlight: 'Understand which products need attention',
    after: ' and prepare follow-up tasks for the next sales cycle.',
    color: 'bg-brand-amber/20 text-amber-800 dark:text-brand-amber',
  },
  {
    name: 'Retail businesses',
    icon: Store,
    before: 'Keep daily operations organized across your team. ',
    highlight: 'Make every shift handoff easier to review',
    after: ' with clear records of tasks, decisions, and pending work.',
    color: 'bg-brand-peach/30 text-orange-800 dark:text-brand-peach',
  },
]

export function CustomerSection() {
  return (
    <section
      id="customers"
      aria-labelledby="customers-title"
      className={cn(landingStyles.container, 'pb-24 lg:pb-36')}
    >
      <div
        data-divider=""
        aria-hidden="true"
        className="
          mb-20 h-px w-full
          bg-linear-to-r
          from-transparent
          via-border to-transparent
          lg:mb-32
        "
      />

      <div data-reveal="" className="mx-auto max-w-3xl text-center">
        <h2 id="customers-title" className={landingStyles.sectionHeading}>
          Built for the people
          <br className="hidden sm:block" /> running the business.
        </h2>

        <p className={landingStyles.sectionDescription}>
          Explore how OXII can support different businesses throughout their working day.
        </p>
      </div>

      <div
        data-stagger=""
        className="
          mx-auto mt-16 grid
          max-w-6xl gap-12
          md:grid-cols-3 md:gap-8
          lg:mt-20 lg:gap-14
        "
      >
        {customers.map(({ name, icon: Icon, before, highlight, after, color }) => (
          <article
            key={name}
            data-stagger-item=""
            className="
              flex min-w-0 flex-col
              justify-between gap-7
            "
          >
            <p
              className="
                text-lg leading-8
                font-normal
                tracking-[-0.015em]
                text-foreground
              "
            >
              {before}
              <mark
                data-highlight=""
                className="
                  box-decoration-clone
                  bg-transparent
                  bg-[linear-gradient(to_right,var(--brand-lemon),var(--brand-peach))]
                  bg-no-repeat px-0.5
                  text-foreground
                  dark:bg-[linear-gradient(to_right,rgba(255,138,0,0.25),rgba(245,184,56,0.18))]
                "
              >
                {highlight}
              </mark>
              {after}
            </p>

            <div className="flex items-center gap-3">
              <div
                className={cn(
                  `
                    grid size-12 shrink-0
                    place-items-center rounded-full
                  `,
                  color,
                )}
              >
                <Icon aria-hidden="true" className="size-5" />
              </div>

              <h3
                className="
                  font-heading text-base
                  font-semibold tracking-tight
                "
              >
                {name}
              </h3>
            </div>
          </article>
        ))}
      </div>

      <div data-reveal="" className="mt-16 flex justify-center">
        <Button
          asChild
          variant="outline"
          size="lg"
          className="
            group h-12 rounded-full
            border-foreground/30
            bg-transparent px-7
            shadow-none
            transition-all duration-300
            hover:border-foreground
            hover:bg-foreground
            hover:text-background
          "
        >
          <a href="#workflow">
            Try an example
            <ArrowRight
              aria-hidden="true"
              className="
                size-4 transition-transform
                group-hover:translate-x-1
              "
            />
          </a>
        </Button>
      </div>
    </section>
  )
}
