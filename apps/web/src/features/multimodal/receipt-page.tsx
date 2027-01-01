'use client'

import { useState, useRef } from 'react'
import { useMutation, useQuery } from '@tanstack/react-query'
import Link from 'next/link'
import { ArrowLeft, ScanLine, ReceiptText, RefreshCw } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { useCurrentWorkspace } from '@/features/workspace/hooks/use-workspace'
import { bffRequest } from '@/lib/api/bff-client'
import { checkUpload } from '@/features/uploads/components/upload-policy'
import { receipt, history, type Receipt } from './schema'

const rupiah = new Intl.NumberFormat('id-ID', {
  style: 'currency',
  currency: 'IDR',
  maximumFractionDigits: 0,
})
export function ReceiptPage({ corrections = false }: { corrections?: boolean }) {
  const workspace = useCurrentWorkspace()
  const slug = workspace.data?.workspace_slug
  if (!slug)
    return (
      <main className="p-8">
        {workspace.isLoading ? (
          'Memuat bisnis…'
        ) : (
          <Button onClick={() => workspace.refetch()}>Coba lagi</Button>
        )}
      </main>
    )
  return <Receipts slug={slug} corrections={corrections} key={slug} />
}

function Receipts({ slug, corrections }: { slug: string; corrections: boolean }) {
  const url = '/bff/multimodal?' + new URLSearchParams({ workspace_slug: slug })
  const query = useQuery({
    queryKey: ['receipts', slug],
    queryFn: async () => history.parse(await bffRequest(url)).receipts,
  })
  const [selected, select] = useState('')
  const [invalid, setInvalid] = useState('')
  const input = useRef<HTMLInputElement>(null)
  const upload = useMutation({
    mutationFn: async ({ file, key }: { file: File; key: string }) => {
      const body = new FormData()
      body.set('file', file)
      return receipt.parse(
        await bffRequest(url, { method: 'POST', body, headers: { 'Idempotency-Key': key } }),
      )
    },
    onSuccess: async (row) => {
      select(row.document_id)
      if (input.current) input.current.value = ''
      await query.refetch()
    },
  })
  const rows = query.data ?? []
  const active = rows.find((row) => row.document_id === selected) ?? rows[0]
  return (
    <main className="mx-auto w-full max-w-6xl px-5 py-8 md:px-10">
      <header className="mb-7 flex items-center justify-between gap-3">
        <h1 className="font-heading text-2xl font-bold tracking-tight sm:text-3xl">
          {corrections ? 'Koreksi nota' : 'Pindai nota'}
        </h1>
        <Button asChild variant="outline">
          <Link href={corrections ? '/multimodal' : '/finance'}>
            <ArrowLeft />
            Kembali
          </Link>
        </Button>
      </header>
      <div className="grid items-start gap-5 lg:grid-cols-[minmax(0,1.4fr)_minmax(0,1fr)]">
        <div className="min-w-0 space-y-5">
          {!corrections && (
            <section className="rounded-xl border bg-card p-5 sm:p-6">
              <h2 className="mb-3 text-lg font-semibold">Unggah foto</h2>
              <Label
                htmlFor="receipt-file"
                className="flex cursor-pointer flex-col items-center gap-2 rounded-lg border border-dashed bg-muted/30 p-6 text-center"
              >
                <ScanLine className="mb-2 size-8 text-primary" />
                Foto nota
                <span aria-hidden className="text-xs font-normal text-muted-foreground">
                  JPEG atau PNG hingga 4 MiB
                </span>
              </Label>
              <Input
                ref={input}
                id="receipt-file"
                aria-label="Foto nota"
                className="mt-3"
                type="file"
                disabled={upload.isPending}
                accept="image/jpeg,image/png"
                onChange={(event) => {
                  const file = event.target.files?.[0]
                  upload.reset()
                  if (!file) return
                  const valid = checkUpload(file)
                  if (!valid.ok || !['image/jpeg', 'image/png'].includes(file.type)) {
                    setInvalid('Pilih foto JPEG atau PNG yang tidak kosong, maksimal 4 MiB.')
                    return
                  }
                  setInvalid('')
                  upload.mutate({ file, key: crypto.randomUUID() })
                }}
              />
              <p className="mt-3 text-sm text-muted-foreground">
                Pastikan nama toko dan baris TOTAL terbaca jelas. Foto diproses di server OXII tanpa
                disimpan.
              </p>
              {invalid && <p role="alert">{invalid}</p>}
              {upload.isPending && <p role="status">Membaca nota…</p>}
              {upload.isError && (
                <div role="alert">
                  Nota belum terbaca. Periksa foto atau coba lagi.
                  <Button
                    variant="link"
                    onClick={() => upload.variables && upload.mutate(upload.variables)}
                  >
                    Coba lagi
                  </Button>
                </div>
              )}
            </section>
          )}
          {active && (
            <Editor
              key={active.document_id + ':' + active.version}
              row={active}
              slug={slug}
              refresh={() => query.refetch()}
            />
          )}
          {!active && corrections && !query.isLoading && (
            <Button asChild>
              <Link href="/multimodal">Unggah nota</Link>
            </Button>
          )}
        </div>
        <section className="rounded-xl border bg-card">
          <header className="flex items-center justify-between p-5">
            <h2 className="text-lg font-semibold">Riwayat nota</h2>
            <Button
              size="icon"
              variant="ghost"
              aria-label="Muat ulang"
              onClick={() => query.refetch()}
            >
              <RefreshCw />
            </Button>
          </header>
          {query.isError ? (
            <p role="alert" className="p-5">
              Riwayat belum dapat dimuat.
            </p>
          ) : !rows.length ? (
            <p className="px-5 pb-5 text-sm text-muted-foreground">
              {query.isLoading ? 'Memuat…' : 'Belum ada nota.'}
            </p>
          ) : null}
          {rows.map((row) => (
            <button
              key={row.document_id}
              type="button"
              onClick={() => select(row.document_id)}
              aria-current={active?.document_id === row.document_id}
              className="flex w-full items-center gap-3 border-t p-4 text-left hover:bg-muted aria-current:bg-accent"
            >
              <ReceiptText className="size-5 shrink-0" />
              <span className="min-w-0 flex-1 truncate text-sm font-medium">
                {row.merchant}
                <span className="block text-xs text-muted-foreground">
                  {new Date(row.created_at).toLocaleDateString('id-ID')} · Versi {row.version}
                </span>
              </span>
              <span className="text-sm font-semibold">{rupiah.format(row.total)}</span>
            </button>
          ))}
          {!corrections && rows.length > 0 && (
            <Button asChild variant="link">
              <Link href="/documents/corrections">Koreksi nota</Link>
            </Button>
          )}
        </section>
      </div>
    </main>
  )
}

function Editor({
  row,
  slug,
  refresh,
}: {
  row: Receipt
  slug: string
  refresh: () => Promise<unknown>
}) {
  const [merchant, setMerchant] = useState(row.merchant)
  const [total, setTotal] = useState(String(row.total))
  const previous = useRef({ signature: '', key: '' })
  const save = useMutation({
    mutationFn: async () => {
      const body = {
        document_id: row.document_id,
        expected_version: row.version,
        workspace_slug: slug,
        merchant: merchant.trim(),
        total: Number(total),
      }
      const signature = JSON.stringify(body)
      if (previous.current.signature !== signature)
        previous.current = { signature, key: crypto.randomUUID() }
      return receipt.parse(
        await bffRequest('/bff/multimodal', {
          method: 'POST',
          headers: { 'Idempotency-Key': previous.current.key },
          body,
        }),
      )
    },
    onSuccess: async () => {
      await refresh()
    },
  })
  return (
    <form
      onSubmit={(event) => {
        event.preventDefault()
        if (!save.isPending) save.mutate()
      }}
      className="space-y-4 rounded-xl border bg-card p-5 sm:p-6"
    >
      <h2 className="text-lg font-semibold">Pratinjau nota</h2>
      <div className="rounded-lg bg-muted/50 p-4">
        <p className="text-sm break-words">{merchant}</p>
        <strong data-testid="receipt-total" className="text-xl">
          {rupiah.format(Number(total))}
        </strong>
        <p className="mt-2 text-xs text-muted-foreground">
          Keyakinan pembacaan {row.confidence}% · Belum dibukukan
        </p>
      </div>
      <Label htmlFor="merchant">Nama toko</Label>
      <Input
        id="merchant"
        maxLength={150}
        required
        value={merchant}
        onChange={(e) => setMerchant(e.target.value)}
      />
      <Label htmlFor="total">Total (Rp)</Label>
      <Input
        id="total"
        type="number"
        min={1}
        max={999999999999}
        required
        value={total}
        onChange={(e) => setTotal(e.target.value)}
      />
      <Button
        disabled={
          save.isPending ||
          !merchant.trim() ||
          (merchant.trim() === row.merchant && Number(total) === row.total)
        }
      >
        Simpan koreksi
      </Button>
      {save.isError && (
        <p role="alert">Koreksi gagal. Muat ulang untuk memeriksa versi terakhir.</p>
      )}
      {(row.corrected_at || save.isSuccess) &&
        merchant === row.merchant &&
        Number(total) === row.total && <p role="status">Koreksi tersimpan.</p>}
    </form>
  )
}
