'use client'

import { ArrowRight, CircleCheck, ClipboardList, GitBranch, ScanEye } from 'lucide-react'
import { useState } from 'react'
import { Button } from '@/components/ui/button'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'

const stages = [
  { label: 'Submit', icon: ClipboardList },
  { label: 'Execute', icon: GitBranch },
  { label: 'Inspect', icon: ScanEye },
] as const

type Stage = (typeof stages)[number]['label']

type Scenario = {
  id: string
  label: string
  job: string
  stages: Record<Stage, { title: string; detail: string }>
}

const scenarios = [
  {
    id: 'weekly',
    label: 'Weekly review',
    job: 'sample-104',
    stages: {
      Submit: {
        title: 'Write the request',
        detail: 'Summarize the week and call out anything that needs follow-up.',
      },
      Execute: {
        title: 'Follow the execution',
        detail: 'The example run organizes the notes and logs its progress through each stage.',
      },
      Inspect: {
        title: 'Review the result',
        detail: 'Read the summary, confirm the exceptions, and use the job history for context.',
      },
    },
  },
  {
    id: 'inventory',
    label: 'Stock check',
    job: 'sample-105',
    stages: {
      Submit: {
        title: 'Supply inventory notes',
        detail: 'Flag items below their stock threshold in this sample inventory.',
      },
      Execute: {
        title: 'Compare the inputs',
        detail:
          'The example run checks quantities from the supplied notes against their thresholds.',
      },
      Inspect: {
        title: 'Review the exceptions',
        detail: 'Review the stock exceptions before assigning follow-up.',
      },
    },
  },
  {
    id: 'handoff',
    label: 'Team handoff',
    job: 'sample-106',
    stages: {
      Submit: {
        title: 'Provide the handoff notes',
        detail: 'List open items from this sample shift and group them by owner.',
      },
      Execute: {
        title: 'Organize the workload',
        detail: 'The example run groups the notes and flags items with missing owners.',
      },
      Inspect: {
        title: 'Confirm the follow-up',
        detail: 'Review the handoff and assign any remaining items to the right people.',
      },
    },
  },
] as const satisfies readonly Scenario[]

function ScenarioRun({ scenario }: { scenario: Scenario }) {
  const [active, setActive] = useState<Stage>('Submit')
  const current = scenario.stages[active]

  return (
    <div className="landing-demo-content">
      <ol aria-label="Workflow stages" className="landing-demo-stages">
        {stages.map(({ label, icon: Icon }, index) => (
          <li key={label} className="landing-demo-stage">
            <Button
              type="button"
              variant="outline"
              aria-pressed={label === active}
              onClick={() => setActive(label)}
              className="landing-demo-step"
            >
              <Icon aria-hidden="true" />
              {label}
            </Button>
            {index < stages.length - 1 && (
              <ArrowRight aria-hidden="true" className="landing-demo-connector" />
            )}
          </li>
        ))}
      </ol>
      <div className="landing-demo-result" aria-live="polite">
        <div className="flex items-center justify-between gap-2">
          <span className="font-mono text-xs text-muted-foreground">{scenario.job}</span>
          {active === 'Inspect' && (
            <span className="flex items-center gap-1.5 text-xs font-medium text-success">
              <CircleCheck className="size-4" aria-hidden="true" /> Ready to review
            </span>
          )}
        </div>
        <div key={active} className="landing-demo-update">
          <h3 className="text-lg font-semibold tracking-tight">{current.title}</h3>
          <p className="mt-1 text-sm leading-relaxed text-muted-foreground">{current.detail}</p>
        </div>
      </div>
    </div>
  )
}

export function WorkflowShowcase() {
  return (
    <div className="landing-border landing-demo" data-landing-border="">
      <div className="landing-demo-bar">
        <span className="text-sm font-medium">Illustrative run</span>
        <span className="font-mono text-xs text-muted-foreground">Local preview</span>
      </div>
      <Tabs defaultValue={scenarios[0].id}>
        <TabsList aria-label="Example scenarios" className="landing-demo-tabs" variant="line">
          {scenarios.map(({ id, label }) => (
            <TabsTrigger key={id} value={id}>
              {label}
            </TabsTrigger>
          ))}
        </TabsList>
        {scenarios.map((scenario) => (
          <TabsContent key={scenario.id} value={scenario.id}>
            <ScenarioRun scenario={scenario} />
          </TabsContent>
        ))}
      </Tabs>
    </div>
  )
}
