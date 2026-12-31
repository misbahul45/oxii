import { render, screen, fireEvent } from '@testing-library/react'
import { expect, test, vi } from 'vitest'
import { PricePreview } from './price-preview'

test('submits a new versioned request without inventing a projection', () => {
  const send = vi.fn()
  render(
    <PricePreview
      catalog={{ prices: [{ name: 'Kopi', sku: 'A', amount: 18000, version: 2 }] }}
      result={{ status: 'draft', percent: 10 }}
      send={send}
    />,
  )
  expect(screen.queryByText('Margin skenario')).toBeNull()
  fireEvent.change(screen.getByLabelText('Biaya per unit (Rp)'), { target: { value: '10000' } })
  fireEvent.click(screen.getByText('Hitung ulang'))
  expect(send).toHaveBeenCalledWith(
    'Simulasi harga SKU [A] versi 2, perubahan 10%, biaya per unit Rp10000',
  )
})
