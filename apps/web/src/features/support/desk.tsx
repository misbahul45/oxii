'use client'

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useRef, useState, type ReactNode } from 'react'
import { PageHeader } from '@/components/shared/page-header'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Textarea } from '@/components/ui/textarea'
import { bffRequest } from '@/lib/api/bff-client'
import { command, lists, detail, type Section } from './contract'

const titles = {
  support: 'Dukungan',
  requests: 'Akses dukungan',
  tickets: 'Tiket dukungan',
  accounts: 'Akun pengguna',
  adjustments: 'Koreksi langganan',
}
function Field({
  name,
  label,
  optional = false,
  multiline = false,
}: {
  name: string
  label: string
  optional?: boolean
  multiline?: boolean
}) {
  const Component = multiline ? Textarea : Input
  return (
    <label className="grid gap-2 text-sm font-medium">
      {label}
      <Component name={name} required={!optional} maxLength={multiline ? 2000 : 500} />
    </label>
  )
}

function Action({
  title,
  children,
  values,
}: {
  title: string
  children?: ReactNode
  values: Record<string, string>
}) {
  const client = useQueryClient()
  const pending = useRef({ json: '', key: '' })
  const mutation = useMutation({
    mutationFn: async (form: HTMLFormElement) => {
      const fields = Object.fromEntries(new FormData(form))
      if (!fields.support_access_reason) delete fields.support_access_reason
      const signature = JSON.stringify([values, fields])
      if (pending.current.json !== signature)
        pending.current = { json: signature, key: crypto.randomUUID() }
      const input = command.safeParse({ ...values, ...fields })
      if (!input.success) throw new Error('Periksa kembali isian dan format ID.')
      await bffRequest('/bff/desk', {
        method: 'POST',
        body: input.data,
        headers: { 'Idempotency-Key': pending.current.key },
      })
      pending.current.json = ''
      form.reset()
      await client.invalidateQueries({ queryKey: ['desk'] })
    },
  })
  return (
    <form
      className="grid gap-4"
      onSubmit={(event) => {
        event.preventDefault()
        mutation.mutate(event.currentTarget)
      }}
      onChange={() => {
        if (!mutation.isPending) mutation.reset()
      }}
    >
      <fieldset disabled={mutation.isPending} className="grid gap-4">
        {children}
        <Button type="submit" className="w-fit">
          {mutation.isPending ? 'Menyimpan…' : title}
        </Button>
      </fieldset>
      {mutation.isError && (
        <p role="alert" className="text-sm text-destructive">
          {mutation.error.message}
        </p>
      )}
      {mutation.isSuccess && (
        <p role="status" className="text-sm">
          Perubahan tersimpan.
        </p>
      )}
    </form>
  )
}

function Ticket({ section, id }: { section: Section; id: string }) {
  const query = useQuery({
    queryKey: ['desk', section, id],
    queryFn: async () =>
      detail.parse(await bffRequest('/bff/desk?section=' + section + '&id=' + id)),
    gcTime: 0,
    retry: false,
  })
  if (query.isError)
    return (
      <p role="alert">
        Tiket tidak dapat diakses.{' '}
        <Button variant="outline" onClick={() => void query.refetch()}>
          Coba lagi
        </Button>
      </p>
    )
  if (!query.data) return <p>Memuat tiket…</p>
  return (
    <div className="grid gap-5 border-t pt-4">
      <p className="break-words whitespace-pre-wrap">
        {query.data.redacted_summary ?? query.data.description}
      </p>
      {query.data.messages.map((item) => (
        <div key={item.message_id} className="rounded-lg bg-muted p-3">
          <strong>{item.author_role}</strong>
          <p>{item.body}</p>
        </div>
      ))}
      {section === 'support' ? (
        <>
          <Action title="Sunting isi tiket" values={{ operation: 'redact', ticket_id: id }}>
            <Field name="redacted_summary" label="Ringkasan aman" multiline />
            <p className="text-xs text-muted-foreground">
              Ringkasan menggantikan uraian asli dan menyembunyikan lampiran.
            </p>
          </Action>
          <Action title="Izinkan akses terbatas" values={{ operation: 'permit', ticket_id: id }}>
            <Field name="reason" label="Alasan pemberian akses" />
          </Action>
        </>
      ) : (
        <Action title="Kirim balasan" values={{ operation: 'reply', ticket_id: id }}>
          <Field name="body" label="Balasan" multiline />
        </Action>
      )}
    </div>
  )
}

function CreateTicket() {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Tiket baru</CardTitle>
      </CardHeader>
      <CardContent>
        <Action title="Buka tiket" values={{ operation: 'open' }}>
          <div className="grid gap-4 sm:grid-cols-2">
            <Field name="incident_code" label="Kode insiden" />
            <label className="grid gap-2 text-sm font-medium">
              Kategori
              <select name="category" className="h-9 rounded-md border bg-background px-3">
                <option value="bug">Kendala teknis</option>
                <option value="billing">Tagihan</option>
                <option value="account">Akun</option>
                <option value="data">Data</option>
                <option value="other">Lainnya</option>
              </select>
            </label>
          </div>
          <Field name="subject" label="Judul tiket" />
          <Field name="description" label="Uraian" multiline />
          <p className="text-sm text-muted-foreground">
            Jangan sertakan kata sandi atau token. Isi alasan di bawah hanya jika Anda mengizinkan
            ADMIN meninjau tiket ini untuk waktu terbatas.
          </p>
          <Field name="support_access_reason" label="Alasan izin dukungan (opsional)" optional />
        </Action>
      </CardContent>
    </Card>
  )
}

function Adjust() {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Koreksi baru</CardTitle>
      </CardHeader>
      <CardContent>
        <Action
          title="Simpan koreksi"
          values={{ operation: 'adjust', target_type: 'subscription' }}
        >
          <Field label="ID langganan" name="target_id" />
          <label className="grid gap-2 text-sm">
            Kolom
            <select name="field" className="h-9 rounded-md border bg-background px-3">
              <option value="status">Status</option>
              <option value="period_end">Akhir periode (ISO 8601)</option>
            </select>
          </label>
          <Field name="expected_before" label="Nilai saat ini" />
          <Field name="new_value" label="Nilai baru" />
          <Field name="reason" label="Alasan koreksi" />
        </Action>
      </CardContent>
    </Card>
  )
}

export function Desk({ section }: { section: Section }) {
  const [offset, setOffset] = useState(0)
  const [active, setActive] = useState('')
  const query = useQuery({
    queryKey: ['desk', section, offset],
    queryFn: async () =>
      lists[section].parse(await bffRequest('/bff/desk?section=' + section + '&offset=' + offset)),
    retry: false,
    gcTime: 0,
  })
  return (
    <main className="mx-auto grid w-full max-w-5xl content-start gap-6 p-4 sm:p-6 lg:p-8">
      <PageHeader
        title={titles[section]}
        description={
          section === 'support'
            ? 'Lacak laporan dan kelola izin untuk setiap tiket.'
            : 'Perubahan administratif tercatat dalam riwayat audit.'
        }
        actions={
          <Button variant="outline" onClick={() => void query.refetch()}>
            Muat ulang
          </Button>
        }
      />
      {section === 'support' && <CreateTicket />}
      {section === 'adjustments' && <Adjust />}
      {query.isPending ? (
        <p>Memuat…</p>
      ) : query.isError ? (
        <p role="alert">Data tidak dapat dimuat. Silakan muat ulang.</p>
      ) : (
        <>
          <h2 className="text-lg font-semibold">
            {section === 'support' ? 'Riwayat tiket' : titles[section]} ({query.data.total})
          </h2>
          {query.data.items.length === 0 && (
            <Card>
              <CardContent>Belum ada data yang dapat ditampilkan.</CardContent>
            </Card>
          )}
          {query.data.items.map((row) => {
            if ('ticket_id' in row)
              return (
                <Card key={row.ticket_id}>
                  <CardContent className="grid gap-3">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <button
                        type="button"
                        className="text-left font-semibold hover:underline"
                        aria-expanded={active === row.ticket_id}
                        onClick={() => setActive(active === row.ticket_id ? '' : row.ticket_id)}
                      >
                        {row.subject}
                      </button>
                      <span className="text-sm text-muted-foreground">
                        {row.incident_code} · {row.status} · {row.message_count} balasan
                      </span>
                    </div>
                    {active === row.ticket_id && <Ticket section={section} id={row.ticket_id} />}
                  </CardContent>
                </Card>
              )
            if ('user_id' in row)
              return (
                <Card key={row.user_id}>
                  <CardContent className="grid gap-3">
                    <strong>{row.email}</strong>
                    <p>
                      {row.tenant_slug} · {row.role} · {row.status}
                    </p>
                    {row.role === 'USER' && ['active', 'suspended'].includes(row.status) && (
                      <details>
                        <summary className="cursor-pointer text-sm font-medium">
                          Kelola akun
                        </summary>
                        <Action
                          title={
                            row.status === 'active'
                              ? 'Tangguhkan akun dan cabut sesi'
                              : 'Pulihkan akun'
                          }
                          values={{
                            operation: row.status === 'active' ? 'suspend' : 'restore',
                            user_id: row.user_id,
                          }}
                        >
                          <Field name="reason" label="Alasan perubahan" />
                        </Action>
                      </details>
                    )}
                  </CardContent>
                </Card>
              )
            if ('grant_id' in row)
              return (
                <Card key={row.grant_id}>
                  <CardContent className="grid gap-3">
                    <strong>{row.reason}</strong>
                    <p className="text-sm break-words">
                      {row.request_id} · {row.status} ·{' '}
                      {row.owner_approved ? 'Pemilik menyetujui' : 'Menunggu pemilik'}
                    </p>
                    {row.status === 'requested' && row.owner_approved && (
                      <Action
                        title="Setujui akses"
                        values={{ operation: 'review', grant_id: row.grant_id }}
                      >
                        <Field label="Alasan peninjauan" name="reason" />
                        <Field
                          label="Berlaku hingga (ISO 8601 UTC, akhiri dengan Z)"
                          name="expires_at"
                        />
                      </Action>
                    )}
                    {row.status === 'granted' && (
                      <>
                        <p>Berlaku hingga {row.expires_at}</p>
                        <Action
                          title="Cabut akses"
                          values={{
                            operation: 'revoke',
                            grant_id: row.grant_id,
                            request_id: row.request_id,
                          }}
                        />
                      </>
                    )}
                  </CardContent>
                </Card>
              )
            return (
              <Card key={row.action_id}>
                <CardContent>
                  <strong>{row.reason}</strong>
                  <p>
                    {row.target_id} · {new Date(row.occurred_at).toLocaleString('id-ID')}
                  </p>
                </CardContent>
              </Card>
            )
          })}
          <div className="flex gap-3">
            <Button variant="outline" disabled={!offset} onClick={() => setOffset(offset - 20)}>
              Sebelumnya
            </Button>
            <Button
              variant="outline"
              disabled={offset + 20 >= query.data.total}
              onClick={() => setOffset(offset + 20)}
            >
              Berikutnya
            </Button>
          </div>
        </>
      )}
    </main>
  )
}
