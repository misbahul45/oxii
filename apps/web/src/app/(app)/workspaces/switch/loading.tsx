import { Loader2 } from 'lucide-react'

export default function Loading() {
  return (
    <div className="flex min-h-svh flex-col items-center justify-center py-12">
      <Loader2 className="animate-spin text-primary" aria-hidden="true" />
      <p>Memuat daftar ruang kerja…</p>
    </div>
  )
}
