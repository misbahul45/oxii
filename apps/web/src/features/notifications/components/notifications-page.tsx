'use client'

import Link from 'next/link'
import { useRef, useState } from 'react'
import { toast } from 'sonner'

import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader } from '@/components/ui/card'
import { Skeleton } from '@/components/ui/skeleton'

import { NotificationsApiError } from '../api/notifications.api'
import { useMarkNotificationReadMutation, useNotificationsList } from '../hooks/use-notifications'
import {
  formatCategoryLabel,
  formatNotificationError,
  formatNotificationStatus,
  formatNotificationTimestamp,
  formatPriorityLabel,
  sanitizeActionUrl,
} from '../lib/notification-format'
import type { NotificationItem } from '../schemas/notifications.schema'
import { NotificationsNav } from './notifications-nav'

const PAGE_SIZE = 20

type StatusFilter = 'all' | 'unread' | 'read'

const FILTER_OPTIONS: { value: StatusFilter; label: string }[] = [
  { value: 'all', label: 'Semua' },
  { value: 'unread', label: 'Belum dibaca' },
  { value: 'read', label: 'Sudah dibaca' },
]

export function NotificationsPage() {
  const [statusFilter, setStatusFilter] = useState<StatusFilter>('all')
  const [offset, setOffset] = useState(0)
  const [actionError, setActionError] = useState<string | null>(null)
  const [pendingIds, setPendingIds] = useState<Set<string>>(() => new Set())
  const retryKeysRef = useRef<Map<string, string>>(new Map())

  const listQuery = useNotificationsList({
    status: statusFilter,
    limit: PAGE_SIZE,
    offset,
  })
  const markReadMutation = useMarkNotificationReadMutation()

  const data = listQuery.data
  const items = data?.items ?? []
  const total = data?.total ?? 0
  const unreadCount = data?.unread_count ?? 0
  const hasPrev = offset > 0
  const hasNext = offset + PAGE_SIZE < total

  function resolveRetryKey(item: NotificationItem): string {
    const fingerprint = `${item.id}:${item.version}`
    const existing = retryKeysRef.current.get(fingerprint)
    if (existing) return existing
    const key = crypto.randomUUID()
    retryKeysRef.current.set(fingerprint, key)
    return key
  }

  async function handleMarkRead(item: NotificationItem) {
    setActionError(null)
    setPendingIds((prev) => {
      const next = new Set(prev)
      next.add(item.id)
      return next
    })
    const fingerprint = `${item.id}:${item.version}`
    const idempotencyKey = resolveRetryKey(item)
    try {
      const result = await markReadMutation.mutateAsync({
        input: {
          notification_id: item.id,
          expected_version: item.version,
        },
        idempotencyKey,
      })
      retryKeysRef.current.delete(fingerprint)
      if (statusFilter === 'unread' && items.length <= 1 && offset > 0) {
        setOffset(Math.max(0, offset - PAGE_SIZE))
      }
      toast.success(
        result.changed
          ? `Pemberitahuan ditandai sudah dibaca. Tersisa ${result.unread_count} belum dibaca.`
          : 'Pemberitahuan sudah dibaca sebelumnya.',
      )
    } catch (error) {
      if (error instanceof NotificationsApiError && error.status === 409) {
        retryKeysRef.current.delete(fingerprint)
        await listQuery.refetch()
      }
      const message =
        error instanceof NotificationsApiError
          ? formatNotificationError(error.code, error.status)
          : 'Gagal menandai pemberitahuan sebagai dibaca.'
      setActionError(message)
      toast.error(message)
    } finally {
      setPendingIds((prev) => {
        const next = new Set(prev)
        next.delete(item.id)
        return next
      })
    }
  }

  return (
    <main className="mx-auto flex w-full max-w-6xl flex-col gap-6 px-4 py-6 sm:px-6">
      <header className="flex flex-wrap items-start justify-between gap-4">
        <div className="flex flex-col gap-2">
          <h1 className="type-page-heading text-foreground">Notifikasi</h1>
          <p className="text-sm text-muted-foreground">
            Pantau pemberitahuan akun Anda dan atur kategori yang ingin diterima.
          </p>
        </div>
        <div
          role="status"
          aria-live="polite"
          className="flex items-center gap-2 rounded-md border border-border bg-card px-3 py-2"
        >
          <span className="text-sm text-muted-foreground">Belum dibaca</span>
          <Badge variant={unreadCount > 0 ? 'default' : 'secondary'} data-testid="unread-count">
            {listQuery.isLoading || listQuery.isError ? '-' : unreadCount}
          </Badge>
        </div>
      </header>

      <NotificationsNav />

      <div className="flex flex-wrap items-center justify-between gap-3">
        <div role="group" aria-label="Filter status notifikasi" className="flex flex-wrap gap-2">
          {FILTER_OPTIONS.map((option) => (
            <Button
              key={option.value}
              type="button"
              size="sm"
              variant={statusFilter === option.value ? 'default' : 'outline'}
              aria-pressed={statusFilter === option.value}
              onClick={() => {
                setStatusFilter(option.value)
                setOffset(0)
              }}
            >
              {option.label}
            </Button>
          ))}
        </div>
        <Button variant="outline" size="sm" asChild>
          <Link href="/notifications/preferences">Atur Preferensi</Link>
        </Button>
      </div>

      {actionError ? (
        <Alert variant="destructive" role="alert">
          <AlertTitle>Gagal memperbarui status</AlertTitle>
          <AlertDescription>{actionError}</AlertDescription>
        </Alert>
      ) : null}

      {listQuery.isLoading ? (
        <div role="status" aria-live="polite" className="flex flex-col gap-3">
          <Skeleton className="h-24 w-full" />
          <Skeleton className="h-24 w-full" />
        </div>
      ) : listQuery.isError ? (
        <Alert variant="destructive" role="alert">
          <AlertTitle>Gagal memuat notifikasi</AlertTitle>
          <AlertDescription className="flex flex-col gap-3">
            <span>
              {listQuery.error instanceof NotificationsApiError
                ? formatNotificationError(listQuery.error.code, listQuery.error.status)
                : 'Layanan notifikasi tidak dapat dijangkau saat ini.'}
            </span>
            <div className="flex flex-wrap gap-2">
              <Button type="button" variant="outline" size="sm" onClick={() => listQuery.refetch()}>
                Muat ulang
              </Button>
              {listQuery.error instanceof NotificationsApiError &&
              listQuery.error.status === 401 ? (
                <Button variant="default" size="sm" asChild>
                  <Link href="/login?next=%2Fnotifications">Masuk kembali</Link>
                </Button>
              ) : null}
            </div>
          </AlertDescription>
        </Alert>
      ) : items.length === 0 ? (
        <Card>
          <CardHeader>
            <h2 className="text-lg leading-none font-semibold tracking-tight">
              Tidak ada notifikasi
            </h2>
            <CardDescription>
              {statusFilter === 'unread' && unreadCount === 0
                ? 'Semua pemberitahuan Anda sudah dibaca.'
                : 'Belum ada pemberitahuan yang tercatat pada halaman ini.'}
            </CardDescription>
          </CardHeader>
          {offset > 0 ? (
            <CardContent>
              <Button
                type="button"
                variant="outline"
                size="sm"
                onClick={() => setOffset((prev) => Math.max(0, prev - PAGE_SIZE))}
              >
                Halaman sebelumnya
              </Button>
            </CardContent>
          ) : null}
        </Card>
      ) : (
        <section aria-label="Daftar pemberitahuan" className="flex flex-col gap-3">
          {items.map((item) => {
            const safeHref = sanitizeActionUrl(item.action_url)
            const isUnread = item.status === 'unread'
            const isPending = pendingIds.has(item.id)
            return (
              <Card key={item.id} className={isUnread ? 'border-foreground/30' : undefined}>
                <CardHeader className="flex flex-row flex-wrap items-start justify-between gap-3">
                  <div className="flex flex-col gap-1">
                    <h2 className="text-base leading-snug font-semibold text-foreground">
                      {item.title}
                    </h2>
                    <div className="flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
                      <span>{formatCategoryLabel(item.category)}</span>
                      <span aria-hidden="true">·</span>
                      <span>Prioritas: {formatPriorityLabel(item.priority)}</span>
                      <span aria-hidden="true">·</span>
                      <time dateTime={item.created_at}>
                        {formatNotificationTimestamp(item.created_at)}
                      </time>
                    </div>
                  </div>
                  <Badge variant={isUnread ? 'default' : 'secondary'}>
                    {formatNotificationStatus(item.status)}
                  </Badge>
                </CardHeader>
                <CardContent className="flex flex-col gap-3">
                  <p className="text-sm text-foreground/90">{item.body}</p>
                  <div className="flex flex-wrap items-center gap-2">
                    {isUnread ? (
                      <Button
                        type="button"
                        size="sm"
                        disabled={isPending}
                        aria-label={
                          isPending
                            ? `Menyimpan status baca: ${item.title}`
                            : `Tandai dibaca: ${item.title}`
                        }
                        onClick={() => handleMarkRead(item)}
                      >
                        {isPending ? 'Menyimpan...' : 'Tandai dibaca'}
                      </Button>
                    ) : null}
                    {safeHref ? (
                      <Button variant="outline" size="sm" asChild>
                        <Link href={safeHref}>Lihat detail</Link>
                      </Button>
                    ) : null}
                  </div>
                </CardContent>
              </Card>
            )
          })}

          {total > PAGE_SIZE || offset > 0 ? (
            <div className="flex items-center justify-between border-t border-border pt-3">
              <span className="text-xs text-muted-foreground">
                Menampilkan {offset + 1}–{offset + items.length} dari {total} pemberitahuan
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
        </section>
      )}
    </main>
  )
}
