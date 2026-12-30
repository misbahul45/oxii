import { expect, it } from 'vitest'
import { knowledgeVersionListDataSchema } from './knowledge.schema'

it('keeps authoritative activity and file metadata in version history', () => {
  const revision = {
    version_id: '8c29aa84-19fe-4c3f-880c-2095b792b32a',
    version: 1,
    published_at: '2026-01-01T00:00:00Z',
    archived_at: null,
    digest: 'a'.repeat(64),
    source_name: 'retur.md',
    source_mime: 'text/markdown',
    active: true,
  }
  expect(knowledgeVersionListDataSchema.parse({ items: [revision] }).items).toEqual([revision])
})
