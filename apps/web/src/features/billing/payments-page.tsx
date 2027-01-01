'use client'

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { CreditCard, FileText, ReceiptText } from 'lucide-react'
import { useRef } from 'react'

import { ErrorState } from '@/components/shared/error-state'
import { PageHeader } from '@/components/shared/page-header'
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import { bffRequest } from '@/lib/api/bff-client'
import { amount, date } from './display'
import {
  checkoutRequestSchema,
  checkoutResultSchema,
  invoicesListSchema,
  paymentsListSchema,
  type InvoiceView,
  type PaymentView,
} from './billing'
import { overviewSchema } from './subscription'

const INVOICES_KEY = ['billing', 'invoices'] as const
const PAYMENTS_KEY = ['billing', 'payments'] as const
const OVERVIEW_KEY = ['subscription', 'current'] as const

const INVOICE_STATUS: Record<InvoiceView['status'], string> = {
  OPEN: 'Menunggu pembayaran',
  PAID: 'Lunas',
  VOID: 'Batal',
}
const INVOICE_BADGE: Record<InvoiceView['status'], string> = {
  OPEN: 'bg-warning/10 text-warning',
  PAID: 'bg-success/5 text-success',
  VOID: 'bg-muted text-muted-foreground',
}
const PAYMENT_STATUS: Record<PaymentView['status'], string> = {
  VERIFIED: 'Terverifikasi',
  REJECTED: 'Ditolak',
}
const PAYMENT_BADGE: Record<PaymentView['status'], string> = {
  VERIFIED: 'bg-success/5 text-success',
  REJECTED: 'bg-destructive/10 text-destructive',
}

const rupiah = (value: string) => (value === '0' ? 'Gratis' : `Rp${amount(value)}`)
const dateTime = (iso: string) =>
  new Date(iso).toLocaleString('id-ID', {
    timeZone: 'UTC',
    dateStyle: 'medium',
    timeStyle: 'short',
  })

function Badge({ className, children }: { className: string; children: string }) {
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full px-2 py-0.5 text-xs font-medium ${className}`}
    >
      <span className="size-1.5 rounded-full bg-current" />
      {children}
    </span>
  )
}

function failureMessage(error: unknown, fallback: string) {
  return error instanceof Error && error.message.trim().length > 0 ? error.message : fallback
}

export function PaymentsPage() {
  const queryClient = useQueryClient()
  const retry = useRef({ body: '', key: '' })
  const invoices = useQuery({
    queryKey: INVOICES_KEY,
    queryFn: async () => invoicesListSchema.parse(await bffRequest('/bff/billing/invoices')),
    retry: false,
    gcTime: 0,
    refetchOnWindowFocus: 'always',
  })
  const payments = useQuery({
    queryKey: PAYMENTS_KEY,
    queryFn: async () => paymentsListSchema.parse(await bffRequest('/bff/billing/payments')),
    retry: false,
    gcTime: 0,
    refetchOnWindowFocus: 'always',
  })
  const overview = useQuery({
    queryKey: OVERVIEW_KEY,
    queryFn: async () => overviewSchema.parse(await bffRequest('/bff/subscriptions')),
    retry: false,
    gcTime: 0,
    refetchOnWindowFocus: 'always',
  })
  const checkout = useMutation({
    mutationFn: async (subscriptionId: string) => {
      const body = checkoutRequestSchema.parse({ subscription_id: subscriptionId })
      const serialized = JSON.stringify(body)
      if (retry.current.body !== serialized)
        retry.current = { body: serialized, key: crypto.randomUUID() }
      return checkoutResultSchema.parse(
        await bffRequest('/bff/billing/invoices', {
          method: 'POST',
          headers: { 'Idempotency-Key': retry.current.key },
          body,
        }),
      )
    },
    onSuccess: () => {
      retry.current = { body: '', key: '' }
      void queryClient.invalidateQueries({ queryKey: INVOICES_KEY })
      void queryClient.invalidateQueries({ queryKey: OVERVIEW_KEY })
    },
  })

  const pending = overview.data?.current?.subscription
  const awaitingPayment = pending?.status === 'PENDING_PAYMENT' ? pending : null
  const invoiceItems = invoices.data?.items ?? []
  const paymentItems = payments.data?.items ?? []
  const failure = checkout.isError && (
    <Alert variant="destructive" role="alert">
      <AlertTitle>Checkout gagal</AlertTitle>
      <AlertDescription>
        {failureMessage(checkout.error, 'Coba lagi untuk memeriksa hasil permintaan.')}
      </AlertDescription>
    </Alert>
  )

  return (
    <main className="mx-auto flex w-full max-w-6xl flex-1 flex-col gap-6 p-4 sm:p-6 lg:p-8">
      <PageHeader
        title="Tagihan dan pembayaran"
        description="Periksa faktur checkout dan status verifikasi pembayaran untuk bisnis ini."
      />
      {failure}
      {awaitingPayment && (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <CreditCard aria-hidden="true" className="size-5" />
              Checkout menunggu pembayaran
            </CardTitle>
            <CardDescription>
              Periode {overview.data?.current?.plan.name ?? 'paket'} aktif setelah pembayaran
              terverifikasi. Tidak ada biaya nyata yang dikenakan saat ini.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <Button
              className="h-10 px-4 font-semibold"
              disabled={checkout.isPending}
              onClick={() => checkout.mutate(awaitingPayment.subscription_id)}
            >
              {checkout.isPending ? 'Membuat checkout…' : 'Buat checkout faktur'}
            </Button>
          </CardContent>
        </Card>
      )}
      {invoices.isPending ? (
        <p role="status">Memuat tagihan…</p>
      ) : invoices.isError ? (
        <ErrorState
          title="Tagihan tidak dapat dimuat"
          description={failureMessage(invoices.error, 'Periksa koneksi dan coba lagi.')}
          onRetry={() => invoices.refetch()}
          retryLabel="Coba lagi"
        />
      ) : (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <FileText aria-hidden="true" className="size-5" />
              Tagihan
            </CardTitle>
            <CardDescription>Faktur checkout yang tercatat untuk bisnis ini.</CardDescription>
          </CardHeader>
          <CardContent>
            {invoiceItems.length === 0 ? (
              <p className="text-muted-foreground">Belum ada tagihan.</p>
            ) : (
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Faktur</TableHead>
                    <TableHead>Jumlah</TableHead>
                    <TableHead>Status</TableHead>
                    <TableHead>Periode</TableHead>
                    <TableHead>Terbit</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {invoiceItems.map((invoice) => (
                    <TableRow key={invoice.invoice_id}>
                      <TableCell className="font-mono text-xs">
                        {invoice.provider_invoice_id}
                      </TableCell>
                      <TableCell className="font-medium tabular-nums">
                        {rupiah(invoice.amount)}
                      </TableCell>
                      <TableCell>
                        <Badge className={INVOICE_BADGE[invoice.status]}>
                          {INVOICE_STATUS[invoice.status]}
                        </Badge>
                      </TableCell>
                      <TableCell className="text-muted-foreground">
                        {date(invoice.period_start)} – {date(invoice.period_end)}
                      </TableCell>
                      <TableCell className="text-muted-foreground">
                        {dateTime(invoice.issued_at)}
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            )}
          </CardContent>
        </Card>
      )}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <ReceiptText aria-hidden="true" className="size-5" />
            Pembayaran
          </CardTitle>
          <CardDescription>
            Pembayaran terverifikasi dari penyedia. Callback yang sah dan berulang tidak dicatat dua
            kali.
          </CardDescription>
        </CardHeader>
        <CardContent>
          {payments.isPending ? (
            <p role="status">Memuat pembayaran…</p>
          ) : payments.isError ? (
            <ErrorState
              title="Pembayaran tidak dapat dimuat"
              description={failureMessage(payments.error, 'Periksa koneksi dan coba lagi.')}
              onRetry={() => payments.refetch()}
              retryLabel="Coba lagi"
            />
          ) : paymentItems.length === 0 ? (
            <p className="text-muted-foreground">Belum ada pembayaran tercatat.</p>
          ) : (
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Referensi</TableHead>
                  <TableHead>Jumlah</TableHead>
                  <TableHead>Status</TableHead>
                  <TableHead>Tercatat</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {paymentItems.map((payment) => (
                  <TableRow key={payment.payment_id}>
                    <TableCell className="font-mono text-xs">
                      {payment.provider_payment_id}
                    </TableCell>
                    <TableCell className="font-medium tabular-nums">
                      {rupiah(payment.amount)}
                    </TableCell>
                    <TableCell>
                      <Badge className={PAYMENT_BADGE[payment.status]}>
                        {PAYMENT_STATUS[payment.status]}
                      </Badge>
                    </TableCell>
                    <TableCell className="text-muted-foreground">
                      {dateTime(payment.recorded_at)}
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          )}
        </CardContent>
      </Card>
    </main>
  )
}
