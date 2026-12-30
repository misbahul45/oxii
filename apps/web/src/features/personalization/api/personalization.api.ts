import { bffRequest } from '@/lib/api/bff-client'

import {
  personalizationPreferencesSchema,
  personalizationResetBodySchema,
  personalizationSaveBodySchema,
  type PersonalizationPreferences,
  type PersonalizationResetBody,
  type PersonalizationSaveBody,
} from '../schemas/personalization.schema'

export async function getPreferences(
  workspaceSlug: string,
): Promise<PersonalizationPreferences> {
  const search = new URLSearchParams({ workspace_slug: workspaceSlug })
  const data = await bffRequest<unknown>(`/bff/personalization?${search.toString()}`, {
    method: 'GET',
    redirectOnUnauthorized: true,
  })
  return personalizationPreferencesSchema.parse(data)
}

export async function savePreferences(
  body: PersonalizationSaveBody,
  idempotencyKey: string,
): Promise<PersonalizationPreferences> {
  const payload = personalizationSaveBodySchema.parse(body)
  const data = await bffRequest<unknown>('/bff/personalization/requests', {
    method: 'POST',
    body: payload,
    headers: { 'Idempotency-Key': idempotencyKey },
    redirectOnUnauthorized: true,
  })
  return personalizationPreferencesSchema.parse(data)
}

export async function resetPreferences(
  body: PersonalizationResetBody,
  idempotencyKey: string,
): Promise<PersonalizationPreferences> {
  const payload = personalizationResetBodySchema.parse(body)
  const data = await bffRequest<unknown>('/bff/personalization/reset', {
    method: 'POST',
    body: payload,
    headers: { 'Idempotency-Key': idempotencyKey },
    redirectOnUnauthorized: true,
  })
  return personalizationPreferencesSchema.parse(data)
}
