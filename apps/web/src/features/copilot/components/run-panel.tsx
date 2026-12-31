'use client'

import { useHydrated } from '@/hooks/use-hydrated'
import dynamic from 'next/dynamic'
import { Maximize2, Minimize2, X } from 'lucide-react'
import { memo, useState, useRef, useEffect, type ReactNode } from 'react'
import { Button } from '@/components/ui/button'
import { PricePreview } from './price-preview'
import { project, type Run } from '../run'

const JobMonitor = dynamic(() => import('./job-monitor').then((m) => m.JobMonitor), { ssr: false })
const ExecutionGraph = dynamic(() => import('./execution-graph').then((m) => m.ExecutionGraph), {
  ssr: false,
  loading: () => <p className="p-5">Memuat grafik…</p>,
})
const ActivityGraph = memo(ExecutionGraph, (before, after) => {
  const last = (run: Run) => run.events.findLast((event) => event.kind !== 'assistant.text.delta')
  return before.run.id === after.run.id && last(before.run) === last(after.run)
})
const labels: Record<string, string> = {
  'standard.checked': 'Standar bisnis diperiksa',
  'approval.requested': 'Usulan diperiksa',
  'revision.checked': 'Sumber diperiksa ulang',
  'run.started': 'Permintaan diterima',
  'run.completed': 'Selesai',
  'run.failed': 'Gagal',
  'run.cancelled': 'Dihentikan',
  'assistant.message.started': 'Menyusun jawaban',
  'tool.completed': 'Data diperiksa',
  'agent.completed': 'Analisis selesai',
  'worker.completed': 'Pekerjaan selesai',
}

function clamp(width: number) {
  return Math.max(35, Math.min(65, width))
}

export function RunPanel({
  run,
  children,
  close,
  send,
}: {
  run?: Run
  children: ReactNode
  close: () => void
  send: (question: string) => void
}) {
  const panel = useRef<HTMLElement>(null)
  useEffect(() => {
    if (!run?.id) return
    const previous = document.activeElement
    panel.current?.focus({ preventScroll: true })
    return () => {
      if (previous instanceof HTMLElement && previous.isConnected)
        previous.focus({ preventScroll: true })
    }
  }, [run?.id])
  const hydrated = useHydrated()
  const [savedWidth, setWidth] = useState(() => {
    if (typeof window === 'undefined') return 50
    try {
      return clamp(Number(localStorage.getItem('oxii:panel-width')) || 50)
    } catch {
      return 50
    }
  })
  const width = hydrated ? savedWidth : 50
  const [full, setFull] = useState(false)
  const [view, setView] = useState<{ id: string; tab: string }>()
  const tool = (id: string) =>
    run?.events.find((e) => e.kind === 'tool.completed' && e.payload.id === id)?.payload
  const scenario = tool('scenario')
  const tab = view && view.id === run?.id ? view.tab : scenario ? 'Simulasi' : 'Proses'
  function resize(value: number) {
    const next = clamp(value)
    setWidth(next)
    try {
      localStorage.setItem('oxii:panel-width', String(next))
    } catch {
      return
    }
  }
  const state = run ? project(run.id, run.events) : null
  const timeline = state?.events.filter((e) => e.kind !== 'assistant.text.delta') ?? []
  const tabs = [
    ...(scenario ? ['Simulasi'] : []),
    'Proses',
    'Aktivitas',
    ...(state?.text ? ['Hasil'] : []),
    'Tugas',
  ]
  const selected = tabs.includes(tab) ? tab : 'Proses'
  return (
    <main className="relative flex h-[calc(100dvh-4rem)] min-w-0 !p-0 lg:h-[calc(100dvh-76px)]">
      <div
        className={
          run && full
            ? 'hidden'
            : run
              ? 'hidden min-w-0 flex-1 flex-col md:flex'
              : 'flex min-w-0 flex-1 flex-col'
        }
      >
        {children}
      </div>
      {run && (
        <>
          {!full && (
            <div
              role="separator"
              aria-label="Lebar kanvas"
              aria-orientation="vertical"
              aria-valuemin={35}
              aria-valuemax={65}
              aria-valuenow={width}
              tabIndex={0}
              className="hidden w-1.5 cursor-col-resize touch-none border-l hover:bg-brand-orange focus:bg-brand-orange md:block"
              onPointerDown={(e) => e.currentTarget.setPointerCapture(e.pointerId)}
              onPointerMove={(e) => {
                if (!e.currentTarget.hasPointerCapture(e.pointerId)) return
                const rect = e.currentTarget.parentElement?.getBoundingClientRect()
                if (rect) resize(Math.round(((rect.right - e.clientX) * 100) / rect.width))
              }}
              onKeyDown={(e) => {
                if (['ArrowLeft', 'ArrowRight'].includes(e.key)) {
                  e.preventDefault()
                  resize(width + (e.key === 'ArrowLeft' ? 5 : -5))
                }
              }}
            />
          )}
          <aside
            ref={panel}
            tabIndex={-1}
            onKeyDown={(event) => {
              if (event.key === 'Escape' && !event.defaultPrevented) {
                setView(undefined)
                setFull(false)
                close()
              }
            }}
            aria-label="Kanvas Copilot"
            className="absolute inset-0 z-10 flex min-w-0 flex-col bg-background outline-none md:static md:w-(--panel)"
            style={{ '--panel': full ? '100%' : width + '%' } as React.CSSProperties}
          >
            <div className="flex h-14 shrink-0 items-center gap-1 border-b px-2">
              <div className="flex min-w-0 flex-1 gap-1 overflow-x-auto">
                {tabs.map((t) => (
                  <Button
                    key={t}
                    variant={t === selected ? 'secondary' : 'ghost'}
                    size="sm"
                    aria-pressed={t === selected}
                    onClick={() => setView({ id: run.id, tab: t })}
                  >
                    {t}
                  </Button>
                ))}
              </div>
              <Button
                className="ml-auto hidden md:inline-flex"
                variant="ghost"
                size="icon"
                aria-label={full ? 'Pulihkan ukuran' : 'Perluas kanvas'}
                onClick={() => setFull(!full)}
              >
                {full ? <Minimize2 /> : <Maximize2 />}
              </Button>
              <Button
                variant="ghost"
                size="icon"
                aria-label="Tutup kanvas"
                onClick={() => {
                  setView(undefined)
                  setFull(false)
                  close()
                }}
              >
                <X />
              </Button>
            </div>
            <div className="flex-1 overflow-auto">
              {selected === 'Simulasi' && scenario && run ? (
                <PricePreview
                  key={run.id}
                  catalog={tool('catalog') ?? {}}
                  result={scenario}
                  send={send}
                />
              ) : selected === 'Tugas' ? (
                <section aria-label="Tugas latar belakang">
                  <JobMonitor />
                </section>
              ) : selected === 'Proses' ? (
                <ActivityGraph key={run.id} run={run} />
              ) : selected === 'Hasil' ? (
                <p className="p-5 whitespace-pre-wrap">{state?.text}</p>
              ) : (
                <ol className="divide-y p-4">
                  {timeline.map((e) => (
                    <li
                      key={e.seq}
                      className="flex items-center justify-between gap-2 py-3 text-sm"
                    >
                      <span>{String(e.payload.label ?? labels[e.kind] ?? e.kind)}</span>
                      <time className="text-xs tabular-nums">
                        {new Date(e.at).toLocaleTimeString('id-ID')}
                      </time>
                    </li>
                  ))}
                </ol>
              )}
            </div>
          </aside>
        </>
      )}
    </main>
  )
}
