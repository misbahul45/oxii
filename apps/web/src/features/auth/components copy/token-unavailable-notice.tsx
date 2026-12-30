import Link from 'next/link'

import { authStyles } from '../lib/auth-styles'

export function TokenUnavailableNotice({
  kind,
  recoveryHref,
  recoveryLabel,
}: {
  kind: 'missing' | 'invalid'
  recoveryHref: string
  recoveryLabel: string
}) {
  return (
    <div className="space-y-4">
      <div className={authStyles.notice}>
        <p className="font-medium text-foreground">
          {kind === 'missing' ? 'Tautan tidak lengkap' : 'Tautan tidak valid'}
        </p>
        <p className="mt-2">
          Tautan ini tidak membawa token yang bisa dipakai, jadi tidak ada yang diubah. Buka tautan
          terbaru dari email. Setiap token hanya berlaku sekali dan bisa kedaluwarsa.
        </p>
      </div>
      <Link href={recoveryHref} className={authStyles.inlineLink}>
        {recoveryLabel}
      </Link>
    </div>
  )
}
