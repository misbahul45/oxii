import '@testing-library/jest-dom/vitest'
import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, it, vi } from 'vitest'
import HelpError from '@/app/(public)/help/error'

afterEach(cleanup)

it('lets visitors return home or retry a failed help page explicitly', async () => {
  const retry = vi.fn()
  render(<HelpError retry={retry} />)
  expect(screen.getByRole('alert')).toHaveTextContent(/help/i)
  expect(screen.getByRole('link', { name: 'Back to home' })).toHaveAttribute('href', '/')
  expect(retry).not.toHaveBeenCalled()
  await userEvent.click(screen.getByRole('button', { name: 'Try again' }))
  expect(retry).toHaveBeenCalledTimes(1)
})
