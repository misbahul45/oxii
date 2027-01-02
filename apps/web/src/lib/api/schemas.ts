import { z } from 'zod'

import {
  AUTH_TOKEN_MAX_CHARS,
  AUTH_TOKEN_MIN_CHARS,
  DEFAULT_PAGE_SIZE,
  MAX_TASK_CHARS,
  PASSWORD_MAX_CHARS,
  PASSWORD_MIN_CHARS,
} from '@/lib/config/app'

export const jobStatusSchema = z.enum([
  'queued',
  'dispatching',
  'running',
  'awaiting_approval',
  'retrying',
  'completed',
  'failed',
  'cancelled',
  'dispatch_failed',
])

export const loginBodySchema = z
  .object({
    email: z.string().trim().toLowerCase().max(320).pipe(z.email()),
    password: z.string().min(1, 'Password is required').max(256),
  })
  .strict()

export const createJobBodySchema = z
  .object({
    task: z
      .string()
      .trim()
      .min(1, 'Enter a task before submitting')
      .max(MAX_TASK_CHARS, `Task must be ${MAX_TASK_CHARS} characters or fewer`),
  })
  .strict()

const statusQuerySchema = z.preprocess(
  (value) => (typeof value === 'string' && value.trim() === '' ? undefined : value),
  jobStatusSchema.optional(),
)

export const jobListQuerySchema = z
  .object({
    page: z.coerce.number().int().min(1).default(1),
    page_size: z.coerce.number().int().min(1).max(50).default(DEFAULT_PAGE_SIZE),
    status: statusQuerySchema,
  })
  .strict()

export const jobIdSchema = z.uuid()

export const idempotencyKeySchema = z
  .string()
  .trim()
  .min(8, 'Idempotency-Key must be at least 8 characters')
  .max(128, 'Idempotency-Key is too long')
  .regex(/^[A-Za-z0-9_-]+$/, 'Idempotency-Key contains invalid characters')

export const publicUserSchema = z.object({
  id: z.string().min(1),
  tenant_id: z.string().min(1),
  email: z.string().min(1),
  role: z.string().min(1),
})

export const loginResponseDataSchema = z.object({
  token: z.string().min(1),
  user: publicUserSchema,
})

const accountEmailSchema = z.string().trim().toLowerCase().max(320).pipe(z.email())

const accountPasswordSchema = z
  .string()
  .min(PASSWORD_MIN_CHARS, `Password must be at least ${PASSWORD_MIN_CHARS} characters`)
  .max(PASSWORD_MAX_CHARS, `Password must be ${PASSWORD_MAX_CHARS} characters or fewer`)

const authTokenSchema = z
  .string()
  .trim()
  .min(AUTH_TOKEN_MIN_CHARS, 'Verification token is invalid')
  .max(AUTH_TOKEN_MAX_CHARS, 'Verification token is invalid')
  .regex(/^\S+$/, 'Verification token is invalid')

export const registrationBodySchema = z
  .object({
    email: accountEmailSchema,
    password: accountPasswordSchema,
  })
  .strict()

export const passwordResetRequestBodySchema = z
  .object({
    email: accountEmailSchema,
  })
  .strict()

export const emailVerificationBodySchema = z
  .object({
    token: authTokenSchema,
  })
  .strict()

export const passwordResetConfirmBodySchema = z
  .object({
    token: authTokenSchema,
    password: accountPasswordSchema,
  })
  .strict()

export const registrationDataSchema = z.object({
  status: z.enum(['registration_accepted', 'pending_verification']),
})

export const emailVerificationDataSchema = z.object({
  status: z.literal('active'),
})

export const passwordResetRequestDataSchema = z.object({
  status: z.literal('reset_requested'),
})

export const passwordResetConfirmDataSchema = z.object({
  status: z.literal('password_reset'),
})
