'use client'

import { useQuery } from '@tanstack/react-query'
import { Loader2 } from 'lucide-react'
import { useEffect } from 'react'
import { useRouter } from 'next/navigation'

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { fetchSessionUser } from '@/features/auth/api/auth.api'
import { requireAuth } from '@/lib/auth/route-guard'

import { ActiveSessionsCard } from './active-sessions-card'
import { DeactivateAccountDialog } from './deactivate-account-dialog'

export function AccountSecurityPage() {
  const router = useRouter()

  useEffect(() => {
    requireAuth().catch(() => router.replace('/login'))
  }, [router])

  const {
    data: user,
    isLoading,
    error,
  } = useQuery({ queryKey: ['auth-session-user'], queryFn: fetchSessionUser })

  if (isLoading) {
    return (
      <main className="flex flex-1 flex-col items-center justify-center py-12">
        <Loader2 className="size-6 animate-spin" aria-hidden="true" />
        <p>Memuat keamanan akun…</p>
      </main>
    )
  }

  if (error || !user) {
    return (
      <main className="flex-1 p-6">
        <div className="mx-auto max-w-3xl">
          <Card>
            <CardContent>
              <p className="text-destructive">
                {error instanceof Error ? error.message : 'Gagal memuat keamanan akun'}
              </p>
            </CardContent>
          </Card>
        </div>
      </main>
    )
  }

  return (
    <main className="flex-1 p-6">
      <div className="mx-auto flex max-w-3xl flex-col gap-6">
        <h1 className="type-page-heading">Keamanan akun</h1>
        <Card>
          <CardHeader>
            <CardTitle>Sesi aktif</CardTitle>
            <CardDescription>
              Periksa setiap sesi masuk untuk akun ini dan cabut yang tidak kamu kenali.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <ActiveSessionsCard email={user.email} />
          </CardContent>
        </Card>
        <Card>
          <CardHeader>
            <CardTitle>Nonaktifkan akun</CardTitle>
            <CardDescription>
              Menonaktifkan akun mencabut semua sesi dan menghapus data setelah masa retensi
              berakhir. Pemilik tunggal ruang kerja harus memindahkan kepemilikan lebih dulu.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <DeactivateAccountDialog />
          </CardContent>
        </Card>
      </div>
    </main>
  )
}
