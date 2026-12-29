'use client'

import { Loader2 } from 'lucide-react'
import { useState } from 'react'

import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from '@/components/ui/dialog'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { useIdempotencyKeys } from '@/features/auth/hooks/use-idempotency-keys'
import { BffError } from '@/lib/api/bff-client'

import { useDeactivateAccount } from '../hooks/use-account-security'

const CONFIRM_PHRASE = 'NONAKTIFKAN'

export function DeactivateAccountDialog() {
  const [open, setOpen] = useState(false)
  const [confirmation, setConfirmation] = useState('')
  const idempotencyKeys = useIdempotencyKeys()
  const deactivate = useDeactivateAccount()
  const confirmed = confirmation === CONFIRM_PHRASE
  const error =
    deactivate.error instanceof BffError
      ? deactivate.error
      : deactivate.error instanceof Error
        ? deactivate.error
        : null

  function handleConfirm() {
    deactivate.mutate(idempotencyKeys.keyFor('account-deactivate'), {
      onSuccess: () => {
        setOpen(false)
        setConfirmation('')
      },
    })
  }

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        <Button variant="destructive">Nonaktifkan akun</Button>
      </DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Nonaktifkan akun</DialogTitle>
          <DialogDescription>
            Akun tidak dapat masuk kembali dan semua sesi dicabut. Data dihapus permanen setelah
            masa retensi berakhir. Tindakan ini tidak dapat dibatalkan.
          </DialogDescription>
        </DialogHeader>
        <div className="grid gap-2">
          <Label htmlFor="deactivate-confirmation">
            Ketik {CONFIRM_PHRASE} untuk mengonfirmasi
          </Label>
          <Input
            id="deactivate-confirmation"
            value={confirmation}
            onChange={(event) => setConfirmation(event.target.value.toUpperCase())}
            autoComplete="off"
          />
        </div>
        {error ? (
          <p role="alert" className="text-sm text-destructive">
            {error.message}
          </p>
        ) : null}
        <DialogFooter>
          <Button
            type="button"
            variant="destructive"
            onClick={handleConfirm}
            disabled={!confirmed || deactivate.isPending}
          >
            {deactivate.isPending ? (
              <Loader2 className="size-4 animate-spin" aria-hidden="true" />
            ) : null}
            Nonaktifkan akun permanen
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
