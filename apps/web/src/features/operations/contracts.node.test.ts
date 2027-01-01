import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { it, expect } from 'vitest'
import { z } from 'zod'
import { actions, operations } from './routes'
import { fieldsFor, forms } from './forms'
const read = (path: string): unknown =>
  JSON.parse(readFileSync(resolve(process.cwd(), '../..', path), 'utf8'))
const api = z
  .object({
    paths: z.record(z.string(), z.unknown()),
    components: z.object({ schemas: z.record(z.string(), z.unknown()) }),
  })
  .parse(read('packages/contracts/openapi.json'))
const command = z.object({
  post: z.object({
    requestBody: z.object({
      content: z.object({
        'application/json': z.object({ schema: z.object({ $ref: z.string() }) }),
      }),
    }),
  }),
})
const input = z.object({
  required: z.array(z.string()).default([]),
  properties: z.record(z.string(), z.unknown()),
})
it('covers every active D2 story outside the public site', () => {
  const tasks = z
    .array(
      z.object({
        id: z.string(),
        pic: z.string(),
        feature: z.string(),
        implementation_state: z.string(),
      }),
    )
    .parse(read('docs/registry/implementation-tasks.json'))
  const ids = tasks
    .filter((t) => t.pic === 'D2' && t.feature !== 'FG-01' && t.implementation_state !== 'RETIRED')
    .map((t) => t.id.slice(5))
  expect(operations.map((row) => row.id).sort()).toEqual(ids.sort())
})
it.each(actions)('matches $id form fields to the published HTTP schema', ({ path, id }) => {
  expect(Object.hasOwn(forms, id)).toBe(true)
  const ref = command.parse(api.paths['/api/v1/' + path]).post.requestBody.content[
    'application/json'
  ].schema.$ref
  const body = input.parse(api.components.schemas[ref.replace('#/components/schemas/', '')])
  const names =
    id === 'SET-LOCATION'
      ? ['branches']
      : id === 'SET-SUPPLIER'
        ? ['suppliers']
        : fieldsFor(id).map((field) => field.key)
  const keys = ['workspace_slug', ...names]
  expect(Object.keys(body.properties)).toEqual(expect.arrayContaining(keys))
  expect(keys).toEqual(expect.arrayContaining(body.required))
})
