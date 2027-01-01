'use client'

import { useQuery, useMutation } from '@tanstack/react-query'
import {
  ArrowLeft,
  ArrowUpRight,
  BookOpen,
  ChartNoAxesCombined,
  Check,
  ChevronRight,
  ListChecks,
} from 'lucide-react'
import Link from 'next/link'
import { Button } from '@/components/ui/button'
import { Switch } from '@/components/ui/switch'
import { bffRequest } from '@/lib/api/bff-client'
import { inboxSchema, type Change } from './schema'

const sections = {
  actions: {
    label: 'Tindakan',
    description: 'Usulan dan hasil eksekusi',
    href: '/action-center',
    icon: ListChecks,
  },
  knowledge: {
    label: 'Pengetahuan',
    description: 'Penerbitan dan arsip dokumen',
    href: '/knowledge',
    icon: BookOpen,
  },
  signals: {
    label: 'Sinyal usaha',
    description: 'Tinjauan kinerja usaha',
    href: '/proactive-intelligence',
    icon: ChartNoAxesCombined,
  },
}
const categories = ['actions', 'knowledge', 'signals'] as const
const date = new Intl.DateTimeFormat('id-ID', { dateStyle: 'long' })
const time = new Intl.DateTimeFormat('id-ID', { hour: '2-digit', minute: '2-digit' })

export function Inbox({ slug }: { slug: string }) {
  const query = useQuery({
    queryKey: ['notifications', slug],
    queryFn: async () =>
      inboxSchema.parse(
        await bffRequest<unknown>(
          '/bff/notifications?' + new URLSearchParams({ workspace_slug: slug }),
          { redirectOnUnauthorized: true },
        ),
      ),
  })
  const mutation = useMutation({
    mutationFn: ({ body, key }: { body: Change; key: string }) =>
      bffRequest('/bff/notifications', {
        method: 'POST',
        body,
        headers: { 'Idempotency-Key': key },
        redirectOnUnauthorized: true,
      }),
    onSuccess: async () => {
      await query.refetch()
    },
  })
  const save = (body: Change) => mutation.mutate({ body, key: crypto.randomUUID() })
  const data = query.data
  const blocked = mutation.isPending || query.isFetching || query.isError
  return (
    <main className="px-4 py-7 sm:px-8 lg:px-11 lg:py-10">
      <header className="mb-6 flex items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight sm:text-[32px]">Pemberitahuan</h1>
          <p className="mt-2 text-sm text-muted-foreground" suppressHydrationWarning>
            {date.format(new Date())}
          </p>
        </div>
        <Link href="/dashboard" className="flex items-center gap-2 text-sm font-semibold">
          <ArrowLeft size={18} />
          Kembali
        </Link>
      </header>
      {query.isLoading && <p role="status">Memuat pemberitahuan…</p>}
      {(query.isError || mutation.isError) && (
        <div role="alert" className="mb-4 flex items-center gap-3 text-sm">
          {query.isError ? 'Pemberitahuan belum dapat dimuat.' : 'Perubahan belum terkonfirmasi.'}
          <Button
            variant="outline"
            onClick={() => {
              mutation.reset()
              void query.refetch()
            }}
          >
            Coba lagi
          </Button>
        </div>
      )}
      {data && (
        <div className="grid items-start gap-6 lg:grid-cols-[minmax(0,2fr)_minmax(285px,1fr)]">
          <section
            aria-label="Daftar pemberitahuan"
            className="rounded-lg border px-4 py-3 sm:px-6"
          >
            <div
              className="flex items-center justify-between text-sm text-muted-foreground"
              role="status"
            >
              {data.unread ? data.unread + ' belum dibaca' : 'Semua sudah dibaca'}
            </div>
            {data.items.length === 0 && (
              <p className="py-10 text-center text-sm">Belum ada pemberitahuan untuk usaha ini.</p>
            )}
            <ul className="divide-y">
              {data.items.map((item) => {
                const section = sections[item.category]
                const Icon = section.icon
                const unread = item.status === 'unread'
                const content = (
                  <>
                    <Icon size={21} className="shrink-0" />
                    <span className="min-w-0 flex-1">
                      <span className={unread ? 'font-semibold' : 'font-medium'}>{item.title}</span>
                      <span className="mt-1 block text-sm text-muted-foreground">
                        {section.description}
                      </span>
                    </span>
                    <time
                      className="text-xs text-muted-foreground"
                      dateTime={item.created_at}
                      title={date.format(new Date(item.created_at))}
                    >
                      {time.format(new Date(item.created_at))}
                    </time>
                    {unread ? <Check size={16} /> : <ChevronRight size={16} />}
                  </>
                )
                const style =
                  'flex w-full items-center gap-3 rounded-md px-1 py-6 text-left text-sm hover:bg-muted sm:gap-5 sm:px-2 sm:text-base'
                return (
                  <li key={item.id}>
                    {unread ? (
                      <button
                        className={style}
                        disabled={blocked}
                        onClick={() =>
                          save({ workspace_slug: slug, notice_id: item.id, version: item.version })
                        }
                      >
                        <span className="sr-only">Tandai dibaca</span>
                        {content}
                      </button>
                    ) : (
                      <Link className={style} href={section.href}>
                        {content}
                      </Link>
                    )}
                  </li>
                )
              })}
            </ul>
          </section>
          <aside className="grid gap-5">
            <section className="grid gap-5 rounded-lg border p-6">
              <h2 className="text-xl font-bold tracking-tight">Tindak lanjut</h2>
              {categories.map((category) => {
                const entry = sections[category]
                return (
                  <Link className="group" key={category} href={entry.href}>
                    <span className="flex items-center justify-between font-semibold group-hover:underline">
                      {entry.label}
                      <ArrowUpRight size={18} />
                    </span>
                    <span className="mt-1 block text-sm text-muted-foreground">
                      {entry.description}
                    </span>
                  </Link>
                )
              })}
            </section>
            <section className="grid gap-4 rounded-lg border p-6">
              <h2 className="text-lg font-semibold">Preferensi pemberitahuan</h2>
              {categories.map((category) => {
                const enabled = data.categories.includes(category)
                return (
                  <label key={category} className="flex items-center justify-between gap-2 text-sm">
                    {sections[category].label}
                    <Switch
                      aria-label={sections[category].label}
                      checked={enabled}
                      disabled={blocked}
                      onCheckedChange={(checked) =>
                        save({
                          workspace_slug: slug,
                          version: data.version,
                          categories: checked
                            ? [...data.categories, category]
                            : data.categories.filter((c) => c !== category),
                        })
                      }
                    />
                  </label>
                )
              })}
            </section>
          </aside>
        </div>
      )}
    </main>
  )
}
