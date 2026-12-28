'use client'

import { useRef, useState } from 'react'

import { gsap } from 'gsap'
import { useGSAP } from '@gsap/react'

import {
  ArrowRight,
  ArrowUpRight,
  BarChart3,
  BrainCircuit,
  Check,
  ChevronRight,
  CircleCheck,
  ClipboardList,
  FileText,
  Package,
  ShoppingBag,
  Sparkles,
  TrendingUp,
  Users,
  Wallet,
  type LucideIcon,
} from 'lucide-react'

import { cn } from '@/lib/utils'

import { Button } from '@/components/ui/button'

import { landingStyles } from '../lib/landing-styles'

import { AnimatedBorder } from './animated-border'

gsap.registerPlugin(useGSAP)

/* =========================================================
   TYPES
   ========================================================= */

interface WorkflowScenario {
  id: string
  label: string
  icon: LucideIcon
  request: string
  agents: readonly {
    name: string
    icon: LucideIcon
    color: string
    background: string
  }[]
  title: string
  description: string
  actions: readonly string[]
}

/* =========================================================
   PRODUCT DATA
   ========================================================= */

const tasks = [
  {
    title: 'Review weekly sales',
    description: 'Sales and order activity',
    icon: ShoppingBag,
  },
  {
    title: 'Check inventory levels',
    description: 'Product stock thresholds',
    icon: Package,
  },
  {
    title: 'Prepare a business summary',
    description: 'Operational records',
    icon: FileText,
  },
]

const chartValues = [
  32, 45, 38, 61, 48, 72,
  57, 81, 69, 88, 76, 96,
]

const inventory = [
  {
    name: 'Arabica coffee beans',
    stock: 8,
    minimum: 15,
  },
  {
    name: 'Fresh milk',
    stock: 24,
    minimum: 12,
  },
  {
    name: 'Paper cups',
    stock: 32,
    minimum: 50,
  },
]

/* =========================================================
   WORKFLOW SCENARIOS
   ========================================================= */

const scenarios = [
  {
    id: 'weekly',
    label: 'Weekly review',
    icon: BarChart3,

    request:
      'Summarize this week’s sales and tell me what needs attention.',

    agents: [
      {
        name: 'Sales',
        icon: BarChart3,
        color: 'text-blue-600 dark:text-blue-400',
        background: 'bg-blue-500/10',
      },
      {
        name: 'Finance',
        icon: Wallet,
        color: 'text-violet-600 dark:text-violet-400',
        background: 'bg-violet-500/10',
      },
      {
        name: 'Strategy',
        icon: BrainCircuit,
        color: 'text-orange-600 dark:text-brand-orange',
        background: 'bg-primary/15',
      },
    ],

    title: 'Know what deserves attention.',

    description:
      'Bring sales activity and product margins together into a weekly review.',

    actions: [
      'Identify your best-selling products.',
      'Review products with declining margins.',
      'Prioritize next week’s actions.',
    ],
  },

  {
    id: 'inventory',
    label: 'Stock check',
    icon: Package,

    request:
      'Check which products need restocking before the weekend.',

    agents: [
      {
        name: 'Inventory',
        icon: Package,
        color: 'text-emerald-600 dark:text-emerald-400',
        background: 'bg-emerald-500/10',
      },
      {
        name: 'Sales',
        icon: BarChart3,
        color: 'text-blue-600 dark:text-blue-400',
        background: 'bg-blue-500/10',
      },
      {
        name: 'Finance',
        icon: Wallet,
        color: 'text-violet-600 dark:text-violet-400',
        background: 'bg-violet-500/10',
      },
    ],

    title: 'Restock with confidence.',

    description:
      'Compare current inventory against demand and purchasing capacity before making a decision.',

    actions: [
      'Identify products below minimum stock.',
      'Estimate replenishment quantities.',
      'Review purchase costs before approval.',
    ],
  },

  {
    id: 'handoff',
    label: 'Team handoff',
    icon: Users,

    request:
      'Prepare a handoff for tomorrow and highlight unfinished work.',

    agents: [
      {
        name: 'Operations',
        icon: ClipboardList,
        color: 'text-blue-600 dark:text-blue-400',
        background: 'bg-blue-500/10',
      },
      {
        name: 'Team',
        icon: Users,
        color: 'text-violet-600 dark:text-violet-400',
        background: 'bg-violet-500/10',
      },
      {
        name: 'Strategy',
        icon: BrainCircuit,
        color: 'text-orange-600 dark:text-brand-orange',
        background: 'bg-primary/15',
      },
    ],

    title: 'Keep everyone aligned.',

    description:
      'Organize unfinished work and give the next shift a clear starting point.',

    actions: [
      'Summarize outstanding requests.',
      'Group tasks by responsibility.',
      'Review priorities for the next shift.',
    ],
  },
] as const satisfies readonly WorkflowScenario[]

/* =========================================================
   TASK PREVIEW
   ========================================================= */

function TaskPreview() {
  return (
    <div
      className={cn(
        landingStyles.previewCard,
        'max-w-[500px]',
      )}
    >
      <div className="mb-6 flex items-center gap-3">
        <div
          className="
            grid size-11 shrink-0
            place-items-center rounded-2xl
            bg-primary/15
          "
        >
          <Sparkles className="size-5 text-primary" />
        </div>

        <div>
          <p className="font-heading text-lg font-semibold">
            What should we work on?
          </p>

          <p className="text-sm text-muted-foreground">
            Start with a business task.
          </p>
        </div>
      </div>

      <div className="space-y-3">
        {tasks.map(
          ({ title, description, icon: Icon }) => (
            <div
              key={title}
              className="
                flex items-center gap-3
                rounded-2xl border
                border-border bg-background
                p-3.5
              "
            >
              <div
                className="
                  grid size-10 shrink-0
                  place-items-center rounded-xl
                  bg-brand-amber/15
                "
              >
                <Icon className="size-5" />
              </div>

              <div className="min-w-0 flex-1">
                <p className="text-sm font-medium">
                  {title}
                </p>

                <p className="mt-0.5 text-xs text-muted-foreground">
                  {description}
                </p>
              </div>

              <ArrowUpRight
                className="
                  size-4 shrink-0
                  text-muted-foreground
                "
              />
            </div>
          ),
        )}
      </div>

      <div
        className="
          mt-5 flex items-center
          justify-between gap-3
          rounded-2xl border
          border-border bg-background
          p-3.5
        "
      >
        <span className="text-sm text-muted-foreground">
          Describe your next task…
        </span>

        <span
          className="
            grid size-9 shrink-0
            place-items-center rounded-full
            bg-primary text-primary-foreground
          "
        >
          <ArrowRight className="size-4" />
        </span>
      </div>
    </div>
  )
}

/* =========================================================
   SALES PREVIEW
   ========================================================= */

function AnalyticsPreview() {
  return (
    <div className={landingStyles.previewCard}>
      <div className="flex items-start justify-between">
        <div>
          <p className="text-sm text-muted-foreground">
            Weekly orders
          </p>

          <p
            className="
              mt-2 font-heading text-4xl
              font-semibold tracking-tight
            "
          >
            128
          </p>
        </div>

        <div
          className="
            grid size-11 place-items-center
            rounded-2xl bg-primary/15
          "
        >
          <TrendingUp className="size-5 text-primary" />
        </div>
      </div>

      <div
        data-chart=""
        aria-hidden="true"
        className="
          mt-8 flex h-40
          items-end gap-2
          border-b border-border
          sm:h-48 sm:gap-3
        "
      >
        {chartValues.map((value, index) => (
          <div
            key={index}
            data-bar=""
            style={{
              height: `${value}%`,
            }}
            className="
              min-w-0 flex-1
              rounded-t-md
              bg-linear-to-t
              from-brand-orange
              to-brand-amber
            "
          />
        ))}
      </div>

      <div
        className="
          mt-3 flex justify-between
          text-xs text-muted-foreground
        "
      >
        {[
          'Mon',
          'Tue',
          'Wed',
          'Thu',
          'Fri',
          'Sat',
          'Sun',
        ].map((day) => (
          <span key={day}>{day}</span>
        ))}
      </div>

      <div
        className="
          mt-6 flex items-center gap-2
          rounded-xl bg-success/10
          p-3 text-sm text-success
        "
      >
        <CircleCheck className="size-4 shrink-0" />

        Weekly summary ready for review
      </div>
    </div>
  )
}

/* =========================================================
   INVENTORY PREVIEW
   ========================================================= */

function InventoryPreview() {
  return (
    <div className={landingStyles.previewCard}>
      <div className="flex items-center gap-3">
        <div
          className="
            grid size-12 shrink-0
            place-items-center rounded-2xl
            bg-primary/15
          "
        >
          <Package className="size-6 text-primary" />
        </div>

        <div>
          <p className="font-heading text-lg font-semibold">
            Inventory review
          </p>

          <p className="text-sm text-muted-foreground">
            Coffee shop inventory
          </p>
        </div>
      </div>

      <div className="mt-7 space-y-5">
        {inventory.map(
          ({ name, stock, minimum }) => {
            const needsRestock = stock < minimum

            return (
              <div key={name}>
                <div
                  className="
                    flex flex-wrap items-center
                    justify-between gap-2
                  "
                >
                  <p className="text-sm font-medium">
                    {name}
                  </p>

                  <span
                    className={cn(
                      'text-xs font-medium',
                      needsRestock
                        ? 'text-orange-700 dark:text-brand-amber'
                        : 'text-success',
                    )}
                  >
                    {stock} / {minimum}
                  </span>
                </div>

                <div
                  className="
                    mt-2 h-2
                    overflow-hidden rounded-full
                    bg-border
                  "
                >
                  <div
                    className={cn(
                      'h-full rounded-full',
                      needsRestock
                        ? 'bg-brand-orange'
                        : 'bg-success',
                    )}
                    style={{
                      width: `${Math.min(
                        (stock / minimum) * 100,
                        100,
                      )}%`,
                    }}
                  />
                </div>
              </div>
            )
          },
        )}
      </div>

      <div
        className="
          mt-7 rounded-2xl
          border border-border
          bg-background p-4
        "
      >
        <div className="flex items-center gap-2">
          <Sparkles className="size-4 text-primary" />

          <p className="text-sm font-medium">
            Replenishment suggested
          </p>
        </div>

        <p
          className="
            mt-2 text-sm
            text-muted-foreground
          "
        >
          Two products are below their minimum
          stock levels. Review quantities before
          ordering.
        </p>
      </div>
    </div>
  )
}

/* =========================================================
   PRODUCT FEATURES
   ========================================================= */

const features = [
  {
    title: 'Start with a simple request.',

    description:
      'Ask OXII to review sales, check inventory, or prepare a business summary using everyday language.',

    link: 'Explore the workflow',

    href: '#workflow',

    preview: TaskPreview,

    background:
      'bg-[#FFF0DC] dark:bg-[#302317]',

    surface:
      'bg-[#FFF8EE] dark:bg-[#211D19]',
  },

  {
    title: 'Understand your business.',

    description:
      'Bring sales and operational records together. Identify changes and understand what needs your attention.',

    link: 'Explore business insights',

    href: '#workflow',

    preview: AnalyticsPreview,

    background:
      'bg-[#FFF7CB] dark:bg-[#2B2818]',

    surface:
      'bg-[#FFFCED] dark:bg-[#211F18]',
  },

  {
    title: 'Stay ahead of stock issues.',

    description:
      'Spot low inventory and review replenishment suggestions before deciding when to place an order.',

    link: 'Explore AI control',

    href: '#control',

    preview: InventoryPreview,

    background:
      'bg-[#FFE2BD] dark:bg-[#332419]',

    surface:
      'bg-[#FFF5E8] dark:bg-[#241D18]',
  },
]

/* =========================================================
   INTERACTIVE WORKFLOW
   ========================================================= */

function WorkflowExperience() {
  const [selected, setSelected] = useState(0)

  const rootRef = useRef<HTMLDivElement>(null)

  const scenario = scenarios[selected] ?? scenarios[0]

  useGSAP(
    () => {
      const root = rootRef.current

      if (!root) return

      const reduced = window.matchMedia(
        '(prefers-reduced-motion: reduce)',
      ).matches

      const select = gsap.utils.selector(root)

      if (reduced) {
        gsap.set(select('[data-workflow-line]'), {
          strokeDashoffset: 0,
        })

        return
      }

      const timeline = gsap.timeline({
        defaults: {
          ease: 'power3.out',
        },
      })

      timeline
        .from(
          select('[data-workflow-request]'),
          {
            opacity: 0,
            y: 14,
            duration: 0.5,
          },
          0,
        )
        .fromTo(
          select('[data-workflow-line]'),
          {
            strokeDashoffset: 1,
          },
          {
            strokeDashoffset: 0,
            duration: 0.8,
            stagger: 0.08,
            ease: 'power2.inOut',
          },
          0.25,
        )
        .from(
          select('[data-workflow-agent]'),
          {
            opacity: 0,
            scale: 0.88,
            y: 10,
            duration: 0.55,
            stagger: 0.1,
            ease: 'back.out(1.2)',
          },
          0.45,
        )
        .from(
          select('[data-workflow-insight]'),
          {
            opacity: 0,
            x: 15,
            duration: 0.6,
          },
          0.6,
        )
        .from(
          select('[data-workflow-action]'),
          {
            opacity: 0,
            y: 10,
            duration: 0.45,
            stagger: 0.09,
          },
          0.85,
        )

      return () => {
        timeline.kill()
      }
    },
    {
      scope: rootRef,
      dependencies: [selected],
      revertOnUpdate: true,
    },
  )

  return (
    <div className="mx-auto mt-12 max-w-6xl">
      {/* Scenario selector */}

      <div
        role="group"
        aria-label="Business scenarios"
        className="
          mx-auto flex w-fit
          max-w-full flex-wrap
          items-center justify-center
          gap-1.5 rounded-2xl
          border border-border
          bg-card p-1.5
        "
      >
        {scenarios.map(
          ({ id, label, icon: Icon }, index) => (
            <button
              key={id}
              type="button"
              aria-pressed={selected === index}
              onClick={() => setSelected(index)}
              className={cn(
                `
                  inline-flex h-11
                  items-center justify-center
                  gap-2 rounded-xl px-3
                  text-xs font-medium
                  transition-all duration-300
                  sm:px-5 sm:text-sm
                `,
                selected === index
                  ? `
                    bg-foreground text-background
                    shadow-sm
                  `
                  : `
                    text-muted-foreground
                    hover:bg-muted
                    hover:text-foreground
                  `,
              )}
            >
              <Icon className="size-4" />

              {label}
            </button>
          ),
        )}
      </div>

      {/* Main experience */}

      <div
        ref={rootRef}
        className="
          mt-8 grid min-w-0
          gap-5 lg:grid-cols-2
          lg:gap-6
        "
      >
        {/* Request and agent visualization */}

        <AnimatedBorder
          className="
            min-w-0 overflow-hidden
            bg-[#FFF5E5]
            dark:bg-[#241D17]
          "
          contentClassName="
            flex h-full min-h-[340px]
            flex-col justify-center
            p-5 sm:p-9
          "
        >
          <div
            aria-hidden="true"
            className="
              pointer-events-none
              absolute inset-0
              bg-[radial-gradient(var(--foreground)_1px,transparent_1px)]
              bg-size-[23px_23px]
              opacity-[0.065]
            "
          />

          <div
            data-workflow-request=""
            className="
              relative mx-auto flex
              w-full max-w-[380px]
              items-center gap-3
              rounded-2xl border
              border-border bg-card
              p-4 shadow-sm
            "
          >
            <div
              className="
                grid size-10 shrink-0
                place-items-center rounded-xl
                bg-primary/15
              "
            >
              <Sparkles className="size-5 text-primary" />
            </div>

            <p
              className="
                text-sm leading-6
                font-medium
              "
            >
              {scenario?.request}
            </p>
          </div>

          {/* Animated connections */}

          <svg
            aria-hidden="true"
            viewBox="0 0 600 100"
            preserveAspectRatio="none"
            fill="none"
            className="relative h-20 w-full"
          >
            {[
              'M300 0 C300 40 100 30 100 100',
              'M300 0 L300 100',
              'M300 0 C300 40 500 30 500 100',
            ].map((path, index) => (
              <g key={index}>
                <path
                  d={path}
                  stroke="var(--border)"
                  strokeWidth="1.5"
                  vectorEffect="non-scaling-stroke"
                />

                <path
                  data-workflow-line=""
                  d={path}
                  pathLength="1"
                  stroke="var(--primary)"
                  strokeWidth="1.5"
                  strokeDasharray="1"
                  strokeDashoffset="1"
                  strokeLinecap="round"
                  vectorEffect="non-scaling-stroke"
                />
              </g>
            ))}
          </svg>

          {/* Specialist nodes */}

          <div
            className="
              relative grid
              grid-cols-3 items-stretch
            "
          >
            {scenario.agents.map(
              ({
                name,
                icon: Icon,
                color,
                background,
              }) => (
                <div
                  key={name}
                  className="min-w-0 px-1 sm:px-2"
                >
                  <div
                    data-workflow-agent=""
                    className="
                      flex h-full min-w-0
                      flex-col items-center
                      justify-center gap-3
                      rounded-2xl border
                      border-border bg-card
                      px-1 py-5
                      shadow-sm
                    "
                  >
                    <div
                      className={cn(
                        `
                          grid size-10 shrink-0
                          place-items-center
                          rounded-xl
                        `,
                        background,
                      )}
                    >
                      <Icon
                        className={cn(
                          'size-5',
                          color,
                        )}
                      />
                    </div>

                    <span
                      className="
                        max-w-full truncate
                        text-[11px] font-medium
                        sm:text-sm
                      "
                    >
                      {name}
                    </span>

                    <Check className="size-4 text-success" />
                  </div>
                </div>
              ),
            )}
          </div>
        </AnimatedBorder>

        {/* Recommendation */}

        <div
          data-workflow-insight=""
          className="
            flex min-w-0 flex-col
            justify-center rounded-3xl
            border border-border
            bg-card p-6
            sm:p-10 lg:p-12
          "
        >
          <div
            className="
              mb-6 grid size-12
              place-items-center rounded-2xl
              bg-primary/15
            "
          >
            <BrainCircuit className="size-6 text-primary" />
          </div>

          <h3
            className="
              font-heading text-3xl
              leading-[1.12]
              font-semibold
              tracking-[-0.045em]
              text-balance sm:text-4xl
            "
          >
            {scenario.title}
          </h3>

          <p
            className="
              mt-4 max-w-md
              text-base leading-7
              text-muted-foreground
            "
          >
            {scenario.description}
          </p>

          <div className="mt-7 space-y-4">
            {scenario.actions.map((action) => (
              <div
                key={action}
                data-workflow-action=""
                className="
                  flex items-start gap-3
                "
              >
                <div
                  className="
                    mt-0.5 grid size-5
                    shrink-0 place-items-center
                    rounded-full bg-success/10
                  "
                >
                  <Check className="size-3 text-success" />
                </div>

                <p className="text-sm leading-6">
                  {action}
                </p>
              </div>
            ))}
          </div>

          <Button
            asChild
            variant="link"
            className="
              group mt-7 h-auto
              w-fit justify-start
              gap-2 p-0
              text-sm font-semibold
              text-foreground
              hover:text-primary
              hover:no-underline
            "
          >
            <a href="#control">
              Explore decision control

              <ChevronRight
                className="
                  size-4 transition-transform
                  group-hover:translate-x-1
                "
              />
            </a>
          </Button>
        </div>
      </div>
    </div>
  )
}

/* =========================================================
   PRODUCT STORY
   ========================================================= */

export function ProductStory() {
  return (
    <>
      {/* Product */}

      <section
        id="product"
        aria-labelledby="product-title"
        className={cn(
          landingStyles.container,
          landingStyles.section,
        )}
      >
        <div
          data-reveal=""
          className="
            mx-auto max-w-3xl
            text-center
          "
        >
          <h2
            id="product-title"
            className={landingStyles.sectionHeading}
          >
            Run your business
            <br className="hidden sm:block" />
            {' '}from one workspace.
          </h2>

          <p className={landingStyles.sectionDescription}>
            Connect daily operations with AI that
            understands your business and helps
            you decide what to do next.
          </p>
        </div>

        {/* Feature cards */}

        <div
          id="capabilities"
          className="
            mt-14 scroll-mt-24
            space-y-5
            lg:mt-20 lg:space-y-6
          "
        >
          {features.map(
            (
              {
                title,
                description,
                link,
                href,
                preview: Preview,
                background,
                surface,
              },
              index,
            ) => (
              <article
                key={title}
                data-reveal=""
                className="
                  grid min-w-0
                  items-stretch gap-4
                  lg:grid-cols-12 lg:gap-6
                "
              >
                <div
                  className={cn(
                    `
                      flex min-w-0
                      flex-col justify-between
                      rounded-3xl p-7
                      sm:p-10
                      lg:col-span-4
                      lg:min-h-[440px]
                    `,
                    surface,
                    index % 2 === 1 &&
                      'lg:order-2',
                  )}
                >
                  <div>
                    <h3
                      className={
                        landingStyles.cardHeading
                      }
                    >
                      {title}
                    </h3>

                    <p
                      className={
                        landingStyles.cardDescription
                      }
                    >
                      {description}
                    </p>
                  </div>

                  <a
                    href={href}
                    className="
                      group mt-9 inline-flex
                      w-fit items-center gap-2
                      text-sm font-semibold
                      transition-colors
                      hover:text-primary
                    "
                  >
                    {link}

                    <ArrowRight
                      aria-hidden="true"
                      className="
                        size-4 shrink-0
                        transition-transform
                        group-hover:translate-x-1
                      "
                    />
                  </a>
                </div>

                <AnimatedBorder
                  className={cn(
                    `
                      min-w-0 overflow-hidden
                      lg:col-span-8
                    `,
                    background,
                    index % 2 === 1 &&
                      'lg:order-1',
                  )}
                  contentClassName="
                    flex h-full
                    min-h-[360px]
                    items-center justify-center
                    p-4 sm:p-9 lg:p-12
                  "
                >
                  <div
                    data-parallax="10"
                    className="w-full min-w-0"
                  >
                    <Preview />
                  </div>
                </AnimatedBorder>
              </article>
            ),
          )}
        </div>
      </section>

      {/* Workflow */}

      <section
        id="workflow"
        aria-labelledby="workflow-title"
        className={cn(
          landingStyles.section,
          `
            relative isolate
            overflow-hidden
            border-y border-border/70
            bg-muted/20
            dark:bg-card/25
          `,
        )}
      >
        <div
          aria-hidden="true"
          className="
            pointer-events-none
            absolute top-1/2 left-1/2
            h-[70%] w-[75%]
            -translate-x-1/2
            -translate-y-1/2 rounded-full
            bg-brand-amber/[0.08]
            blur-[140px]
            dark:bg-brand-orange/[0.035]
          "
        />

        <div
          className={cn(
            landingStyles.container,
            'relative',
          )}
        >
          <div
            data-reveal=""
            className="
              mx-auto max-w-3xl
              text-center
            "
          >
            <h2
              id="workflow-title"
              className={landingStyles.sectionHeading}
            >
              One request.
              <br className="hidden sm:block" />

              <span
                className="
                  text-orange-600
                  dark:text-brand-orange
                "
              >
                {' '}A team of AI agents.
              </span>
            </h2>

            <p className={landingStyles.sectionDescription}>
              OXII coordinates specialized AI agents
              to analyze your business and prepare
              recommendations for your review.
            </p>
          </div>

          <div data-reveal="">
            <WorkflowExperience />
          </div>
        </div>
      </section>
    </>
  )
}
