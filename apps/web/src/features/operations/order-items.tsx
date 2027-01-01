import Link from 'next/link'
import { useState } from 'react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { type BusinessData, recordName, recordId, rowsOf } from './records'

export function OrderItems({
  data,
  purchase,
  selected,
}: {
  data: BusinessData
  purchase: boolean
  selected?: BusinessData
}) {
  const [lines, setLines] = useState([0])
  const items = selected ? rowsOf(selected, 'items') : []
  const products = rowsOf(data, 'products').filter((row) =>
    items.length
      ? items.some((item) => item.product_id === recordId(row, 'products'))
      : !row.archived && row.status !== 'archived',
  )
  return (
    <fieldset className="space-y-3">
      <legend className="text-sm font-medium">Daftar barang</legend>
      {!products.length && !selected ? (
        <Link href="/catalog" className="text-sm underline">
          Tambah produk
        </Link>
      ) : null}
      {lines.map((line, i) => (
        <div key={line} className="grid gap-3 rounded-md border p-3">
          <label className="grid min-w-0 gap-1 text-sm">
            Produk {i + 1}
            <select
              className="h-10 w-full min-w-0 rounded-md border bg-background px-2"
              name="line-product"
              required
              defaultValue=""
            >
              <option value="">Pilih produk</option>
              {products.map((product) => (
                <option key={recordId(product, 'products')} value={recordId(product, 'products')}>
                  {recordName(product)} · {String(product.sku ?? '')}
                </option>
              ))}
            </select>
          </label>
          <label className="grid gap-1 text-sm">
            Jumlah {i + 1}
            <Input required name="line-quantity" type="number" min={0.001} step="0.001" />
          </label>
          {purchase ? (
            <label className="grid gap-1 text-sm">
              Harga beli satuan (Rp) {i + 1}
              <Input required name="line-price" type="number" min={0} />
            </label>
          ) : null}
          {lines.length > 1 ? (
            <Button
              type="button"
              variant="ghost"
              onClick={() => setLines(lines.filter((id) => id !== line))}
            >
              Hapus baris
            </Button>
          ) : null}
        </div>
      ))}
      <Button
        type="button"
        variant="outline"
        disabled={lines.length >= products.length}
        onClick={() => setLines([...lines, Math.max(...lines) + 1])}
      >
        Tambah barang
      </Button>
    </fieldset>
  )
}
export function readItems(form: FormData, id: string) {
  const quantities = form.getAll('line-quantity')
  const prices = form.getAll('line-price')
  return form.getAll('line-product').map((product, i) => ({
    product_id: String(product),
    [id === 'PUR-002' ? 'received_quantity' : 'quantity']: Number(quantities[i]),
    ...(id === 'PUR-001' ? { unit_price: Number(prices[i]) } : {}),
  }))
}
