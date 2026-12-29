'use client'

import { useState } from 'react'

import { createIdempotencyKeyStore } from '@/lib/api/idempotency'

export function useIdempotencyKeys() {
  const [store] = useState(createIdempotencyKeyStore)
  return store
}
