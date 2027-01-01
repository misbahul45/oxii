'use client'

import Link from 'next/link'
import { useRef, useState } from 'react'
import { toast } from 'sonner'

import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader } from '@/components/ui/card'
import { Label } from '@/components/ui/label'
import { Skeleton } from '@/components/ui/skeleton'
import { Textarea } from '@/components/ui/textarea'

import { ApprovalApiError } from '../api/approval.api'
import { useApprovalsList, useSubmitRevisionRequestMutation } from '../hooks/use-approval'
import {
  formatApprovalError,
  formatApprovalStatus,
  isEffectiveExpired,
  shortHash,
} from '../lib/approval-format'
import { requestRevisionSchema } from '../schemas/approval.schema'
import { ApprovalNav } from './approval-nav'

type ApprovalRevisionPageProps = {
  approvalId?: string
}

export function ApprovalRevisionPage({ approvalId }: ApprovalRevisionPageProps) {
  const listQuery = useApprovalsList({ status: 'pending', limit: 50, offset: 0 })
  const revisionMutation = useSubmitRevisionRequestMutation()
  const [selectedId, setSelectedId] = useState<string>('')
  const [reason, setReason] = useState('')
  const [formError, setFormError] = useState<string | null>(null)
  const [doneMessage, setDoneMessage] = useState<string | null>(null)
  const retryKeyRef = useRef<{ fingerprint: string; key: string } | null>(null)

  const items = listQuery.data?.items ?? []
  const targetItem = approvalId
    ? (items.find((item) => item.id === approvalId) ?? null)
    : ((selectedId ? items.find((item) => item.id === selectedId) : items[0]) ?? null)
  const targetExpired =
    targetItem !== null &&
    isEffectiveExpired(targetItem.created_at, targetItem.expires_at, listQuery.dataUpdatedAt)
  const loginNextHref = `/login?next=${encodeURIComponent(
    approvalId ? `/approvals/${approvalId}/revision` : '/approvals/revision',
  )}`

  function resolveRetryKey(fingerprint: string): string {
    if (retryKeyRef.current?.fingerprint === fingerprint) {
      return retryKeyRef.current.key
    }
    const key = crypto.randomUUID()
    retryKeyRef.current = { fingerprint, key }
    return key
  }

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!targetItem) return
    if (targetExpired) {
      setFormError('Usulan ini telah kedaluwarsa dan tidak dapat diminta revisi lagi.')
      return
    }
    setFormError(null)
    setDoneMessage(null)
    const parsed = requestRevisionSchema.safeParse({
      expected_version: targetItem.version,
      payload_version: targetItem.payload_version,
      payload_hash: targetItem.payload_hash,
      reason,
    })
    if (!parsed.success) {
      setFormError(parsed.error.issues[0]?.message ?? 'Alasan revisi tidak valid.')
      return
    }
    const idempotencyKey = resolveRetryKey(
      JSON.stringify({ approvalId: targetItem.id, ...parsed.data }),
    )
    try {
      await revisionMutation.mutateAsync({
        approvalId: targetItem.id,
        input: parsed.data,
        idempotencyKey,
      })
      retryKeyRef.current = null
      const message = 'Permintaan revisi tercatat tanpa mengeksekusi tindakan.'
      setDoneMessage(message)
      setReason('')
      toast.success(message)
    } catch (error) {
      if (error instanceof ApprovalApiError && error.status === 409) {
        retryKeyRef.current = null
        await listQuery.refetch()
      }
      const message =
        error instanceof ApprovalApiError
          ? formatApprovalError(error.code, error.status, error.message)
          : 'Gagal mengirim permintaan revisi.'
      setFormError(message)
      toast.error(message)
    }
  }

  return (
    <main className="mx-auto flex w-full max-w-6xl flex-col gap-6 px-4 py-6 sm:px-6">
      <header className="flex flex-col gap-2">
        <h1 className="type-page-heading text-foreground">Minta Revisi Usulan</h1>
        <p className="text-sm text-muted-foreground">
          Kembalikan usulan yang belum layak ke status revisi dengan alasan jelas tanpa eksekusi.
        </p>
      </header>

      <ApprovalNav activeApprovalId={targetItem?.id ?? approvalId ?? null} />

      {listQuery.isLoading ? (
        <div role="status" aria-live="polite" className="flex flex-col gap-3">
          <Skeleton className="h-32 w-full" />
        </div>
      ) : listQuery.isError ? (
        <Alert variant="destructive" role="alert">
          <AlertTitle>Gagal memuat usulan</AlertTitle>
          <AlertDescription className="flex flex-col gap-3">
            <span>
              {listQuery.error instanceof ApprovalApiError
                ? formatApprovalError(
                    listQuery.error.code,
                    listQuery.error.status,
                    listQuery.error.message,
                  )
                : 'Layanan persetujuan tidak dapat dijangkau.'}
            </span>
            <div className="flex flex-wrap gap-2">
              <Button type="button" variant="outline" size="sm" onClick={() => listQuery.refetch()}>
                Muat ulang
              </Button>
              {listQuery.error instanceof ApprovalApiError && listQuery.error.status === 401 ? (
                <Button variant="default" size="sm" asChild>
                  <Link href={loginNextHref}>Masuk kembali</Link>
                </Button>
              ) : null}
            </div>
          </AlertDescription>
        </Alert>
      ) : !targetItem ? (
        <Alert role={doneMessage ? 'status' : 'alert'}>
          <AlertTitle>
            {doneMessage
              ? 'Permintaan revisi selesai'
              : 'Usulan tidak ditemukan atau sudah tidak menunggu tinjauan'}
          </AlertTitle>
          <AlertDescription className="flex flex-col gap-3">
            <span>
              {doneMessage ??
                'Usulan yang dipilih tidak tersedia di antrian tertunda. Kembali ke antrian untuk memilih usulan lain.'}
            </span>
            <div>
              <Button variant="outline" size="sm" asChild>
                <Link href="/approval">Kembali ke Antrian</Link>
              </Button>
            </div>
          </AlertDescription>
        </Alert>
      ) : (
        <Card>
          <CardHeader>
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-lg leading-none font-semibold tracking-tight">
                {targetItem.title}
              </h2>
              <Badge variant={targetExpired ? 'secondary' : 'default'}>
                {targetExpired ? 'Kedaluwarsa' : formatApprovalStatus(targetItem.status)}
              </Badge>
            </div>
            <CardDescription>
              Versi payload v{targetItem.payload_version} · Hash{' '}
              {shortHash(targetItem.payload_hash)}
            </CardDescription>
          </CardHeader>
          <CardContent>
            <form className="flex flex-col gap-4" onSubmit={handleSubmit} noValidate>
              {!approvalId && items.length > 1 ? (
                <div className="flex flex-wrap gap-2">
                  {items.map((item) => (
                    <Button
                      key={item.id}
                      type="button"
                      variant={item.id === targetItem.id ? 'default' : 'outline'}
                      size="sm"
                      onClick={() => {
                        retryKeyRef.current = null
                        setSelectedId(item.id)
                        setReason('')
                        setFormError(null)
                        setDoneMessage(null)
                      }}
                    >
                      {item.title}
                    </Button>
                  ))}
                </div>
              ) : null}

              <div className="flex flex-col gap-2">
                <Label htmlFor="revision-reason">Alasan permintaan revisi</Label>
                <Textarea
                  id="revision-reason"
                  rows={4}
                  maxLength={500}
                  value={reason}
                  onChange={(event) => {
                    retryKeyRef.current = null
                    setReason(event.target.value)
                  }}
                  placeholder="Jelaskan bagian payload atau bukti yang perlu diperbaiki"
                  required
                />
              </div>

              {formError ? (
                <Alert variant="destructive" role="alert">
                  <AlertTitle>Validasi gagal</AlertTitle>
                  <AlertDescription>{formError}</AlertDescription>
                </Alert>
              ) : null}

              {doneMessage ? (
                <Alert role="status" aria-live="polite">
                  <AlertTitle>Berhasil dicatat</AlertTitle>
                  <AlertDescription>{doneMessage}</AlertDescription>
                </Alert>
              ) : null}

              {targetExpired ? (
                <Alert variant="destructive" role="alert">
                  <AlertTitle>Usulan telah kedaluwarsa</AlertTitle>
                  <AlertDescription>
                    Usulan ini melewati batas masa berlaku 24 jam dan tidak dapat direvisi lagi.
                  </AlertDescription>
                </Alert>
              ) : null}

              <div className="flex flex-wrap items-center gap-3">
                <Button type="submit" disabled={revisionMutation.isPending || targetExpired}>
                  {revisionMutation.isPending ? 'Mengirim...' : 'Kirim Permintaan Revisi'}
                </Button>
                <Button variant="outline" asChild>
                  <Link href="/approval">Kembali ke Antrian</Link>
                </Button>
              </div>
            </form>
          </CardContent>
        </Card>
      )}
    </main>
  )
}
