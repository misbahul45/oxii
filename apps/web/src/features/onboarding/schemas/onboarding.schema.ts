import { z } from 'zod'

import {
  businessProfileSchema,
  workspaceTextSchema,
} from '@/features/workspace/schemas/workspace.schema'

const REVENUE_PATTERN = /^\d+(?:\.\d{1,2})?$/

export const BUSINESS_CATEGORY_OPTIONS = [
  { value: 'retail', label: 'Ritel' },
  { value: 'food_beverage', label: 'Makanan & Minuman' },
  { value: 'services', label: 'Jasa' },
  { value: 'fashion', label: 'Fesyen' },
  { value: 'health_beauty', label: 'Kesehatan & Kecantikan' },
  { value: 'other', label: 'Lainnya' },
] as const

const categorySchema = z
  .string()
  .trim()
  .min(1, 'Kategori wajib diisi.')
  .max(120, 'Kategori maksimal 120 karakter.')

const revenueSchema = z
  .string()
  .trim()
  .min(1, 'Target omzet wajib diisi.')
  .max(64, 'Target omzet maksimal 64 karakter.')
  .regex(REVENUE_PATTERN, 'Target omzet harus berupa angka desimal non-negatif.')

export const onboardingProfileBodySchema = z
  .object({
    expected_version: z.number().int().min(1),
    business_name: workspaceTextSchema,
    business_category: categorySchema,
    location: z
      .string()
      .trim()
      .min(1, 'Lokasi wajib diisi.')
      .max(200, 'Lokasi maksimal 200 karakter.'),
    target_monthly_revenue: revenueSchema,
  })
  .strict()

export const onboardingConfirmationBodySchema = z
  .object({
    expected_version: z.number().int().min(1),
    business_category: categorySchema,
    target_monthly_revenue: revenueSchema,
  })
  .strict()

export const onboardingDataSchema = z
  .object({
    status: z.enum(['draft', 'confirmed']),
    profile: businessProfileSchema,
  })
  .strict()

export type OnboardingProfileBody = z.infer<typeof onboardingProfileBodySchema>
export type OnboardingConfirmationBody = z.infer<typeof onboardingConfirmationBodySchema>
export type OnboardingData = z.infer<typeof onboardingDataSchema>
