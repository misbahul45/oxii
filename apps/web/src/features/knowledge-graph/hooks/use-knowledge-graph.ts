'use client'

import { useMutation } from '@tanstack/react-query'
import { toast } from 'sonner'

import { linkProduct, resolveEntity } from '../api/knowledge-graph.api'
import type {
  KnowledgeGraphLinkBody,
  KnowledgeGraphResolveBody,
} from '../schemas/knowledge-graph.schema'

export function useLinkProduct() {
  return useMutation({
    mutationFn: (input: { body: KnowledgeGraphLinkBody; idempotencyKey?: string }) =>
      linkProduct(input.body, input.idempotencyKey ?? crypto.randomUUID()),
    onSuccess: () => toast.success('Produk berhasil ditautkan ke sumber pengetahuan.'),
  })
}

export function useResolveEntity() {
  return useMutation({
    mutationFn: (input: { body: KnowledgeGraphResolveBody; idempotencyKey?: string }) =>
      resolveEntity(input.body, input.idempotencyKey ?? crypto.randomUUID()),
    onSuccess: () => toast.success('Entitas berhasil diselesaikan dan ditautkan.'),
  })
}
