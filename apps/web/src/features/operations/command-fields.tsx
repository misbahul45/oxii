import Link from 'next/link'
import { OrderItems, readItems } from './order-items'
import { useState, type FormEvent } from 'react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'
import { type Operation } from './routes'
import { type BusinessData, recordName, recordId, rowsOf } from './records'
import { fieldsFor, type Field } from './forms'

const setupLinks: Record<string, [string, string]> = {
  customers: ['/customers', 'Tambah pelanggan'],
  products: ['/catalog', 'Tambah produk'],
  suppliers: ['/procurement/suppliers', 'Tambah pemasok'],
  branches: ['/inventory/locations', 'Tambah lokasi'],
  order_items: ['/sales/drafts', 'Buat draf pesanan'],
  accounts: ['/finance/accounts', 'Tambah rekening'],
  strategies: ['/strategy', 'Buat target'],
  observations: ['/market-intelligence', 'Catat harga pasar'],
  scenarios: ['/sandbox', 'Uji harga'],
  outcomes: ['/outcome', 'Ukur hasil'],
  executions: ['/execution', 'Lihat eksekusi'],
  metrics: ['/analytics', 'Hitung omzet'],
  snapshots: ['/digital-twin', 'Simpan potret'],
}

function FieldControl({ field, data }: { field: Field; data: BusinessData }) {
  const { key, title, type, collection, options } = field
  const setup = collection ? setupLinks[collection] : undefined
  const attrs = { id: key, name: key, required: !field.optional }
  const choices = collection
    ? rowsOf(data, collection).map((row) => ({
        id: collection === 'branches' ? String(row.code) : recordId(row, collection),
        name: recordName(row) || recordId(row, collection),
      }))
    : options?.map((value) => ({ id: value, name: value }))
  return (
    <div className="grid min-w-0 gap-2">
      {type === 'checkbox' ? (
        <label className="flex items-start gap-2 text-sm">
          <input {...attrs} type="checkbox" className="mt-0.5 size-4 accent-primary" />
          {title}
        </label>
      ) : (
        <>
          <Label htmlFor={key}>
            {title}
            {field.optional ? ' (opsional)' : ''}
          </Label>
          {choices && field.multiple ? (
            <div id={key} className="space-y-2">
              {choices.map((choice) => (
                <label key={choice.id} className="flex items-center gap-2 text-sm">
                  <input name={key} type="checkbox" value={choice.id} />
                  {choice.name}
                </label>
              ))}
              {!choices.length ? (
                <p className="text-sm text-muted-foreground">Belum ada pilihan.</p>
              ) : null}
            </div>
          ) : choices ? (
            <select
              {...attrs}
              defaultValue={field.initial ?? ''}
              className="h-10 w-full min-w-0 rounded-md border bg-background px-3 text-sm"
            >
              <option value="">Pilih {title.toLowerCase()}</option>
              {choices.map((choice) => (
                <option key={choice.id} value={choice.id}>
                  {choice.name}
                </option>
              ))}
            </select>
          ) : type === 'textarea' ? (
            <Textarea {...attrs} maxLength={field.maxLength} />
          ) : (
            <Input
              {...attrs}
              className="h-10"
              type={type}
              min={field.min}
              max={field.max}
              step={field.step}
              maxLength={field.maxLength}
              defaultValue={field.initial}
            />
          )}
        </>
      )}
      {setup && choices?.length === 0 ? (
        <Link className="text-sm underline underline-offset-4" href={setup[0]}>
          {setup[1]}
        </Link>
      ) : null}
      {field.hint ? <p className="text-xs text-muted-foreground">{field.hint}</p> : null}
    </div>
  )
}
export function CommandFields({
  operation,
  data,
  selected,
  busy,
  submit,
}: {
  operation: Operation
  data: BusinessData
  selected?: BusinessData
  busy: boolean
  submit: (fields: BusinessData) => void
}) {
  const fields = fieldsFor(operation.id)
  const [error, setError] = useState('')
  function handle(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (busy) return
    setError('')
    const form = new FormData(event.currentTarget)
    const values: BusinessData = {}
    for (const field of fields) {
      if (field.type === 'items') {
        const items = readItems(form, operation.id)
        if (!items.length || new Set(items.map((item) => item.product_id)).size !== items.length) {
          setError('Gunakan satu baris untuk setiap produk.')
          return
        }
        values.items = items
        continue
      }
      const raw = String(form.get(field.key) ?? '').trim()
      if (field.multiple) {
        const chosen = form.getAll(field.key).map(String)
        if (chosen.length < 2) {
          setError('Pilih minimal dua data untuk perbandingan.')
          return
        }
        values[field.key] = chosen
        continue
      }
      if (field.type === 'checkbox') {
        values[field.key] = form.has(field.key)
        continue
      }
      if (field.key === 'expected_version' && operation.id === 'STR-002') {
        const plan = rowsOf(data, 'strategies').find((row) => row.id === form.get('strategy_id'))
        if (typeof plan?.version !== 'number') {
          setError('Pilih rencana aktif.')
          return
        }
        values.expected_version = plan.version
        continue
      }
      if (field.key === 'expected_version' && typeof selected?.version === 'number') {
        values[field.key] = selected.version
        continue
      }
      if (!raw) {
        if (field.optional) continue
        setError('Lengkapi ' + field.title.toLowerCase() + '.')
        return
      }
      if (field.type === 'datetime-local') {
        values[field.key] = new Date(raw).toISOString()
      } else if (field.type === 'number') {
        values[field.key] = Number(raw)
      } else values[field.key] = raw
    }
    if (operation.id === 'SET-LOCATION') submit({ branches: [values] })
    else if (operation.id === 'SET-SUPPLIER') submit({ suppliers: [values] })
    else submit(values)
  }
  return (
    <form onSubmit={handle} className="space-y-5">
      {fields
        .filter(
          (field) =>
            !(
              field.key === 'expected_version' &&
              (operation.id === 'STR-002' || typeof selected?.version === 'number')
            ),
        )
        .map((field) =>
          field.type === 'items' ? (
            <OrderItems
              key={field.key}
              data={data}
              purchase={operation.id === 'PUR-001'}
              selected={selected}
            />
          ) : (
            <FieldControl key={field.key} field={field} data={data} />
          ),
        )}
      {error ? (
        <p role="alert" className="text-sm text-destructive">
          {error}
        </p>
      ) : null}
      <Button type="submit" disabled={busy} className="min-h-10 w-full">
        {busy ? 'Memproses…' : operation.label}
      </Button>
    </form>
  )
}
