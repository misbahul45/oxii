'use client'

import { Button } from '@/components/ui/button'

export default function Error({ reset }: { reset: () => void }) {
  return (
    <div className="flex flex-col items-start gap-3 p-6">
      <p className="text-destructive">Gagal memuat daftar ruang kerja.</p>
      <Button type="button" variant="outline" onClick={reset}>
        Coba lagi
      </Button>
    </div>
  )
}
