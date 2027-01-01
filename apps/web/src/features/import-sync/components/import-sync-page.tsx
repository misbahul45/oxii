'use client'

import { FileUp, Loader2, Play } from 'lucide-react'
import Link from 'next/link'
import { useState } from 'react'

import { PageHeader } from '@/components/shared/page-header'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'
import {
  useCurrentWorkspace,
  useIdempotencyKeyStore,
} from '@/features/workspace/hooks/use-workspace'

import { useImportList, usePreviewImport } from '../hooks/use-import-sync'
import {
  defaultMapping,
  formatImportState,
  formatRowError,
  formatTimestamp,
  parseCsv,
  previewSummary,
} from '../lib/import-sync-format'
import type { ImportPreview } from '../schemas/import-sync.schema'

const SAMPLE_CSV = 'sku,name,price\nSKU-101,Kopi Susu,15000\nSKU-102,Teh Manis,10000'

export function ImportSyncPage() {
  const workspace = useCurrentWorkspace()
  const slug = workspace.data?.slug
  const listQuery = useImportList(slug, Boolean(slug))
  const previewMutation = usePreviewImport(slug)
  const { getKey, clearKey } = useIdempotencyKeyStore()
  const [sourceName, setSourceName] = useState('catalog.csv')
  const [csv, setCsv] = useState('')
  const [preview, setPreview] = useState<ImportPreview | null>(null)
  const [error, setError] = useState<string | null>(null)

  const imports = listQuery.data?.items ?? []

  async function handlePreview() {
    if (!slug) return
    setPreview(null)
    let parsed
    try {
      parsed = parseCsv(csv.trim())
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'CSV tidak valid.')
      return
    }
    if (parsed.rows.length === 0) {
      setError('Berkas CSV kosong atau tidak terbaca.')
      return
    }
    const signature = JSON.stringify([slug, sourceName, csv])
    const key = getKey(signature)
    setError(null)
    try {
      const result = await previewMutation.mutateAsync({
        body: {
          source_name: sourceName.trim() || 'catalog.csv',
          mapping: defaultMapping(parsed.columns),
          rows: parsed.rows,
        },
        idempotencyKey: key,
      })
      clearKey(signature)
      setPreview(result)
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Pratinjau gagal.')
    }
  }

  return (
    <main className="mx-auto flex w-full max-w-6xl flex-1 flex-col gap-6 px-4 py-8 sm:px-6">
      <PageHeader
        title="Impor & Sinkronisasi"
        description="Periksa baris impor SKU. Pratinjau memisahkan konflik sebelum penerapan, lalu Anda dapat mengonfirmasi impor sebagian."
      />

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-lg leading-none font-semibold tracking-tight">
            <FileUp aria-hidden="true" className="size-4 text-muted-foreground" />
            Pratinjau impor SKU
          </CardTitle>
          <CardDescription>
            Tempel isi CSV dengan baris header (kolom sku, name, price). Pratinjau tersimpan dan
            dapat dibaca ulang sebelum diterapkan.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-3">
          <div className="space-y-2">
            <Label htmlFor="source-name">Nama sumber</Label>
            <Input
              id="source-name"
              value={sourceName}
              disabled={previewMutation.isPending}
              onChange={(event) => {
                setPreview(null)
                setSourceName(event.target.value)
              }}
              maxLength={200}
            />
          </div>
          <div className="space-y-2">
            <Label htmlFor="csv-input">Isi CSV</Label>
            <Textarea
              id="csv-input"
              value={csv}
              disabled={previewMutation.isPending}
              onChange={(event) => {
                setPreview(null)
                setCsv(event.target.value)
              }}
              placeholder={SAMPLE_CSV}
              className="min-h-36 font-mono text-xs"
            />
          </div>
          {error ? <p className="text-xs text-destructive">{error}</p> : null}
          <Button
            onClick={handlePreview}
            disabled={previewMutation.isPending || !slug}
            className="h-9 rounded-lg px-4"
          >
            {previewMutation.isPending ? (
              <Loader2 aria-hidden="true" className="mr-1.5 size-4 animate-spin" />
            ) : (
              <Play aria-hidden="true" className="mr-1.5 size-4" />
            )}
            Pratinjau baris
          </Button>
        </CardContent>
      </Card>

      {preview ? (
        <Card data-testid="import-preview">
          <CardHeader>
            <div className="flex flex-wrap items-center justify-between gap-2">
              <CardTitle className="text-lg leading-none font-semibold tracking-tight">
                Pratinjau {preview.source_name}
              </CardTitle>
              <Badge variant={preview.status === 'validated' ? 'default' : 'secondary'}>
                {formatImportState(preview.status)}
              </Badge>
            </div>
            <CardDescription>{previewSummary(preview)}</CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            <div className="space-y-1">
              {preview.rows.map((row) => (
                <div
                  key={row.row_number}
                  className="flex flex-wrap items-center justify-between gap-2 rounded-lg border bg-background px-3 py-2 text-xs"
                  data-testid={`import-row-${row.row_number}`}
                >
                  <span className="font-medium">
                    Baris {row.row_number}: {row.source_key ?? '(tanpa SKU)'}
                  </span>
                  <span className="flex flex-wrap items-center gap-2">
                    {row.validation_errors.map((code) => (
                      <Badge key={code} variant="outline">
                        {formatRowError(code)}
                      </Badge>
                    ))}
                    <Badge
                      variant={
                        row.state === 'valid' || row.state === 'applied' ? 'default' : 'secondary'
                      }
                    >
                      {row.state}
                    </Badge>
                  </span>
                </div>
              ))}
            </div>
            {preview.status === 'validated' ? (
              <Button asChild size="sm" className="h-9 rounded-lg px-4">
                <Link href={`/imports/${preview.import_id}/confirm`}>
                  Konfirmasi impor sebagian
                </Link>
              </Button>
            ) : null}
          </CardContent>
        </Card>
      ) : null}

      <Card>
        <CardHeader>
          <CardTitle className="text-lg leading-none font-semibold tracking-tight">
            Riwayat impor
          </CardTitle>
          <CardDescription>Pratinjau yang tersimpan untuk bisnis ini.</CardDescription>
        </CardHeader>
        <CardContent className="space-y-2">
          {listQuery.isLoading ? (
            <div
              role="status"
              className="flex items-center justify-center gap-2 py-6 text-sm text-muted-foreground"
            >
              <Loader2 aria-hidden="true" className="size-4 animate-spin" />
              <span>Memuat riwayat impor…</span>
            </div>
          ) : imports.length === 0 ? (
            <p className="py-4 text-center text-sm text-muted-foreground">
              Belum ada impor. Pratinjau pertama akan muncul di sini.
            </p>
          ) : (
            imports.map((item) => (
              <div
                key={item.import_id}
                className="flex flex-wrap items-center justify-between gap-2 rounded-lg border bg-background px-3 py-2 text-xs"
              >
                <Link
                  href={`/imports/${item.import_id}/confirm`}
                  className="font-medium underline-offset-4 hover:underline"
                >
                  {item.source_name ?? item.import_id}
                </Link>
                <span className="flex items-center gap-2 text-muted-foreground">
                  <Badge variant="secondary">{formatImportState(item.state)}</Badge>
                  <span>v{item.version}</span>
                  <span>{formatTimestamp(item.updated_at)}</span>
                </span>
              </div>
            ))
          )}
        </CardContent>
      </Card>
    </main>
  )
}
