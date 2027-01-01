'use client'

import { useMutation, useQuery } from '@tanstack/react-query'
import { ArrowLeft, CheckCircle2, RefreshCw } from 'lucide-react'
import Link from 'next/link'
import { useRef, useState } from 'react'
import { Button } from '@/components/ui/button'
import { useCurrentWorkspace } from '@/features/workspace/hooks/use-workspace'
import { bffRequest } from '@/lib/api/bff-client'
import { CommandFields } from './command-fields'
import {
  businessData,
  collectionFor,
  recordId,
  recordName,
  rowsOf,
  type BusinessData,
} from './records'
import { Details, RecordList } from './record-list'
import { actions, titles, type Operation } from './routes'

export function OperationsPage({ operation, target }: { operation: string; target?: string }) {
  const workspace = useCurrentWorkspace()
  const slug = workspace.data?.workspace_slug
  const row = actions.find((item) => item.id === operation)
  if (!slug || !row)
    return (
      <main className="p-8">
        {workspace.isLoading ? (
          'Memuat usaha…'
        ) : (
          <Button onClick={() => workspace.refetch()}>Muat ulang usaha</Button>
        )}
      </main>
    )
  return (
    <Workspace
      key={[slug, operation, target].join(':')}
      slug={slug}
      name={workspace.data?.name ?? slug}
      operation={row}
      target={target}
    />
  )
}

function Workspace({
  slug,
  name,
  operation,
  target,
}: {
  slug: string
  name: string
  operation: Operation
  target?: string
}) {
  const area = operation.area
  const query = useQuery({
    queryKey: ['business-operations', slug, area],
    queryFn: async () =>
      businessData.parse(
        await bffRequest<unknown>(
          '/bff/operations?' + new URLSearchParams({ area, workspace_slug: slug }),
          { redirectOnUnauthorized: true },
        ),
      ),
  })
  const [formVersion, resetForm] = useState(0)
  const previous = useRef<{ signature: string; key: string } | null>(null)
  const mutation = useMutation({
    mutationFn: async (fields: BusinessData) => {
      const body = { operation: operation.id, target, values: { ...fields, workspace_slug: slug } }
      const signature = JSON.stringify(body)
      if (previous.current?.signature !== signature)
        previous.current = { signature, key: crypto.randomUUID() }
      const result = businessData.parse(
        await bffRequest<unknown>('/bff/operations', {
          method: 'POST',
          body,
          headers: { 'Idempotency-Key': previous.current.key },
          redirectOnUnauthorized: true,
        }),
      )
      previous.current = null
      return result
    },
    onSuccess: async () => {
      resetForm((n) => n + 1)
      await query.refetch()
    },
  })
  const data = query.data
  const collection = collectionFor(operation)
  const selected =
    data && target
      ? rowsOf(data, collection).find((row) => recordId(row, collection) === target)
      : undefined
  const links = actions.filter((row) => row.group === operation.group && !row.page.includes('{'))
  const busy = mutation.isPending || query.isFetching
  return (
    <main className="mx-auto w-full max-w-[1440px] min-w-0 px-4 py-7 sm:px-8 lg:px-11 lg:py-10">
      <header className="mb-6 flex items-center justify-between gap-3">
        <div>
          <h1 className="font-heading text-2xl font-bold tracking-tight sm:text-[32px]">
            {titles[operation.group]}
          </h1>
          <p className="mt-2 text-sm text-muted-foreground">{name}</p>
        </div>
        {target ? (
          <Button variant="outline" asChild>
            <Link href={links[0]?.page ?? '/dashboard'}>
              <ArrowLeft />
              Kembali
            </Link>
          </Button>
        ) : (
          <Button variant="outline" disabled={busy} onClick={() => query.refetch()}>
            <RefreshCw className={query.isFetching ? 'animate-spin' : ''} />
            <span className="sr-only sm:not-sr-only">Muat ulang</span>
          </Button>
        )}
      </header>
      {links.length > 1 && !target ? (
        <nav className="mb-5 flex flex-wrap gap-2" aria-label="Pilihan kegiatan">
          {links.map((link) => (
            <Link
              className="rounded-md border px-3 py-2 text-sm font-medium aria-current:border-primary aria-current:bg-primary/10"
              key={link.id}
              aria-current={link.id === operation.id ? 'page' : undefined}
              href={link.page}
            >
              {link.label}
            </Link>
          ))}
        </nav>
      ) : null}
      {query.isLoading ? <p role="status">Memuat data…</p> : null}
      {query.isError ? (
        <div role="alert" className="rounded-lg border p-5">
          Data usaha belum dapat dimuat.{' '}
          <Button variant="link" onClick={() => query.refetch()}>
            Coba lagi
          </Button>
        </div>
      ) : null}
      {data ? (
        <div className="grid items-start gap-6 xl:grid-cols-[minmax(0,1.15fr)_minmax(0,1fr)]">
          <div className="min-w-0 space-y-4">
            {mutation.isSuccess ? (
              <section role="status" className="space-y-4 rounded-lg border bg-card p-5">
                <h2 className="flex items-center gap-2 font-semibold">
                  <CheckCircle2 className="size-5" />
                  Hasil {operation.label.toLowerCase()}
                </h2>
                <Details data={mutation.data} />
              </section>
            ) : null}
            {target && !selected && !mutation.isSuccess ? (
              <p role="alert">Data tidak ditemukan di bisnis ini.</p>
            ) : null}
            {(!target || selected) && !(target && mutation.isSuccess) ? (
              <section className="rounded-lg border bg-card p-5 sm:p-6">
                <h2 className="mb-4 font-heading text-lg font-semibold">{operation.label}</h2>
                {selected ? (
                  <div className="mb-5 space-y-3 rounded-md bg-muted/50 p-4">
                    <strong className="text-sm">{recordName(selected)}</strong>
                    <Details data={selected} />
                  </div>
                ) : null}
                <CommandFields
                  key={formVersion}
                  operation={operation}
                  data={data}
                  selected={selected}
                  busy={busy || query.isError}
                  submit={(fields) => mutation.mutate(fields)}
                />
                {mutation.isError ? (
                  <p role="alert" className="mt-3 text-sm text-destructive">
                    {mutation.error.message}
                  </p>
                ) : null}
              </section>
            ) : null}
          </div>
          <RecordList data={data} operation={operation} />
        </div>
      ) : null}
    </main>
  )
}
