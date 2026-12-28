'use client'

import { useState } from 'react'

import { Check, CircleCheck, RotateCcw, ShieldCheck, Sparkles, X } from 'lucide-react'

import { cn } from '@/lib/utils'

import { Button } from '@/components/ui/button'

import { landingStyles } from '../lib/landing-styles'
import { AnimatedBorder } from './animated-border'

type Decision = 'pending' | 'approved' | 'rejected'

const proposal = [
  {
    label: 'Product',
    value: 'Arabica coffee beans',
  },
  {
    label: 'Current stock',
    value: '8 units',
  },
  {
    label: 'Suggested quantity',
    value: '12 units',
  },
  {
    label: 'Estimated cost',
    value: 'Rp 1.440.000',
  },
]

export function HumanControlSection() {
  const [decision, setDecision] = useState<Decision>('pending')

  return (
    <section
      id="control"
      aria-labelledby="control-title"
      className={cn(landingStyles.container, landingStyles.section)}
    >
      <div
        className="
          grid min-w-0 items-center
          gap-12 lg:grid-cols-2
          lg:gap-20
        "
      >
        <div data-reveal="" className="min-w-0">
          <h2 id="control-title" className={landingStyles.sectionHeading}>
            AI recommends.
            <br />
            <span
              className="
                text-orange-700
                dark:text-brand-amber
              "
            >
              You decide.
            </span>
          </h2>

          <p
            className="
              mt-6 max-w-lg text-base
              leading-7 text-muted-foreground
              sm:text-lg sm:leading-8
            "
          >
            Review proposed actions, understand their estimated impact, and decide what your
            business should do next.
          </p>

          <div className="mt-9 space-y-5">
            {[
              'Review the reason behind a recommendation.',
              'Approve or reject proposed actions.',
              'Keep a record of business decisions.',
            ].map((item) => (
              <div key={item} className="flex items-start gap-3">
                <CircleCheck
                  className="
                    mt-1 size-5 shrink-0
                    text-orange-700
                    dark:text-brand-amber
                  "
                />

                <p className="text-base leading-7">{item}</p>
              </div>
            ))}
          </div>
        </div>

        <div data-reveal="" className="min-w-0">
          <AnimatedBorder
            className="
              overflow-hidden
              bg-[#FFF4E4]
              dark:bg-[#2B2118]
            "
            contentClassName="p-4 sm:p-9"
          >
            <div className={landingStyles.previewCard}>
              <div className="flex items-start gap-3">
                <div
                  className="
                    grid size-11 shrink-0
                    place-items-center rounded-2xl
                    bg-primary/15
                  "
                >
                  <Sparkles className="size-5 text-primary" />
                </div>

                <div className="min-w-0">
                  <h3 className="font-heading text-xl font-semibold">Restock proposal</h3>

                  <p className="mt-1 text-sm text-muted-foreground">Interactive demo</p>
                </div>
              </div>

              <div className="mt-6 space-y-4">
                {proposal.map(({ label, value }) => (
                  <div
                    key={label}
                    className="
                      flex flex-wrap items-center
                      justify-between gap-2
                      border-b border-border
                      pb-4 text-sm
                    "
                  >
                    <span className="text-muted-foreground">{label}</span>

                    <span className="font-medium">{value}</span>
                  </div>
                ))}
              </div>

              <p
                className="
                  mt-5 rounded-xl
                  bg-muted/60 p-4
                  text-sm leading-6
                  text-muted-foreground
                "
              >
                Current inventory is below the minimum of 15 units. The suggested purchase would
                bring stock to 20 units.
              </p>

              <div aria-live="polite" className="mt-6">
                {decision === 'pending' ? (
                  <div
                    className="
                      grid grid-cols-1
                      gap-3 sm:grid-cols-2
                    "
                  >
                    <Button
                      type="button"
                      variant="outline"
                      className="h-11 rounded-xl"
                      onClick={() => setDecision('rejected')}
                    >
                      <X className="size-4" />
                      Reject
                    </Button>

                    <Button
                      type="button"
                      className="
                        h-11 rounded-xl
                        bg-primary
                        text-primary-foreground
                        hover:bg-primary-hover
                      "
                      onClick={() => setDecision('approved')}
                    >
                      <Check className="size-4" />
                      Approve
                    </Button>
                  </div>
                ) : (
                  <div
                    className="
                      animate-in space-y-4
                      fade-in slide-in-from-bottom-2
                      duration-300
                    "
                  >
                    <div
                      className={cn(
                        `
                          flex items-center gap-2
                          rounded-xl p-4 text-sm
                          font-medium
                        `,
                        decision === 'approved'
                          ? 'bg-success/10 text-success'
                          : 'bg-destructive/10 text-destructive',
                      )}
                    >
                      <ShieldCheck className="size-5 shrink-0" />

                      {decision === 'approved'
                        ? 'Simulated approval recorded.'
                        : 'Simulated proposal rejected.'}
                    </div>

                    <Button
                      type="button"
                      variant="outline"
                      className="w-full rounded-xl"
                      onClick={() => setDecision('pending')}
                    >
                      <RotateCcw className="size-4" />
                      Reset demo
                    </Button>
                  </div>
                )}
              </div>

              <p
                className="
                  mt-5 text-center
                  text-xs leading-5
                  text-muted-foreground
                "
              >
                Sample data only. No purchase will be created.
              </p>
            </div>
          </AnimatedBorder>
        </div>
      </div>
    </section>
  )
}
