'use client'

import { AlertCircle, ArrowRight, ChevronLeft, ChevronRight, History, Loader2 } from 'lucide-react'
import Link from 'next/link'
import { useState } from 'react'

import { PageHeader } from '@/components/shared/page-header'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader } from '@/components/ui/card'

import { useTeamActivity } from '../hooks/use-team'
import {
  formatActivityLabel,
  formatActivitySummary,
  formatTeamError,
  formatTeamTimestamp,
} from '../lib/team-format'

const AUDIT_PAGE_SIZE = 50

export function TeamPage() {
  const [offset, setOffset] = useState(0)
  const activityQuery = useTeamActivity({ limit: AUDIT_PAGE_SIZE, offset }, true)
  const data = activityQuery.data
  const total = data?.total ?? 0
  const itemCount = data?.items.length ?? 0
  const rangeStart = total === 0 || itemCount === 0 ? 0 : offset + 1
  const rangeEnd = total === 0 || itemCount === 0 ? 0 : Math.min(offset + itemCount, total)
  const canPrevious = offset > 0
  const canNext = offset + AUDIT_PAGE_SIZE < total

  return (
    <main className="mx-auto flex w-full max-w-6xl flex-1 flex-col gap-6 px-4 py-8 sm:px-6">
      <PageHeader
        title="Tim & Kolaborasi"
        description="Fitur kolaborasi tim telah dipensiunkan dalam mode bisnis tunggal. Riwayat audit lama tetap tersimpan sebagai arsip baca-saja."
        actions={
          <>
            <span
              role="status"
              className="inline-flex items-center gap-1.5 text-sm font-medium text-muted-foreground"
            >
              <span aria-hidden="true" className="size-2 rounded-full bg-muted-foreground" />
              Diarsipkan
            </span>
            <Button asChild size="sm" className="h-9 rounded-lg px-4">
              <Link href="/workspace">
                Buka Bisnis Saya
                <ArrowRight aria-hidden="true" className="ml-1.5 size-4" />
              </Link>
            </Button>
          </>
        }
      />

      <Card>
        <CardHeader>
          <h2 className="text-lg leading-none font-semibold tracking-tight">
            Kebijakan bisnis tunggal
          </h2>
          <CardDescription>
            Setiap akun pemilik kini terhubung ke satu bisnis tanpa undangan anggota, pembagian
            peran, atau pengalihan kepemilikan.
          </CardDescription>
        </CardHeader>
        <CardContent className="flex flex-wrap gap-3">
          <Button asChild variant="outline" size="sm" className="h-9 rounded-lg px-4">
            <Link href="/dashboard">Kembali ke Ringkasan</Link>
          </Button>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="flex items-center gap-2 text-lg leading-none font-semibold tracking-tight">
              <History aria-hidden="true" className="size-4 text-muted-foreground" />
              Riwayat aktivitas tim
            </h2>
            {data && total > 0 ? (
              <p
                data-testid="team-audit-range"
                className="text-xs font-medium text-muted-foreground tabular-nums"
              >
                Menampilkan {rangeStart}–{rangeEnd} dari {total} catatan audit
              </p>
            ) : null}
          </div>
          <CardDescription>
            Arsip audit baca-saja untuk aktivitas kolaborasi yang pernah tercatat pada bisnis ini.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          {activityQuery.isLoading ? (
            <div
              role="status"
              className="flex items-center justify-center gap-2 py-8 text-sm text-muted-foreground"
            >
              <Loader2 aria-hidden="true" className="size-4 animate-spin" />
              <span>Memuat riwayat audit…</span>
            </div>
          ) : activityQuery.error ? (
            <div
              role="alert"
              className="flex flex-col gap-3 rounded-lg bg-red-50 px-4 py-3 text-sm text-red-900 sm:flex-row sm:items-center sm:justify-between dark:bg-red-950/50 dark:text-red-100"
            >
              <div className="flex items-start gap-2.5">
                <AlertCircle
                  aria-hidden="true"
                  className="mt-0.5 size-4 shrink-0 text-red-700 dark:text-red-300"
                />
                <div>
                  <p className="font-medium">Gagal memuat riwayat audit</p>
                  <p className="mt-0.5">
                    {formatTeamError(
                      activityQuery.error,
                      'Riwayat aktivitas tim tidak dapat dimuat saat ini.',
                    )}
                  </p>
                </div>
              </div>
              <Button
                type="button"
                variant="outline"
                size="sm"
                className="h-9 shrink-0 rounded-lg"
                onClick={() => void activityQuery.refetch()}
              >
                Coba lagi
              </Button>
            </div>
          ) : !data || data.items.length === 0 ? (
            <p className="py-6 text-center text-sm text-muted-foreground">
              Belum ada riwayat aktivitas tim yang tersimpan untuk bisnis ini.
            </p>
          ) : (
            <>
              <ol className="divide-y divide-border" data-testid="team-audit-list">
                {data.items.map((item) => (
                  <li
                    key={item.id}
                    className="flex flex-col gap-1 py-3.5 first:pt-0 last:pb-0 sm:flex-row sm:items-center sm:justify-between"
                  >
                    <div className="min-w-0">
                      <p className="font-medium text-foreground">
                        {formatActivityLabel(item.action)}
                      </p>
                      <p className="text-sm text-muted-foreground">{formatActivitySummary(item)}</p>
                    </div>
                    <time
                      dateTime={item.created_at}
                      className="shrink-0 text-xs text-muted-foreground tabular-nums"
                    >
                      {formatTeamTimestamp(item.created_at)}
                    </time>
                  </li>
                ))}
              </ol>

              {total > AUDIT_PAGE_SIZE ? (
                <div className="flex flex-wrap items-center justify-between gap-3 border-t border-border pt-4">
                  <p className="text-xs text-muted-foreground tabular-nums">
                    Halaman {Math.floor(offset / AUDIT_PAGE_SIZE) + 1} dari{' '}
                    {Math.ceil(total / AUDIT_PAGE_SIZE)}
                  </p>
                  <div className="flex items-center gap-2">
                    <Button
                      type="button"
                      variant="outline"
                      size="sm"
                      className="h-9 rounded-lg px-3"
                      disabled={!canPrevious || activityQuery.isFetching}
                      onClick={() => setOffset((prev) => Math.max(0, prev - AUDIT_PAGE_SIZE))}
                    >
                      <ChevronLeft aria-hidden="true" className="mr-1 size-4" />
                      Sebelumnya
                    </Button>
                    <Button
                      type="button"
                      variant="outline"
                      size="sm"
                      className="h-9 rounded-lg px-3"
                      disabled={!canNext || activityQuery.isFetching}
                      onClick={() => setOffset((prev) => prev + AUDIT_PAGE_SIZE)}
                    >
                      Berikutnya
                      <ChevronRight aria-hidden="true" className="ml-1 size-4" />
                    </Button>
                  </div>
                </div>
              ) : null}
            </>
          )}
        </CardContent>
      </Card>
    </main>
  )
}
