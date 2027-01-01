'use client'

import { useState } from 'react'
import Image from 'next/image'
import Link from 'next/link'
import { Loader2 } from 'lucide-react'

import { PageHeader } from '@/components/shared/page-header'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { BffError } from '@/lib/api/bff-client'
import { useIdempotencyKeyStore } from '@/features/workspace/hooks/use-workspace'

import { useConfirmOnboarding, useOnboardingProfile } from '../hooks/use-onboarding'
import { onboardingConfirmationBodySchema, type OnboardingData } from '../schemas/onboarding.schema'
import {
  BusinessCategoryField,
  OnboardingBadges,
  OnboardingFormError,
  OnboardingLoadError,
  OnboardingLoading,
  OnboardingNotice,
  TargetRevenueField,
} from './onboarding-shared'

export function OnboardingPage() {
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
          title="Konfirmasi bisnis Anda"
          description="Periksa kategori usaha dan target omzet bulanan. Konfirmasi menyimpan jawaban pada profil bisnis Anda."
          actions={
            <>
              <OnboardingBadges data={data} />
              <Button asChild variant="outline" size="sm">
                <Link href="/onboarding/profile">Ubah profil</Link>
              </Button>
            </>
          }
        />
        {notice ? <OnboardingNotice>{notice}</OnboardingNotice> : null}
        <ConfirmationForm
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

function ConfirmationForm({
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
  const [businessCategory, setBusinessCategory] = useState(profile.business_category)
  const [targetRevenue, setTargetRevenue] = useState(profile.details.target_monthly_revenue ?? '')
  const [formError, setFormError] = useState<string | null>(null)
  const [conflict, setConflict] = useState(false)
  const { getKey, clearKey } = useIdempotencyKeyStore()
  const confirmMutation = useConfirmOnboarding()

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setFormError(null)
    setConflict(false)
    onClearNotice()
    const parsed = onboardingConfirmationBodySchema.safeParse({
      expected_version: profile.version,
      business_category: businessCategory,
      target_monthly_revenue: targetRevenue,
    })
    if (!parsed.success) {
      setFormError(parsed.error.issues[0]?.message ?? 'Periksa kembali isian konfirmasi.')
      return
    }
    const signature = JSON.stringify(['onboarding_confirmation', parsed.data])
    const idempotencyKey = getKey(signature)
    try {
      await confirmMutation.mutateAsync({ body: parsed.data, idempotencyKey })
      clearKey(signature)
      onSaved('Bisnis terkonfirmasi')
    } catch (error) {
      if (error instanceof BffError && error.status === 409) setConflict(true)
      setFormError(error instanceof Error ? error.message : 'Gagal mengonfirmasi bisnis.')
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
        <CardTitle className="text-lg">Jenis usaha dan target</CardTitle>
        <CardDescription>
          Data tersimpan atas nama {profile.business_name}. Versi profil saat ini adalah v
          {profile.version}.
        </CardDescription>
      </CardHeader>
      <CardContent>
        <form noValidate onSubmit={(event) => void handleSubmit(event)} className="space-y-5">
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
            <BusinessCategoryField
              id="onboarding-confirmation-category"
              value={businessCategory}
              onChange={setBusinessCategory}
            />
            <TargetRevenueField
              id="onboarding-confirmation-revenue"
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
            <Button asChild variant="ghost" size="sm" className="w-full sm:w-auto">
              <Link href="/workspace">Buka Bisnis Saya</Link>
            </Button>
            <Button
              type="submit"
              size="lg"
              className="w-full sm:w-auto"
              disabled={confirmMutation.isPending}
            >
              {confirmMutation.isPending ? (
                <Loader2 aria-hidden="true" className="animate-spin" />
              ) : null}
              Konfirmasi bisnis
            </Button>
          </div>
        </form>
      </CardContent>
    </Card>
  )
}
