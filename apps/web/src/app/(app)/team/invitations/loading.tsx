import { Loader2 } from 'lucide-react'

export default function Loading() {
  return (
    <div className="flex flex-1 flex-col items-center justify-center gap-2 py-12">
      <Loader2 className="size-5 animate-spin text-primary" aria-hidden="true" />
      <p className="text-sm text-muted-foreground">Loading invitation page…</p>
    </div>
  )
}
