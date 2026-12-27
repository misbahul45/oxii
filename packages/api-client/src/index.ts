/**
 * @oxii/api-client
 * Typed API client for the OXII backend.
 * 
 * Generated from the FastAPI OpenAPI specification using Orval.
 * Uses axios for HTTP requests.
 * 
 * Generated functions map to BFF same-origin routes:
 * - /health, /ready
 * - /api/v1/jobs (GET, POST, GET/{id}, /{id}/events, /summary)
 * - /api/v1/agents (GET, POST /run)
 * - /api/v1/system/status
 */

import type {
  AxiosRequestConfig,
  AxiosResponse
} from 'axios'

import * as API from './generated/oxiiApi'

export type {
  // Core API types
  ValidationErrorCtx,
  ValidationError,
  HTTPValidationError,

  // API response types
  ApiHealthApiHealthGetResult,
  ApiReadyApiReadyGetResult,
  ListAgentsApiV1AgentsGetResult,
  RunAgentApiV1AgentsRunPostResult,
  ListJobsApiV1JobsGetResult,
  CreateJobApiV1JobsPostResult,
  JobSummaryApiV1JobsSummaryGetResult,
  GetJobApiV1JobsJobIdGetResult,
  GetJobEventsApiV1JobsJobIdEventsGetResult,
  SystemStatusApiV1SystemStatusGetResult,
  HealthHealthGetResult,
  ReadyReadyGetResult,

  // Axios config type
  AxiosRequestConfig,
  AxiosResponse,

  // Generated API functions
  apiHealthApiHealthGet,
  apiReadyApiReadyGet,
  listAgentsApiV1AgentsGet,
  runAgentApiV1AgentsRunPost,
  listJobsApiV1JobsGet,
  createJobApiV1JobsPost,
  jobSummaryApiV1JobsSummaryGet,
  getJobApiV1JobsJobIdGet,
  getJobEventsApiV1JobsJobIdEventsGet,
  systemStatusApiV1SystemStatusGet,
  healthHealthGet,
  readyReadyGet,
} from './generated/oxiiApi'

// Export with a namespace for grouped access
export const api = API

// Default export for tree-shaking
export default API