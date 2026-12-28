import '@testing-library/jest-dom/vitest'
import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it } from 'vitest'
import { WorkflowShowcase } from './workflow-showcase'

afterEach(cleanup)

describe('the workflow sample', () => {
  it('explains the example and makes the initial request available', () => {
    render(<WorkflowShowcase />)

    expect(screen.getByText('Illustrative run')).toBeVisible()
    expect(screen.getByRole('tab', { name: 'Weekly review', selected: true })).toBeVisible()
    expect(
      screen.getByText('Summarize the week and call out anything that needs follow-up.'),
    ).toBeVisible()
  })

  it('changes the sample through keyboard tabs and exposes its outcome for review', async () => {
    const user = userEvent.setup()
    render(<WorkflowShowcase />)

    screen.getByRole('tab', { name: 'Weekly review' }).focus()
    await user.keyboard('{ArrowRight}')
    expect(screen.getByRole('tab', { name: 'Stock check', selected: true })).toBeVisible()
    expect(
      screen.getByText('Flag items below their stock threshold in this sample inventory.'),
    ).toBeVisible()

    await user.click(screen.getByRole('button', { name: 'Inspect' }))
    expect(screen.getByRole('button', { name: 'Inspect' })).toHaveAttribute('aria-pressed', 'true')
    expect(
      screen.getByText('Review the stock exceptions before assigning follow-up.'),
    ).toBeVisible()
  })
})
