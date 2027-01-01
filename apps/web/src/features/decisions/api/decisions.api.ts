import { bffRequest } from '@/lib/api/bff-client'

import {
  decisionApproveBodySchema,
  decisionApproveResultSchema,
  decisionReauthBodySchema,
  decisionReauthResultSchema,
  decisionRevisionBodySchema,
  decisionRevisionResultSchema,
  policyActivateBodySchema,
  policyListSchema,
  policyRecordSchema,
  policySetBodySchema,
  proposalListSchema,
  type DecisionApproveBody,
  type DecisionApproveResult,
  type DecisionReauthBody,
  type DecisionReauthResult,
  type DecisionRevisionBody,
  type DecisionRevisionResult,
  type PolicyActivateBody,
  type PolicyList,
  type PolicyRecord,
  type PolicySetBody,
  type ProposalList,
} from '../schemas/decisions.schema'

export async function approveDecision(
  body: DecisionApproveBody,
  idempotencyKey: string,
): Promise<DecisionApproveResult> {
  const payload = decisionApproveBodySchema.parse(body)
  const data = await bffRequest<unknown>('/bff/decisions/requests', {
    method: 'POST',
    body: payload,
    headers: { 'Idempotency-Key': idempotencyKey },
    redirectOnUnauthorized: true,
  })
  return decisionApproveResultSchema.parse(data)
}

export async function reauthenticate(
  body: DecisionReauthBody,
  idempotencyKey: string,
): Promise<DecisionReauthResult> {
  const payload = decisionReauthBodySchema.parse(body)
  const data = await bffRequest<unknown>('/bff/decisions/reauth', {
    method: 'POST',
    body: payload,
    headers: { 'Idempotency-Key': idempotencyKey },
    redirectOnUnauthorized: true,
  })
  return decisionReauthResultSchema.parse(data)
}

export async function requestRevision(
  actionId: string,
  body: DecisionRevisionBody,
  idempotencyKey: string,
): Promise<DecisionRevisionResult> {
  const payload = decisionRevisionBodySchema.parse(body)
  const data = await bffRequest<unknown>(
    `/bff/decisions/${encodeURIComponent(actionId)}/revision`,
    {
      method: 'POST',
      body: payload,
      headers: { 'Idempotency-Key': idempotencyKey },
      redirectOnUnauthorized: true,
    },
  )
  return decisionRevisionResultSchema.parse(data)
}

export async function listProposals(workspaceSlug: string): Promise<ProposalList> {
  const data = await bffRequest<unknown>(
    `/bff/decisions/proposals?workspace_slug=${encodeURIComponent(workspaceSlug)}`,
    { redirectOnUnauthorized: true },
  )
  return proposalListSchema.parse(data)
}

export async function setPolicyThreshold(
  body: PolicySetBody,
  idempotencyKey: string,
): Promise<PolicyRecord> {
  const payload = policySetBodySchema.parse(body)
  const data = await bffRequest<unknown>('/bff/decisions/policy', {
    method: 'POST',
    body: payload,
    headers: { 'Idempotency-Key': idempotencyKey },
    redirectOnUnauthorized: true,
  })
  return policyRecordSchema.parse(data)
}

export async function listPolicies(workspaceSlug: string): Promise<PolicyList> {
  const data = await bffRequest<unknown>(
    `/bff/decisions/policies?workspace_slug=${encodeURIComponent(workspaceSlug)}`,
    { redirectOnUnauthorized: true },
  )
  return policyListSchema.parse(data)
}

export async function activatePolicyRevision(
  policyId: string,
  body: PolicyActivateBody,
  idempotencyKey: string,
): Promise<PolicyRecord> {
  const payload = policyActivateBodySchema.parse(body)
  const data = await bffRequest<unknown>(
    `/bff/decisions/policies/${encodeURIComponent(policyId)}/activate`,
    {
      method: 'POST',
      body: payload,
      headers: { 'Idempotency-Key': idempotencyKey },
      redirectOnUnauthorized: true,
    },
  )
  return policyRecordSchema.parse(data)
}
