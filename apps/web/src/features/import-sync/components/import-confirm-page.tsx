'use client'

import { CheckCircle2, Loader2 } from 'lucide-react'
import Link from 'next/link'
import { useState } from 'react'

import { PageHeader } from '@/components/shared/page-header'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { useCurrentWorkspace, useIdempotencyKeyStore } from '@/features/workspace/hooks/use-workspace'

import { useConfirmImport, useImportPreview } from '../hooks/use-import-sync'
import {
  formatImportState,
  formatRowError,
  formatRowState,
  previewSummary,
} from '../lib/import-sync-format'

export function ImportConfirmPage({ importId }: { importId: string }) {
  const workspace = useCurrentWorkspace()
  const slug = workspace.data?.slug
  const previewQuery = useImportPreview(slug, importId, Boolean(slug))
  const confirmMutation = useConfirmImport(slug)
  const { getKey, clearKey } = useIdempotencyKeyStore()
  const [error, setError] = useState<string | null>(null)

  const preview = previewQuery.data

  async function handleConfirm() {
    if (!slug || !preview) return
    const signature = `confirm:${importId}`
    const key = getKey(signature)
    setError(null)
    try {
      await confirmMutation.mutateAsync({
        importId,
        expectedVersion: preview.version,
        idempotencyKey: key,
      })
      clearKey(signature)
    } catch (cause) {
      clearKey(signature)
      setError(cause instanceof Error ? cause.message : 'Konfirmasi impor gagal.')
    }
  }

  return (
    <main className="mx-auto flex w-full max-w-6xl flex-1 flex-col gap-6 px-4 py-8 sm:px-6">
      <PageHeader
        title="Konfirmasi impor"
        description="Terapkan baris valid dari pratinjau. Baris gagal tetap tersedia untuk diperbaiki."
        actions={
          <Button asChild variant="outline" size="sm" className="h-9 rounded-lg px-4">
            <Link href="/import-sync">Kembali ke impor</Link>
          </Button>
        }
      />

      <Card>
        <CardHeader>
          {preview ? (
            <div className="flex flex-wrap items-center justify-between gap-2">
              <CardTitle className="text-lg leading-none font-semibold tracking-tight">
                {preview.source_name ?? preview.import_id}
              </CardTitle>
              <Badge variant={preview.status === 'confirmed' ? 'default' : 'secondary'}>
                {formatImportState(preview.status)}
              </Badge>
            </div>
          ) : (
            <CardTitle className="text-lg leading-none font-semibold tracking-tight">
              Memuat pratinjau…
            </CardTitle>
          )}
          <CardDescription>{preview ? previewSummary(preview) : null}</CardDescription>
        </CardHeader>
        <CardContent className="space-y-3">
          {previewQuery.isLoading ? (
            <div
              role="status"
              className="flex items-center justify-center gap-2 py-6 text-sm text-muted-foreground"
            >
              <Loader2 aria-hidden="true" className="size-4 animate-spin" />
              <span>Memuat pratinjau tersimpan…</span>
            </div>
          ) : preview ? (
            <>
              <div className="space-y-1">
                {preview.rows.map((row) => (
                  <div
                    key={row.row_number}
                    className="flex flex-wrap items-center justify-between gap-2 rounded-lg border bg-background px-3 py-2 text-xs"
                    data-testid={`confirm-row-${row.row_number}`}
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
                        {formatRowState(row.state)}
                      </Badge>
                    </span>
                  </div>
                ))}
              </div>
              {error ? <p className="text-xs text-destructive">{error}</p> : null}
              {preview.status === 'validated' ? (
                <Button
                  onClick={handleConfirm}
                  disabled={confirmMutation.isPending || !slug}
                  className="h-9 rounded-lg px-4"
                  data-testid="confirm-import-button"
                >
                  {confirmMutation.isPending ? (
                    <Loader2 aria-hidden="true" className="mr-1.5 size-4 animate-spin" />
                  ) : (
                    <CheckCircle2 aria-hidden="true" className="mr-1.5 size-4" />
                  )}
                  Terapkan baris valid (v{preview.version})
                </Button>
              ) : null}
            </>
          ) : (
            <p className="py-4 text-center text-sm text-muted-foreground">
              Pratinjau tidak ditemukan untuk bisnis ini.
            </p>
          )}
        </CardContent>
      </Card>
    </main>
  )
}
