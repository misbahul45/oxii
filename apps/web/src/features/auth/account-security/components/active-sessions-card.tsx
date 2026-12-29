'use client'

import { Loader2 } from 'lucide-react'

import { Badge } from '@/components/ui/badge'
import { SignOutButton } from '@/features/auth/components/sign-out-button'
import { BffError } from '@/lib/api/bff-client'
import { formatDateTime } from '@/lib/format'

import { useAccountSessions } from '../hooks/use-account-security'
import type { SessionSummary } from '../schemas/account-security.schema'
import { RevokeSessionDialog } from './revoke-session-dialog'

function describeSession(session: SessionSummary): string {
  return `dibuat ${formatDateTime(session.created_at)}`
}

export function ActiveSessionsCard({ email }: { email: string }) {
  const { data: sessions, isLoading, error } = useAccountSessions()

  if (isLoading) {
    return (
      <p role="status" className="flex items-center gap-2 text-sm text-muted-foreground">
        <Loader2 className="size-4 animate-spin" aria-hidden="true" />
        Memuat sesi aktif…
      </p>
    )
  }

  if (error) {
    return (
      <p role="alert" className="text-sm text-destructive">
        {error instanceof BffError || error instanceof Error
          ? error.message
          : 'Gagal memuat sesi aktif'}
      </p>
    )
  }

  const activeSessions = sessions ?? []

  if (activeSessions.length === 0) {
    return <p className="text-sm text-muted-foreground">Tidak ada sesi aktif untuk akun ini.</p>
  }

  return (
    <ul aria-label="Sesi aktif" className="divide-y">
      {activeSessions.map((session) => (
        <li
          key={session.id}
          className="flex flex-col gap-3 py-4 first:pt-0 last:pb-0 sm:flex-row sm:items-center sm:justify-between"
        >
          <div className="min-w-0">
            <p className="flex items-center gap-2 font-medium">
              {session.current ? email : 'Perangkat lain'}
              <Badge variant={session.current ? 'default' : 'secondary'}>
                {session.current ? 'Sesi ini' : 'Sesi lain'}
              </Badge>
            </p>
            <p className="text-sm text-muted-foreground">
              Dibuat {formatDateTime(session.created_at)} · Berakhir{' '}
              {formatDateTime(session.expires_at)}
            </p>
          </div>
          {session.current ? (
            <SignOutButton />
          ) : (
            <RevokeSessionDialog sessionId={session.id} sessionLabel={describeSession(session)} />
          )}
        </li>
      ))}
    </ul>
  )
}
