'use client'

import { useState } from 'react'

import { ArrowRight, CircleCheck, ClipboardList, GitBranch, ScanEye } from 'lucide-react'

import { cn } from '@/lib/utils'

import { Button } from '@/components/ui/button'

import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'

import { AnimatedBorder } from './animated-border'

const stages = [
  {
    label: 'Submit',
    icon: ClipboardList,
  },
  {
    label: 'Execute',
    icon: GitBranch,
  },
  {
    label: 'Inspect',
    icon: ScanEye,
  },
] as const

type Stage = (typeof stages)[number]['label']

interface Scenario {
  id: string
  label: string
  job: string
  stages: Record<
    Stage,
    {
      title: string
      detail: string
    }
  >
}

const scenarios: Scenario[] = [
  {
    id: 'weekly',
    label: 'Weekly review',
    job: 'DEMO-001',
    stages: {
      Submit: {
        title: 'Prepare a weekly overview',
        detail: 'Summarize the week and call out anything that needs follow-up.',
      },
      Execute: {
        title: 'Analyze business activity',
        detail:
          'The simulated workflow reviews sample sales, inventory, and unfinished tasks.',
      },
      Inspect: {
        title: 'Your weekly review is ready',
        detail: 'Review the summary and choose which recommendations to prioritize.',
      },
    },
  },
  {
    id: 'stock',
    label: 'Stock check',
    job: 'DEMO-002',
    stages: {
      Submit: {
        title: 'Check inventory levels',
        detail: 'Flag items below their stock threshold in this sample inventory.',
      },
      Execute: {
        title: 'Compare inventory thresholds',
        detail:
          'Two products are below their minimum stock levels. A replenishment proposal has been prepared.',
      },
      Inspect: {
        title: 'Stock exceptions identified',
        detail: 'Review the stock exceptions before assigning follow-up.',
      },
    },
  },
  {
    id: 'handoff',
    label: 'Team handoff',
    job: 'DEMO-003',
    stages: {
      Submit: {
        title: 'Prepare the next shift',
        detail: 'Summarize unfinished work for the next team member.',
      },
      Execute: {
        title: 'Organize outstanding work',
        detail:
          'The simulated workflow groups tasks by status and identifies unresolved items.',
      },
      Inspect: {
        title: 'Your handoff is ready',
        detail: 'Check the pending tasks before sharing the handoff with your team.',
      },
    },
  },
]

function ScenarioRun({ scenario }: { scenario: Scenario }) {
  const [active, setActive] = useState<Stage>('Submit')

  const current = scenario.stages[active]

  const activeIndex = stages.findIndex(({ label }) => label === active)

  return (
    <div className="p-4 sm:p-8 lg:p-10">
      <ol
        aria-label="Workflow stages"
        className="
          flex flex-col items-stretch
          justify-center gap-3
          sm:flex-row sm:items-center
          sm:gap-4
        "
      >
        {stages.map(({ label, icon: Icon }, index) => (
          <li
            key={label}
            className="
              flex min-w-0 flex-col
              items-center gap-3
              sm:flex-row sm:gap-4
            "
          >
            <Button
              type="button"
              variant="outline"
              aria-pressed={active === label}
              onClick={() => setActive(label)}
              className={cn(
                `
                  h-12 w-full rounded-xl
                  px-5 shadow-none
                  transition-all duration-300
                  sm:w-auto
                `,
                active === label
                  ? `
                    border-primary bg-primary
                    text-primary-foreground
                    hover:bg-primary-hover
                    hover:text-primary-foreground
                  `
                  : `
                    border-border bg-background
                    text-muted-foreground
                    hover:text-foreground
                  `,
              )}
            >
              <Icon className="size-4" />
              {label}
            </Button>

            {index < stages.length - 1 && (
              <ArrowRight
                aria-hidden="true"
                className={cn(
                  `
                    size-4 shrink-0 rotate-90
                    transition-colors sm:rotate-0
                  `,
                  index < activeIndex ? 'text-primary' : 'text-muted-foreground/50',
                )}
              />
            )}
          </li>
        ))}
      </ol>

      <div
        aria-hidden="true"
        className="
          mx-auto mt-8 h-1
          max-w-xl overflow-hidden
          rounded-full bg-border
        "
      >
        <div
          className="
            h-full rounded-full
            bg-linear-to-r
            from-brand-amber to-brand-orange
            transition-[width]
            duration-500 ease-out
          "
          style={{
            width: `${((activeIndex + 1) / stages.length) * 100}%`,
          }}
        />
      </div>

      <div
        aria-live="polite"
        className="
          mt-8 min-h-52 rounded-2xl
          border border-border
          bg-background p-5 sm:p-8
        "
      >
        <div
          className="
            flex flex-wrap items-center
            justify-between gap-3
          "
        >
          <span className="font-mono text-xs text-muted-foreground">{scenario.job}</span>

          {active === 'Inspect' && (
            <span
              className="
                flex items-center gap-1.5
                text-xs font-medium text-success
              "
            >
              <CircleCheck className="size-4" />
              Ready to review
            </span>
          )}
        </div>

        <div
          key={active}
          className="
            mt-5 animate-in
            fade-in slide-in-from-bottom-2
            duration-300
          "
        >
          <h3
            className="
              font-heading text-2xl
              font-semibold tracking-tight
              sm:text-3xl
            "
          >
            {current.title}
          </h3>

          <p
            className="
              mt-3 max-w-xl
              text-base leading-7
              text-muted-foreground
            "
          >
            {current.detail}
          </p>
        </div>
      </div>
    </div>
  )
}

export function WorkflowShowcase() {
  return (
    <AnimatedBorder
      className="
        min-w-0 overflow-hidden bg-card
        shadow-[0_24px_80px_rgba(0,0,0,0.05)]
        dark:shadow-[0_24px_80px_rgba(0,0,0,0.2)]
      "
    >
      <div
        className="
          flex flex-wrap items-center
          justify-between gap-3
          border-b border-border
          px-5 py-4 sm:px-8
        "
      >
        <div className="flex items-center gap-3">
          <div aria-hidden="true" className="flex gap-1.5">
            <span className="size-2.5 rounded-full bg-brand-orange" />

            <span className="size-2.5 rounded-full bg-brand-amber" />

            <span className="size-2.5 rounded-full bg-brand-peach" />
          </div>

          <span className="text-sm font-medium">Illustrative run</span>
        </div>

        <span className="text-xs text-muted-foreground">Local demo</span>
      </div>

      <Tabs defaultValue="weekly" className="min-w-0 gap-0">
        <div className="px-4 pt-5 sm:px-8">
          <TabsList
            aria-label="Example scenarios"
            variant="line"
            className="
              grid h-auto w-full
              grid-cols-1 gap-2
              sm:grid-cols-3
            "
          >
            {scenarios.map(({ id, label }) => (
              <TabsTrigger
                key={id}
                value={id}
                className="
                  h-11 min-w-0
                  px-2 text-sm
                  font-medium
                "
              >
                {label}
              </TabsTrigger>
            ))}
          </TabsList>
        </div>

        {scenarios.map((scenario) => (
          <TabsContent key={scenario.id} value={scenario.id} className="mt-0 min-w-0">
            <ScenarioRun scenario={scenario} />
          </TabsContent>
        ))}
      </Tabs>
    </AnimatedBorder>
  )
}
