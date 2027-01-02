'use client'

import { useEffect, useRef, useState, type FormEvent } from 'react'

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

import { HeroBackground, IntegrationOrbit } from '@/components/shared/hero-backdrop'
import { Button } from '@/components/ui/button'
import { cn } from '@/lib/utils'

import type { LandingAction } from '../lib/landing-links'

gsap.registerPlugin(useGSAP, ScrollTrigger)

/* =========================================================
   TYPES
   ========================================================= */

interface HeroSectionProps {
  action: LandingAction
}

type ChatMode = 'ask' | 'analyze' | 'inventory' | 'strategy'

type WorkflowStage = 'idle' | 'planning' | 'executing' | 'synthesizing' | 'completed'

type AgentStatus = 'waiting' | 'running' | 'completed'

interface Agent {
  id: string
  name: string
  shortName: string
  icon: LucideIcon
  color: string
  surface: string
  description: string
}

interface Result {
  title: string
  summary: string
  recommendations: string[]
}

/* =========================================================
   DATA
   ========================================================= */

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
    summary: 'Three operational priorities are ready for review.',
    recommendations: [
      'Review outstanding customer orders.',
      'Check products below their stock threshold.',
      'Follow up on unfinished team tasks.',
    ],
  },

  analyze: {
    title: 'Your weekly sales review',
    summary: 'Weekend demand is stronger in the example sales data.',
    recommendations: [
      'Review the three best-selling products.',
      'Compare revenue with product margins.',
      'Prepare a weekend promotion experiment.',
    ],
  },

  inventory: {
    title: 'Two products need restocking',
    summary: 'Inventory levels are below the configured minimum.',
    recommendations: [
      'Review coffee beans, currently 8 of 15 units.',
      'Review paper cups, currently 32 of 50 units.',
      'Confirm quantities before placing an order.',
    ],
  },

  strategy: {
    title: 'Your campaign plan is ready',
    summary: 'Focus on returning customers and available inventory.',
    recommendations: [
      'Create a returning-customer segment.',
      'Select products with healthy margins.',
      'Review the campaign budget before approval.',
    ],
  },
}

function detectMode(input: string, fallback: ChatMode): ChatMode {
  const message = input.toLowerCase()

  if (/stock|inventory|restock|stok|barang|persediaan/.test(message)) {
    return 'inventory'
  }

  if (/sales|profit|revenue|penjualan|omzet/.test(message)) {
    return 'analyze'
  }

  if (/campaign|marketing|strategy|promosi|strategi/.test(message)) {
    return 'strategy'
  }

  return fallback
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
        `relative flex min-h-0 min-w-0 items-center justify-center gap-2 rounded-2xl border bg-card/95 px-2 transition-[border-color,box-shadow,background-color] duration-500 [@media(max-height:600px)]:rounded-xl`,
        primary
          ? `mx-auto h-full max-h-[68px] w-fit max-w-full px-4 sm:min-w-[220px]`
          : `h-full max-h-[76px] w-full flex-col gap-1 sm:flex-row sm:gap-3 [@media(max-height:600px)]:flex-row`,
        running && `border-primary/70 shadow-[0_0_28px_rgba(255,138,0,0.13)]`,
        completed && 'border-success/35',
        status === 'waiting' && 'border-border',
      )}
    >
      <div
        data-agent-glow=""
        aria-hidden="true"
        className="pointer-events-none absolute inset-0 rounded-[inherit] border border-primary/50 opacity-0"
      />

      <div
        data-agent-icon=""
        className={cn(
          `relative grid size-8 shrink-0 place-items-center rounded-xl sm:size-9 [@media(max-height:600px)]:size-5 [@media(max-height:600px)]:rounded-md`,
          agent.surface,
        )}
      >
        <Icon className={cn(`size-4 sm:size-5 [@media(max-height:600px)]:size-3.5`, agent.color)} />
      </div>

      <div className={cn('min-w-0', primary ? 'text-left' : 'text-center sm:text-left')}>
        <p className="truncate font-heading text-[11px] font-semibold tracking-tight sm:text-sm [@media(max-height:600px)]:text-[11px]">
          <span className="hidden sm:inline">{agent.name}</span>

          <span className="sm:hidden">{agent.shortName}</span>
        </p>

        <p
          className={cn(
            `hidden truncate text-[11px] sm:block [@media(max-height:600px)]:hidden`,
            completed ? 'text-success' : 'text-muted-foreground',
          )}
        >
          {completed ? 'Completed' : running ? agent.description : 'Waiting'}
        </p>
      </div>

      <div className="hidden shrink-0 sm:block [@media(max-height:600px)]:hidden">
        {running && (
          <LoaderCircle className="size-3.5 animate-spin text-primary motion-reduce:animate-none" />
        )}

        {completed && (
          <div className="grid size-4 place-items-center rounded-full bg-success/15">
            <Check className="size-3 text-success" />
          </div>
        )}

        {status === 'waiting' && (
          <span className="block size-1.5 rounded-full bg-muted-foreground/30" />
        )}
      </div>
    </div>
  )
}

/* =========================================================
   SVG CONNECTIONS
   ========================================================= */

function AgentConnections({ direction }: { direction: 'out' | 'in' }) {
  const paths =
    direction === 'out'
      ? ['M300 0 C300 36 100 24 100 100', 'M300 0 L300 100', 'M300 0 C300 36 500 24 500 100']
      : ['M100 0 C100 76 300 64 300 100', 'M300 0 L300 100', 'M500 0 C500 76 300 64 300 100']

  return (
    <svg
      aria-hidden="true"
      viewBox="0 0 600 100"
      preserveAspectRatio="none"
      fill="none"
      className="block size-full min-h-0 overflow-visible"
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

function AgentGraph({ onStageChange }: AgentGraphProps) {
  const rootRef = useRef<HTMLDivElement>(null)

  const [statuses, setStatuses] = useState<AgentStatuses>([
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

      const nodes = Array.from(root.querySelectorAll<HTMLElement>('[data-agent]'))

      const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches

      const updateNode = (index: AgentIndex, status: AgentStatus) => {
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
        gsap.set(select('[data-wire]'), {
          strokeDashoffset: 0,
        })

        timeline
          .call(
            () => {
              onStageChange('executing')

              setStatuses(['completed', 'running', 'running', 'running', 'waiting'])
            },
            [],
            0.2,
          )
          .call(
            () => {
              onStageChange('synthesizing')

              setStatuses(['completed', 'completed', 'completed', 'completed', 'running'])
            },
            [],
            0.5,
          )
          .call(() => onStageChange('completed'), [], 0.8)

        return () => {
          timeline.kill()
        }
      }

      const pulse = (index: number, position: number) => {
        const node = nodes[index]

        if (!node) return

        const icon = node.querySelector('[data-agent-icon]')

        const glow = node.querySelector('[data-agent-glow]')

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

        timeline.call(() => updateNode(index, 'running'), [], start)

        pulse(index, start)

        timeline.call(() => updateNode(index, 'completed'), [], 2.6 + order * 0.18)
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

      timeline.call(() => updateNode(4, 'completed'), [], 4.5)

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

      timeline.call(() => onStageChange('completed'), [], 5.35)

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
      className="mx-auto grid h-full min-h-0 w-full max-w-[680px] grid-rows-[1fr_0.6fr_1fr_0.6fr_1fr] items-center"
    >
      <div className="flex h-full min-h-0 items-end">
        <AgentNode agent={agents[0]} status={statuses[0]} primary />
      </div>

      <AgentConnections direction="out" />

      <div className="grid h-full min-h-0 grid-cols-3 items-center">
        {specialistIndexes.map((index) => (
          <div key={agents[index].id} className="flex h-full min-w-0 items-center px-1 sm:px-2">
            <AgentNode agent={agents[index]} status={statuses[index]} />
          </div>
        ))}
      </div>

      <AgentConnections direction="in" />

      <div className="flex h-full min-h-0 items-start">
        <AgentNode agent={agents[4]} status={statuses[4]} primary />
      </div>
    </div>
  )
}

/* =========================================================
   RESULT PANEL
   ========================================================= */

function ResultPanel({ result }: { result: Result }) {
  const rootRef = useRef<HTMLDivElement>(null)

  const [index, setIndex] = useState(0)

  useGSAP(
    () => {
      const root = rootRef.current

      if (!root) return

      if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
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
      className="mx-auto flex h-full min-h-0 w-full max-w-[640px] items-center justify-center"
    >
      <div className="w-full rounded-3xl border border-border bg-card/95 p-5 text-left shadow-lg backdrop-blur-xl sm:p-7 [@media(max-height:600px)]:rounded-2xl [@media(max-height:600px)]:p-3">
        <div className="flex items-center gap-3">
          <div className="grid size-10 shrink-0 place-items-center rounded-xl bg-primary/15 [@media(max-height:600px)]:size-7">
            <Sparkles className="size-5 text-primary" />
          </div>

          <div className="min-w-0 flex-1">
            <h2 className="font-heading text-lg leading-tight font-semibold tracking-tight sm:text-2xl [@media(max-height:600px)]:text-base">
              {result.title}
            </h2>
          </div>

          <span className="shrink-0 rounded-full bg-success/10 px-2.5 py-1 text-[10px] font-medium text-success">
            Example
          </span>
        </div>

        <p className="mt-3 text-sm leading-6 text-muted-foreground [@media(max-height:600px)]:hidden">
          {result.summary}
        </p>

        {/* Normal viewport */}

        <div className="mt-5 space-y-3 [@media(max-height:600px)]:hidden">
          {result.recommendations.map((recommendation) => (
            <div
              key={recommendation}
              data-result-item=""
              className="flex items-start gap-3 rounded-xl border border-border/80 bg-background/70 px-3 py-3"
            >
              <div className="grid size-5 shrink-0 place-items-center rounded-full bg-success/10">
                <Check className="size-3 text-success" />
              </div>

              <p className="text-sm leading-5">{recommendation}</p>
            </div>
          ))}
        </div>

        {/* Compact viewport */}

        <div className="mt-3 hidden items-center gap-2 [@media(max-height:600px)]:flex">
          <Button
            type="button"
            variant="outline"
            size="icon"
            aria-label="Previous recommendation"
            className="size-8 shrink-0"
            onClick={() =>
              setIndex(
                (previous) =>
                  (previous - 1 + result.recommendations.length) % result.recommendations.length,
              )
            }
          >
            <ChevronLeft className="size-4" />
          </Button>

          <p key={index} className="flex-1 animate-in text-xs leading-5 duration-300 fade-in">
            {result.recommendations[index]}
          </p>

          <Button
            type="button"
            variant="outline"
            size="icon"
            aria-label="Next recommendation"
            className="size-8 shrink-0"
            onClick={() => setIndex((previous) => (previous + 1) % result.recommendations.length)}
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

function ChatComposer({ mode, running, active, onModeChange, onSubmit }: ComposerProps) {
  const inputRef = useRef<HTMLInputElement>(null)

  const [message, setMessage] = useState('')
  const [focused, setFocused] = useState(false)

  const [placeholderIndex, setPlaceholderIndex] = useState(0)

  useEffect(() => {
    if (
      focused ||
      message ||
      active ||
      mode !== 'ask' ||
      window.matchMedia('(prefers-reduced-motion: reduce)').matches
    ) {
      return
    }

    const interval = window.setInterval(() => {
      setPlaceholderIndex((previous) => (previous + 1) % modes.length)
    }, 3500)

    return () => window.clearInterval(interval)
  }, [focused, message, active, mode])

  const selectedMode = modes.find((item) => item.id === mode) ?? modes[0]

  const placeholder = active
    ? 'Ask a follow-up question…'
    : mode === 'ask'
      ? (modes[placeholderIndex] ?? modes[0]).prompt
      : selectedMode.prompt

  const submit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()

    if (running) return

    const input = message.trim()

    if (!input && active) return

    inputRef.current?.blur()

    onSubmit(input || placeholder)

    setMessage('')
  }

  return (
    <div className="relative mx-auto w-full max-w-[640px]">
      <div
        aria-hidden="true"
        className={cn(
          `pointer-events-none absolute -inset-2 rounded-3xl bg-linear-to-r from-brand-orange/20 via-brand-amber/20 to-brand-peach/20 blur-2xl transition-opacity duration-500`,
          focused || running ? 'opacity-100' : 'opacity-20',
        )}
      />

      <div
        className={cn(
          `relative rounded-[22px] p-px transition-all duration-500`,
          focused || running
            ? `bg-linear-to-r from-brand-orange via-brand-amber to-brand-peach`
            : 'bg-border',
        )}
      >
        <form
          onSubmit={submit}
          className="overflow-hidden rounded-[21px] bg-card shadow-[0_16px_60px_rgba(0,0,0,0.06)] dark:shadow-[0_16px_60px_rgba(0,0,0,0.25)] [@media(max-height:600px)]:flex [@media(max-height:600px)]:items-center"
        >
          <div className="flex h-[54px] min-w-0 flex-1 items-center gap-3 px-4 [@media(max-height:600px)]:h-[46px]">
            <Sparkles
              className={cn(
                'size-5 shrink-0 transition-colors',
                focused || running ? 'text-primary' : 'text-muted-foreground',
              )}
            />

            <div className="relative min-w-0 flex-1">
              <input
                ref={inputRef}
                type="text"
                value={message}
                disabled={running}
                onChange={(event) => setMessage(event.target.value)}
                onFocus={() => setFocused(true)}
                onBlur={() => setFocused(false)}
                aria-label="Ask OXII"
                autoComplete="off"
                maxLength={500}
                className="relative z-10 h-10 w-full bg-transparent text-base outline-none disabled:cursor-wait"
              />

              {!message && (
                <span
                  key={running ? 'running' : placeholder}
                  aria-hidden="true"
                  className="pointer-events-none absolute inset-0 flex animate-in items-center text-sm text-muted-foreground duration-300 fade-in slide-in-from-bottom-1 sm:text-base"
                >
                  <span className="truncate">{running ? 'Agents are working…' : placeholder}</span>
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
                className="grid size-7 shrink-0 place-items-center rounded-full text-muted-foreground hover:bg-muted"
              >
                <X className="size-4" />
              </button>
            )}
          </div>

          <div className="flex h-[52px] items-center justify-between gap-2 border-t border-border px-2.5 [@media(max-height:600px)]:h-[46px] [@media(max-height:600px)]:border-0">
            <div
              role="group"
              aria-label="AI modes"
              className="flex min-w-0 items-center gap-1 [@media(max-height:600px)]:hidden"
            >
              {modes.map(({ id, label, icon: Icon, prompt }) => (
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
                    `inline-flex h-9 min-w-0 items-center justify-center gap-1.5 rounded-[10px] px-2 text-xs font-medium transition-all duration-300 disabled:opacity-50 sm:px-3 sm:text-sm`,
                    mode === id
                      ? `bg-foreground/[0.075] text-foreground dark:bg-white/[0.09]`
                      : `text-muted-foreground hover:bg-foreground/[0.04] hover:text-foreground`,
                  )}
                >
                  <Icon className={cn('size-4 shrink-0', mode === id && 'text-primary')} />

                  <span
                    className={cn(mode === id ? 'hidden min-[380px]:inline' : 'hidden sm:inline')}
                  >
                    {label}
                  </span>
                </button>
              ))}
            </div>

            <Button
              type="submit"
              disabled={running}
              aria-label="Send message"
              className="group/send h-9 w-12 shrink-0 rounded-xl bg-primary p-0 text-primary-foreground shadow-none transition-all duration-300 hover:bg-primary-hover hover:shadow-[0_6px_20px_rgba(255,138,0,0.25)] sm:w-15"
            >
              {running ? (
                <LoaderCircle className="size-4 animate-spin" />
              ) : (
                <ArrowRight className="size-5 transition-transform group-hover/send:translate-x-1" />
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

export function HeroSection({ action }: HeroSectionProps) {
  const heroRef = useRef<HTMLElement>(null)

  const [mode, setMode] = useState<ChatMode>('ask')

  const [stage, setStage] = useState<WorkflowStage>('idle')

  const [question, setQuestion] = useState('')

  const [runId, setRunId] = useState(0)

  const active = stage !== 'idle'

  const running = stage === 'planning' || stage === 'executing' || stage === 'synthesizing'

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

      const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches

      if (reduced) return

      const elements = hero.querySelectorAll(
        active ? '[data-workspace-enter]' : '[data-hero-enter]',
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
      className="relative isolate h-dvh min-h-[320px] overflow-clip bg-background text-foreground"
    >
      <HeroBackground />

      {/* Orbit area */}

      <div className="absolute inset-x-0 top-[72px] bottom-0 mx-auto max-w-[1920px] [@media(max-height:600px)]:top-[64px]">
        <IntegrationOrbit active={active} />
      </div>

      {/* Fixed viewport workspace */}

      <div className="relative z-10 grid h-full w-full grid-cols-[minmax(0,1fr)] grid-rows-[minmax(0,1fr)] place-items-center px-4 pt-[80px] pb-3 sm:px-8 [@media(max-height:600px)]:px-3 [@media(max-height:600px)]:pt-[74px] [@media(max-height:600px)]:pb-[6px]">
        <div
          data-hero-center=""
          className={cn(
            `mx-auto grid min-h-0 w-full max-w-[820px] min-w-0 grid-cols-[minmax(0,1fr)] items-center`,
            active
              ? `h-full max-h-[580px] grid-rows-[40px_minmax(0,1fr)_108px] gap-3 [@media(max-height:600px)]:grid-rows-[32px_minmax(0,1fr)_48px] [@media(max-height:600px)]:gap-1.5`
              : `h-fit max-h-full grid-rows-[minmax(0,1fr)_auto] gap-[clamp(20px,4svh,44px)] [@media(max-height:600px)]:gap-3`,
          )}
        >
          {/* Idle hero */}

          {!active && (
            <div className="flex min-h-0 flex-col items-center text-center">
              <div data-orbit-protected="">
                <h1
                  data-hero-enter=""
                  className="font-heading text-[clamp(2.1rem,min(5.2vw,8.5svh),5.5rem)] leading-[1.04] font-semibold tracking-[-0.06em] text-balance [@media(max-height:600px)]:text-[clamp(1.6rem,7svh,3rem)]"
                >
                  <span className="block">Your business.</span>

                  <span className="block">
                    Operating{' '}
                    <span className="text-orange-600 dark:text-brand-orange">smarter.</span>
                  </span>
                </h1>
              </div>

              <div
                data-orbit-protected=""
                className="mt-[clamp(14px,2.5svh,26px)] max-w-[min(82vw,550px)] [@media(max-height:600px)]:mt-2"
              >
                <p
                  data-hero-enter=""
                  className="text-sm leading-6 text-balance text-muted-foreground sm:text-base sm:leading-7 lg:text-lg [@media(max-height:600px)]:text-xs [@media(max-height:600px)]:leading-4"
                >
                  Connect sales, inventory, and daily operations. Ask OXII what needs your attention
                  and decide what happens next.
                </p>
              </div>

              <div
                data-orbit-protected=""
                className="mt-[clamp(18px,3.5svh,34px)] [@media(max-height:600px)]:mt-3"
              >
                <div
                  data-hero-enter=""
                  className="flex flex-wrap items-center justify-center gap-2 sm:gap-3"
                >
                  {action && (
                    <Button
                      asChild
                      className="group h-11 rounded-xl bg-primary px-4 text-sm font-semibold text-primary-foreground shadow-[0_8px_24px_rgba(255,138,0,0.15)] transition-all duration-300 hover:-translate-y-0.5 hover:bg-primary-hover sm:h-12 sm:px-6 [@media(max-height:600px)]:h-9"
                    >
                      <Link href={action.href}>
                        {action.shortLabel}

                        <ArrowUpRight className="size-4 transition-transform group-hover:translate-x-0.5 group-hover:-translate-y-0.5" />
                      </Link>
                    </Button>
                  )}

                  <Button
                    asChild
                    variant="outline"
                    className="group h-11 rounded-xl bg-card/80 px-4 text-sm font-medium shadow-none backdrop-blur-sm transition-all duration-300 hover:-translate-y-0.5 hover:border-foreground/30 sm:h-12 sm:px-6 [@media(max-height:600px)]:h-9"
                  >
                    <a href="#product">
                      Explore OXII
                      <ArrowDown className="size-4 transition-transform group-hover:translate-y-0.5" />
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
              className="mx-auto flex h-full w-full max-w-[680px] min-w-0 items-center justify-between gap-3"
            >
              <div data-workspace-enter="" className="flex min-w-0 flex-1 items-center gap-3">
                <div className="grid size-9 shrink-0 place-items-center rounded-xl bg-primary/15 [@media(max-height:600px)]:size-7">
                  {running ? (
                    <LoaderCircle className="size-4 animate-spin text-primary motion-reduce:animate-none" />
                  ) : (
                    <Check className="size-4 text-success" />
                  )}
                </div>

                <div className="min-w-0 flex-1 text-left">
                  <p
                    title={question}
                    className="truncate text-sm font-medium [@media(max-height:600px)]:text-xs"
                  >
                    {question}
                  </p>

                  <p
                    role="status"
                    aria-live="polite"
                    className="truncate text-xs text-muted-foreground [@media(max-height:600px)]:text-[10px]"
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
                className="shrink-0 rounded-xl text-muted-foreground hover:text-foreground"
              >
                <RotateCcw className="size-4" />

                <span className="hidden sm:inline">Reset</span>
              </Button>
            </div>
          )}

          {/* Shared graph/result stage */}

          {active && (
            <div
              data-orbit-protected=""
              className="relative mx-auto flex h-full min-h-0 w-full max-w-[700px] min-w-0 items-center justify-center"
            >
              {stage !== 'completed' ? (
                <AgentGraph key={runId} onStageChange={setStage} />
              ) : (
                <ResultPanel key={`result-${runId}`} result={result} />
              )}
            </div>
          )}

          {/* Persistent composer */}

          <div data-orbit-protected="" className="mx-auto w-full max-w-[640px] min-w-0">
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
