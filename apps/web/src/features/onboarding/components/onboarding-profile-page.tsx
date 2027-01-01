'use client'

import { useState } from 'react'
import Image from 'next/image'
import Link from 'next/link'
import { Loader2 } from 'lucide-react'

import { PageHeader } from '@/components/shared/page-header'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { BffError } from '@/lib/api/bff-client'
import { useIdempotencyKeyStore } from '@/features/workspace/hooks/use-workspace'

import { useOnboardingProfile, useSaveOnboardingProfile } from '../hooks/use-onboarding'
import { onboardingProfileBodySchema, type OnboardingData } from '../schemas/onboarding.schema'
import {
  BusinessCategoryField,
  OnboardingBadges,
  OnboardingFormError,
  OnboardingLoadError,
  OnboardingLoading,
  OnboardingNotice,
  TargetRevenueField,
} from './onboarding-shared'

export function OnboardingProfilePage() {
  const profileQuery = useOnboardingProfile()
  const [notice, setNotice] = useState<string | null>(null)
  const data = profileQuery.data

  async function reload() {
    setNotice(null)
    await profileQuery.refetch()
  }

  if (profileQuery.isLoading) return <OnboardingLoading />
  if (profileQuery.isError || !data) {
    return (
      <OnboardingLoadError
        message={
          profileQuery.error instanceof Error
            ? profileQuery.error.message
            : 'Profil bisnis tidak dapat dimuat.'
        }
        onRetry={() => void reload()}
      />
    )
  }

  return (
    <main className="flex-1 p-4 sm:p-8 lg:py-12">
      <div className="mx-auto flex w-full max-w-2xl flex-col gap-6 rounded-lg border bg-muted/40 p-4 sm:p-8 [&_[data-slot=card-content]]:px-0 [&_[data-slot=card-header]]:px-0 [&_[data-slot=card]]:gap-4 [&_[data-slot=card]]:bg-transparent [&_[data-slot=card]]:p-0 [&_[data-slot=card]]:shadow-none [&_[data-slot=card]]:ring-0">
        <div className="relative aspect-[3.7] overflow-hidden rounded-md">
          <Image
            src="/cafe.jpg"
            alt=""
            fill
            sizes="(max-width: 768px) 92vw, 604px"
            className="object-cover"
          />
        </div>
        <PageHeader
          title="Lengkapi profil usaha"
          description="Simpan informasi dasar bisnis sebagai draf. Anda dapat meninjau dan mengonfirmasinya setelah data lengkap."
          actions={
            <>
              <OnboardingBadges data={data} />
              <Button asChild variant="outline" size="sm">
                <Link href="/onboarding">Konfirmasi bisnis</Link>
              </Button>
            </>
          }
        />
        {notice ? <OnboardingNotice>{notice}</OnboardingNotice> : null}
        <ManualProfileForm
          key={`${data.profile.business_id}-${data.profile.version}`}
          initialData={data}
          onSaved={setNotice}
          onClearNotice={() => setNotice(null)}
          onReload={reload}
        />
      </div>
    </main>
  )
}

function ManualProfileForm({
  initialData,
  onSaved,
  onClearNotice,
  onReload,
}: {
  initialData: OnboardingData
  onSaved: (message: string) => void
  onClearNotice: () => void
  onReload: () => Promise<void>
}) {
  const profile = initialData.profile
  const [businessName, setBusinessName] = useState(profile.business_name)
  const [businessCategory, setBusinessCategory] = useState(profile.business_category)
  const [location, setLocation] = useState(profile.details.location ?? '')
  const [targetRevenue, setTargetRevenue] = useState(profile.details.target_monthly_revenue ?? '')
  const [formError, setFormError] = useState<string | null>(null)
  const [conflict, setConflict] = useState(false)
  const { getKey, clearKey } = useIdempotencyKeyStore()
  const saveMutation = useSaveOnboardingProfile()

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setFormError(null)
    setConflict(false)
    onClearNotice()
    const parsed = onboardingProfileBodySchema.safeParse({
      expected_version: profile.version,
      business_name: businessName,
      business_category: businessCategory,
      location,
      target_monthly_revenue: targetRevenue,
    })
    if (!parsed.success) {
      setFormError(parsed.error.issues[0]?.message ?? 'Periksa kembali isian profil.')
      return
    }
    const signature = JSON.stringify(['onboarding_profile', parsed.data])
    const idempotencyKey = getKey(signature)
    try {
      await saveMutation.mutateAsync({ body: parsed.data, idempotencyKey })
      clearKey(signature)
      onSaved('Draf profil tersimpan')
    } catch (error) {
      if (error instanceof BffError && error.status === 409) setConflict(true)
      setFormError(error instanceof Error ? error.message : 'Gagal menyimpan draf profil.')
    }
  }

  async function handleReload() {
    setFormError(null)
    setConflict(false)
    await onReload()
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-lg">Informasi usaha</CardTitle>
        <CardDescription>
          Nama, kategori, lokasi, dan target usaha wajib diisi sebelum draf dapat disimpan.
        </CardDescription>
      </CardHeader>
      <CardContent>
        <form noValidate onSubmit={(event) => void handleSubmit(event)} className="space-y-5">
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
            <div className="space-y-1.5">
              <Label htmlFor="onboarding-business-name">Nama bisnis</Label>
              <Input
                id="onboarding-business-name"
                value={businessName}
                onChange={(event) => setBusinessName(event.target.value)}
                autoComplete="organization"
                maxLength={200}
                required
              />
            </div>
            <BusinessCategoryField
              id="onboarding-business-category"
              value={businessCategory}
              onChange={setBusinessCategory}
            />
            <div className="space-y-1.5">
              <Label htmlFor="onboarding-business-location">Lokasi</Label>
              <Input
                id="onboarding-business-location"
                value={location}
                onChange={(event) => setLocation(event.target.value)}
                placeholder="Contoh: Jakarta Selatan"
                autoComplete="address-level2"
                maxLength={200}
                required
              />
            </div>
            <TargetRevenueField
              id="onboarding-business-revenue"
              value={targetRevenue}
              onChange={setTargetRevenue}
            />
          </div>
          {formError ? (
            <OnboardingFormError
              message={formError}
              onReload={conflict ? () => void handleReload() : undefined}
            />
          ) : null}
          <div className="flex flex-col gap-3 border-t border-border pt-4 sm:flex-row sm:items-center sm:justify-between">
            <p className="text-xs text-muted-foreground">
              Perubahan tetap berstatus draf sampai Anda mengonfirmasi bisnis.
            </p>
            <Button
              type="submit"
              size="lg"
              className="w-full sm:w-auto"
              disabled={saveMutation.isPending}
            >
              {saveMutation.isPending ? (
                <Loader2 aria-hidden="true" className="animate-spin" />
              ) : null}
              Simpan draf profil
            </Button>
          </div>
        </form>
      </CardContent>
    </Card>
  )
}
