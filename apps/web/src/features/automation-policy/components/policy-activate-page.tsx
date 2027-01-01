'use client'

import Link from 'next/link'
import { useRef, useState } from 'react'
import { toast } from 'sonner'

import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader } from '@/components/ui/card'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { Label } from '@/components/ui/label'
import { Skeleton } from '@/components/ui/skeleton'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import { Textarea } from '@/components/ui/textarea'

import { PolicyApiError } from '../api/policy.api'
import {
  useActivatePolicyRevisionMutation,
  usePolicyOverview,
} from '../hooks/use-automation-policy'
import {
  formatMoney,
  formatPolicyErrorMessage,
  formatPolicyStatus,
  formatPolicyTimestamp,
} from '../lib/policy-format'
import type { PolicyVersion } from '../schemas/policy.schema'
import { PolicyNav } from './policy-nav'

const PAGE_SIZE = 50

type PolicyActivatePageProps = {
  policyId?: string
}

export function PolicyActivatePage({ policyId }: PolicyActivatePageProps) {
  const [offset, setOffset] = useState(0)
  const overviewQuery = usePolicyOverview({ limit: PAGE_SIZE, offset })
  const activateMutation = useActivatePolicyRevisionMutation()
  const [selectedRevision, setSelectedRevision] = useState<PolicyVersion | null>(null)
  const [reason, setReason] = useState('')
  const [actionError, setActionError] = useState<string | null>(null)
  const retryKeyRef = useRef<{ fingerprint: string; key: string } | null>(null)

  const data = overviewQuery.data
  const policy = data?.policy ?? null
  const total = data?.total ?? 0
  const effectivePolicyId = policyId ?? policy?.id ?? null
  const idMismatch = Boolean(policyId && policy && policy.id !== policyId)
  const activatableItems = (data?.items ?? []).filter(
    (item) => item.status === 'draft' || item.status === 'paused',
  )
  const hasPrev = offset > 0
  const hasNext = offset + PAGE_SIZE < total

  function closeDialog() {
    setSelectedRevision(null)
    setReason('')
    setActionError(null)
    retryKeyRef.current = null
  }

  function resolveRetryKey(fingerprint: string): string {
    if (retryKeyRef.current?.fingerprint === fingerprint) {
      return retryKeyRef.current.key
    }
    const key = crypto.randomUUID()
    retryKeyRef.current = { fingerprint, key }
    return key
  }

  async function handleConfirmActivate() {
    if (!selectedRevision || !effectivePolicyId || !policy) return
    setActionError(null)
    const payload = {
      revision_id: selectedRevision.id,
      expected_version: policy.version,
      reason: reason.trim() ? reason.trim() : undefined,
    }
    const idempotencyKey = resolveRetryKey(JSON.stringify({ effectivePolicyId, ...payload }))
    try {
      const result = await activateMutation.mutateAsync({
        policyId: effectivePolicyId,
        input: payload,
        idempotencyKey,
      })
      toast.success(
        `Revisi #${result.revision.revision_number} aktif. Revisi sebelumnya tetap dapat diaudit.`,
      )
      closeDialog()
    } catch (error) {
      if (error instanceof PolicyApiError && error.status === 409) {
        retryKeyRef.current = null
        await overviewQuery.refetch()
      }
      const message =
        error instanceof PolicyApiError
          ? formatPolicyErrorMessage(error.code, error.status)
          : 'Gagal mengaktifkan revisi kebijakan.'
      setActionError(message)
      toast.error(message)
    }
  }

  return (
    <main className="mx-auto flex w-full max-w-6xl flex-col gap-6 px-4 py-6 sm:px-6">
      <header className="flex flex-col gap-2">
        <h1 className="type-page-heading text-foreground">Aktivasi Revisi Kebijakan</h1>
        <p className="text-sm text-muted-foreground">
          Aktifkan revisi draf atau jeda. Evaluasi baru memakai revisi aktif sementara keputusan
          lama tetap tersimpan untuk audit.
        </p>
      </header>

      <PolicyNav activePolicyId={effectivePolicyId} />

      {overviewQuery.isLoading ? (
        <div role="status" aria-live="polite" className="flex flex-col gap-3">
          <Skeleton className="h-24 w-full" />
          <Skeleton className="h-40 w-full" />
        </div>
      ) : overviewQuery.isError ? (
        <Alert variant="destructive" role="alert">
          <AlertTitle>Gagal memuat daftar revisi</AlertTitle>
          <AlertDescription className="flex flex-col gap-3">
            <span>
              {overviewQuery.error instanceof PolicyApiError
                ? formatPolicyErrorMessage(overviewQuery.error.code, overviewQuery.error.status)
                : 'Layanan kebijakan tidak dapat dijangkau saat ini.'}
            </span>
            <div className="flex flex-wrap gap-2">
              <Button
                type="button"
                variant="outline"
                size="sm"
                onClick={() => overviewQuery.refetch()}
              >
                Muat ulang
              </Button>
              {overviewQuery.error instanceof PolicyApiError &&
              overviewQuery.error.status === 401 ? (
                <Button variant="default" size="sm" asChild>
                  <Link
                    href={`/login?next=${encodeURIComponent(
                      effectivePolicyId
                        ? `/automation/policies/${effectivePolicyId}/activate`
                        : '/automation-policy',
                    )}`}
                  >
                    Masuk kembali
                  </Link>
                </Button>
              ) : null}
            </div>
          </AlertDescription>
        </Alert>
      ) : idMismatch ? (
        <Alert variant="destructive" role="alert">
          <AlertTitle>Kebijakan tidak ditemukan</AlertTitle>
          <AlertDescription className="flex flex-col gap-3">
            <span>Kebijakan yang dipilih tidak cocok dengan bisnis aktif Anda.</span>
            <div>
              <Button variant="outline" size="sm" asChild>
                <Link href="/automation-policy">Kembali ke Kebijakan Otomatisasi</Link>
              </Button>
            </div>
          </AlertDescription>
        </Alert>
      ) : !policy ? (
        <Alert role="status">
          <AlertTitle>Belum ada kebijakan otomatisasi</AlertTitle>
          <AlertDescription className="flex flex-col gap-3">
            <span>Buat batas persetujuan pengeluaran terlebih dahulu sebelum aktivasi revisi.</span>
            <div>
              <Button variant="outline" size="sm" asChild>
                <Link href="/automation-policy">Buat Kebijakan Pertama</Link>
              </Button>
            </div>
          </AlertDescription>
        </Alert>
      ) : (
        <Card>
          <CardHeader>
            <h2 className="text-lg leading-none font-semibold tracking-tight">
              Revisi yang dapat diaktifkan
            </h2>
            <CardDescription>
              Revisi aktif saat ini:{' '}
              {data?.active_version
                ? `Revisi #${data.active_version.revision_number} (${formatMoney(
                    data.active_version.spending_limit_amount,
                    data.active_version.currency,
                  )})`
                : 'Belum ada'}
            </CardDescription>
          </CardHeader>
          <CardContent className="flex flex-col gap-4">
            {activatableItems.length === 0 ? (
              <p role="status" className="text-sm text-muted-foreground">
                Tidak ada revisi draf atau dijeda yang menunggu aktivasi.
              </p>
            ) : (
              <div className="overflow-x-auto">
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead>Revisi</TableHead>
                      <TableHead>Status</TableHead>
                      <TableHead>Batas pengeluaran</TableHead>
                      <TableHead>Ambang persetujuan</TableHead>
                      <TableHead>Aksi / hari</TableHead>
                      <TableHead>Henti darurat</TableHead>
                      <TableHead>Catatan</TableHead>
                      <TableHead>Dibuat</TableHead>
                      <TableHead className="text-right">Tindakan</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {activatableItems.map((item) => (
                      <TableRow key={item.id}>
                        <TableCell className="font-medium">#{item.revision_number}</TableCell>
                        <TableCell>
                          <Badge variant="outline">{formatPolicyStatus(item.status)}</Badge>
                        </TableCell>
                        <TableCell>
                          {formatMoney(item.spending_limit_amount, item.currency)}
                        </TableCell>
                        <TableCell>
                          {formatMoney(item.requires_approval_above, item.currency)}
                        </TableCell>
                        <TableCell>{item.max_actions_per_day}</TableCell>
                        <TableCell>
                          <Badge variant={item.emergency_stop ? 'destructive' : 'secondary'}>
                            {item.emergency_stop ? 'Aktif (ditahan)' : 'Tidak aktif'}
                          </Badge>
                        </TableCell>
                        <TableCell className="max-w-48 truncate text-xs text-muted-foreground">
                          {item.reason ?? 'Tanpa catatan'}
                        </TableCell>
                        <TableCell>
                          <time dateTime={item.created_at}>
                            {formatPolicyTimestamp(item.created_at)}
                          </time>
                        </TableCell>
                        <TableCell className="text-right">
                          <Button
                            type="button"
                            size="sm"
                            onClick={() => {
                              setActionError(null)
                              setReason('')
                              retryKeyRef.current = null
                              setSelectedRevision(item)
                            }}
                          >
                            Aktifkan
                          </Button>
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </div>
            )}

            {total > PAGE_SIZE ? (
              <div className="flex items-center justify-between border-t border-border pt-3">
                <span className="text-xs text-muted-foreground">
                  Halaman {Math.floor(offset / PAGE_SIZE) + 1} dari {Math.ceil(total / PAGE_SIZE)}
                </span>
                <div className="flex gap-2">
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    disabled={!hasPrev}
                    onClick={() => setOffset((prev) => Math.max(0, prev - PAGE_SIZE))}
                  >
                    Sebelumnya
                  </Button>
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    disabled={!hasNext}
                    onClick={() => setOffset((prev) => prev + PAGE_SIZE)}
                  >
                    Berikutnya
                  </Button>
                </div>
              </div>
            ) : null}
          </CardContent>
        </Card>
      )}

      <Dialog
        open={selectedRevision !== null}
        onOpenChange={(open) => {
          if (!open) closeDialog()
        }}
      >
        <DialogContent className="oxii-shell">
          <DialogHeader>
            <DialogTitle>Aktifkan revisi #{selectedRevision?.revision_number ?? ''}?</DialogTitle>
            <DialogDescription>
              Revisi ini akan berlaku untuk evaluasi berikutnya. Revisi aktif sebelumnya berubah
              menjadi digantikan dan tetap dapat diaudit.
            </DialogDescription>
          </DialogHeader>
          {selectedRevision ? (
            <dl className="grid gap-2 rounded-md border border-border bg-muted/40 p-3 text-xs sm:grid-cols-2">
              <div>
                <dt className="text-muted-foreground">Batas pengeluaran</dt>
                <dd className="font-medium text-foreground">
                  {formatMoney(selectedRevision.spending_limit_amount, selectedRevision.currency)}
                </dd>
              </div>
              <div>
                <dt className="text-muted-foreground">Maksimal aksi per hari</dt>
                <dd className="font-medium text-foreground">
                  {selectedRevision.max_actions_per_day} aksi/hari
                </dd>
              </div>
              <div>
                <dt className="text-muted-foreground">Henti darurat</dt>
                <dd className="font-medium text-foreground">
                  {selectedRevision.emergency_stop
                    ? 'Aktif (eksekusi otomatis ditahan)'
                    : 'Tidak aktif'}
                </dd>
              </div>
              <div>
                <dt className="text-muted-foreground">Catatan draf</dt>
                <dd className="font-medium text-foreground">
                  {selectedRevision.reason ?? 'Tanpa catatan'}
                </dd>
              </div>
            </dl>
          ) : null}
          {selectedRevision?.emergency_stop ? (
            <Alert variant="destructive" role="alert">
              <AlertTitle>Peringatan henti darurat</AlertTitle>
              <AlertDescription>
                Mengaktifkan revisi ini akan menghentikan seluruh eksekusi otomatis sampai revisi
                baru diaktifkan.
              </AlertDescription>
            </Alert>
          ) : null}
          <div className="flex flex-col gap-2">
            <Label htmlFor="activate-reason">Alasan aktivasi (opsional)</Label>
            <Textarea
              id="activate-reason"
              rows={2}
              maxLength={500}
              value={reason}
              onChange={(event) => setReason(event.target.value)}
              placeholder="Catat alasan aktivasi revisi untuk jejak audit"
            />
          </div>
          {actionError ? (
            <Alert variant="destructive" role="alert">
              <AlertDescription>{actionError}</AlertDescription>
            </Alert>
          ) : null}
          <DialogFooter>
            <Button
              type="button"
              variant="outline"
              onClick={closeDialog}
              disabled={activateMutation.isPending}
            >
              Batal
            </Button>
            <Button
              type="button"
              onClick={handleConfirmActivate}
              disabled={activateMutation.isPending}
            >
              {activateMutation.isPending ? 'Mengaktifkan...' : 'Konfirmasi Aktivasi'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </main>
  )
}
