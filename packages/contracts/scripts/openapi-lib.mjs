import { spawnSync } from 'node:child_process'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const scriptDirectory = dirname(fileURLToPath(import.meta.url))

export const PACKAGE_ROOT = resolve(scriptDirectory, '..')
export const REPO_ROOT = resolve(PACKAGE_ROOT, '..', '..')
export const OPENAPI_PATH = resolve(PACKAGE_ROOT, 'openapi.json')

const UV_ARGS = ['run', '--project', 'apps/api', 'python', '-m', 'oxii.scripts.export_openapi']

export const EXPORT_COMMAND = `uv ${UV_ARGS.join(' ')}`

/** Public operations required by the shared FastAPI contract. */
export const REQUIRED_OPERATIONS = [
  ['get', '/health'],
  ['get', '/ready'],
  ['get', '/api/v1/jobs'],
  ['post', '/api/v1/jobs'],
  ['get', '/api/v1/jobs/{job_id}'],
  ['get', '/api/v1/jobs/{job_id}/events'],
  ['get', '/api/v1/jobs/summary'],
  ['get', '/api/v1/agents'],
  ['post', '/api/v1/agents/run'],
  ['get', '/api/v1/system/status'],
]

function isRecord(value) {
  return typeof value === 'object' && value !== null && !Array.isArray(value)
}

function sortValue(value) {
  if (Array.isArray(value)) {
    return value.map(sortValue)
  }

  if (isRecord(value)) {
    const sorted = {}
    for (const key of Object.keys(value).sort()) {
      sorted[key] = sortValue(value[key])
    }
    return sorted
  }

  return value
}

function excerpt(text, limit = 500) {
  const normalized = String(text ?? '').trim()
  return normalized.length > limit ? `${normalized.slice(0, limit)}…` : normalized
}

/**
 * Export the canonical FastAPI OpenAPI schema without starting a service.
 * The backend module is expected to print one JSON document on stdout.
 */
export function runOpenApiExport({ root = REPO_ROOT, spawn = spawnSync } = {}) {
  const result = spawn('uv', UV_ARGS, {
    cwd: root,
    encoding: 'utf8',
    env: process.env,
    maxBuffer: 64 * 1024 * 1024,
  })

  if (result.error) {
    throw new Error(`Failed to start "${EXPORT_COMMAND}" from ${root}: ${result.error.message}`)
  }

  if (result.status !== 0) {
    const stderr = excerpt(result.stderr)
    const stdout = excerpt(result.stdout)
    const details = [stderr, stdout].filter(Boolean).join('\n')
    throw new Error(
      `OpenAPI export failed (exit ${String(result.status ?? 'unknown')}) while running "${EXPORT_COMMAND}" from ${root}${details ? `:\n${details}` : ''}`,
    )
  }

  const stdout = typeof result.stdout === 'string' ? result.stdout : String(result.stdout ?? '')
  if (!stdout.trim()) {
    throw new Error(`OpenAPI export produced no stdout while running "${EXPORT_COMMAND}"`)
  }

  let document
  try {
    document = JSON.parse(stdout)
  } catch (error) {
    throw new Error(
      `OpenAPI export did not print valid JSON while running "${EXPORT_COMMAND}": ${error instanceof Error ? error.message : String(error)}\nReceived: ${excerpt(stdout)}`,
    )
  }

  if (!isRecord(document)) {
    throw new Error('OpenAPI export must return a JSON object at the document root')
  }

  return document
}

/** Recursively sort object keys so canonical diffs do not depend on serialization order. */
export function normalizeOpenApiDocument(document) {
  if (!isRecord(document)) {
    throw new TypeError('OpenAPI document must be a JSON object')
  }
  return sortValue(document)
}

export function serializeOpenApiDocument(document) {
  return `${JSON.stringify(normalizeOpenApiDocument(document), null, 2)}\n`
}

export function validateCanonicalOpenApi(document) {
  if (!isRecord(document)) {
    throw new Error('OpenAPI document must be a JSON object')
  }

  const errors = []

  if (typeof document.openapi !== 'string' || !document.openapi.startsWith('3.')) {
    errors.push('openapi must be an OpenAPI 3.x version string')
  }

  if (
    !isRecord(document.info) ||
    typeof document.info.title !== 'string' ||
    typeof document.info.version !== 'string'
  ) {
    errors.push('info must contain string title and version')
  }

  const paths = isRecord(document.paths) ? document.paths : {}
  if (!isRecord(document.paths)) {
    errors.push('paths must be an object')
  }

  for (const [method, path] of REQUIRED_OPERATIONS) {
    const pathItem = paths[path]
    if (!isRecord(pathItem)) {
      errors.push(`missing required path ${path}`)
      continue
    }

    const operation = pathItem[method]
    if (!isRecord(operation)) {
      errors.push(`missing required operation ${method.toUpperCase()} ${path}`)
      continue
    }

    if (!isRecord(operation.responses) || Object.keys(operation.responses).length === 0) {
      errors.push(`operation ${method.toUpperCase()} ${path} has no responses`)
    }
  }

  if (errors.length > 0) {
    throw new Error(`OpenAPI contract validation failed:\n - ${errors.join('\n - ')}`)
  }

  return document
}
