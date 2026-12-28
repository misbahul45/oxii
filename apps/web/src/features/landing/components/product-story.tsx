import {
  Activity,
  ArrowDownRight,
  ArrowRight,
  Check,
  CircleDot,
  FileText,
  History,
  Workflow,
} from 'lucide-react'
import { WorkflowShowcase } from './workflow-showcase'

const exampleEvents = [
  { label: 'Request accepted', time: '09:41:02', icon: FileText },
  { label: 'Workflow executed', time: '09:41:07', icon: Workflow },
  { label: 'Result recorded', time: '09:41:12', icon: Check },
]

const capabilities = [
  {
    title: 'Start with the context',
    detail:
      'Describe the task in plain language and give the workflow the information you want it to use.',
    icon: FileText,
  },
  {
    title: 'Follow the work',
    detail: 'See progress through execution events. Open a job to inspect its status and result.',
    icon: Activity,
  },
  {
    title: 'Keep a record',
    detail:
      'Return to job history to see what was submitted, what happened, and what the workflow returned.',
    icon: History,
  },
]

function WorkspacePreview() {
  return (
    <figure
      className="landing-border landing-workspace"
      data-landing-border=""
      aria-label="Example OXII execution history"
    >
      <figcaption className="landing-workspace-bar">
        <span className="flex items-center gap-2">
          <Activity className="size-4" aria-hidden="true" /> Job activity
        </span>
        <span className="text-xs opacity-65">Example workspace</span>
      </figcaption>
      <div className="landing-run">
        <div className="landing-run-summary">
          <div className="min-w-0">
            <p className="font-mono text-xs opacity-65">sample-104</p>
            <p className="mt-1 text-lg font-medium tracking-tight">Review weekly operations</p>
          </div>
          <span className="landing-run-status">
            <Check aria-hidden="true" className="size-3.5" /> Completed
          </span>
        </div>
        <ol className="landing-run-events" aria-label="Example execution events">
          {exampleEvents.map(({ label, time, icon: Icon }) => (
            <li key={label}>
              <Icon aria-hidden="true" className="size-4 shrink-0" />
              <span>{label}</span>
              <time className="font-mono tabular-nums" dateTime={time}>
                {time}
              </time>
            </li>
          ))}
        </ol>
        <p className="landing-run-output">
          <CircleDot aria-hidden="true" className="size-4 shrink-0" /> Summary ready for review
        </p>
      </div>
    </figure>
  )
}

export function ProductStory() {
  return (
    <>
      <section
        id="product"
        tabIndex={-1}
        aria-labelledby="product-title"
        className="landing-product"
      >
        <div className="landing-shell landing-product-grid">
          <div className="landing-section-copy" data-landing-reveal="">
            <h2 id="product-title" className="landing-title">
              See the work behind every result.
            </h2>
            <p>
              Start a business task, follow its progress, and review the outcome. Each run leaves a
              record you can return to.
            </p>
            <a href="#workflow" className="landing-text-link">
              Walk through a sample run <ArrowDownRight aria-hidden="true" size={17} />
            </a>
          </div>
          <WorkspacePreview />
        </div>
      </section>

      <section
        id="capabilities"
        tabIndex={-1}
        aria-labelledby="capabilities-title"
        className="landing-capabilities"
      >
        <div className="landing-shell landing-capability-grid">
          <div className="landing-section-copy" data-landing-reveal="">
            <h2 id="capabilities-title" className="landing-title">
              From a business question to a recorded outcome.
            </h2>
            <p>
              Use the same workspace for a weekly review, an inventory question, or a team handoff.
              Each task starts with the context you provide.
            </p>
          </div>
          <ul className="landing-capability-list">
            {capabilities.map(({ title, detail, icon: Icon }) => (
              <li key={title}>
                <Icon aria-hidden="true" />
                <div>
                  <h3>{title}</h3>
                  <p>{detail}</p>
                </div>
              </li>
            ))}
          </ul>
        </div>
      </section>

      <section
        id="workflow"
        tabIndex={-1}
        aria-labelledby="workflow-title"
        className="landing-workflow"
      >
        <div className="landing-shell landing-workflow-grid">
          <div className="landing-section-copy" data-landing-reveal="">
            <h2 id="workflow-title" className="landing-title">
              Follow a workflow from start to finish.
            </h2>
            <p>
              Choose an example and step through the request, execution, and result. The sample uses
              preset content.
            </p>
          </div>
          <WorkflowShowcase />
        </div>
      </section>

      <section aria-labelledby="review-title" className="landing-review">
        <div className="landing-shell landing-review-grid">
          <div className="landing-section-copy" data-landing-reveal="">
            <h2 id="review-title" className="landing-title">
              Make the next task better informed.
            </h2>
            <p>
              Bring the previous result into your next review. Revisit the run to see what changed
              and decide what to ask next.
            </p>
          </div>
          <ol className="landing-review-cycle" aria-label="Review and follow-up">
            <li>
              Read the result <ArrowRight aria-hidden="true" />
            </li>
            <li>
              Check the history <ArrowRight aria-hidden="true" />
            </li>
            <li>Set the next task</li>
          </ol>
        </div>
      </section>
    </>
  )
}
