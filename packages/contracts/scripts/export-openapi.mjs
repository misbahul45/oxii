#!/usr/bin/env node
import { writeFile } from 'node:fs/promises'
import { relative } from 'node:path'

import {
  OPENAPI_PATH,
  normalizeOpenApiDocument,
  runOpenApiExport,
  serializeOpenApiDocument,
  validateCanonicalOpenApi,
} from './openapi-lib.mjs'

try {
  const document = validateCanonicalOpenApi(runOpenApiExport())
  const serialized = serializeOpenApiDocument(normalizeOpenApiDocument(document))
  await writeFile(OPENAPI_PATH, serialized, 'utf8')

  const pathCount = Object.keys(document.paths ?? {}).length
  const displayPath = relative(process.cwd(), OPENAPI_PATH) || OPENAPI_PATH
  console.log(
    `[@oxii/contracts] wrote ${displayPath} (${pathCount} paths, ${Buffer.byteLength(serialized)} bytes)`,
  )
} catch (error) {
  console.error(`[@oxii/contracts] export failed: ${error instanceof Error ? error.message : String(error)}`)
  process.exitCode = 1
}
