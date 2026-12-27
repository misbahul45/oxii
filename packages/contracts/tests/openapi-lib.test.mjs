import assert from 'node:assert/strict'
import { describe, it } from 'node:test'

import {
  EXPORT_COMMAND,
  REQUIRED_OPERATIONS,
  normalizeOpenApiDocument,
  runOpenApiExport,
  serializeOpenApiDocument,
  validateCanonicalOpenApi,
} from '../scripts/openapi-lib.mjs'

function createMinimalDocument() {
  const paths = {}
  for (const [method, path] of REQUIRED_OPERATIONS) {
    paths[path] ??= {}
    paths[path][method] = {
      operationId: `${method}_${path.replaceAll('/', '_')}`,
      responses: {
        '200': {
          description: 'OK',
          content: {
            'application/json': { schema: { type: 'object' } },
          },
        },
      },
    }
  }

  return {
    openapi: '3.1.0',
    info: { title: 'OXII API', version: '0.1.0' },
    paths,
  }
}

describe('OpenAPI contract helpers', () => {
  it('normalizes object keys deterministically while preserving array order', () => {
    const left = {
      z: 1,
      a: { y: 2, b: 3 },
      items: [
        { d: 4, c: 5 },
        { b: 6, a: 7 },
      ],
    }
    const right = {
      items: [
        { c: 5, d: 4 },
        { a: 7, b: 6 },
      ],
      a: { b: 3, y: 2 },
      z: 1,
    }

    const normalizedLeft = normalizeOpenApiDocument(left)
    const normalizedRight = normalizeOpenApiDocument(right)

    assert.deepEqual(Object.keys(normalizedLeft), ['a', 'items', 'z'])
    assert.deepEqual(Object.keys(normalizedLeft.a), ['b', 'y'])
    assert.deepEqual(normalizedLeft.items, normalizedRight.items)
    assert.equal(JSON.stringify(normalizedLeft), JSON.stringify(normalizedRight))
    assert.equal(serializeOpenApiDocument(left), serializeOpenApiDocument(right))
    assert.ok(serializeOpenApiDocument(left).endsWith('\n'))
  })

  it('does not mutate the input document while normalizing', () => {
    const input = { z: 1, a: { y: 2, b: 3 } }
    normalizeOpenApiDocument(input)
    assert.deepEqual(Object.keys(input), ['z', 'a'])
    assert.deepEqual(Object.keys(input.a), ['y', 'b'])
  })

  it('validates every required public operation', () => {
    const document = createMinimalDocument()
    assert.equal(validateCanonicalOpenApi(document), document)

    delete document.paths['/api/v1/jobs'].post
    assert.throws(
      () => validateCanonicalOpenApi(document),
      /missing required operation POST \/api\/v1\/jobs/,
    )
  })

  it('reports missing paths and operations together', () => {
    const document = createMinimalDocument()
    delete document.paths['/health']
    delete document.paths['/api/v1/jobs'].get

    assert.throws(
      () => validateCanonicalOpenApi(document),
      (error) => {
        assert.match(error.message, /missing required path \/health/)
        assert.match(error.message, /missing required operation GET \/api\/v1\/jobs/)
        return true
      },
    )
  })

  it('runs the backend export command from the repository root and parses JSON stdout', () => {
    const document = createMinimalDocument()
    const calls = []
    const result = runOpenApiExport({
      root: '/repo',
      spawn: (command, args, options) => {
        calls.push({ command, args, options })
        return { status: 0, stdout: JSON.stringify(document), stderr: '' }
      },
    })

    assert.deepEqual(result, document)
    assert.equal(calls.length, 1)
    assert.equal(calls[0].command, 'uv')
    assert.deepEqual(calls[0].args, [
      'run',
      '--project',
      'apps/api',
      'python',
      '-m',
      'oxii.scripts.export_openapi',
    ])
    assert.equal(calls[0].options.cwd, '/repo')
    assert.equal(calls[0].options.encoding, 'utf8')
    assert.equal(
      EXPORT_COMMAND,
      'uv run --project apps/api python -m oxii.scripts.export_openapi',
    )
  })

  it('fails clearly when the backend export command fails or prints invalid JSON', () => {
    assert.throws(
      () =>
        runOpenApiExport({
          spawn: () => ({ status: 2, stdout: '', stderr: 'ModuleNotFoundError: oxii.scripts.export_openapi' }),
        }),
      /OpenAPI export failed \(exit 2\).*ModuleNotFoundError/s,
    )

    assert.throws(
      () =>
        runOpenApiExport({
          spawn: () => ({ status: 0, stdout: 'not-json', stderr: '' }),
        }),
      /did not print valid JSON/,
    )

    assert.throws(
      () =>
        runOpenApiExport({
          spawn: () => ({ error: new Error('ENOENT'), status: null, stdout: '', stderr: '' }),
        }),
      /Failed to start/,
    )
  })
})
