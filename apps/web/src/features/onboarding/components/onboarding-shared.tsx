import type { ReactNode } from 'react'
import { AlertTriangle, CheckCircle2, Loader2 } from 'lucide-react'

import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'

import { BUSINESS_CATEGORY_OPTIONS, type OnboardingData } from '../schemas/onboarding.schema'

export function OnboardingLoading() {
  return (
    <main className="flex flex-1 flex-col items-center justify-center gap-3 p-6 py-16">
      <Loader2 aria-hidden="true" className="size-6 animate-spin text-muted-foreground" />
      <p className="text-sm text-muted-foreground">Memuat profil bisnis...</p>
    </main>
  )
}

export function OnboardingLoadError({
  message,
  onRetry,
}: {
  message: string
  onRetry: () => void
}) {
  return (
    <main className="flex-1 p-4 sm:p-6">
      <Alert className="mx-auto max-w-3xl border-red-700/30 bg-red-50 text-red-900 dark:border-red-500/40 dark:bg-red-950/50 dark:text-red-100">
        <AlertTriangle aria-hidden="true" className="size-4 text-red-700 dark:text-red-300" />
        <AlertTitle>Profil bisnis tidak tersedia</AlertTitle>
        <AlertDescription className="space-y-3">
          <p>{message}</p>
          <Button type="button" variant="outline" size="sm" onClick={onRetry}>
            Coba lagi
          </Button>
        </AlertDescription>
      </Alert>
    </main>
  )
}

export function OnboardingNotice({ children }: { children: ReactNode }) {
  return (
    <Alert className="border-emerald-700/30 bg-emerald-50 text-emerald-950 dark:border-emerald-500/40 dark:bg-emerald-950/40 dark:text-emerald-100">
      <CheckCircle2 aria-hidden="true" className="size-4 text-emerald-700 dark:text-emerald-300" />
      <AlertTitle>{children}</AlertTitle>
    </Alert>
  )
}

export function OnboardingBadges({ data }: { data: OnboardingData }) {
  const confirmed = data.status === 'confirmed'
  return (
    <div className="flex flex-wrap items-center gap-2">
      <span
        data-testid="onboarding-status"
        className={
          confirmed
            ? 'inline-flex items-center rounded-full bg-emerald-50 px-2.5 py-1 text-xs font-medium text-emerald-800 dark:bg-emerald-950/50 dark:text-emerald-300'
            : 'inline-flex items-center rounded-full bg-amber-50 px-2.5 py-1 text-xs font-medium text-amber-900 dark:bg-amber-950/50 dark:text-amber-200'
        }
      >
        {confirmed ? 'Terkonfirmasi' : 'Draf'}
      </span>
      <span
        data-testid="onboarding-version"
        className="font-mono text-xs text-muted-foreground tabular-nums"
      >
        v{data.profile.version}
      </span>
    </div>
  )
}

export function BusinessCategoryField({
  id,
  value,
  onChange,
}: {
  id: string
  value: string
  onChange: (value: string) => void
}) {
  return (
    <div className="space-y-1.5">
      <Label htmlFor={id}>Kategori bisnis</Label>
      <Select value={value} onValueChange={onChange}>
        <SelectTrigger id={id} className="w-full">
          <SelectValue />
        </SelectTrigger>
        <SelectContent>
          {BUSINESS_CATEGORY_OPTIONS.map((category) => (
            <SelectItem key={category.value} value={category.value}>
              {category.label}
            </SelectItem>
          ))}
          {!BUSINESS_CATEGORY_OPTIONS.some((category) => category.value === value) && (
            <SelectItem value={value}>{value}</SelectItem>
          )}
        </SelectContent>
      </Select>
    </div>
  )
}

export function TargetRevenueField({
  id,
  value,
  onChange,
}: {
  id: string
  value: string
  onChange: (value: string) => void
}) {
  return (
    <div className="space-y-1.5">
      <Label htmlFor={id}>Target omzet bulanan (IDR)</Label>
      <Input
        id={id}
        value={value}
        onChange={(event) => onChange(event.target.value)}
        placeholder="Contoh: 50000000"
        inputMode="decimal"
        autoComplete="off"
        maxLength={64}
        className="font-sans tabular-nums"
        required
      />
      <p className="text-xs text-muted-foreground">Masukkan angka tanpa titik atau koma.</p>
    </div>
  )
}

export function OnboardingFormError({
  message,
  onReload,
}: {
  message: string
  onReload?: () => void
}) {
  return (
    <div
      role="alert"
      className="flex items-start gap-2.5 rounded-lg bg-red-50 px-4 py-3 text-sm text-red-900 dark:bg-red-950/50 dark:text-red-100"
    >
      <AlertTriangle
        aria-hidden="true"
        className="mt-0.5 size-4 shrink-0 text-red-700 dark:text-red-300"
      />
      <div className="space-y-2">
        <p className="font-medium">Profil belum disimpan</p>
        <p>{message}</p>
        {onReload ? (
          <Button type="button" variant="outline" size="sm" onClick={onReload}>
            Muat ulang versi terbaru
          </Button>
        ) : null}
      </div>
    </div>
  )
}
