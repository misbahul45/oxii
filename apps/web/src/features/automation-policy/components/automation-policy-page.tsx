'use client'

import Link from 'next/link'
import { useEffect, useRef, useState } from 'react'
import { toast } from 'sonner'

import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { Skeleton } from '@/components/ui/skeleton'
import { Switch } from '@/components/ui/switch'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import { Textarea } from '@/components/ui/textarea'

import { PolicyApiError } from '../api/policy.api'
import { useCreatePolicyMutation, usePolicyOverview } from '../hooks/use-automation-policy'
import {
  formatActorRole,
  formatMoney,
  formatPolicyErrorMessage,
  formatPolicyEvent,
  formatPolicyStatus,
  formatPolicyTimestamp,
} from '../lib/policy-format'
import { createPolicyRequestSchema, type PolicyCurrency } from '../schemas/policy.schema'
import { PolicyNav } from './policy-nav'

const PAGE_SIZE = 20

function statusBadgeVariant(status: string): 'default' | 'secondary' | 'outline' {
  if (status === 'active') return 'default'
  if (status === 'superseded') return 'secondary'
  return 'outline'
}

export function AutomationPolicyPage() {
  const [offset, setOffset] = useState(0)
  const overviewQuery = usePolicyOverview({ limit: PAGE_SIZE, offset })
  const createMutation = useCreatePolicyMutation()
  const hydratedVersionIdRef = useRef<string | null>(null)
  const retryKeyRef = useRef<{ fingerprint: string; key: string } | null>(null)

  const [policyName, setPolicyName] = useState('Batas Persetujuan Pengeluaran')
  const [spendingLimit, setSpendingLimit] = useState('10000000')
  const [approvalThreshold, setApprovalThreshold] = useState('2500000')
  const [currency, setCurrency] = useState<PolicyCurrency>('IDR')
  const [maxActions, setMaxActions] = useState('20')
  const [emergencyStop, setEmergencyStop] = useState(false)
  const [activateImmediately, setActivateImmediately] = useState(true)
  const [reason, setReason] = useState('')
  const [formError, setFormError] = useState<string | null>(null)
  const [lastReceipt, setLastReceipt] = useState<{
    revisionNumber: number
    status: string
    eventLabel: string
  } | null>(null)

  const data = overviewQuery.data
  const activeVersion = data?.active_version ?? null
  const policy = data?.policy ?? null
  const total = data?.total ?? 0
  const hasPrev = offset > 0
  const hasNext = offset + PAGE_SIZE < total

  useEffect(() => {
    if (!policy || !activeVersion) return
    if (hydratedVersionIdRef.current === activeVersion.id) return
    hydratedVersionIdRef.current = activeVersion.id
    setPolicyName(policy.name)
    setSpendingLimit(String(activeVersion.spending_limit_amount))
    setApprovalThreshold(String(activeVersion.requires_approval_above))
    setCurrency(activeVersion.currency)
    setMaxActions(String(activeVersion.max_actions_per_day))
    setEmergencyStop(activeVersion.emergency_stop)
  }, [policy, activeVersion])

  function resolveRetryKey(fingerprint: string): string {
    if (retryKeyRef.current?.fingerprint === fingerprint) {
      return retryKeyRef.current.key
    }
    const key = crypto.randomUUID()
    retryKeyRef.current = { fingerprint, key }
    return key
  }

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setFormError(null)
    const parsed = createPolicyRequestSchema.safeParse({
      policy_key: 'spending_approval_limit',
      name: policyName,
      spending_limit_amount: spendingLimit,
      requires_approval_above: approvalThreshold,
      currency,
      max_actions_per_day: maxActions,
      emergency_stop: emergencyStop,
      activate_immediately: activateImmediately,
      expected_version: policy?.version,
      reason: reason.trim() ? reason.trim() : undefined,
    })

    if (!parsed.success) {
      setFormError(parsed.error.issues[0]?.message ?? 'Periksa kembali nilai masukan Anda.')
      return
    }

    const fingerprint = JSON.stringify(parsed.data)
    const idempotencyKey = resolveRetryKey(fingerprint)
    try {
      const result = await createMutation.mutateAsync({
        input: parsed.data,
        idempotencyKey,
      })
      retryKeyRef.current = null
      const eventLabel = formatPolicyEvent(result.event_name)
      setLastReceipt({
        revisionNumber: result.revision.revision_number,
        status: result.revision.status,
        eventLabel,
      })
      setReason('')
      setOffset(0)
      toast.success(
        result.revision.status === 'active'
          ? `Revisi #${result.revision.revision_number} aktif untuk usulan berikutnya.`
          : `Revisi draf #${result.revision.revision_number} tersimpan.`,
      )
    } catch (error) {
      if (error instanceof PolicyApiError) {
        if (error.status === 409) {
          retryKeyRef.current = null
          await overviewQuery.refetch()
        }
        const message = formatPolicyErrorMessage(error.code, error.status)
        setFormError(message)
        toast.error(message)
      } else {
        const message = 'Terjadi kendala saat menyimpan kebijakan otomatisasi.'
        setFormError(message)
        toast.error(message)
      }
    }
  }

  return (
    <main className="mx-auto flex w-full max-w-6xl flex-col gap-6 px-4 py-6 sm:px-6">
      <header className="flex flex-col gap-2">
        <h1 className="type-page-heading text-foreground">Kebijakan Otomatisasi</h1>
        <p className="text-sm text-muted-foreground">
          Tetapkan batas persetujuan pengeluaran dan pantau riwayat revisi yang berlaku untuk bisnis
          Anda.
        </p>
      </header>

      <PolicyNav activePolicyId={policy?.id ?? null} />

      {overviewQuery.isLoading ? (
        <div role="status" aria-live="polite" className="grid gap-4 md:grid-cols-3">
          <Skeleton className="h-28 w-full" />
          <Skeleton className="h-28 w-full" />
          <Skeleton className="h-28 w-full" />
        </div>
      ) : overviewQuery.isError ? (
        <Alert variant="destructive" role="alert">
          <AlertTitle>Gagal memuat kebijakan otomatisasi</AlertTitle>
          <AlertDescription className="flex flex-col gap-3">
            <span>
              {overviewQuery.error instanceof PolicyApiError
                ? formatPolicyErrorMessage(overviewQuery.error.code, overviewQuery.error.status)
                : 'Layanan kebijakan tidak dapat dijangkau saat ini. Silakan coba lagi.'}
            </span>
            <div className="flex flex-wrap gap-2">
              <Button
                type="button"
                variant="outline"
                size="sm"
                onClick={() => overviewQuery.refetch()}
              >
                Muat ulang
              </Button>
              {overviewQuery.error instanceof PolicyApiError &&
              overviewQuery.error.status === 401 ? (
                <Button variant="default" size="sm" asChild>
                  <Link href="/login?next=%2Fautomation-policy">Masuk kembali</Link>
                </Button>
              ) : null}
            </div>
          </AlertDescription>
        </Alert>
      ) : (
        <>
          <section className="grid gap-4 md:grid-cols-3" aria-label="Ringkasan kebijakan aktif">
            <Card>
              <CardHeader>
                <h2 className="text-sm font-medium text-muted-foreground">Status kebijakan</h2>
              </CardHeader>
              <CardContent className="flex flex-col gap-1">
                <div className="flex items-center gap-2">
                  <span className="text-xl font-semibold text-foreground">
                    {activeVersion ? `Revisi #${activeVersion.revision_number}` : 'Belum aktif'}
                  </span>
                  {activeVersion ? (
                    <Badge variant={statusBadgeVariant(activeVersion.status)}>
                      {formatPolicyStatus(activeVersion.status)}
                    </Badge>
                  ) : null}
                </div>
                <p className="text-xs text-muted-foreground">
                  Peran aktif: {formatActorRole(data?.actor_role ?? '')}
                </p>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <h2 className="text-sm font-medium text-muted-foreground">Batas pengeluaran</h2>
              </CardHeader>
              <CardContent className="flex flex-col gap-1">
                <span className="text-xl font-semibold text-foreground">
                  {activeVersion
                    ? formatMoney(activeVersion.spending_limit_amount, activeVersion.currency)
                    : 'Belum ditetapkan'}
                </span>
                <p className="text-xs text-muted-foreground">
                  Maksimal {activeVersion ? activeVersion.max_actions_per_day : 0} aksi per hari
                </p>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <h2 className="text-sm font-medium text-muted-foreground">
                  Wajib persetujuan di atas
                </h2>
              </CardHeader>
              <CardContent className="flex flex-col gap-1">
                <span className="text-xl font-semibold text-foreground">
                  {activeVersion
                    ? formatMoney(activeVersion.requires_approval_above, activeVersion.currency)
                    : 'Belum ditetapkan'}
                </span>
                <p className="text-xs text-muted-foreground">
                  Henti darurat: {activeVersion?.emergency_stop ? 'Aktif (ditahan)' : 'Tidak aktif'}
                </p>
              </CardContent>
            </Card>
          </section>

          {lastReceipt ? (
            <Alert role="status" aria-live="polite">
              <AlertTitle>{lastReceipt.eventLabel}</AlertTitle>
              <AlertDescription>
                Revisi #{lastReceipt.revisionNumber} berstatus{' '}
                {formatPolicyStatus(lastReceipt.status)}.
              </AlertDescription>
            </Alert>
          ) : null}

          <Card>
            <CardHeader>
              <h2 className="text-lg leading-none font-semibold tracking-tight">
                Tetapkan batas persetujuan pengeluaran
              </h2>
              <CardDescription>
                Nilai negatif ditolak sebelum disimpan. Revisi aktif sebelumnya tetap tersimpan
                untuk keperluan audit.
              </CardDescription>
            </CardHeader>
            <CardContent>
              <form className="grid gap-4 md:grid-cols-2" onSubmit={handleSubmit} noValidate>
                <div className="flex flex-col gap-2 md:col-span-2">
                  <Label htmlFor="policy-name">Nama kebijakan</Label>
                  <Input
                    id="policy-name"
                    name="name"
                    value={policyName}
                    onChange={(event) => setPolicyName(event.target.value)}
                    maxLength={120}
                    required
                  />
                </div>

                <div className="flex flex-col gap-2">
                  <Label htmlFor="spending-limit">Batas pengeluaran</Label>
                  <Input
                    id="spending-limit"
                    name="spending_limit_amount"
                    type="number"
                    step="0.01"
                    min="0"
                    inputMode="decimal"
                    value={spendingLimit}
                    onChange={(event) => setSpendingLimit(event.target.value)}
                    required
                  />
                </div>

                <div className="flex flex-col gap-2">
                  <Label htmlFor="approval-threshold">Wajib persetujuan di atas</Label>
                  <Input
                    id="approval-threshold"
                    name="requires_approval_above"
                    type="number"
                    step="0.01"
                    min="0"
                    inputMode="decimal"
                    value={approvalThreshold}
                    onChange={(event) => setApprovalThreshold(event.target.value)}
                    required
                  />
                </div>

                <div className="flex flex-col gap-2">
                  <Label htmlFor="policy-currency">Mata uang</Label>
                  <Select
                    value={currency}
                    onValueChange={(value) => setCurrency(value as PolicyCurrency)}
                  >
                    <SelectTrigger id="policy-currency">
                      <SelectValue placeholder="Pilih mata uang" />
                    </SelectTrigger>
                    <SelectContent className="oxii-shell [--accent-foreground:var(--foreground)] [--accent:var(--muted)]">
                      <SelectItem
                        value="IDR"
                        className="focus:bg-muted focus:text-foreground data-[highlighted]:bg-muted data-[highlighted]:text-foreground"
                      >
                        Rupiah (IDR)
                      </SelectItem>
                      <SelectItem
                        value="USD"
                        className="focus:bg-muted focus:text-foreground data-[highlighted]:bg-muted data-[highlighted]:text-foreground"
                      >
                        Dolar AS (USD)
                      </SelectItem>
                    </SelectContent>
                  </Select>
                </div>

                <div className="flex flex-col gap-2">
                  <Label htmlFor="max-actions">Maksimal aksi per hari</Label>
                  <Input
                    id="max-actions"
                    name="max_actions_per_day"
                    type="number"
                    min="1"
                    max="10000"
                    step="1"
                    value={maxActions}
                    onChange={(event) => setMaxActions(event.target.value)}
                    required
                  />
                </div>

                <div className="flex flex-col gap-2 md:col-span-2">
                  <Label htmlFor="policy-reason">Catatan perubahan (opsional)</Label>
                  <Textarea
                    id="policy-reason"
                    name="reason"
                    maxLength={500}
                    rows={2}
                    placeholder="Jelaskan alasan perubahan batas persetujuan"
                    value={reason}
                    onChange={(event) => setReason(event.target.value)}
                  />
                </div>

                <div className="flex items-center justify-between gap-4 rounded-md border border-border p-3">
                  <div className="flex flex-col">
                    <Label htmlFor="activate-immediately">Aktifkan langsung</Label>
                    <span className="text-xs text-muted-foreground">
                      Matikan bila ingin menyimpan sebagai draf sebelum diaktifkan.
                    </span>
                  </div>
                  <Switch
                    id="activate-immediately"
                    checked={activateImmediately}
                    disabled={createMutation.isPending}
                    onCheckedChange={setActivateImmediately}
                  />
                </div>

                <div className="flex items-center justify-between gap-4 rounded-md border border-border p-3">
                  <div className="flex flex-col">
                    <Label htmlFor="emergency-stop">Henti darurat</Label>
                    <span className="text-xs text-muted-foreground">
                      Tahan semua eksekusi otomatis sampai ditinjau kembali.
                    </span>
                  </div>
                  <Switch
                    id="emergency-stop"
                    checked={emergencyStop}
                    disabled={createMutation.isPending}
                    onCheckedChange={setEmergencyStop}
                  />
                </div>

                {formError ? (
                  <Alert variant="destructive" role="alert" className="md:col-span-2">
                    <AlertTitle>Validasi kebijakan gagal</AlertTitle>
                    <AlertDescription>{formError}</AlertDescription>
                  </Alert>
                ) : null}

                <div className="flex flex-wrap items-center gap-3 md:col-span-2">
                  <Button type="submit" disabled={createMutation.isPending}>
                    {createMutation.isPending
                      ? 'Menyimpan...'
                      : activateImmediately
                        ? 'Simpan & Aktifkan'
                        : 'Simpan Draf'}
                  </Button>
                  {policy ? (
                    <Button variant="outline" asChild>
                      <Link href={`/automation/policies/${encodeURIComponent(policy.id)}/activate`}>
                        Kelola Aktivasi Revisi
                      </Link>
                    </Button>
                  ) : null}
                </div>
              </form>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <h2 className="text-lg leading-none font-semibold tracking-tight">
                Riwayat revisi kebijakan
              </h2>
              <CardDescription>
                {data && data.items.length > 0
                  ? `Menampilkan ${offset + 1}–${offset + data.items.length} dari ${total} revisi tercatat untuk audit.`
                  : `Menampilkan 0 dari ${total} revisi tercatat untuk audit.`}
              </CardDescription>
            </CardHeader>
            <CardContent className="flex flex-col gap-4">
              {!data || data.items.length === 0 ? (
                <p role="status" className="text-sm text-muted-foreground">
                  Belum ada revisi kebijakan yang disimpan.
                </p>
              ) : (
                <div className="overflow-x-auto">
                  <Table>
                    <TableHeader>
                      <TableRow>
                        <TableHead>Revisi</TableHead>
                        <TableHead>Status</TableHead>
                        <TableHead>Batas pengeluaran</TableHead>
                        <TableHead>Ambang persetujuan</TableHead>
                        <TableHead>Peristiwa</TableHead>
                        <TableHead>Waktu dibuat</TableHead>
                      </TableRow>
                    </TableHeader>
                    <TableBody>
                      {data.items.map((item) => (
                        <TableRow key={item.id}>
                          <TableCell className="font-medium">#{item.revision_number}</TableCell>
                          <TableCell>
                            <Badge variant={statusBadgeVariant(item.status)}>
                              {formatPolicyStatus(item.status)}
                            </Badge>
                          </TableCell>
                          <TableCell>
                            {formatMoney(item.spending_limit_amount, item.currency)}
                          </TableCell>
                          <TableCell>
                            {formatMoney(item.requires_approval_above, item.currency)}
                          </TableCell>
                          <TableCell>
                            {item.event_name === 'automation_policy.draft_created.v1' &&
                            (item.activated_at || item.activation_correlation_id)
                              ? 'Revisi kebijakan diaktifkan'
                              : formatPolicyEvent(item.event_name)}
                          </TableCell>
                          <TableCell>
                            <time dateTime={item.created_at}>
                              {formatPolicyTimestamp(item.created_at)}
                            </time>
                          </TableCell>
                        </TableRow>
                      ))}
                    </TableBody>
                  </Table>
                </div>
              )}

              {total > PAGE_SIZE ? (
                <div className="flex items-center justify-between border-t border-border pt-3">
                  <span className="text-xs text-muted-foreground">
                    Halaman {Math.floor(offset / PAGE_SIZE) + 1} dari {Math.ceil(total / PAGE_SIZE)}
                  </span>
                  <div className="flex gap-2">
                    <Button
                      type="button"
                      variant="outline"
                      size="sm"
                      disabled={!hasPrev}
                      onClick={() => setOffset((prev) => Math.max(0, prev - PAGE_SIZE))}
                    >
                      Sebelumnya
                    </Button>
                    <Button
                      type="button"
                      variant="outline"
                      size="sm"
                      disabled={!hasNext}
                      onClick={() => setOffset((prev) => prev + PAGE_SIZE)}
                    >
                      Berikutnya
                    </Button>
                  </div>
                </div>
              ) : null}
            </CardContent>
          </Card>
        </>
      )}
    </main>
  )
}
