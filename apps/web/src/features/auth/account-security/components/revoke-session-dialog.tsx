'use client'

import { useState, type MouseEvent } from 'react'

import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
  AlertDialogTrigger,
} from '@/components/ui/alert-dialog'
import { Button } from '@/components/ui/button'
import { useIdempotencyKeys } from '@/features/auth/hooks/use-idempotency-keys'
import { BffError } from '@/lib/api/bff-client'

import { useRevokeSession } from '../hooks/use-account-security'

export function RevokeSessionDialog({
  sessionId,
  sessionLabel,
}: {
  sessionId: string
  sessionLabel: string
}) {
  const [open, setOpen] = useState(false)
  const idempotencyKeys = useIdempotencyKeys()
  const revoke = useRevokeSession()
  const error =
    revoke.error instanceof BffError || revoke.error instanceof Error ? revoke.error : null

  function handleConfirm(event: MouseEvent<HTMLButtonElement>) {
    event.preventDefault()
    revoke.mutate(
      { sessionId, idempotencyKey: idempotencyKeys.keyFor(`session-revoke:${sessionId}`) },
      { onSuccess: () => setOpen(false) },
    )
  }

  return (
    <AlertDialog open={open} onOpenChange={setOpen}>
      <AlertDialogTrigger asChild>
        <Button type="button" variant="outline" size="sm" aria-label={`Cabut sesi ${sessionLabel}`}>
          Cabut sesi
        </Button>
      </AlertDialogTrigger>
      <AlertDialogContent>
        <AlertDialogHeader>
          <AlertDialogTitle>Cabut sesi ini?</AlertDialogTitle>
          <AlertDialogDescription>
            Sesi {sessionLabel} langsung berakhir. Perangkat itu harus masuk lagi untuk melanjutkan.
            Sesi yang sedang kamu pakai tidak terpengaruh.
          </AlertDialogDescription>
        </AlertDialogHeader>
        {error ? (
          <p role="alert" className="text-sm text-destructive">
            {error.message}
          </p>
        ) : null}
        <AlertDialogFooter>
          <AlertDialogCancel>Batal</AlertDialogCancel>
          <AlertDialogAction
            variant="destructive"
            onClick={handleConfirm}
            disabled={revoke.isPending}
          >
            Cabut sesi
          </AlertDialogAction>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  )
}
