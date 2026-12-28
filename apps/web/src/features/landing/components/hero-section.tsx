'use client'

import {
  useEffect,
  useId,
  useRef,
  useState,
  type FormEvent,
} from 'react'

import Link from 'next/link'

import { gsap } from 'gsap'
import { useGSAP } from '@gsap/react'
import { ScrollTrigger } from 'gsap/dist/ScrollTrigger'

import {
  ArrowDown,
  ArrowRight,
  ArrowUpRight,
  BarChart3,
  BrainCircuit,
  Check,
  ChevronLeft,
  ChevronRight,
  LoaderCircle,
  MessageSquare,
  Network,
  Package,
  RotateCcw,
  Sparkles,
  Target,
  Wallet,
  X,
  type LucideIcon,
} from 'lucide-react'

import type { IconType } from 'react-icons'

import {
  SiFacebook,
  SiGoogledrive,
  SiGooglesheets,
  SiInstagram,
  SiShopee,
  SiTiktok,
  SiWhatsapp,
} from 'react-icons/si'

import { FaFileExcel } from 'react-icons/fa6'

import { Button } from '@/components/ui/button'
import { cn } from '@/lib/utils'

gsap.registerPlugin(useGSAP, ScrollTrigger)

/* =========================================================
   TYPES
   ========================================================= */

interface HeroSectionProps {
  hasSession: boolean
}

type ChatMode =
  | 'ask'
  | 'analyze'
  | 'inventory'
  | 'strategy'

type WorkflowStage =
  | 'idle'
  | 'planning'
  | 'executing'
  | 'synthesizing'
  | 'completed'

type AgentStatus =
  | 'waiting'
  | 'running'
  | 'completed'

interface Agent {
  id: string
  name: string
  shortName: string
  icon: LucideIcon
  color: string
  surface: string
  description: string
}

interface Integration {
  name: string
  icon: IconType
  color: string
  surface: string
  glow: string
}

interface Result {
  title: string
  summary: string
  recommendations: string[]
}

/* =========================================================
   DATA
   ========================================================= */

const integrations: Integration[] = [
  {
    name: 'Google Sheets',
    icon: SiGooglesheets,
    color: 'text-[#15803D] dark:text-[#4ADE80]',
    surface: 'bg-[#DCFCE7] dark:bg-[#123D28]',
    glow: 'rgba(34,197,94,0.28)',
  },
  {
    name: 'Shopee',
    icon: SiShopee,
    color: 'text-[#EE4D2D] dark:text-[#FB923C]',
    surface: 'bg-[#FFEDD5] dark:bg-[#482419]',
    glow: 'rgba(249,115,22,0.28)',
  },
  {
    name: 'Instagram',
    icon: SiInstagram,
    color: 'text-[#DB2777] dark:text-[#F472B6]',
    surface: 'bg-[#FCE7F3] dark:bg-[#431C34]',
    glow: 'rgba(236,72,153,0.28)',
  },
  {
    name: 'WhatsApp',
    icon: SiWhatsapp,
    color: 'text-[#15803D] dark:text-[#4ADE80]',
    surface: 'bg-[#DCFCE7] dark:bg-[#153C28]',
    glow: 'rgba(34,197,94,0.28)',
  },
  {
    name: 'Facebook',
    icon: SiFacebook,
    color: 'text-[#1877F2] dark:text-[#60A5FA]',
    surface: 'bg-[#DBEAFE] dark:bg-[#192D4A]',
    glow: 'rgba(59,130,246,0.28)',
  },
  {
    name: 'Google Drive',
    icon: SiGoogledrive,
    color: 'text-[#2563EB] dark:text-[#93C5FD]',
    surface: 'bg-[#DBEAFE] dark:bg-[#1E2D54]',
    glow: 'rgba(37,99,235,0.28)',
  },
  {
    name: 'TikTok',
    icon: SiTiktok,
    color: 'text-[#111827] dark:text-[#67E8F9]',
    surface: 'bg-[#CFFAFE] dark:bg-[#15363C]',
    glow: 'rgba(34,211,238,0.25)',
  },
  {
    name: 'Excel',
    icon: FaFileExcel,
    color: 'text-[#166534] dark:text-[#86EFAC]',
    surface: 'bg-[#D1FAE5] dark:bg-[#14392D]',
    glow: 'rgba(16,185,129,0.28)',
  },
]

const modes = [
  {
    id: 'ask',
    label: 'Ask',
    icon: MessageSquare,
    prompt: 'What should I focus on today?',
  },
  {
    id: 'analyze',
    label: 'Analyze',
    icon: BarChart3,
    prompt: 'Analyze my weekly sales performance.',
  },
  {
    id: 'inventory',
    label: 'Inventory',
    icon: Package,
    prompt: 'Which products need restocking?',
  },
  {
    id: 'strategy',
    label: 'Strategy',
    icon: Target,
    prompt: 'Plan my next marketing campaign.',
  },
] as const

const agents = [
  {
    id: 'orchestrator',
    name: 'OXII Orchestrator',
    shortName: 'Orchestrator',
    icon: Network,
    color: 'text-orange-600 dark:text-brand-orange',
    surface: 'bg-primary/15',
    description: 'Planning workflow',
  },
  {
    id: 'sales',
    name: 'Sales Agent',
    shortName: 'Sales',
    icon: BarChart3,
    color: 'text-blue-600 dark:text-blue-400',
    surface: 'bg-blue-500/10',
    description: 'Analyzing sales',
  },
  {
    id: 'inventory',
    name: 'Inventory Agent',
    shortName: 'Inventory',
    icon: Package,
    color: 'text-emerald-600 dark:text-emerald-400',
    surface: 'bg-emerald-500/10',
    description: 'Checking stock',
  },
  {
    id: 'finance',
    name: 'Finance Agent',
    shortName: 'Finance',
    icon: Wallet,
    color: 'text-violet-600 dark:text-violet-400',
    surface: 'bg-violet-500/10',
    description: 'Reviewing costs',
  },
  {
    id: 'strategy',
    name: 'Strategy Agent',
    shortName: 'Strategy',
    icon: BrainCircuit,
    color: 'text-amber-700 dark:text-brand-amber',
    surface: 'bg-brand-amber/15',
    description: 'Preparing insights',
  },
] as const satisfies readonly Agent[]

const specialistIndexes = [1, 2, 3] as const
type AgentIndex = 0 | (typeof specialistIndexes)[number] | 4
type AgentStatuses = [AgentStatus, AgentStatus, AgentStatus, AgentStatus, AgentStatus]

const results: Record<ChatMode, Result> = {
  ask: {
    title: 'Your priorities for today',
    summary:
      'Three operational priorities are ready for review.',
    recommendations: [
      'Review outstanding customer orders.',
      'Check products below their stock threshold.',
      'Follow up on unfinished team tasks.',
    ],
  },

  analyze: {
    title: 'Your weekly sales review',
    summary:
      'Weekend demand is stronger in the example sales data.',
    recommendations: [
      'Review the three best-selling products.',
      'Compare revenue with product margins.',
      'Prepare a weekend promotion experiment.',
    ],
  },

  inventory: {
    title: 'Two products need restocking',
    summary:
      'Inventory levels are below the configured minimum.',
    recommendations: [
      'Review coffee beans, currently 8 of 15 units.',
      'Review paper cups, currently 32 of 50 units.',
      'Confirm quantities before placing an order.',
    ],
  },

  strategy: {
    title: 'Your campaign plan is ready',
    summary:
      'Focus on returning customers and available inventory.',
    recommendations: [
      'Create a returning-customer segment.',
      'Select products with healthy margins.',
      'Review the campaign budget before approval.',
    ],
  },
}

const stars = Array.from(
  { length: 90 },
  (_, index) => ({
    id: index,
    x: (index * 37 + 17) % 100,
    y: (index * 53 + 23) % 100,
    size: index % 8 === 0 ? 3 : 1.5,
    opacity: 0.1 + (index % 5) * 0.04,
  }),
)

function detectMode(
  input: string,
  fallback: ChatMode,
): ChatMode {
  const message = input.toLowerCase()

  if (
    /stock|inventory|restock|stok|barang|persediaan/.test(
      message,
    )
  ) {
    return 'inventory'
  }

  if (
    /sales|profit|revenue|penjualan|omzet/.test(
      message,
    )
  ) {
    return 'analyze'
  }

  if (
    /campaign|marketing|strategy|promosi|strategi/.test(
      message,
    )
  ) {
    return 'strategy'
  }

  return fallback
}

/* =========================================================
   HERO BACKGROUND
   ========================================================= */

function HeroBackground() {
  return (
    <div
      aria-hidden="true"
      className="
        pointer-events-none
        absolute inset-0
        overflow-hidden
      "
    >
      <div
        className="
          absolute inset-0
          bg-[linear-gradient(to_right,var(--border)_1px,transparent_1px),linear-gradient(to_bottom,var(--border)_1px,transparent_1px)]
          bg-size-[72px_72px]
          bg-center opacity-30
          mask-[radial-gradient(ellipse_at_center,transparent_12%,black_65%,transparent_100%)]
          sm:bg-size-[96px_96px]
        "
      />

      <div
        className="
          absolute top-1/2 left-1/2
          h-[68%] w-[78%]
          -translate-x-1/2
          -translate-y-1/2
          rounded-full
          bg-brand-lemon/30
          blur-[145px]
          dark:bg-brand-orange/[0.045]
        "
      />

      <div
        className="
          absolute top-[12%] left-[8%]
          size-[28vw] rounded-full
          bg-brand-peach/20
          blur-[140px]
          dark:bg-brand-amber/[0.035]
        "
      />

      <div
        className="
          absolute right-[8%] bottom-[8%]
          size-[28vw] rounded-full
          bg-brand-orange/[0.06]
          blur-[140px]
          dark:bg-brand-orange/[0.035]
        "
      />

      {stars.map((star) => (
        <span
          key={star.id}
          className="absolute rounded-full bg-foreground"
          style={{
            left: `${star.x}%`,
            top: `${star.y}%`,
            width: star.size,
            height: star.size,
            opacity: star.opacity,
          }}
        />
      ))}

      <div
        className="
          absolute inset-x-0 bottom-0
          h-20 bg-linear-to-t
          from-background to-transparent
        "
      />
    </div>
  )
}

/* =========================================================
   TRUE ELLIPTICAL ORBIT
   ========================================================= */

function IntegrationOrbit({
  active,
}: {
  active: boolean
}) {
  const rootRef = useRef<HTMLDivElement>(null)

  const id = useId().replace(
    /[^a-zA-Z0-9_-]/g,
    '',
  )

  useGSAP(
    () => {
      const root = rootRef.current

      if (!root) return

      const hero = root.closest<HTMLElement>(
        '[data-oxii-hero]',
      )

      const svg =
        root.querySelector<SVGSVGElement>(
          '[data-orbit-svg]',
        )

      if (!hero || !svg) return

      const elements = Array.from(
        root.querySelectorAll<HTMLElement>(
          '[data-orbit-icon]',
        ),
      )

      const icons = elements.map(
        (element, index) => ({
          element,
          index,
          x: gsap.quickSetter(element, 'x', 'px'),
          y: gsap.quickSetter(element, 'y', 'px'),
          opacity: gsap.quickSetter(
            element,
            'opacity',
          ),
        }),
      )

      const createOrbit = (index: 0 | 1) => ({
        index,
        cx: 0,
        cy: 0,
        rx: 0,
        ry: 0,
        duration: index === 0 ? 95 : 76,
        direction: index === 0 ? 1 : -1,
        offset: index === 0 ? -0.32 : 0.45,

        group:
          root.querySelector<SVGGElement>(
            `[data-orbit-group="${index}"]`,
          ),

        ellipses: Array.from(
          root.querySelectorAll<SVGEllipseElement>(
            `[data-ellipse="${index}"]`,
          ),
        ),

        trail:
          root.querySelector<SVGEllipseElement>(
            `[data-trail="${index}"]`,
          ),
      })
      const orbits = [createOrbit(0), createOrbit(1)] as const

      let protectedAreas: {
        left: number
        right: number
        top: number
        bottom: number
      }[] = []

      let elapsed = 0
      let size = 60
      let visible = true
      let double = false

      const motion = window.matchMedia(
        '(prefers-reduced-motion: reduce)',
      )

      const draw = () => {
        icons.forEach((icon) => {
          const orbit = orbits[double && icon.index % 2 === 1 ? 1 : 0]

          const position = double
            ? Math.floor(icon.index / 2)
            : icon.index

          const count = double ? 4 : icons.length

          const theta =
            (position / count) * Math.PI * 2 +
            orbit.offset +
            (elapsed / orbit.duration) *
              Math.PI *
              2 *
              orbit.direction

          const x =
            orbit.cx + orbit.rx * Math.cos(theta)

          const y =
            orbit.cy + orbit.ry * Math.sin(theta)

          let opacity = 1

          for (const area of protectedAreas) {
            const dx = Math.max(
              area.left - x,
              0,
              x - area.right,
            )

            const dy = Math.max(
              area.top - y,
              0,
              y - area.bottom,
            )

            const distance = Math.max(dx, dy)

            const value = Math.min(
              1,
              Math.max(
                0,
                (distance - size / 2) / 24,
              ),
            )

            opacity = Math.min(
              opacity,
              value * value * (3 - 2 * value),
            )
          }

          icon.x(x)
          icon.y(y)
          icon.opacity(opacity)
        })

        orbits.forEach((orbit) => {
          if (!orbit.trail) return

          orbit.trail.style.strokeDashoffset =
            String(
              -(elapsed / orbit.duration) *
                1000 *
                orbit.direction,
            )
        })
      }

      const measure = () => {
        const width = root.clientWidth
        const height = root.clientHeight

        if (!width || !height) return

        svg.setAttribute(
          'viewBox',
          `0 0 ${width} ${height}`,
        )

        size = Math.max(
          28,
          Math.min(
            76,
            width * 0.052,
            height * 0.095,
          ),
        )

        const rx = Math.max(
          1,
          width / 2 - size * 0.85,
        )

        const ry = Math.max(
          1,
          height / 2 - size * 0.85,
        )

        const radius = Math.min(rx, ry)

        const gap = size * 1.55

        double =
          width >= 1024 &&
          radius > gap * 2.35

        orbits.forEach((orbit) => {
          const scale =
            orbit.index === 0
              ? 1
              : Math.max(0.4, 1 - gap / radius)

          orbit.cx = width / 2
          orbit.cy = height / 2
          orbit.rx = rx * scale
          orbit.ry = ry * scale

          if (orbit.group) {
            orbit.group.style.display =
              orbit.index === 1 && !double
                ? 'none'
                : ''
          }

          orbit.ellipses.forEach((ellipse) => {
            ellipse.setAttribute(
              'cx',
              String(orbit.cx),
            )

            ellipse.setAttribute(
              'cy',
              String(orbit.cy),
            )

            ellipse.setAttribute(
              'rx',
              String(orbit.rx),
            )

            ellipse.setAttribute(
              'ry',
              String(orbit.ry),
            )
          })
        })

        icons.forEach(({ element }) => {
          element.style.width = `${size}px`
          element.style.height = `${size}px`
        })

        const rect = root.getBoundingClientRect()

        protectedAreas = Array.from(
          hero.querySelectorAll<HTMLElement>(
            '[data-orbit-protected]',
          ),
        )
          .filter(
            (element) =>
              element.getClientRects().length > 0,
          )
          .map((element) => {
            const box =
              element.getBoundingClientRect()

            return {
              left: box.left - rect.left - 18,
              right: box.right - rect.left + 18,
              top: box.top - rect.top - 18,
              bottom: box.bottom - rect.top + 18,
            }
          })

        draw()
      }

      gsap.set(elements, {
        xPercent: -50,
        yPercent: -50,
        force3D: true,
      })

      measure()

      gsap.set(root, {
        opacity: 1,
      })

      const tick = (
        _time: number,
        deltaTime: number,
      ) => {
        if (
          !visible ||
          motion.matches ||
          document.hidden
        ) {
          return
        }

        elapsed += Math.min(
          deltaTime,
          50,
        ) / 1000

        draw()
      }

      gsap.ticker.add(tick)

      const trigger = ScrollTrigger.create({
        trigger: hero,
        start: 'top bottom',
        end: 'bottom top',

        onToggle: ({ isActive }) => {
          visible = isActive
        },
      })

      visible = trigger.isActive

      let frame = 0
      let disposed = false

      const refresh = () => {
        cancelAnimationFrame(frame)

        frame = requestAnimationFrame(() => {
          if (!disposed) measure()
        })
      }

      const observer = new ResizeObserver(refresh)

      observer.observe(root)

      const center = hero.querySelector<HTMLElement>(
        '[data-hero-center]',
      )

      const mutations = new MutationObserver(refresh)

      if (center) {
        observer.observe(center)

        mutations.observe(center, {
          childList: true,
          subtree: true,
        })
      }

      void document.fonts.ready.then(refresh)

      ScrollTrigger.addEventListener(
        'refresh',
        refresh,
      )

      return () => {
        disposed = true

        cancelAnimationFrame(frame)

        observer.disconnect()
        mutations.disconnect()

        gsap.ticker.remove(tick)

        ScrollTrigger.removeEventListener(
          'refresh',
          refresh,
        )
      }
    },
    {
      scope: rootRef,
    },
  )

  return (
    <div
      aria-hidden="true"
      className={cn(
        `
          pointer-events-none
          absolute inset-0
          transition-opacity duration-700
        `,
        active ? 'opacity-15' : 'opacity-100',
      )}
    >
      <div
        ref={rootRef}
        className="
          absolute inset-0
          overflow-hidden opacity-0
        "
      >
        <svg
          data-orbit-svg=""
          width="100%"
          height="100%"
          fill="none"
          preserveAspectRatio="none"
          className="
            absolute inset-0 size-full
            mask-[radial-gradient(ellipse_at_center,transparent_28%,black_72%)]
          "
        >
          <defs>
            <linearGradient
              id={`${id}-orbit`}
              x1="0%"
              y1="0%"
              x2="100%"
              y2="100%"
            >
              <stop
                offset="0%"
                stopColor="#FF8A00"
                stopOpacity="0.2"
              />

              <stop
                offset="35%"
                stopColor="#F59E0B"
                stopOpacity="0.9"
              />

              <stop
                offset="70%"
                stopColor="#8B5CF6"
                stopOpacity="0.75"
              />

              <stop
                offset="100%"
                stopColor="#3B82F6"
                stopOpacity="0.2"
              />
            </linearGradient>
          </defs>

          {[0, 1].map((index) => (
            <g
              key={index}
              data-orbit-group={index}
            >
              <ellipse
                data-ellipse={index}
                stroke="currentColor"
                strokeWidth="1"
                className="
                  text-foreground/[0.075]
                  dark:text-foreground/[0.1]
                "
                vectorEffect="non-scaling-stroke"
              />

              <ellipse
                data-ellipse={index}
                data-trail={index}
                pathLength="1000"
                stroke={`url(#${id}-orbit)`}
                strokeWidth="1.5"
                strokeDasharray="70 180"
                strokeLinecap="round"
                vectorEffect="non-scaling-stroke"
              />
            </g>
          ))}
        </svg>

        {integrations.map(
          ({
            name,
            icon: Icon,
            color,
            surface,
            glow,
          }) => (
            <div
              key={name}
              data-orbit-icon=""
              className="
                absolute top-0 left-0
                will-change-transform
              "
            >
              <div
                className={cn(
                  `
                    grid size-full
                    place-items-center
                    rounded-[25%]
                    border border-foreground/[0.08]
                    dark:border-white/[0.12]
                  `,
                  surface,
                )}
                style={{
                  boxShadow: `
                    0 8px 28px ${glow},
                    inset 0 1px 0 rgba(255,255,255,0.18)
                  `,
                }}
              >
                <Icon
                  className={cn(
                    'size-[54%]',
                    color,
                  )}
                />
              </div>
            </div>
          ),
        )}
      </div>
    </div>
  )
}

/* =========================================================
   AGENT NODE
   ========================================================= */

function AgentNode({
  agent,
  status,
  primary = false,
}: {
  agent: Agent
  status: AgentStatus
  primary?: boolean
}) {
  const Icon = agent.icon

  const running = status === 'running'
  const completed = status === 'completed'

  return (
    <div
      data-agent={agent.id}
      className={cn(
        `
          relative flex min-h-0 min-w-0
          items-center justify-center
          gap-2 rounded-2xl border
          bg-card/95 px-2
          transition-[border-color,box-shadow,background-color]
          duration-500
          [@media(max-height:600px)]:rounded-xl
        `,
        primary
          ? `
            mx-auto h-full
            max-h-[68px] w-fit
            max-w-full px-4
            sm:min-w-[220px]
          `
          : `
            h-full max-h-[76px]
            w-full flex-col
            gap-1 sm:flex-row sm:gap-3
            [@media(max-height:600px)]:flex-row
          `,
        running &&
          `
            border-primary/70
            shadow-[0_0_28px_rgba(255,138,0,0.13)]
          `,
        completed && 'border-success/35',
        status === 'waiting' && 'border-border',
      )}
    >
      <div
        data-agent-glow=""
        aria-hidden="true"
        className="
          pointer-events-none
          absolute inset-0
          rounded-[inherit]
          border border-primary/50
          opacity-0
        "
      />

      <div
        data-agent-icon=""
        className={cn(
          `
            relative grid
            size-8 shrink-0
            place-items-center
            rounded-xl sm:size-9
            [@media(max-height:600px)]:size-5
            [@media(max-height:600px)]:rounded-md
          `,
          agent.surface,
        )}
      >
        <Icon
          className={cn(
            `
              size-4 sm:size-5
              [@media(max-height:600px)]:size-3.5
            `,
            agent.color,
          )}
        />
      </div>

      <div
        className={cn(
          'min-w-0',
          primary
            ? 'text-left'
            : 'text-center sm:text-left',
        )}
      >
        <p
          className="
            truncate font-heading
            text-[11px] font-semibold
            tracking-tight sm:text-sm
            [@media(max-height:600px)]:text-[11px]
          "
        >
          <span className="hidden sm:inline">
            {agent.name}
          </span>

          <span className="sm:hidden">
            {agent.shortName}
          </span>
        </p>

        <p
          className={cn(
            `
              hidden truncate text-[11px]
              sm:block
              [@media(max-height:600px)]:hidden
            `,
            completed
              ? 'text-success'
              : 'text-muted-foreground',
          )}
        >
          {completed
            ? 'Completed'
            : running
              ? agent.description
              : 'Waiting'}
        </p>
      </div>

      <div
        className="
          hidden shrink-0
          sm:block
          [@media(max-height:600px)]:hidden
        "
      >
        {running && (
          <LoaderCircle
            className="
              size-3.5 animate-spin
              text-primary
              motion-reduce:animate-none
            "
          />
        )}

        {completed && (
          <div
            className="
              grid size-4
              place-items-center
              rounded-full bg-success/15
            "
          >
            <Check className="size-3 text-success" />
          </div>
        )}

        {status === 'waiting' && (
          <span
            className="
              block size-1.5
              rounded-full
              bg-muted-foreground/30
            "
          />
        )}
      </div>
    </div>
  )
}

/* =========================================================
   SVG CONNECTIONS
   ========================================================= */

function AgentConnections({
  direction,
}: {
  direction: 'out' | 'in'
}) {
  const paths =
    direction === 'out'
      ? [
          'M300 0 C300 36 100 24 100 100',
          'M300 0 L300 100',
          'M300 0 C300 36 500 24 500 100',
        ]
      : [
          'M100 0 C100 76 300 64 300 100',
          'M300 0 L300 100',
          'M500 0 C500 76 300 64 300 100',
        ]

  return (
    <svg
      aria-hidden="true"
      viewBox="0 0 600 100"
      preserveAspectRatio="none"
      fill="none"
      className="
        block size-full
        min-h-0 overflow-visible
      "
    >
      {paths.map((path, index) => (
        <g key={index}>
          <path
            d={path}
            stroke="var(--border)"
            strokeWidth="1.5"
            vectorEffect="non-scaling-stroke"
          />

          <path
            data-wire={direction}
            d={path}
            pathLength="1"
            stroke="var(--primary)"
            strokeWidth="1.6"
            strokeLinecap="round"
            strokeDasharray="1"
            strokeDashoffset="1"
            vectorEffect="non-scaling-stroke"
          />

          <path
            data-signal={direction}
            d={path}
            pathLength="1"
            stroke="var(--brand-amber)"
            strokeWidth="3.5"
            strokeLinecap="round"
            strokeDasharray="0.09 0.91"
            strokeDashoffset="1"
            opacity="0"
            vectorEffect="non-scaling-stroke"
          />
        </g>
      ))}
    </svg>
  )
}

/* =========================================================
   ORCHESTRATION TIMELINE
   ========================================================= */

interface AgentGraphProps {
  onStageChange: (stage: WorkflowStage) => void
}

function AgentGraph({
  onStageChange,
}: AgentGraphProps) {
  const rootRef = useRef<HTMLDivElement>(null)

  const [statuses, setStatuses] = useState<
    AgentStatuses
  >([
    'running',
    'waiting',
    'waiting',
    'waiting',
    'waiting',
  ])

  useGSAP(
    () => {
      const root = rootRef.current

      if (!root) return

      const select = gsap.utils.selector(root)

      const nodes = Array.from(
        root.querySelectorAll<HTMLElement>(
          '[data-agent]',
        ),
      )

      const reduced = window.matchMedia(
        '(prefers-reduced-motion: reduce)',
      ).matches

      const updateNode = (
        index: AgentIndex,
        status: AgentStatus,
      ) => {
        setStatuses((previous) => {
          const next: AgentStatuses = [...previous]

          next[index] = status

          return next
        })
      }

      const timeline = gsap.timeline({
        defaults: {
          ease: 'power3.out',
        },
      })

      if (reduced) {
        gsap.set(
          select('[data-wire]'),
          {
            strokeDashoffset: 0,
          },
        )

        timeline
          .call(
            () => {
              onStageChange('executing')

              setStatuses([
                'completed',
                'running',
                'running',
                'running',
                'waiting',
              ])
            },
            [],
            0.2,
          )
          .call(
            () => {
              onStageChange('synthesizing')

              setStatuses([
                'completed',
                'completed',
                'completed',
                'completed',
                'running',
              ])
            },
            [],
            0.5,
          )
          .call(
            () => onStageChange('completed'),
            [],
            0.8,
          )

        return () => {
          timeline.kill()
        }
      }

      const pulse = (
        index: number,
        position: number,
      ) => {
        const node = nodes[index]

        if (!node) return

        const icon = node.querySelector(
          '[data-agent-icon]',
        )

        const glow = node.querySelector(
          '[data-agent-glow]',
        )

        if (icon) {
          timeline.fromTo(
            icon,
            {
              scale: 0.85,
            },
            {
              scale: 1,
              duration: 0.55,
              ease: 'back.out(1.7)',
            },
            position,
          )
        }

        if (glow) {
          timeline.fromTo(
            glow,
            {
              opacity: 0.7,
              scale: 1,
            },
            {
              opacity: 0,
              scale: 1.06,
              duration: 0.75,
              repeat: 1,
              ease: 'sine.out',
            },
            position,
          )
        }
      }

      /* Initial graph appearance */

      timeline.fromTo(
        nodes,
        {
          opacity: 0,
          y: 10,
          scale: 0.92,
        },
        {
          opacity: 1,
          y: 0,
          scale: 1,
          duration: 0.55,
          stagger: 0.07,
          ease: 'power3.out',
        },
        0,
      )

      pulse(0, 0.15)

      /* Outgoing branches */

      timeline.to(
        select('[data-wire="out"]'),
        {
          strokeDashoffset: 0,
          duration: 0.65,
          stagger: 0.09,
          ease: 'power2.inOut',
        },
        0.65,
      )

      timeline.fromTo(
        select('[data-signal="out"]'),
        {
          strokeDashoffset: 1,
          opacity: 1,
        },
        {
          strokeDashoffset: 0,
          duration: 0.78,
          stagger: 0.09,
          repeat: 1,
          ease: 'none',
        },
        0.7,
      )

      timeline.call(
        () => {
          onStageChange('executing')

          updateNode(0, 'completed')
        },
        [],
        1.1,
      )

      /* Parallel specialists */

      specialistIndexes.forEach((index, order) => {
        const start = 1.15 + order * 0.12

        timeline.call(
          () => updateNode(index, 'running'),
          [],
          start,
        )

        pulse(index, start)

        timeline.call(
          () => updateNode(index, 'completed'),
          [],
          2.6 + order * 0.18,
        )
      })

      timeline.to(
        select('[data-signal="out"]'),
        {
          opacity: 0,
          duration: 0.25,
        },
        2.45,
      )

      /* Incoming branches */

      timeline.to(
        select('[data-wire="in"]'),
        {
          strokeDashoffset: 0,
          duration: 0.65,
          stagger: 0.08,
          ease: 'power2.inOut',
        },
        2.75,
      )

      timeline.fromTo(
        select('[data-signal="in"]'),
        {
          opacity: 1,
          strokeDashoffset: 1,
        },
        {
          strokeDashoffset: 0,
          duration: 0.75,
          stagger: 0.08,
          ease: 'none',
        },
        2.9,
      )

      /* Strategy synthesis */

      timeline.call(
        () => {
          onStageChange('synthesizing')

          updateNode(4, 'running')
        },
        [],
        3.4,
      )

      pulse(4, 3.4)

      timeline.to(
        select('[data-signal="in"]'),
        {
          opacity: 0,
          duration: 0.25,
        },
        3.85,
      )

      timeline.call(
        () => updateNode(4, 'completed'),
        [],
        4.5,
      )

      timeline.to(
        select('[data-wire]'),
        {
          stroke: 'var(--success)',
          duration: 0.35,
        },
        4.5,
      )

      /* Smooth graph exit */

      timeline.to(
        root,
        {
          opacity: 0,
          scale: 0.975,
          y: -8,
          duration: 0.4,
          ease: 'power2.inOut',
        },
        4.95,
      )

      timeline.call(
        () => onStageChange('completed'),
        [],
        5.35,
      )

      return () => {
        timeline.kill()
      }
    },
    {
      scope: rootRef,
    },
  )

  return (
    <div
      ref={rootRef}
      className="
        mx-auto grid h-full
        w-full max-w-[680px]
        min-h-0
        grid-rows-[1fr_0.6fr_1fr_0.6fr_1fr]
        items-center
      "
    >
      <div className="flex h-full min-h-0 items-end">
        <AgentNode
          agent={agents[0]}
          status={statuses[0]}
          primary
        />
      </div>

      <AgentConnections direction="out" />

      <div
        className="
          grid h-full min-h-0
          grid-cols-3 items-center
        "
      >
        {specialistIndexes.map((index) => (
          <div
            key={agents[index].id}
            className="
              flex h-full min-w-0
              items-center px-1
              sm:px-2
            "
          >
            <AgentNode
              agent={agents[index]}
              status={statuses[index]}
            />
          </div>
        ))}
      </div>

      <AgentConnections direction="in" />

      <div className="flex h-full min-h-0 items-start">
        <AgentNode
          agent={agents[4]}
          status={statuses[4]}
          primary
        />
      </div>
    </div>
  )
}

/* =========================================================
   RESULT PANEL
   ========================================================= */

function ResultPanel({
  result,
}: {
  result: Result
}) {
  const rootRef = useRef<HTMLDivElement>(null)

  const [index, setIndex] = useState(0)

  useGSAP(
    () => {
      const root = rootRef.current

      if (!root) return

      if (
        window.matchMedia(
          '(prefers-reduced-motion: reduce)',
        ).matches
      ) {
        return
      }

      const timeline = gsap.timeline()

      timeline
        .from(root, {
          y: 14,
          scale: 0.985,
          opacity: 0,
          duration: 0.55,
          ease: 'power3.out',
        })
        .from(
          root.querySelectorAll('[data-result-item]'),
          {
            y: 8,
            opacity: 0,
            stagger: 0.075,
            duration: 0.4,
            ease: 'power3.out',
          },
          0.12,
        )
    },
    {
      scope: rootRef,
    },
  )

  return (
    <div
      ref={rootRef}
      className="
        mx-auto flex h-full
        w-full max-w-[640px]
        min-h-0 items-center
        justify-center
      "
    >
      <div
        className="
          w-full rounded-3xl
          border border-border
          bg-card/95 p-5
          text-left shadow-lg
          backdrop-blur-xl
          sm:p-7
          [@media(max-height:600px)]:rounded-2xl
          [@media(max-height:600px)]:p-3
        "
      >
        <div className="flex items-center gap-3">
          <div
            className="
              grid size-10 shrink-0
              place-items-center
              rounded-xl bg-primary/15
              [@media(max-height:600px)]:size-7
            "
          >
            <Sparkles className="size-5 text-primary" />
          </div>

          <div className="min-w-0 flex-1">
            <h2
              className="
                font-heading text-lg
                leading-tight font-semibold
                tracking-tight sm:text-2xl
                [@media(max-height:600px)]:text-base
              "
            >
              {result.title}
            </h2>
          </div>

          <span
            className="
              shrink-0 rounded-full
              bg-success/10 px-2.5 py-1
              text-[10px] font-medium
              text-success
            "
          >
            Example
          </span>
        </div>

        <p
          className="
            mt-3 text-sm leading-6
            text-muted-foreground
            [@media(max-height:600px)]:hidden
          "
        >
          {result.summary}
        </p>

        {/* Normal viewport */}

        <div
          className="
            mt-5 space-y-3
            [@media(max-height:600px)]:hidden
          "
        >
          {result.recommendations.map(
            (recommendation) => (
              <div
                key={recommendation}
                data-result-item=""
                className="
                  flex items-start gap-3
                  rounded-xl border
                  border-border/80
                  bg-background/70
                  px-3 py-3
                "
              >
                <div
                  className="
                    grid size-5 shrink-0
                    place-items-center
                    rounded-full bg-success/10
                  "
                >
                  <Check className="size-3 text-success" />
                </div>

                <p className="text-sm leading-5">
                  {recommendation}
                </p>
              </div>
            ),
          )}
        </div>

        {/* Compact viewport */}

        <div
          className="
            mt-3 hidden
            items-center gap-2
            [@media(max-height:600px)]:flex
          "
        >
          <Button
            type="button"
            variant="outline"
            size="icon"
            aria-label="Previous recommendation"
            className="size-8 shrink-0"
            onClick={() =>
              setIndex(
                (previous) =>
                  (
                    previous -
                    1 +
                    result.recommendations.length
                  ) % result.recommendations.length,
              )
            }
          >
            <ChevronLeft className="size-4" />
          </Button>

          <p
            key={index}
            className="
              flex-1 animate-in
              fade-in text-xs
              leading-5 duration-300
            "
          >
            {result.recommendations[index]}
          </p>

          <Button
            type="button"
            variant="outline"
            size="icon"
            aria-label="Next recommendation"
            className="size-8 shrink-0"
            onClick={() =>
              setIndex(
                (previous) =>
                  (previous + 1) %
                  result.recommendations.length,
              )
            }
          >
            <ChevronRight className="size-4" />
          </Button>
        </div>
      </div>
    </div>
  )
}

/* =========================================================
   CHAT COMPOSER
   ========================================================= */

interface ComposerProps {
  mode: ChatMode
  running: boolean
  active: boolean
  onModeChange: (mode: ChatMode) => void
  onSubmit: (message: string) => void
}

function ChatComposer({
  mode,
  running,
  active,
  onModeChange,
  onSubmit,
}: ComposerProps) {
  const inputRef = useRef<HTMLInputElement>(null)

  const [message, setMessage] = useState('')
  const [focused, setFocused] = useState(false)

  const [placeholderIndex, setPlaceholderIndex] =
    useState(0)

  useEffect(() => {
    if (
      focused ||
      message ||
      active ||
      mode !== 'ask' ||
      window.matchMedia(
        '(prefers-reduced-motion: reduce)',
      ).matches
    ) {
      return
    }

    const interval = window.setInterval(() => {
      setPlaceholderIndex(
        (previous) =>
          (previous + 1) % modes.length,
      )
    }, 3500)

    return () => window.clearInterval(interval)
  }, [focused, message, active, mode])

  const selectedMode =
    modes.find((item) => item.id === mode) ??
    modes[0]

  const placeholder = active
    ? 'Ask a follow-up question…'
    : mode === 'ask'
      ? (modes[placeholderIndex] ?? modes[0]).prompt
      : selectedMode.prompt

  const submit = (
    event: FormEvent<HTMLFormElement>,
  ) => {
    event.preventDefault()

    if (running) return

    const input = message.trim()

    if (!input && active) return

    inputRef.current?.blur()

    onSubmit(input || placeholder)

    setMessage('')
  }

  return (
    <div
      className="
        relative mx-auto
        w-full max-w-[640px]
      "
    >
      <div
        aria-hidden="true"
        className={cn(
          `
            pointer-events-none
            absolute -inset-2 rounded-3xl
            bg-linear-to-r
            from-brand-orange/20
            via-brand-amber/20
            to-brand-peach/20
            blur-2xl
            transition-opacity duration-500
          `,
          focused || running
            ? 'opacity-100'
            : 'opacity-20',
        )}
      />

      <div
        className={cn(
          `
            relative rounded-[22px]
            p-px transition-all duration-500
          `,
          focused || running
            ? `
              bg-linear-to-r
              from-brand-orange
              via-brand-amber
              to-brand-peach
            `
            : 'bg-border',
        )}
      >
        <form
          onSubmit={submit}
          className="
            overflow-hidden rounded-[21px]
            bg-card shadow-[0_16px_60px_rgba(0,0,0,0.06)]
            dark:shadow-[0_16px_60px_rgba(0,0,0,0.25)]
            [@media(max-height:600px)]:flex
            [@media(max-height:600px)]:items-center
          "
        >
          <div
            className="
              flex h-[54px]
              min-w-0 flex-1
              items-center gap-3
              px-4
              [@media(max-height:600px)]:h-[46px]
            "
          >
            <Sparkles
              className={cn(
                'size-5 shrink-0 transition-colors',
                focused || running
                  ? 'text-primary'
                  : 'text-muted-foreground',
              )}
            />

            <div className="relative min-w-0 flex-1">
              <input
                ref={inputRef}
                type="text"
                value={message}
                disabled={running}
                onChange={(event) =>
                  setMessage(event.target.value)
                }
                onFocus={() => setFocused(true)}
                onBlur={() => setFocused(false)}
                aria-label="Ask OXII"
                autoComplete="off"
                maxLength={500}
                className="
                  relative z-10 h-10
                  w-full bg-transparent
                  text-base outline-none
                  disabled:cursor-wait
                "
              />

              {!message && (
                <span
                  key={
                    running
                      ? 'running'
                      : placeholder
                  }
                  aria-hidden="true"
                  className="
                    pointer-events-none
                    absolute inset-0
                    flex items-center
                    animate-in fade-in
                    slide-in-from-bottom-1
                    text-sm text-muted-foreground
                    duration-300 sm:text-base
                  "
                >
                  <span className="truncate">
                    {running
                      ? 'Agents are working…'
                      : placeholder}
                  </span>
                </span>
              )}
            </div>

            {message && !running && (
              <button
                type="button"
                aria-label="Clear message"
                onClick={() => {
                  setMessage('')
                  inputRef.current?.focus()
                }}
                className="
                  grid size-7 shrink-0
                  place-items-center rounded-full
                  text-muted-foreground
                  hover:bg-muted
                "
              >
                <X className="size-4" />
              </button>
            )}
          </div>

          <div
            className="
              flex h-[52px]
              items-center justify-between
              gap-2 border-t border-border
              px-2.5
              [@media(max-height:600px)]:h-[46px]
              [@media(max-height:600px)]:border-0
            "
          >
            <div
              role="group"
              aria-label="AI modes"
              className="
                flex min-w-0
                items-center gap-1
                [@media(max-height:600px)]:hidden
              "
            >
              {modes.map(
                ({ id, label, icon: Icon, prompt }) => (
                  <button
                    key={id}
                    type="button"
                    disabled={running}
                    aria-label={label}
                    aria-pressed={mode === id}
                    title={label}
                    onClick={() => {
                      onModeChange(id)

                      setMessage(prompt)

                      requestAnimationFrame(() => {
                        inputRef.current?.focus()
                        inputRef.current?.select()
                      })
                    }}
                    className={cn(
                      `
                        inline-flex h-9
                        min-w-0 items-center
                        justify-center gap-1.5
                        rounded-[10px] px-2
                        text-xs font-medium
                        transition-all duration-300
                        disabled:opacity-50
                        sm:px-3 sm:text-sm
                      `,
                      mode === id
                        ? `
                          bg-foreground/[0.075]
                          text-foreground
                          dark:bg-white/[0.09]
                        `
                        : `
                          text-muted-foreground
                          hover:bg-foreground/[0.04]
                          hover:text-foreground
                        `,
                    )}
                  >
                    <Icon
                      className={cn(
                        'size-4 shrink-0',
                        mode === id && 'text-primary',
                      )}
                    />

                    <span
                      className={cn(
                        mode === id
                          ? 'hidden min-[380px]:inline'
                          : 'hidden sm:inline',
                      )}
                    >
                      {label}
                    </span>
                  </button>
                ),
              )}
            </div>

            <Button
              type="submit"
              disabled={running}
              aria-label="Send message"
              className="
                group/send h-9 w-12
                shrink-0 rounded-xl
                bg-primary p-0
                text-primary-foreground
                shadow-none
                transition-all duration-300
                hover:bg-primary-hover
                hover:shadow-[0_6px_20px_rgba(255,138,0,0.25)]
                sm:w-15
              "
            >
              {running ? (
                <LoaderCircle className="size-4 animate-spin" />
              ) : (
                <ArrowRight
                  className="
                    size-5 transition-transform
                    group-hover/send:translate-x-1
                  "
                />
              )}
            </Button>
          </div>
        </form>
      </div>
    </div>
  )
}

/* =========================================================
   MAIN HERO
   ========================================================= */

export function HeroSection({
  hasSession,
}: HeroSectionProps) {
  const heroRef = useRef<HTMLElement>(null)

  const [mode, setMode] =
    useState<ChatMode>('ask')

  const [stage, setStage] =
    useState<WorkflowStage>('idle')

  const [question, setQuestion] =
    useState('')

  const [runId, setRunId] = useState(0)

  const active = stage !== 'idle'

  const running =
    stage === 'planning' ||
    stage === 'executing' ||
    stage === 'synthesizing'

  const result = results[mode]

  const handleSubmit = (prompt: string) => {
    const input = prompt.trim()

    if (!input || running) return

    setMode(detectMode(input, mode))

    setQuestion(input)

    setStage('planning')

    setRunId((previous) => previous + 1)
  }

  const reset = () => {
    setStage('idle')
    setMode('ask')
    setQuestion('')
    setRunId(0)
  }

  const statusText = {
    idle: '',
    planning: 'Planning your workflow',
    executing: 'Analyzing business activity',
    synthesizing: 'Preparing recommendations',
    completed: 'Ready for review',
  }[stage]

  useGSAP(
    () => {
      const hero = heroRef.current

      if (!hero) return

      const reduced = window.matchMedia(
        '(prefers-reduced-motion: reduce)',
      ).matches

      if (reduced) return

      const elements = hero.querySelectorAll(
        active
          ? '[data-workspace-enter]'
          : '[data-hero-enter]',
      )

      gsap.fromTo(
        elements,
        {
          opacity: 0,
          y: 14,
        },
        {
          opacity: 1,
          y: 0,
          duration: 0.65,
          stagger: 0.08,
          ease: 'power3.out',
          clearProps: 'transform,opacity',

          onComplete: () => {
            ScrollTrigger.refresh()
          },
        },
      )
    },
    {
      scope: heroRef,
      dependencies: [active],
      revertOnUpdate: true,
    },
  )

  return (
    <section
      ref={heroRef}
      data-oxii-hero=""
      aria-label="OXII business workspace"
      className="
        relative isolate
        h-dvh min-h-[320px]
        overflow-clip
        bg-background text-foreground
      "
    >
      <HeroBackground />

      {/* Orbit area */}

      <div
        className="
          absolute inset-x-0
          top-[72px] bottom-0
          mx-auto max-w-[1920px]
          [@media(max-height:600px)]:top-[64px]
        "
      >
        <IntegrationOrbit active={active} />
      </div>

      {/* Fixed viewport workspace */}

      <div
        className="
          relative z-10
          grid h-full w-full
          grid-cols-[minmax(0,1fr)]
          grid-rows-[minmax(0,1fr)]
          place-items-center
          px-4 pt-[80px] pb-3
          sm:px-8
          [@media(max-height:600px)]:px-3
          [@media(max-height:600px)]:pt-[74px]
          [@media(max-height:600px)]:pb-[6px]
        "
      >
        <div
          data-hero-center=""
          className={cn(
            `
              mx-auto grid w-full
              min-h-0 min-w-0
              max-w-[820px]
              grid-cols-[minmax(0,1fr)]
              items-center
            `,
            active
              ? `
                h-full max-h-[580px]
                grid-rows-[40px_minmax(0,1fr)_108px]
                gap-3
                [@media(max-height:600px)]:grid-rows-[32px_minmax(0,1fr)_48px]
                [@media(max-height:600px)]:gap-1.5
              `
              : `
                h-fit max-h-full
                grid-rows-[minmax(0,1fr)_auto]
                gap-[clamp(20px,4svh,44px)]
                [@media(max-height:600px)]:gap-3
              `,
          )}
        >
          {/* Idle hero */}

          {!active && (
            <div
              className="
                flex min-h-0 flex-col
                items-center text-center
              "
            >
              <div data-orbit-protected="">
                <h1
                  data-hero-enter=""
                  className="
                    font-heading
                    text-[clamp(2.1rem,min(5.2vw,8.5svh),5.5rem)]
                    leading-[1.04]
                    font-semibold
                    tracking-[-0.06em]
                    text-balance
                    [@media(max-height:600px)]:text-[clamp(1.6rem,7svh,3rem)]
                  "
                >
                  <span className="block">
                    Your business.
                  </span>

                  <span className="block">
                    Operating{' '}

                    <span
                      className="
                        text-orange-600
                        dark:text-brand-orange
                      "
                    >
                      smarter.
                    </span>
                  </span>
                </h1>
              </div>

              <div
                data-orbit-protected=""
                className="
                  mt-[clamp(14px,2.5svh,26px)]
                  max-w-[min(82vw,550px)]
                  [@media(max-height:600px)]:mt-2
                "
              >
                <p
                  data-hero-enter=""
                  className="
                    text-sm leading-6
                    text-balance
                    text-muted-foreground
                    sm:text-base sm:leading-7
                    lg:text-lg
                    [@media(max-height:600px)]:text-xs
                    [@media(max-height:600px)]:leading-4
                  "
                >
                  Connect sales, inventory, and daily
                  operations. Ask OXII what needs your
                  attention and decide what happens next.
                </p>
              </div>

              <div
                data-orbit-protected=""
                className="
                  mt-[clamp(18px,3.5svh,34px)]
                  [@media(max-height:600px)]:mt-3
                "
              >
                <div
                  data-hero-enter=""
                  className="
                    flex flex-wrap
                    items-center justify-center
                    gap-2 sm:gap-3
                  "
                >
                  <Button
                    asChild
                    className="
                      group h-11 rounded-xl
                      bg-primary px-4
                      text-sm font-semibold
                      text-primary-foreground
                      shadow-[0_8px_24px_rgba(255,138,0,0.15)]
                      transition-all duration-300
                      hover:-translate-y-0.5
                      hover:bg-primary-hover
                      sm:h-12 sm:px-6
                      [@media(max-height:600px)]:h-9
                    "
                  >
                    <Link
                      href={
                        hasSession
                          ? '/dashboard'
                          : '/login'
                      }
                    >
                      {hasSession
                        ? 'Workspace'
                        : 'Get started'}

                      <ArrowUpRight
                        className="
                          size-4 transition-transform
                          group-hover:translate-x-0.5
                          group-hover:-translate-y-0.5
                        "
                      />
                    </Link>
                  </Button>

                  <Button
                    asChild
                    variant="outline"
                    className="
                      group h-11 rounded-xl
                      bg-card/80 px-4
                      text-sm font-medium
                      shadow-none
                      backdrop-blur-sm
                      transition-all duration-300
                      hover:-translate-y-0.5
                      hover:border-foreground/30
                      sm:h-12 sm:px-6
                      [@media(max-height:600px)]:h-9
                    "
                  >
                    <a href="#product">
                      Explore OXII

                      <ArrowDown
                        className="
                          size-4 transition-transform
                          group-hover:translate-y-0.5
                        "
                      />
                    </a>
                  </Button>
                </div>
              </div>
            </div>
          )}

          {/* Active workspace header */}

          {active && (
            <div
              data-orbit-protected=""
              className="
                mx-auto flex h-full
                w-full max-w-[680px]
                min-w-0 items-center
                justify-between gap-3
              "
            >
              <div
                data-workspace-enter=""
                className="
                  flex min-w-0 flex-1
                  items-center gap-3
                "
              >
                <div
                  className="
                    grid size-9 shrink-0
                    place-items-center
                    rounded-xl bg-primary/15
                    [@media(max-height:600px)]:size-7
                  "
                >
                  {running ? (
                    <LoaderCircle
                      className="
                        size-4 animate-spin
                        text-primary
                        motion-reduce:animate-none
                      "
                    />
                  ) : (
                    <Check className="size-4 text-success" />
                  )}
                </div>

                <div className="min-w-0 flex-1 text-left">
                  <p
                    title={question}
                    className="
                      truncate text-sm
                      font-medium
                      [@media(max-height:600px)]:text-xs
                    "
                  >
                    {question}
                  </p>

                  <p
                    role="status"
                    aria-live="polite"
                    className="
                      truncate text-xs
                      text-muted-foreground
                      [@media(max-height:600px)]:text-[10px]
                    "
                  >
                    {statusText}
                  </p>
                </div>
              </div>

              <Button
                type="button"
                size="sm"
                variant="ghost"
                onClick={reset}
                aria-label="Reset conversation"
                className="
                  shrink-0 rounded-xl
                  text-muted-foreground
                  hover:text-foreground
                "
              >
                <RotateCcw className="size-4" />

                <span className="hidden sm:inline">
                  Reset
                </span>
              </Button>
            </div>
          )}

          {/* Shared graph/result stage */}

          {active && (
            <div
              data-orbit-protected=""
              className="
                relative mx-auto
                flex h-full w-full
                max-w-[700px]
                min-h-0 min-w-0
                items-center justify-center
              "
            >
              {stage !== 'completed' ? (
                <AgentGraph
                  key={runId}
                  onStageChange={setStage}
                />
              ) : (
                <ResultPanel
                  key={`result-${runId}`}
                  result={result}
                />
              )}
            </div>
          )}

          {/* Persistent composer */}

          <div
            data-orbit-protected=""
            className="
              mx-auto w-full
              max-w-[640px] min-w-0
            "
          >
            <ChatComposer
              key={active ? 'active' : 'idle'}
              mode={mode}
              running={running}
              active={active}
              onModeChange={setMode}
              onSubmit={handleSubmit}
            />
          </div>
        </div>
      </div>
    </section>
  )
}
