'use client'

import { Loader2, ArrowLeft } from 'lucide-react'
import Link from 'next/link'
import { useState } from 'react'

import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'

import { useCurrentWorkspace, useSwitchWorkspace, useWorkspaces } from '../hooks/use-workspace'
import { workspaceSlugSchema } from '../schemas/workspace.schema'

function errorMessage(error: unknown, fallback: string): string {
  if (error instanceof Error && error.message.trim().length > 0) return error.message
  return fallback
}

export function WorkspaceSwitchPage() {
  const currentQuery = useCurrentWorkspace()
  const listQuery = useWorkspaces({ limit: 20, offset: 0 })
  const switchMutation = useSwitchWorkspace()
  const [actionError, setActionError] = useState<string | null>(null)
  const [confirmSlug, setConfirmSlug] = useState('')

  function handleSwitch(workspaceId: string, fallbackSlug: string) {
    setActionError(null)
    const candidate = confirmSlug.trim()
    let slug: string | undefined
    if (candidate.length > 0) {
      const parsed = workspaceSlugSchema.safeParse(candidate)
      if (!parsed.success) {
        setActionError(parsed.error.issues[0]?.message ?? 'Slug konfirmasi tidak valid.')
        return
      }
      slug = parsed.data
    } else {
      slug = fallbackSlug
    }

    switchMutation.mutate(
      { workspaceId, body: { slug }, idempotencyKey: crypto.randomUUID() },
      {
        onSuccess: () => {
          setConfirmSlug('')
          setActionError(null)
        },
        onError: (error) => {
          setActionError(errorMessage(error, 'Tidak dapat beralih ke ruang kerja tersebut.'))
        },
      },
    )
  }

  if (currentQuery.isLoading || listQuery.isLoading) {
    return (
      <main className="flex flex-1 flex-col items-center justify-center py-12">
        <Loader2 className="size-6 animate-spin text-primary" aria-hidden="true" />
        <p role="status">Memuat daftar ruang kerja…</p>
      </main>
    )
  }

  if (currentQuery.error || listQuery.error || !currentQuery.data || !listQuery.data) {
    return (
      <main className="flex-1 p-6">
        <div className="mx-auto max-w-3xl">
          <Alert variant="destructive">
            <AlertTitle>Gagal memuat daftar ruang kerja</AlertTitle>
            <AlertDescription className="flex flex-wrap items-center justify-between gap-2">
              <span>
                {errorMessage(
                  currentQuery.error ?? listQuery.error,
                  'Daftar ruang kerja belum dapat dimuat.',
                )}
              </span>
              <Button
                type="button"
                variant="outline"
                size="sm"
                onClick={() => {
                  void currentQuery.refetch()
                  void listQuery.refetch()
                }}
              >
                Coba lagi
              </Button>
            </AlertDescription>
          </Alert>
        </div>
      </main>
    )
  }

  const active = currentQuery.data
  const items = listQuery.data.items

  return (
    <main className="flex-1 p-6">
      <div className="mx-auto flex max-w-3xl flex-col gap-6">
        <header className="flex flex-wrap items-start justify-between gap-4">
          <div className="flex flex-col gap-1">
            <h1 className="type-page-heading">Beralih ruang kerja</h1>
            <p className="text-sm text-muted-foreground">
              Pilih ruang kerja tujuan. Sesi dan daftar cabang akan diperbarui sesuai tenant aktif.
            </p>
          </div>
          <Button asChild variant="outline">
            <Link href="/workspace">
              <ArrowLeft aria-hidden="true" />
              Kelola ruang kerja
            </Link>
          </Button>
        </header>

        {actionError ? (
          <Alert variant="destructive">
            <AlertTitle>Gagal beralih ruang kerja</AlertTitle>
            <AlertDescription>{actionError}</AlertDescription>
          </Alert>
        ) : null}

        <Card>
          <CardHeader>
            <CardTitle>Konteks aktif</CardTitle>
            <CardDescription>
              {active.name} (<span className="font-mono">{active.slug}</span>) · {active.timezone}
            </CardDescription>
          </CardHeader>
          <CardContent className="flex flex-col gap-3">
            {active.branches.length > 0 ? (
              <ul className="flex flex-wrap gap-2">
                {active.branches.map((branch) => (
                  <li key={branch.id} className="rounded-md border px-2.5 py-1 text-xs font-medium">
                    {branch.name}{' '}
                    <span className="font-mono text-muted-foreground">{branch.code}</span>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-sm text-muted-foreground">Belum ada cabang aktif.</p>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Ruang kerja tersedia</CardTitle>
            <CardDescription>
              Konfirmasi slug bersifat opsional sebelum beralih ke ruang kerja tujuan.
            </CardDescription>
          </CardHeader>
          <CardContent className="flex flex-col gap-4">
            <div className="flex flex-col gap-1.5">
              <Label htmlFor="switch-confirm-slug">Konfirmasi slug (opsional)</Label>
              <Input
                id="switch-confirm-slug"
                value={confirmSlug}
                onChange={(event) => setConfirmSlug(event.target.value)}
                placeholder="contoh: toko-beta"
                autoComplete="off"
                disabled={switchMutation.isPending}
              />
            </div>

            <div role="list" className="flex flex-col gap-3">
              {items.map((item) => {
                const isActive = item.id === active.id
                return (
                  <div
                    key={item.id}
                    role="listitem"
                    className="flex flex-wrap items-center justify-between gap-3 rounded-lg border p-4"
                  >
                    <div className="flex flex-col gap-1">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="font-medium">{item.name}</span>
                        <Badge variant="secondary">{item.membership_role}</Badge>
                        {isActive ? <Badge>Aktif</Badge> : null}
                      </div>
                      <span className="font-mono text-xs text-muted-foreground">{item.slug}</span>
                    </div>
                    {isActive ? (
                      <Button type="button" variant="outline" disabled>
                        Sedang aktif
                      </Button>
                    ) : (
                      <Button
                        type="button"
                        aria-label={`Beralih ke ${item.name}`}
                        disabled={switchMutation.isPending}
                        onClick={() => handleSwitch(item.id, item.slug)}
                      >
                        {switchMutation.isPending ? 'Memproses…' : 'Beralih'}
                      </Button>
                    )}
                  </div>
                )
              })}
            </div>
          </CardContent>
        </Card>
      </div>
    </main>
  )
}
