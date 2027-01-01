import { bffRequest } from '@/lib/api/bff-client'

import {
  onboardingConfirmationBodySchema,
  onboardingDataSchema,
  onboardingProfileBodySchema,
  type OnboardingConfirmationBody,
  type OnboardingData,
  type OnboardingProfileBody,
} from '../schemas/onboarding.schema'

export async function getOnboardingProfile(): Promise<OnboardingData> {
  const data = await bffRequest<unknown>('/bff/onboarding/profile', {
    method: 'GET',
    redirectOnUnauthorized: true,
  })
  return onboardingDataSchema.parse(data)
}

export async function saveOnboardingProfile(
  body: OnboardingProfileBody,
  idempotencyKey: string,
): Promise<OnboardingData> {
  const payload = onboardingProfileBodySchema.parse(body)
  const data = await bffRequest<unknown>('/bff/onboarding/profile', {
    method: 'POST',
    body: payload,
    headers: { 'Idempotency-Key': idempotencyKey },
    redirectOnUnauthorized: true,
  })
  return onboardingDataSchema.parse(data)
}

export async function confirmOnboarding(
  body: OnboardingConfirmationBody,
  idempotencyKey: string,
): Promise<OnboardingData> {
  const payload = onboardingConfirmationBodySchema.parse(body)
  const data = await bffRequest<unknown>('/bff/onboarding/requests', {
    method: 'POST',
    body: payload,
    headers: { 'Idempotency-Key': idempotencyKey },
    redirectOnUnauthorized: true,
  })
  return onboardingDataSchema.parse(data)
}
