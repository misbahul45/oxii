#!/usr/bin/env node
import { readFile } from 'node:fs/promises'
import { relative } from 'node:path'

import {
  OPENAPI_PATH,
  runOpenApiExport,
  serializeOpenApiDocument,
  validateCanonicalOpenApi,
} from './openapi-lib.mjs'

function firstLineDifference(left, right) {
  const leftLines = left.split('\n')
  const rightLines = right.split('\n')
  const maxLines = Math.max(leftLines.length, rightLines.length)
  for (let index = 0; index < maxLines; index += 1) {
    if (leftLines[index] !== rightLines[index]) {
      return index + 1
    }
  }
  return undefined
}

try {
  const exported = validateCanonicalOpenApi(runOpenApiExport())
  const expected = serializeOpenApiDocument(exported)

  let committed
  try {
    committed = await readFile(OPENAPI_PATH, 'utf8')
  } catch (error) {
    throw new Error(
      `Missing packages/contracts/openapi.json; run "bun run --cwd packages/contracts generate" first (${error instanceof Error ? error.message : String(error)})`,
    )
  }

  if (committed !== expected) {
    const line = firstLineDifference(committed, expected)
    const displayPath = relative(process.cwd(), OPENAPI_PATH) || OPENAPI_PATH
    throw new Error(
      `${displayPath} is out of sync with the FastAPI OpenAPI export${line ? ` (first difference at line ${line})` : ''}. Run "bun run --cwd packages/contracts generate" and commit the result.`,
    )
  }

  console.log(
    `[@oxii/contracts] openapi.json is in sync with FastAPI (${Object.keys(exported.paths ?? {}).length} paths)`,
  )
} catch (error) {
  console.error(
    `[@oxii/contracts] verify failed: ${error instanceof Error ? error.message : String(error)}`,
  )
  process.exitCode = 1
}
