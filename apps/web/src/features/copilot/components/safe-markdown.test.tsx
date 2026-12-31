import { render } from '@testing-library/react'
import { expect, test } from 'vitest'
import { MarkdownContent } from '@/components/shared/markdown-content'

test('an answer cannot cause the browser to load a tracking pixel', () => {
  const { container } = render(
    <MarkdownContent
      allowImages={false}
      content="![Tanda terima](https://example.invalid/pixel)"
    />,
  )
  expect(container.querySelector('img')).toBeNull()
  expect(container.textContent).toContain('Tanda terima')
})
