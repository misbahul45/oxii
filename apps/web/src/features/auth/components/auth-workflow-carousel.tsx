'use client'

import { useEffect, useRef, useState, useSyncExternalStore, type PointerEvent } from 'react'
import {
  BarChart3,
  BookOpen,
  Bot,
  Check,
  FileText,
  LoaderCircle,
  Pause,
  Play,
  Search,
  Send,
  ShieldCheck,
  Sparkles,
  Target,
  TrendingUp,
  Zap,
  type LucideIcon,
} from 'lucide-react'

type NodeState = 'idle' | 'running' | 'done'
type Step = [kind: 'cari' | 'olah', title: string, doing: string, result: string]
type Agent = { name: string; role: string; icon: LucideIcon; steps: Step[] }
type Scenario = {
  tab: string
  prompt: string
  answer: string
  agents: Agent[]
  doc?: { title: string; sections: [string, string][] }
  sources?: { title: string; note: string; archived?: boolean }[]
}

const scenarios: Scenario[] = [
  {
    tab: 'Tanya cepat',
    prompt: 'Bedanya omzet sama laba apa?',
    answer:
      'Omzet adalah semua uang hasil jualan sebelum dikurangi biaya. Laba adalah sisa uang setelah biaya dibayar. Contohnya, omzet Rp10 juta dengan biaya Rp7 juta berarti labamu Rp3 juta.',
    agents: [],
  },
  {
    tab: 'Buat rencana',
    prompt: 'Buatkan rencana promosi akhir tahun.',
    answer: 'Rencananya sudah jadi. Cek dulu, ya. Belum ada yang dikirim ke pelanggan.',
    agents: [
      {
        name: 'Pengamat Pasar',
        role: 'Melihat harga dan peluang',
        icon: TrendingUp,
        steps: [
          ['cari', 'Catatan pasar', 'Mengumpulkan informasi pasar', 'Asal dan tanggalnya dicatat'],
          [
            'cari',
            'Harga toko lain',
            'Membandingkan dengan hargamu',
            'Posisi hargamu sudah terlihat',
          ],
          [
            'olah',
            'Peluang terbaik',
            'Memilih yang paling bagus',
            'Paket hemat paling menjanjikan',
          ],
        ],
      },
      {
        name: 'Penyusun Rencana',
        role: 'Mengatur promo dan jadwal',
        icon: Target,
        steps: [
          ['cari', 'Barang paling laku', 'Mencari dari penjualanmu', 'Barang utama sudah dipilih'],
          [
            'olah',
            'Hitung diskon',
            'Menghitung untung tiap pilihan',
            'Semua pilihan sudah dibandingkan',
          ],
          ['olah', 'Jadwal promosi', 'Membagi waktu promosi', 'Jadwal dua minggu siap'],
        ],
      },
      {
        name: 'Penulis Laporan',
        role: 'Merapikan jadi dokumen',
        icon: FileText,
        steps: [
          ['olah', 'Kalimat promosi', 'Menulis pesan untuk pelanggan', 'Contoh pesan sudah dibuat'],
          ['cari', 'Cek uang promosi', 'Melihat apakah dananya cukup', 'Perlu persetujuanmu'],
          ['olah', 'Dokumen akhir', 'Menggabungkan semua bagian', 'Siap kamu baca'],
        ],
      },
    ],
    doc: {
      title: 'Rencana Promosi Akhir Tahun',
      sections: [
        ['Tujuan', 'Pelanggan lama belanja lagi.'],
        ['Promo', 'Paket hemat barang terlaris.'],
        ['Jadwal', 'Minggu 1 kenalkan, minggu 2 ingatkan.'],
        ['Status', 'Menunggu persetujuanmu.'],
      ],
    },
  },
  {
    tab: 'Cek aturan',
    prompt: 'Apa syarat retur barang di toko kita?',
    answer:
      'Pelanggan perlu memberi nomor pesanan [1] dan foto barang [2]. Batas harinya belum tertulis, jadi aku tidak mengarang.',
    agents: [
      {
        name: 'Pencari Dokumen',
        role: 'Membuka catatan usahamu',
        icon: BookOpen,
        steps: [
          ['cari', 'Aturan retur', 'Mencari di dokumenmu', 'Ketemu tiga dokumen'],
          ['cari', 'Aturan terbaru', 'Membaca yang masih berlaku', 'Aturan lama tidak dipakai'],
          ['olah', 'Kalimat penting', 'Menandai bagian yang menjawab', 'Dua kalimat ditemukan'],
        ],
      },
      {
        name: 'Pemeriksa Jawaban',
        role: 'Memastikan isinya benar',
        icon: ShieldCheck,
        steps: [
          ['cari', 'Cocokkan isi', 'Membandingkan dengan dokumen', 'Jawaban sesuai dokumen'],
          ['cari', 'Izin membuka', 'Memastikan kamu boleh melihat', 'Kamu boleh membukanya'],
          ['olah', 'Yang belum ada', 'Mencari info yang kosong', 'Batas hari tidak tertulis'],
        ],
      },
    ],
    sources: [
      { title: 'Panduan Retur (terbaru)', note: 'Lampirkan nomor pesanan.' },
      { title: 'Aturan Kerja Gudang', note: 'Foto barang wajib ada.' },
      { title: 'Panduan Retur (lama)', note: 'Sudah tidak berlaku.', archived: true },
    ],
  },
]

// Waktu dalam tick (1 tick = 100 ms)
const SENT = 18
const START = 34
const HANDOFF = 10
const STEP = 13
const SLOT = HANDOFF + STEP * 3 + 8
const HOLD = 90

function getTimeline(scene: Scenario, tick: number) {
  const count = scene.agents.length
  const end = START + count * SLOT
  const answerAt = end + (count ? 12 : 0)
  const docAt = answerAt + Math.ceil(scene.answer.length / 3)
  const index = tick >= START && tick < end ? Math.floor((tick - START) / SLOT) : -1
  const local = index < 0 ? 0 : (tick - START) % SLOT
  const detail = index >= 0 && local >= HANDOFF
  const step = detail ? Math.min(Math.floor((local - HANDOFF) / STEP), 3) : -1
  const doneCount = tick < START ? 0 : tick >= end ? count : index + (step === 3 ? 1 : 0)
  return { end, answerAt, docAt, index, detail, step, doneCount, length: docAt + HOLD }
}

type Timeline = ReturnType<typeof getTimeline>
type ViewProps = { scene: Scenario; tick: number; time: Timeline }

const styles = `
@keyframes oxii-pop { 0% { opacity: 0; transform: scale(.7) } 70% { transform: scale(1.06) } }
@keyframes oxii-up { from { opacity: 0; transform: translateY(12px) } }
@keyframes oxii-spin { to { transform: rotate(360deg) } }
@keyframes oxii-float { 50% { transform: translateY(-5px) } }
@keyframes oxii-shimmer { from { background-position: 200% 0 } to { background-position: 0% 0 } }
@media (prefers-reduced-motion: reduce) { [data-oxii] * { animation: none !important; transition: none !important } }
`

const panel = 'min-w-0 rounded-3xl border border-border bg-card text-left text-card-foreground'
const pop = 'animate-[oxii-pop_0.45s_ease-out_both]'
const up = 'animate-[oxii-up_0.45s_ease-out_both]'
const shimmer = 'bg-size-[200%_100%] animate-[oxii-shimmer_1.6s_linear_infinite]'

const cardStyles: Record<NodeState, string> = {
  idle: 'border-border shadow-[0_5px_0_var(--border)]',
  running:
    'border-primary shadow-[0_5px_0_var(--primary),0_22px_34px_-10px_color-mix(in_oklab,var(--primary)_55%,transparent)]',
  done: 'border-success shadow-[0_5px_0_var(--success)]',
}

const iconStyles: Record<NodeState, string> = {
  idle: 'bg-border text-muted-foreground',
  running: 'bg-linear-to-br from-brand-amber to-brand-orange text-primary-foreground',
  done: 'bg-success text-success-foreground',
}

const reducedQuery = '(prefers-reduced-motion: reduce)'

function subscribeReducedMotion(onChange: () => void) {
  const media = window.matchMedia(reducedQuery)
  media.addEventListener('change', onChange)
  return () => media.removeEventListener('change', onChange)
}

function useDirector() {
  const [clock, setClock] = useState({ scene: 0, tick: 0 })
  const [paused, setPaused] = useState(false)
  const reduced = useSyncExternalStore(
    subscribeReducedMotion,
    () => window.matchMedia(reducedQuery).matches,
    () => false,
  )

  useEffect(() => {
    if (reduced || paused) return
    const interval = window.setInterval(() => {
      if (document.hidden) return
      setClock(({ scene, tick }) =>
        tick + 1 < getTimeline(scenarios[scene] as Scenario, tick).length
          ? { scene, tick: tick + 1 }
          : { scene: (scene + 1) % scenarios.length, tick: 0 },
      )
    }, 100)
    return () => window.clearInterval(interval)
  }, [reduced, paused])

  const select = (scene: number) => {
    setClock({ scene, tick: 0 })
    setPaused(false)
  }

  return {
    active: clock.scene,
    // Tanpa animasi, langsung tampilkan hasil akhirnya
    tick: reduced ? getTimeline(scenarios[clock.scene] as Scenario, 0).length - 1 : clock.tick,
    reduced,
    paused,
    togglePause: () => setPaused((value) => !value),
    select,
  }
}

function Answer({ text }: { text: string }) {
  return text.split(/(\[\d\])/).map((part, i) =>
    /^\[\d\]$/.test(part) ? (
      <sup
        key={i}
        className={`mx-0.5 inline-block rounded-full bg-primary px-1.5 text-[10px] leading-4 font-bold text-primary-foreground ${pop}`}
      >
        {part[1]}
      </sup>
    ) : (
      part
    ),
  )
}

function ChatPanel({
  scene,
  tick,
  time,
  active,
  onSelect,
}: ViewProps & { active: number; onSelect: (i: number) => void }) {
  const { index, detail, step, doneCount, end, answerAt, docAt } = time
  const feed = useRef<HTMLDivElement>(null)
  const agent = scene.agents[index]
  const answering = tick >= answerAt
  const finished = tick >= docAt
  const status = finished
    ? 'Selesai'
    : answering
      ? 'Menulis jawaban'
      : tick >= end && scene.agents.length
        ? 'Menyatukan hasil'
        : !agent
          ? 'Sedang berpikir'
          : !detail
            ? `Memanggil ${agent.name}`
            : (agent.steps[step]?.[2] ?? `${agent.name} selesai`)

  // Selalu tampilkan pesan paling bawah, seperti aplikasi chat
  useEffect(() => {
    if (feed.current) feed.current.scrollTop = feed.current.scrollHeight
  }, [tick, scene])

  return (
    <div
      className={`flex h-[520px] flex-col @[680px]:h-[540px] @[680px]:w-[44%] @[680px]:shrink-0 ${panel}`}
    >
      <header className="px-4 pt-4">
        <h3 className="font-heading text-lg font-semibold">OXII Chat</h3>
        <div role="group" aria-label="Pilih contoh" className="mt-2 flex flex-wrap gap-1.5">
          {scenarios.map((item, i) => (
            <button
              key={item.tab}
              type="button"
              aria-pressed={i === active}
              onClick={() => onSelect(i)}
              className={`min-h-9 rounded-full border px-2.5 text-xs font-semibold transition-colors focus-visible:ring-2 focus-visible:ring-ring ${
                i === active
                  ? 'border-primary bg-primary text-primary-foreground'
                  : 'border-border text-muted-foreground hover:border-primary'
              }`}
            >
              {item.tab}
            </button>
          ))}
        </div>
      </header>

      <div ref={feed} className="mt-2 min-h-0 flex-1 overflow-y-auto px-4">
        <div key={scene.tab} className="flex min-h-full flex-col justify-end gap-2.5 pb-1">
          {tick >= SENT && (
            <p
              className={`ml-auto max-w-[90%] shrink-0 rounded-3xl rounded-br-md bg-primary px-4 py-2.5 text-[13px] leading-5 text-primary-foreground ${up}`}
            >
              {scene.prompt}
            </p>
          )}

          {tick >= SENT + 3 && (
            <div className="flex shrink-0 items-center gap-2">
              <span className="relative flex size-8 shrink-0 items-center justify-center">
                {!finished && (
                  <span className="absolute inset-0 animate-[oxii-spin_1s_linear_infinite] rounded-full bg-[conic-gradient(transparent_15%,var(--primary))] mask-[radial-gradient(farthest-side,transparent_calc(100%-2.5px),black_calc(100%-2px))]" />
                )}
                <Sparkles className="size-4 text-primary" />
              </span>
              <span
                className={
                  finished
                    ? 'text-[13px] font-medium'
                    : `bg-[linear-gradient(90deg,var(--muted-foreground)_35%,var(--primary)_50%,var(--muted-foreground)_65%)] bg-clip-text text-[13px] font-medium text-transparent ${shimmer}`
                }
              >
                {status}
              </span>
              {answering && scene.agents.length > 0 && (
                <span className="ml-auto text-[11px] text-muted-foreground">
                  {scene.agents.length} asisten
                </span>
              )}
            </div>
          )}

          {!answering && tick >= SENT + 3 && (
            <div className="shrink-0 space-y-2 pl-10">
              {scene.agents.map((item, i) =>
                i < doneCount || i === index ? (
                  <p key={item.name} className={`flex items-center gap-2 text-[13px] ${up}`}>
                    {i < doneCount ? (
                      <Check className="size-4 text-success" />
                    ) : (
                      <LoaderCircle className="size-4 animate-spin text-primary" />
                    )}
                    {item.name}
                  </p>
                ) : null,
              )}
              {['w-full', 'w-11/12', 'w-2/3'].map((width) => (
                <div
                  key={width}
                  className={`h-3 rounded-full bg-[linear-gradient(90deg,var(--border),color-mix(in_oklab,var(--primary)_50%,var(--card)),var(--border))] ${width} ${shimmer}`}
                />
              ))}
            </div>
          )}

          {answering && (
            <p className="shrink-0 text-[13px] leading-5">
              <Answer text={scene.answer.slice(0, (tick - answerAt) * 3)} />
            </p>
          )}

          {finished && scene.doc && (
            <div className={`shrink-0 rounded-2xl border border-success p-3 ${up}`}>
              <h4 className="flex items-center gap-2 font-heading text-[13px] font-semibold">
                <FileText className="size-4 shrink-0 text-success" />
                {scene.doc.title}
              </h4>
              {scene.doc.sections.map(([title, body], i) =>
                tick >= docAt + i * 5 ? (
                  <p key={title} className={`mt-1.5 text-xs leading-4 text-muted-foreground ${up}`}>
                    <b className="text-card-foreground">{title}:</b> {body}
                  </p>
                ) : null,
              )}
            </div>
          )}

          {finished && scene.sources && (
            <ul className="shrink-0 space-y-1.5">
              {scene.sources.map((source, i) =>
                tick >= docAt + i * 5 ? (
                  <li
                    key={source.title}
                    className={`flex gap-2.5 rounded-xl border border-border px-2.5 py-1.5 text-[11px] leading-4 ${up} ${source.archived ? 'opacity-55' : ''}`}
                  >
                    <span
                      className={`flex size-5 shrink-0 items-center justify-center rounded-full text-[10px] font-bold ${iconStyles[source.archived ? 'idle' : 'running']}`}
                    >
                      {source.archived ? '–' : i + 1}
                    </span>
                    <span>
                      <b className="block">{source.title}</b>
                      <span className="text-muted-foreground">{source.note}</span>
                    </span>
                  </li>
                ) : null,
              )}
            </ul>
          )}
        </div>
      </div>

      <div className="m-3 mt-2 flex items-center gap-2 rounded-full border border-input p-1.5 pl-4">
        <p className="min-w-0 flex-1 truncate text-[13px]">
          {tick < SENT ? (
            <>
              {scene.prompt.slice(0, tick * 3)}
              <span className="animate-pulse text-primary">|</span>
            </>
          ) : (
            <span className="text-muted-foreground">Tulis pertanyaanmu</span>
          )}
        </p>
        <span
          aria-hidden="true"
          className="flex size-8 shrink-0 items-center justify-center rounded-full bg-primary text-primary-foreground"
        >
          <Send className="size-4" />
        </span>
      </div>
    </div>
  )
}

function Node({
  title,
  note,
  icon: Icon,
  state,
  badge,
  x,
  y,
  w,
}: {
  title: string
  note?: string
  icon: LucideIcon
  state: NodeState
  badge?: string
  x: number
  y: number
  w: number
}) {
  const lift = state === 'running' ? 50 : state === 'done' ? 26 : 14

  return (
    <div
      className="absolute transition-transform duration-500"
      style={{ left: x - w / 2, top: y, width: w, transform: `translateZ(${lift}px)` }}
    >
      {badge && (
        <span
          key={badge}
          className={`absolute -top-3 right-0 z-10 rounded-full px-2 py-0.5 text-[10px] font-semibold ${iconStyles[state]} ${pop}`}
        >
          {badge}
        </span>
      )}
      <div
        className={`flex min-h-24 flex-col items-center justify-center gap-1 rounded-2xl border-2 bg-card p-2 text-center ${cardStyles[state]}`}
      >
        <span className={`flex size-8 items-center justify-center rounded-xl ${iconStyles[state]}`}>
          <Icon className="size-4" />
        </span>
        <span className="font-heading text-xs leading-tight font-semibold">{title}</span>
        {note && <span className="text-[10px] leading-3.5 text-muted-foreground">{note}</span>}
      </div>
    </div>
  )
}

function FlowLink({ d, state }: { d: string; state: NodeState }) {
  return (
    <g fill="none" strokeWidth="3" strokeLinecap="round">
      <path
        d={d}
        stroke={state === 'idle' ? 'var(--border)' : 'var(--primary)'}
        strokeDasharray={state === 'running' ? '8 8' : undefined}
      />
      {state === 'running' && (
        <circle r="5" fill="var(--primary)">
          <animateMotion dur="1.1s" repeatCount="indefinite" path={d} />
        </circle>
      )}
    </g>
  )
}

// Grafik digambar sesuai lebar asli panel, jadi tulisan tidak ikut mengecil
function GraphView({ scene, tick, time }: ViewProps) {
  const box = useRef<HTMLDivElement>(null)
  const stage = useRef<HTMLDivElement>(null)
  const [width, setWidth] = useState(0)
  const { index, doneCount, end, answerAt, docAt } = time

  useEffect(() => {
    if (!box.current) return
    const observer = new ResizeObserver(([entry]) => {
      if (entry) setWidth(Math.min(entry.contentRect.width, 600))
    })
    observer.observe(box.current)
    return () => observer.disconnect()
  }, [])

  const count = scene.agents.length
  const finished = tick >= docAt
  const middle = width / 2
  const column = width / (count || 1)
  const nodeWidth = Math.max(Math.min(column - 8, 180), 0)
  const positions = scene.agents.map((_, i) => column * (i + 0.5))
  const output: NodeState = finished
    ? 'done'
    : tick >= (count ? end : answerAt)
      ? 'running'
      : 'idle'

  const tilt = (x: number, y: number) => {
    if (stage.current)
      stage.current.style.transform = `rotateX(${10 - y * 8}deg) rotateY(${x * 12}deg)`
  }
  const handleMove = (event: PointerEvent<HTMLDivElement>) => {
    if (event.pointerType !== 'mouse') return
    const rect = event.currentTarget.getBoundingClientRect()
    tilt(
      (event.clientX - rect.left) / rect.width - 0.5,
      (event.clientY - rect.top) / rect.height - 0.5,
    )
  }

  return (
    <div
      ref={box}
      onPointerMove={handleMove}
      onPointerLeave={() => tilt(0, 0)}
      className="flex size-full justify-center px-3 pt-12 perspective-[1300px]"
    >
      {width > 0 && (
        <div
          ref={stage}
          className="relative h-[400px] shrink-0 transition-transform duration-200 transform-3d"
          style={{ width, transform: 'rotateX(10deg)' }}
        >
          <svg viewBox={`0 0 ${width} 400`} className="absolute inset-0 size-full overflow-visible">
            {count === 0 && <FlowLink d={`M${middle} 96V304`} state={output} />}
            {positions.map((x, i) => (
              <g key={x}>
                <FlowLink
                  d={`M${middle} 96C${middle} 130 ${x} 116 ${x} 152`}
                  state={i < doneCount ? 'done' : i === index ? 'running' : 'idle'}
                />
                <FlowLink
                  d={`M${x} 248C${x} 288 ${middle} 266 ${middle} 304`}
                  state={finished ? 'done' : i < doneCount ? 'running' : 'idle'}
                />
              </g>
            ))}
          </svg>

          <Node
            title="OXII"
            note="Memahami dan membagi tugas"
            icon={Bot}
            state={finished ? 'done' : tick >= SENT ? 'running' : 'idle'}
            x={middle}
            y={0}
            w={Math.min(width, 250)}
          />

          {scene.agents.map((agent, i) => (
            <Node
              key={agent.name}
              title={agent.name}
              note={nodeWidth >= 120 ? agent.role : undefined}
              icon={agent.icon}
              state={i < doneCount ? 'done' : i === index ? 'running' : 'idle'}
              badge={i < doneCount ? 'Selesai' : i === index ? 'Bekerja' : undefined}
              x={positions[i] ?? 0}
              y={152}
              w={nodeWidth}
            />
          ))}

          <Node
            title={
              count === 0
                ? 'Jawaban langsung'
                : scene.doc
                  ? 'Dokumen rencana'
                  : 'Jawaban dan sumbernya'
            }
            note={
              count === 0
                ? 'Tidak perlu bantuan asisten'
                : `${doneCount} dari ${count} asisten selesai`
            }
            icon={scene.doc ? FileText : scene.sources ? BookOpen : count ? BarChart3 : Sparkles}
            state={output}
            x={middle}
            y={304}
            w={Math.min(width, 270)}
          />
        </div>
      )}
    </div>
  )
}

function AgentDetail({ agent, step }: { agent: Agent; step: number }) {
  const finished = step >= agent.steps.length
  const Icon = agent.icon

  return (
    <div key={agent.name} className="mx-auto flex max-w-[600px] flex-col gap-3 px-4 pt-12">
      <div
        className={`flex items-center gap-3 rounded-3xl border-2 bg-card p-3.5 ${up} ${cardStyles[finished ? 'done' : 'running']}`}
      >
        <span
          className={`flex size-12 shrink-0 animate-[oxii-float_3s_ease-in-out_infinite] items-center justify-center rounded-2xl ${iconStyles[finished ? 'done' : 'running']}`}
        >
          <Icon className="size-6" />
        </span>
        <div className="min-w-0 flex-1">
          <h4 className="font-heading text-[15px] leading-tight font-semibold">{agent.name}</h4>
          <p className="text-xs text-muted-foreground">{agent.role}</p>
          <div className="mt-2 h-1.5 overflow-hidden rounded-full bg-border">
            <div
              className="h-full origin-left bg-primary transition-transform duration-700"
              style={{ transform: `scaleX(${Math.max(step, 0) / 3})` }}
            />
          </div>
        </div>
      </div>

      {agent.steps.map(([kind, title, doing, result], i) => {
        const state: NodeState = i < step ? 'done' : i === step ? 'running' : 'idle'
        const KindIcon = kind === 'cari' ? Search : Zap
        const badge = state === 'done' ? 'Selesai' : state === 'idle' ? 'Antre' : 'Proses'

        return (
          <div
            key={title}
            className={`flex min-h-[72px] items-center gap-2.5 rounded-2xl border-2 bg-card px-3 py-2 transition-all duration-500 ${cardStyles[state]} ${state === 'running' ? 'scale-[1.02]' : state === 'idle' ? 'opacity-55' : ''}`}
          >
            <span
              className={`flex size-9 shrink-0 items-center justify-center rounded-xl ${iconStyles[state]}`}
            >
              <KindIcon className="size-4" />
            </span>
            <div className="min-w-0 flex-1">
              <p className="text-[13px] leading-tight font-semibold">{title}</p>
              <p className="mt-0.5 text-[11px] leading-4 text-muted-foreground">
                {state === 'done' ? result : doing}
              </p>
            </div>
            <span
              key={badge}
              className={`flex shrink-0 items-center gap-1 rounded-full px-2 py-1 text-[10px] font-semibold ${iconStyles[state]} ${pop}`}
            >
              {state === 'running' && <LoaderCircle className="size-3 animate-spin" />}
              {state === 'done' && <Check className="size-3" />}
              {badge}
            </span>
          </div>
        )
      })}
    </div>
  )
}

function WorkflowStage({ scene, tick, time }: ViewProps) {
  const { index, detail, step, end, answerAt, docAt } = time
  const count = scene.agents.length
  const agent = scene.agents[index]
  // Tahan asisten sebelumnya saat kembali ke grafik agar transisi mulus
  const shown = scene.agents[tick >= end ? count - 1 : detail ? index : Math.max(index - 1, 0)]
  const toast =
    tick < SENT
      ? null
      : tick >= docAt
        ? 'Semua sudah selesai'
        : tick >= answerAt
          ? 'Mengirim jawaban ke chat'
          : !count
            ? 'Pertanyaan mudah, dijawab langsung'
            : tick >= end
              ? 'OXII menyatukan hasilnya'
              : !agent
                ? 'Pertanyaan diterima'
                : detail
                  ? `${agent.name} bekerja`
                  : `Tugas diberikan ke ${agent.name}`
  const view = 'absolute inset-0 transition-all duration-500'

  return (
    <div className="relative min-h-0 flex-1 overflow-hidden">
      {toast && (
        <div className="absolute inset-x-0 top-2 z-20 flex justify-center px-3">
          <span
            key={toast}
            className={`truncate rounded-full border border-primary bg-card px-3 py-1 text-[11px] font-semibold shadow-lg ${pop}`}
          >
            {toast}
          </span>
        </div>
      )}
      <div
        className={`${view} ${detail ? 'pointer-events-none invisible scale-125 opacity-0' : ''}`}
      >
        <GraphView scene={scene} tick={tick} time={time} />
      </div>
      {shown && (
        <div
          className={`${view} ${detail ? '' : 'pointer-events-none invisible scale-75 opacity-0'}`}
        >
          <AgentDetail agent={shown} step={detail ? step : 3} />
        </div>
      )}
    </div>
  )
}

export function AuthWorkflowCarousel() {
  const { active, tick, reduced, paused, togglePause, select } = useDirector()
  const scene = scenarios[active] as Scenario
  const time = getTimeline(scene, tick)

  return (
    <section
      data-oxii
      aria-label="Contoh cara OXII bekerja"
      className="@container w-full max-w-[1100px]"
    >
      <style>{styles}</style>

      {/* Berdampingan kalau kolomnya lebar, bertumpuk kalau sempit */}
      <div className="flex flex-col gap-3 @[680px]:flex-row">
        <ChatPanel scene={scene} tick={tick} time={time} active={active} onSelect={select} />

        <div
          className={`flex h-[520px] flex-col overflow-hidden @[680px]:h-[540px] @[680px]:flex-1 ${panel}`}
        >
          <header className="flex items-start justify-between gap-2 px-4 pt-4">
            <div>
              <h3 className="font-heading text-lg font-semibold">Cara OXII Bekerja</h3>
              <p className="mt-0.5 text-xs text-muted-foreground">
                Asisten dipanggil sesuai kebutuhan
              </p>
            </div>
            {!reduced && (
              <button
                type="button"
                onClick={togglePause}
                aria-label={paused ? 'Lanjutkan animasi' : 'Jeda animasi'}
                className="flex size-9 shrink-0 items-center justify-center rounded-full border border-border hover:border-primary focus-visible:ring-2 focus-visible:ring-ring"
              >
                {paused ? <Play className="size-4" /> : <Pause className="size-4" />}
              </button>
            )}
          </header>
          <WorkflowStage key={scene.tab} scene={scene} tick={tick} time={time} />
        </div>
      </div>

      <p className="mt-2 text-center text-[11px] text-muted-foreground">
        Ini hanya contoh tampilan, bukan data usahamu.
      </p>
    </section>
  )
}

export default AuthWorkflowCarousel
