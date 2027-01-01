'use client'

import { Link2, Loader2, PlugZap, Unlink2 } from 'lucide-react'
import { useState } from 'react'

import { PageHeader } from '@/components/shared/page-header'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import {
  useCurrentWorkspace,
  useIdempotencyKeyStore,
} from '@/features/workspace/hooks/use-workspace'

import {
  useConnectIntegration,
  useDisconnectIntegration,
  useIntegrationConnections,
  useIntegrationProviders,
} from '../hooks/use-integrations'
import {
  formatConsentPurpose,
  formatIntegrationState,
  formatScopeLabel,
  formatTimestamp,
  isWriteScopeDemand,
} from '../lib/integrations-format'
import type { IntegrationProvider } from '../schemas/integrations.schema'

type ConnectDialogState = {
  provider: IntegrationProvider
} | null

export function IntegrationsPage() {
  const workspace = useCurrentWorkspace()
  const slug = workspace.data?.slug
  const providersQuery = useIntegrationProviders(Boolean(slug))
  const connectionsQuery = useIntegrationConnections(slug, Boolean(slug))
  const connectMutation = useConnectIntegration(slug)
  const disconnectMutation = useDisconnectIntegration(slug)
  const { getKey, clearKey } = useIdempotencyKeyStore()
  const [dialog, setDialog] = useState<ConnectDialogState>(null)
  const [accountRef, setAccountRef] = useState('')
  const [error, setError] = useState<string | null>(null)

  const providers = providersQuery.data ?? []
  const connections = connectionsQuery.data ?? []

  function openDialog(provider: IntegrationProvider) {
    setDialog({ provider })
    setAccountRef('')
    setError(null)
  }

  function closeDialog() {
    if (connectMutation.isPending) return
    setDialog(null)
    setError(null)
  }

  async function handleConnect() {
    if (!dialog || !slug) return
    const signature = JSON.stringify([
      slug,
      dialog.provider.provider,
      accountRef.trim(),
      dialog.provider.read_scopes,
    ])
    const key = getKey(signature)
    setError(null)
    try {
      await connectMutation.mutateAsync({
        body: {
          provider: dialog.provider.provider,
          external_account_ref: accountRef.trim(),
          scopes: dialog.provider.read_scopes,
        },
        idempotencyKey: key,
      })
      clearKey(signature)
      setDialog(null)
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Gagal menghubungkan penyedia.')
    }
  }

  async function handleDisconnect(integrationId: string, version: number) {
    if (!slug) return
    const signature = `disconnect:${slug}:${integrationId}:${version}`
    setError(null)
    const key = getKey(signature)
    try {
      await disconnectMutation.mutateAsync({
        integrationId,
        expectedVersion: version,
        idempotencyKey: key,
      })
      clearKey(signature)
    } catch {
      setError('Koneksi belum diputus. Muat ulang status lalu coba lagi.')
    }
  }

  return (
    <main className="mx-auto flex w-full max-w-6xl flex-1 flex-col gap-6 px-4 py-8 sm:px-6">
      <PageHeader
        title="Integrasi"
        description="Izinkan koneksi baca katalog dari penyedia eksternal. Koneksi mencatat cakupan dan waktu persetujuan, dan hanya meminta izin baca."
      />

      {!dialog && error ? (
        <p role="alert" className="text-destructive">
          {error}
        </p>
      ) : null}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-lg leading-none font-semibold tracking-tight">
            <PlugZap aria-hidden="true" className="size-4 text-muted-foreground" />
            Penyedia yang tersedia
          </CardTitle>
          <CardDescription>
            Hubungkan katalog eksternal dengan izin baca-saja. Penyedia yang meminta izin tulis akan
            ditahan pada status tertunda.
          </CardDescription>
        </CardHeader>
        <CardContent>
          {providersQuery.isLoading ? (
            <div
              role="status"
              className="flex items-center justify-center gap-2 py-6 text-sm text-muted-foreground"
            >
              <Loader2 aria-hidden="true" className="size-4 animate-spin" />
              <span>Memuat penyedia…</span>
            </div>
          ) : (
            <div className="grid gap-3 sm:grid-cols-2">
              {providers.map((provider) => (
                <div
                  key={provider.provider}
                  className="flex flex-col gap-2 rounded-lg border bg-background p-4"
                >
                  <div className="flex items-center justify-between gap-2">
                    <p className="text-sm font-semibold">{provider.label}</p>
                    <Button
                      size="sm"
                      className="h-8 rounded-lg px-3"
                      onClick={() => openDialog(provider)}
                      disabled={connectMutation.isPending}
                    >
                      <Link2 aria-hidden="true" className="mr-1.5 size-3.5" />
                      Hubungkan
                    </Button>
                  </div>
                  <p className="text-xs leading-relaxed text-muted-foreground">
                    {provider.description}
                  </p>
                  <p className="text-xs text-muted-foreground">
                    Izin baca: {provider.read_scopes.map(formatScopeLabel).join(', ')}
                  </p>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle className="text-lg leading-none font-semibold tracking-tight">
            Koneksi aktif
          </CardTitle>
          <CardDescription>
            Setiap koneksi mencatat cakupan, waktu persetujuan, dan status kredensial. Memutus
            koneksi mencabut rujukan kredensial dan menghentikan sinkronisasi berikutnya.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-3">
          {connectionsQuery.isLoading ? (
            <div
              role="status"
              className="flex items-center justify-center gap-2 py-6 text-sm text-muted-foreground"
            >
              <Loader2 aria-hidden="true" className="size-4 animate-spin" />
              <span>Memuat koneksi…</span>
            </div>
          ) : connections.length === 0 ? (
            <p className="py-4 text-center text-sm text-muted-foreground">
              Belum ada koneksi. Hubungkan penyedia katalog untuk mulai menyinkronkan.
            </p>
          ) : (
            connections.map((connection) => (
              <div
                key={connection.integration_id}
                className="flex flex-wrap items-center justify-between gap-3 rounded-lg border bg-background p-4"
                data-testid={`integration-${connection.provider}`}
              >
                <div className="min-w-0 space-y-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <p className="text-sm font-semibold">
                      {providers.find((p) => p.provider === connection.provider)?.label ??
                        connection.provider}
                    </p>
                    <Badge variant={connection.state === 'connected' ? 'default' : 'secondary'}>
                      {formatIntegrationState(connection.state)}
                    </Badge>
                    {isWriteScopeDemand(connection) ? (
                      <span className="text-xs font-medium text-amber-600 dark:text-amber-400">
                        penyedia meminta izin tulis
                      </span>
                    ) : null}
                  </div>
                  <p className="text-xs text-muted-foreground">
                    Akun: {connection.external_account_ref} · Cakupan:{' '}
                    {connection.scopes.map(formatScopeLabel).join(', ') || '—'}
                  </p>
                  <p className="text-xs text-muted-foreground">
                    Disetujui: {formatTimestamp(connection.connected_at)}
                    {connection.consent
                      ? ` · Izin: ${formatConsentPurpose(connection.consent.purpose)} (v${connection.consent.version})`
                      : ''}
                  </p>
                </div>
                {connection.state === 'connected' ? (
                  <Button
                    variant="outline"
                    size="sm"
                    className="h-9 rounded-lg px-4"
                    disabled={disconnectMutation.isPending}
                    onClick={() => handleDisconnect(connection.integration_id, connection.version)}
                  >
                    <Unlink2 aria-hidden="true" className="mr-1.5 size-3.5" />
                    Putuskan
                  </Button>
                ) : null}
              </div>
            ))
          )}
        </CardContent>
      </Card>

      <Dialog open={dialog !== null} onOpenChange={(open) => (open ? null : closeDialog())}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Hubungkan {dialog?.provider.label}</DialogTitle>
            <DialogDescription>
              Koneksi ini hanya meminta izin baca katalog
              {dialog ? ` (${dialog.provider.read_scopes.map(formatScopeLabel).join(', ')})` : ''}.
              Waktu persetujuan dicatat pada koneksi.
            </DialogDescription>
          </DialogHeader>
          <div className="space-y-2">
            <Label htmlFor="external-account-ref">Referensi akun eksternal</Label>
            <Input
              id="external-account-ref"
              value={accountRef}
              onChange={(event) => setAccountRef(event.target.value)}
              placeholder="mis. nama toko atau ID akun"
              maxLength={200}
            />
            {error ? <p className="text-xs text-destructive">{error}</p> : null}
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={closeDialog} disabled={connectMutation.isPending}>
              Batal
            </Button>
            <Button
              onClick={handleConnect}
              disabled={connectMutation.isPending || accountRef.trim().length === 0}
            >
              {connectMutation.isPending ? 'Menghubungkan…' : 'Izinkan koneksi baca'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </main>
  )
}
