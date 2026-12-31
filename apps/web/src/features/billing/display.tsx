import {
  ArrowRight,
  Check,
  ChevronRight,
  CircleCheck,
  Clock3,
  FileSpreadsheet,
  History,
  Pencil,
  RefreshCw,
  ScanLine,
  Sparkles,
} from 'lucide-react'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import type { Plan, Revision, Terms } from './plans'

const features = {
  AI_REQUEST: { label: 'AI requests', icon: Sparkles, detail: 'Run AI tasks with Copilot' },
  OCR: { label: 'Receipt scans', icon: ScanLine, detail: 'Extract details from receipts' },
  IMPORT_ROW: {
    label: 'Import rows',
    icon: FileSpreadsheet,
    detail: 'Import products from a file',
  },
  SYNC_RUN: { label: 'Catalog syncs', icon: RefreshCw, detail: 'Refresh connected catalogs' },
}

export function feature(key: string) {
  const [code, metric] = JSON.parse(key) as [string, string | null]
  if (metric && Object.hasOwn(features, metric)) return features[metric as keyof typeof features]
  return { label: metric ?? code, detail: code, icon: CircleCheck }
}

const dateFormat = new Intl.DateTimeFormat('en-US', { timeZone: 'UTC', dateStyle: 'medium' })
export const date = (iso: string) => dateFormat.format(new Date(iso))
export const amount = (value: string) => BigInt(value).toLocaleString('en-US')
export const money = (value: string) => (value === '0' ? 'Free' : `Rp${amount(value)}`)
const limit = (value?: string | null) => {
  if (value === 'Unlimited') return value
  return value ? amount(value) : 'Off'
}
const section = 'min-w-0 rounded-xl border bg-card text-card-foreground'
const title = 'font-heading text-lg font-bold tracking-tight'

function Layers({ count }: { count: number }) {
  const key = `tier-${count}`
  return (
    <svg aria-hidden="true" viewBox="0 0 80 80" className="w-12 shrink-0 sm:w-[68px]">
      <defs>
        <linearGradient id={key} x2=".88" y2=".94">
          <stop stopColor="var(--brand-lemon)" />
          <stop offset=".53" stopColor="var(--brand-amber)" />
          <stop offset="1" stopColor="var(--brand-orange)" />
        </linearGradient>
      </defs>
      <path d="m40 35 34 17-34 18L6 52Z" fill="currentColor" opacity=".055" />
      {Array.from({ length: count }, (_, i) => (
        <g
          key={i}
          transform={`translate(0 ${17 - (count - 1) * 1.5 - i * 7})`}
          strokeLinejoin="round"
        >
          <path
            d="M7 29v4q0 2 3 3l27 14q3 1.5 6 0l27-14q3-1 3-3v-4"
            fill="var(--chart-3)"
            stroke="var(--chart-3)"
          />
          <path
            d="M9 27 37 13q3-1.5 6 0l28 14q4 2 0 4L43 45q-3 1.5-6 0L9 31q-4-2 0-4Z"
            fill={`url(#${key})`}
            stroke="var(--brand-orange)"
          />
          <path d="M10 31.3 37 45q3 1.5 6 0l27-13.7" fill="none" stroke="var(--brand-lemon)" />
        </g>
      ))}
    </svg>
  )
}

export function TermsList({ terms, previous }: { terms: Terms; previous?: Terms }) {
  const values = [
    ['Monthly price', previous && money(previous.price), money(terms.price)],
    ...Object.keys(terms.limits).map((m) => [
      feature(m).label,
      previous && limit(previous.limits[m]),
      limit(terms.limits[m]),
    ]),
  ] as const
  return (
    <dl className="divide-y rounded-lg border px-3">
      {values.map(
        ([label, before, after]) =>
          (!previous || before !== after) && (
            <div
              key={label}
              className="flex flex-wrap items-center justify-between gap-x-3 gap-y-1 py-3"
            >
              <dt className="text-muted-foreground">{label}</dt>
              <dd className="flex flex-wrap items-center gap-2 font-medium tabular-nums">
                {before && (
                  <>
                    <span className="font-normal text-muted-foreground">{before}</span>
                    <ArrowRight className="size-4" aria-label="to" />
                  </>
                )}
                {after}
              </dd>
            </div>
          ),
      )}
    </dl>
  )
}

function VersionState({ revision, active }: { revision: Revision; active: Revision }) {
  const scheduled = revision.version > active.version
  if (revision.version < active.version) return null
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-xs font-medium ${scheduled ? 'bg-info/5 text-info' : 'bg-success/5 text-success'}`}
    >
      {scheduled ? 'Scheduled' : 'Current'}
    </span>
  )
}

type OpenVersion = (plan: Plan, revision: Revision) => void
export function VersionDetails({
  plan,
  revision,
  close,
}: {
  plan: Plan
  revision: Revision
  close: () => void
}) {
  const previous = plan.versions.find((v) => v.version === revision.version - 1)
  return (
    <Dialog open onOpenChange={(open) => !open && close()}>
      <DialogContent className="max-h-[92dvh] gap-5 overflow-y-auto p-5 sm:max-w-md sm:p-6">
        <DialogHeader className="pr-5">
          <DialogTitle className={title}>
            {plan.name} · Version {revision.version}
          </DialogTitle>
          <DialogDescription>
            Effective {date(revision.effectiveAt)} at {revision.effectiveAt.slice(11, 16)} UTC
          </DialogDescription>
        </DialogHeader>
        <div className="flex flex-wrap items-center gap-2 font-medium">
          <VersionState revision={revision} active={plan.active} />
          <span>Monthly terms</span>
        </div>
        <TermsList terms={revision} />
        {previous && (
          <>
            <h3 className="font-semibold">Changes from version {previous.version}</h3>
            <TermsList terms={revision} previous={previous} />
          </>
        )}
        <div className="space-y-1">
          <h3 className="font-semibold">Reason for change</h3>
          <p className="break-words">{revision.reason}</p>
          <p className="text-xs leading-5 break-words text-muted-foreground">
            {revision.actor} · {date(revision.recordedAt)} at {revision.recordedAt.slice(11, 16)}{' '}
            UTC
          </p>
        </div>
      </DialogContent>
    </Dialog>
  )
}

function LimitRow({ metric, terms }: { metric: string; terms: Terms }) {
  const { label, detail, icon: Icon } = feature(metric)
  const value = terms.limits[metric]
  return (
    <div className="flex flex-wrap items-center justify-between gap-3 py-4">
      <dt className="flex items-center gap-3">
        <span className="grid size-9 shrink-0 place-items-center rounded-lg border bg-muted/50">
          <Icon className="size-[18px]" aria-hidden="true" />
        </span>
        <span>
          <span className="font-medium">{label}</span>
          <span className="mt-0.5 hidden text-[13px] text-muted-foreground sm:block">{detail}</span>
        </span>
      </dt>
      <dd className="flex items-center gap-2 font-semibold tabular-nums">
        {value ? (
          <>
            {limit(value)}
            <CircleCheck className="size-4 text-success" aria-label="Enabled" />
          </>
        ) : (
          <span className="font-normal text-muted-foreground">Off</span>
        )}
      </dd>
    </div>
  )
}

type CatalogProps = {
  plans: Plan[]
  plan: Plan
  select: (plan: Plan) => void
  edit: () => void
  openVersion: OpenVersion
  history: () => void
}

export function Catalog({ plans, plan, select, edit, openVersion, history }: CatalogProps) {
  const active = plan.active
  const scheduled = plan.versions.find((v) => v.version > active.version)
  return (
    <>
      <div
        className="grid grid-cols-2 gap-3 sm:gap-4 md:grid-cols-4"
        role="group"
        aria-label="Select a plan"
      >
        {plans.map((p, index) => {
          const selected = p.code === plan.code
          const terms = p.active
          return (
            <button
              key={p.code}
              type="button"
              aria-pressed={selected}
              onClick={() => select(p)}
              className={`${section} relative flex flex-col items-start px-3 py-4 text-left transition-colors sm:p-5 ${selected ? 'border-primary bg-primary/[.055] ring-1 ring-primary' : 'hover:border-muted-foreground/50 hover:bg-muted/50'}`}
            >
              <span className="flex w-full items-center justify-between">
                <Layers count={index + 1} />
                {selected && (
                  <span className="mb-auto grid size-5 place-items-center rounded-full bg-primary text-primary-foreground">
                    <Check aria-hidden="true" className="size-3.5 stroke-[3]" />
                  </span>
                )}
              </span>
              <span className="mt-1.5 max-w-full font-heading text-base font-bold tracking-tight wrap-anywhere sm:text-xl">
                {p.name}
              </span>
              <span className="mt-1 flex max-w-full flex-wrap items-baseline gap-x-1 text-sm font-medium wrap-anywhere tabular-nums">
                {money(terms.price)}
                <span className="text-xs font-normal text-muted-foreground">
                  {terms.price !== '0' && '/ month'}
                </span>
              </span>
            </button>
          )
        })}
      </div>
      <div className="mt-6 grid items-start gap-5 xl:grid-cols-[minmax(0,1.65fr)_minmax(0,1fr)]">
        <section aria-label="Selected plan" className={`${section} p-4 sm:p-6`}>
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <div className="flex flex-wrap items-center gap-2.5">
                <h2 className="font-heading text-[22px] font-bold tracking-tight">{plan.name}</h2>
                <span className="flex items-center gap-1.5 rounded-full bg-success/5 px-2 py-0.5 text-xs font-medium text-success">
                  <span className="size-1.5 rounded-full bg-success" />
                  Active
                </span>
              </div>
              <p className="mt-1 text-[13px] text-muted-foreground">
                Version {active.version} · Effective {date(active.effectiveAt)}
              </p>
            </div>
            <Button
              className="h-10 rounded-lg px-4 font-semibold"
              onClick={edit}
              disabled={!!scheduled}
            >
              <Pencil aria-hidden="true" />
              Edit plan
            </Button>
          </div>
          {scheduled && (
            <p className="mt-4 flex items-start gap-2 rounded-lg bg-muted p-3 text-sm">
              <Clock3 className="mt-0.5 size-4 shrink-0" aria-hidden="true" />
              Version {scheduled.version} starts on {date(scheduled.effectiveAt)} UTC. Only one
              change can be scheduled at a time.
            </p>
          )}
          <div className="mt-7 flex items-center justify-between border-b pb-3 text-[13px] font-medium text-muted-foreground">
            <h3>Feature access</h3>
            <span>Monthly limit</span>
          </div>
          <dl className="divide-y">
            {Object.keys(active.limits).map((m) => (
              <LimitRow key={m} metric={m} terms={active} />
            ))}
          </dl>
          <p className="border-t pt-4 text-[13px] text-muted-foreground">
            Plan changes leave account roles unchanged.
          </p>
        </section>
        <section aria-labelledby="recent-title" className={`${section} p-4 sm:p-6`}>
          <div className="flex items-center gap-2">
            <History aria-hidden="true" className="size-5" />
            <h2 className={title} id="recent-title">
              Version history
            </h2>
          </div>
          <ol className="mt-3">
            {plan.versions
              .slice(-3)
              .reverse()
              .map((v) => (
                <li
                  key={v.version}
                  className="relative before:absolute before:inset-y-0 before:left-[5px] before:w-px before:bg-border first:before:top-6 last:before:h-6"
                >
                  <button
                    onClick={() => openVersion(plan, v)}
                    className="group relative flex w-full items-center gap-2 rounded-lg py-3.5 text-left hover:bg-muted/60"
                  >
                    <span
                      className={`absolute top-[19px] left-0 size-[11px] rounded-full border-2 ring-4 ring-card ${v.version === active.version ? 'border-primary bg-primary' : 'border-muted-foreground/50 bg-card'}`}
                    />
                    <span className="flex min-w-0 flex-1 flex-col gap-1 pl-6">
                      <span className="flex flex-wrap items-center gap-2 font-semibold">
                        <span className="sr-only">View {plan.name} </span>Version {v.version}{' '}
                        <VersionState revision={v} active={active} />
                      </span>
                      <span className="line-clamp-2 text-[13px] break-words">{v.reason}</span>
                      <span className="text-xs text-muted-foreground">{date(v.effectiveAt)}</span>
                    </span>
                    <ChevronRight
                      aria-hidden="true"
                      className="size-4 shrink-0 text-muted-foreground"
                    />
                  </button>
                </li>
              ))}
          </ol>
          <div className="mt-2 border-t pt-3">
            <Button variant="ghost" className="h-10 w-full" onClick={history}>
              View full history
              <ArrowRight aria-hidden="true" />
            </Button>
          </div>
        </section>
      </div>
    </>
  )
}

export function Comparison({ plans, select }: Pick<CatalogProps, 'plans' | 'select'>) {
  const metrics = [...new Set(plans.flatMap((p) => Object.keys(p.active.limits)))]
  const rows = [
    { name: 'Monthly price', value: (v: Revision) => money(v.price) },
    ...metrics.map((m) => ({
      name: feature(m).label,
      value: (v: Revision) => limit(v.limits[m]),
    })),
  ]
  return (
    <section className={`${section} p-4 sm:p-6`}>
      <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
        <h2 className={title}>Monthly limits</h2>
      </div>
      <div className="hidden xl:block">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Plan</TableHead>
              {plans.map((p) => (
                <TableHead className="text-right" key={p.code}>
                  {p.name}
                </TableHead>
              ))}
            </TableRow>
          </TableHeader>
          <TableBody>
            {rows.map((r) => (
              <TableRow key={r.name}>
                <TableHead scope="row" className="h-14">
                  {r.name}
                </TableHead>
                {plans.map((p) => (
                  <TableCell className="text-right tabular-nums" key={p.code}>
                    {r.value(p.active)}
                  </TableCell>
                ))}
              </TableRow>
            ))}
            <TableRow>
              <TableCell />
              {plans.map((p) => (
                <TableCell key={p.code} className="pr-0 text-right">
                  <Button variant="ghost" aria-label={`View ${p.name}`} onClick={() => select(p)}>
                    View
                    <ChevronRight aria-hidden="true" />
                  </Button>
                </TableCell>
              ))}
            </TableRow>
          </TableBody>
        </Table>
      </div>
      <div className="grid gap-4 sm:grid-cols-2 xl:hidden">
        {plans.map((p) => (
          <div key={p.code}>
            <Button
              className="mb-2 h-10 w-full justify-between"
              variant="ghost"
              onClick={() => select(p)}
            >
              {p.name}
              <ChevronRight aria-hidden="true" />
            </Button>
            <TermsList terms={p.active} />
          </div>
        ))}
      </div>
    </section>
  )
}

export function Archive({
  plans,
  plan,
  select,
  openVersion,
}: Pick<CatalogProps, 'plans' | 'plan' | 'select' | 'openVersion'>) {
  return (
    <section className={`${section} px-4 sm:px-6`}>
      <div className="flex flex-wrap gap-2 border-b py-4" role="group" aria-label="Filter by plan">
        {plans.map((p) => (
          <Button
            key={p.code}
            variant={plan.code === p.code ? 'default' : 'outline'}
            aria-pressed={plan.code === p.code}
            className="h-10"
            onClick={() => select(p)}
          >
            {p.name}
          </Button>
        ))}
      </div>
      <ol className="divide-y">
        {plan.versions
          .slice()
          .reverse()
          .map((v) => (
            <li key={v.version}>
              <button
                className="flex w-full items-center justify-between gap-2 rounded-lg py-5 text-left hover:bg-muted/70 sm:px-3"
                onClick={() => openVersion(plan, v)}
              >
                <span className="min-w-0 flex-1">
                  <span className="flex flex-wrap items-center gap-2 font-semibold">
                    <span className="sr-only">View </span>
                    {plan.name} · Version {v.version}
                    <VersionState revision={v} active={plan.active} />
                  </span>
                  <span className="mt-1 block break-words">{v.reason}</span>
                  <span className="mt-1 block text-xs leading-5 text-muted-foreground">
                    {v.actor} · Effective {date(v.effectiveAt)} · {money(v.price)}
                  </span>
                </span>
                <ChevronRight className="size-4 shrink-0" aria-hidden="true" />
              </button>
            </li>
          ))}
      </ol>
    </section>
  )
}
