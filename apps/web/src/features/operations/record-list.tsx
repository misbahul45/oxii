import Link from 'next/link'
import { ArrowUpRight, Search } from 'lucide-react'
import { useState } from 'react'
import { Input } from '@/components/ui/input'
import {
  type BusinessData,
  collectionFor,
  collections,
  display,
  label,
  recordId,
  recordName,
  rowsOf,
} from './records'
import { type Operation, actions as allActions } from './routes'
const hidden =
  /^(?:tenant_id|workspace_slug|user_id|actor_id|owner_id|id|.*_id|.*token.*|.*secret.*|.*password.*|.*hash.*)$/
export function Details({ data }: { data: BusinessData }) {
  return (
    <dl className="grid min-w-0 gap-2 text-sm">
      {Object.entries(data).map(([key, value]) => {
        if (hidden.test(key) || value === null || value === '') return null
        if (typeof value === 'object') {
          const list = Array.isArray(value) ? value : [value]
          return list.length ? (
            <div key={key} className="space-y-2">
              <dt className="text-muted-foreground">{label(key)}</dt>
              {list.map((item, index) => (
                <dd key={index} className="border-l-2 pl-3">
                  {item !== null && typeof item === 'object' && !Array.isArray(item) ? (
                    <Details data={item} />
                  ) : (
                    String(item)
                  )}
                </dd>
              ))}
            </div>
          ) : null
        }
        return (
          <div key={key} className="flex min-w-0 justify-between gap-4">
            <dt className="text-muted-foreground">{label(key)}</dt>
            <dd className="text-right font-medium wrap-anywhere">{display(key, value)}</dd>
          </div>
        )
      })}
    </dl>
  )
}
export function RecordList({ operation, data }: { operation: Operation; data: BusinessData }) {
  const [search, setSearch] = useState('')
  const [limit, setLimit] = useState(12)
  return (
    <section className="min-w-0 space-y-4">
      <div className="relative">
        <Search className="absolute top-3 left-3 size-4 text-muted-foreground" />
        <Input
          type="search"
          aria-label="Cari data"
          className="h-10 pl-9"
          placeholder="Cari nama, kode, atau SKU"
          value={search}
          onChange={(e) => {
            setSearch(e.target.value)
            setLimit(12)
          }}
        />
      </div>
      {collections[operation.group].map((collection) => {
        const rows = rowsOf(data, collection).filter((row) =>
          Object.entries(row).some(
            ([key, value]) =>
              !hidden.test(key) &&
              typeof value !== 'object' &&
              String(value).toLowerCase().includes(search.trim().toLowerCase()),
          ),
        )
        const candidates = allActions.filter(
          (item) =>
            item.group === operation.group &&
            item.page.includes('{') &&
            collectionFor(item) === collection,
        )
        return (
          <div key={collection} className="rounded-lg border bg-card">
            <div className="flex items-center justify-between p-5">
              <h2 className="font-heading text-lg font-semibold">{label(collection)}</h2>
              <span className="text-sm text-muted-foreground">{rows.length}</span>
            </div>
            {!rows.length ? (
              <p className="px-5 pb-5 text-sm text-muted-foreground">
                {search ? 'Tidak ada hasil yang sesuai.' : 'Belum ada data.'}
              </p>
            ) : null}
            {rows.slice(0, limit).map((row, index) => {
              const actions = candidates.filter((action) => {
                switch (action.id) {
                  case 'SET-CONFIRM':
                    return row.status === 'draft'
                  case 'SAL-002':
                    return ['draft', 'confirmed'].includes(String(row.status)) && !row.paid
                  case 'SAL-003':
                    return row.status === 'confirmed' && Number(row.balance) > 0
                  case 'SAL-004':
                    return row.status === 'fulfilled'
                  case 'SAL-005':
                    return row.status === 'confirmed' && row.balance === 0
                  case 'INV-002':
                    return row.status === 'active'
                  case 'CAM-002':
                    return row.status === 'draft'
                  case 'PUR-002':
                    return row.status !== 'received'
                  case 'PRD-002':
                    return !row.archived
                  default:
                    return true
                }
              })
              const id = recordId(row, collection)
              const name =
                recordName(row) || label(collection) + ' ' + (id.slice(0, 8) || String(index + 1))
              return (
                <article key={id + ':' + index} className="border-t px-5 py-4">
                  <details>
                    <summary className="cursor-pointer text-sm font-semibold wrap-anywhere">
                      {name}
                      {row.status ? (
                        <span className="ml-2 inline-block rounded-md bg-muted px-2 py-1 text-xs font-medium">
                          {display('status', String(row.status))}
                        </span>
                      ) : null}
                    </summary>
                    <div className="mt-4">
                      <Details data={row} />
                    </div>
                  </details>
                  <div className="mt-1 flex flex-wrap gap-x-4 text-sm text-muted-foreground">
                    {['sku', 'code', 'amount', 'price', 'total', 'available', 'quantity'].map(
                      (k) =>
                        typeof row[k] === 'number' || typeof row[k] === 'string' ? (
                          <span key={k}>
                            {label(k)} · {display(k, row[k])}
                          </span>
                        ) : null,
                    )}
                  </div>
                  {id && actions.length ? (
                    <div className="mt-3 flex flex-wrap gap-3">
                      {actions.map((action) => (
                        <Link
                          key={action.id}
                          className="inline-flex items-center gap-1 text-sm font-medium hover:underline"
                          href={action.page.replace(/\{\w+\}/, encodeURIComponent(id))}
                        >
                          {action.label}
                          <ArrowUpRight className="size-3.5" />
                        </Link>
                      ))}
                    </div>
                  ) : null}
                </article>
              )
            })}
            {rows.length > limit ? (
              <button
                type="button"
                className="w-full border-t p-3 text-sm font-medium"
                onClick={() => setLimit(limit + 12)}
              >
                Tampilkan lainnya
              </button>
            ) : null}
          </div>
        )
      })}
    </section>
  )
}
