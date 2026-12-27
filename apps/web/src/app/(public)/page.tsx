import { Activity, FileClock, ListChecks, Workflow } from 'lucide-react'
import Link from 'next/link'

import { Button } from '@/components/ui/button'

const STEPS = [
  {
    icon: ListChecks,
    title: 'Submit a task',
    description:
      'Describe work in plain language. OXII accepts it as a durable job with an idempotency key.',
  },
  {
    icon: Workflow,
    title: 'Orchestrate the run',
    description:
      'A LangGraph workflow executes the job and records each node, event, attempt and checkpoint.',
  },
  {
    icon: FileClock,
    title: 'Inspect the outcome',
    description:
      'Follow live status, review the agent response, and keep a paginated history of every execution.',
  },
]

export default function LandingPage() {
  return (
    <main className="flex-1">
      <section className="mx-auto flex w-full max-w-6xl flex-col gap-8 px-4 py-20 sm:px-6 md:py-28">
        <div className="max-w-3xl space-y-5">
          <p className="inline-flex items-center gap-2 rounded-full border px-3 py-1 text-xs font-medium text-muted-foreground">
            <Activity className="size-3.5 text-primary" aria-hidden="true" />
            AI workflow operations
          </p>
          <h1 className="font-heading text-4xl font-semibold tracking-tight text-balance sm:text-5xl md:text-6xl">
            Durable AI execution, visible from task to result
            <span className="text-primary">.</span>
          </h1>
          <p className="max-w-2xl text-lg leading-relaxed text-muted-foreground">
            OXII is an orchestration workspace for business tasks. Submit work, follow each workflow
            stage as it happens, and keep a reliable history of what the system produced.
          </p>
          <div className="flex flex-wrap items-center gap-3 pt-1">
            <Button size="lg" asChild>
              <Link href="/dashboard">Open dashboard</Link>
            </Button>
            <Button size="lg" variant="outline" asChild>
              <Link href="/login">Sign in</Link>
            </Button>
          </div>
        </div>

        <div className="grid gap-4 border-t pt-10 md:grid-cols-3">
          {STEPS.map((step, index) => (
            <div key={step.title} className="space-y-3 rounded-xl border bg-card p-5">
              <div className="flex items-center justify-between">
                <span className="flex size-9 items-center justify-center rounded-lg bg-primary/10 text-primary">
                  <step.icon className="size-4.5" aria-hidden="true" />
                </span>
                <span className="font-mono text-xs text-muted-foreground">0{index + 1}</span>
              </div>
              <h2 className="font-heading text-base font-semibold">{step.title}</h2>
              <p className="text-sm leading-relaxed text-muted-foreground">{step.description}</p>
            </div>
          ))}
        </div>
      </section>
    </main>
  )
}
