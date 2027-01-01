'use client'

import { useState } from 'react'
import {
  AlertTriangle,
  Building2,
  Loader2,
  Plus,
  RefreshCw,
  ShieldAlert,
  ShieldCheck,
  Store,
} from 'lucide-react'

import { PageHeader } from '@/components/shared/page-header'
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { Textarea } from '@/components/ui/textarea'
import { BffError } from '@/lib/api/bff-client'

import {
  useArchiveCurrentWorkspace,
  useBusinessProfile,
  useCreateBranch,
  useCurrentWorkspace,
  useIdempotencyKeyStore,
  useIsolationStatus,
  useRunIsolationAudit,
  useSaveBusinessProfile,
  useUpdateBranch,
} from '../hooks/use-workspace'
import type { BusinessProfile, WorkspaceBranchSummary } from '../schemas/workspace.schema'

const TIMEZONES = ['Asia/Jakarta', 'Asia/Makassar', 'Asia/Jayapura', 'UTC'] as const
const CATEGORIES = [
  { value: 'retail', label: 'Ritel' },
  { value: 'food_beverage', label: 'Makanan & Minuman' },
  { value: 'services', label: 'Jasa' },
  { value: 'fashion', label: 'Fesyen' },
  { value: 'health_beauty', label: 'Kesehatan & Kecantikan' },
  { value: 'other', label: 'Lainnya' },
] as const

const ONBOARDING_LABELS: Record<string, string> = {
  CONFIRMED: 'Terkonfirmasi',
  IN_PROGRESS: 'Dalam proses',
  NOT_STARTED: 'Belum dimulai',
}

function onboardingStatusLabel(status: string): string {
  return ONBOARDING_LABELS[status] ?? 'Belum tersedia'
}

function localizeAccessError(error: unknown): string {
  if (error instanceof Error) {
    const raw = error.message.toLowerCase()
    if (raw.includes('quarantin')) {
      return 'Kepemilikan bisnis sedang dikarantina karena konflik data. Hubungi dukungan platform.'
    }
    if (raw.includes('inactive')) {
      return 'Akun tidak aktif atau sedang dibatasi.'
    }
    if (error.message.trim().length > 0) {
      return error.message
    }
  }
  return 'Kepemilikan bisnis sedang dikarantina atau tidak valid.'
}

const DIALOG_CONTENT_CLASS =
  'border border-[#d1d5db] bg-white shadow-xl sm:max-w-md dark:border-[#4b453e] dark:bg-[#211e1b]'
const DIALOG_FOOTER_CLASS =
  'gap-2 border-t border-[#e3e5e9] bg-[#f7f8fa] dark:border-[#37322d] dark:bg-[#292521]'

function BusinessProfileForm({
  profile,
  onReload,
}: {
  profile: BusinessProfile
  onReload: () => Promise<void>
}) {
  const [businessName, setBusinessName] = useState(profile.business_name)
  const [businessCategory, setBusinessCategory] = useState(profile.business_category)
  const [location, setLocation] = useState(profile.details.location ?? '')
  const [description, setDescription] = useState(profile.details.description ?? '')
  const [targetRevenue, setTargetRevenue] = useState(profile.details.target_monthly_revenue ?? '')
  const [timezone, setTimezone] = useState(profile.timezone)
  const [formError, setFormError] = useState<string | null>(null)
  const [conflictError, setConflictError] = useState(false)

  const { getKey, clearKey } = useIdempotencyKeyStore()
  const saveMutation = useSaveBusinessProfile()

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setFormError(null)
    setConflictError(false)

    const trimmedName = businessName.trim()
    if (!trimmedName) {
      setFormError('Nama bisnis wajib diisi.')
      return
    }
    const trimmedRevenue = targetRevenue.trim()
    if (trimmedRevenue && !/^\d+(?:\.\d{1,2})?$/.test(trimmedRevenue)) {
      setFormError('Target omzet harus berupa angka desimal non-negatif.')
      return
    }

    const payload = {
      expected_version: profile.version,
      business_name: trimmedName,
      business_category: businessCategory,
      location: location.trim() || null,
      description: description.trim() || null,
      target_monthly_revenue: trimmedRevenue || null,
      currency: 'IDR' as const,
      timezone,
      confirm: true,
    }
    const signature = JSON.stringify(['profile_save', payload])
    const idempotencyKey = getKey(signature)

    try {
      await saveMutation.mutateAsync({ body: payload, idempotencyKey })
      clearKey(signature)
    } catch (error) {
      if (error instanceof BffError && error.status === 409) {
        setConflictError(true)
      }
      setFormError(error instanceof Error ? error.message : 'Gagal menyimpan profil bisnis.')
    }
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-lg">Profil Bisnis Saya</CardTitle>
        <CardDescription>
          Bisnis ditentukan otomatis dari sesi akun Anda. Perubahan zona waktu disinkronkan langsung
          ke Copilot.
        </CardDescription>
      </CardHeader>
      <CardContent>
        <form onSubmit={(event) => void handleSubmit(event)} className="space-y-5">
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
            <div className="space-y-1.5">
              <Label htmlFor="business-name">Nama bisnis</Label>
              <Input
                id="business-name"
                value={businessName}
                onChange={(event) => setBusinessName(event.target.value)}
                maxLength={200}
                className="h-9"
                required
              />
            </div>

            <div className="space-y-1.5">
              <Label htmlFor="business-category">Kategori bisnis</Label>
              <Select value={businessCategory} onValueChange={setBusinessCategory}>
                <SelectTrigger id="business-category" className="w-full data-[size=default]:h-9">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  {CATEGORIES.map((category) => (
                    <SelectItem key={category.value} value={category.value}>
                      {category.label}
                    </SelectItem>
                  ))}
                  {!CATEGORIES.some((item) => item.value === businessCategory) && (
                    <SelectItem value={businessCategory}>{businessCategory}</SelectItem>
                  )}
                </SelectContent>
              </Select>
            </div>

            <div className="space-y-1.5">
              <Label htmlFor="business-location">Lokasi</Label>
              <Input
                id="business-location"
                value={location}
                onChange={(event) => setLocation(event.target.value)}
                placeholder="Contoh: Jakarta Selatan"
                maxLength={200}
                className="h-9"
              />
            </div>

            <div className="space-y-1.5">
              <Label htmlFor="business-timezone">Zona waktu</Label>
              <Select value={timezone} onValueChange={setTimezone}>
                <SelectTrigger id="business-timezone" className="w-full data-[size=default]:h-9">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  {TIMEZONES.map((zone) => (
                    <SelectItem key={zone} value={zone}>
                      {zone}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>

            <div className="space-y-1.5">
              <Label htmlFor="business-revenue">Target omzet bulanan (IDR)</Label>
              <Input
                id="business-revenue"
                value={targetRevenue}
                onChange={(event) => setTargetRevenue(event.target.value)}
                placeholder="Contoh: 50000000"
                inputMode="decimal"
                maxLength={64}
                className="h-9 font-sans tabular-nums"
              />
              <p className="text-xs text-muted-foreground">Masukkan angka tanpa titik atau koma.</p>
            </div>

            <div className="space-y-1.5">
              <Label htmlFor="business-currency">Mata uang</Label>
              <Input
                id="business-currency"
                value={profile.currency}
                disabled
                className="h-9 bg-muted text-foreground opacity-100 disabled:opacity-100"
              />
            </div>
          </div>

          <div className="space-y-1.5">
            <Label htmlFor="business-description">Deskripsi singkat</Label>
            <Textarea
              id="business-description"
              value={description}
              onChange={(event) => setDescription(event.target.value)}
              placeholder="Ceritakan produk utama atau model operasional bisnis Anda"
              maxLength={500}
              rows={3}
            />
            <p className="text-xs text-muted-foreground">{description.length}/500 karakter</p>
          </div>

          {formError && (
            <div
              role="alert"
              className="flex items-start gap-2.5 rounded-lg bg-red-50 px-4 py-3 text-sm text-red-900 dark:bg-red-950/50 dark:text-red-100"
            >
              <AlertTriangle
                aria-hidden="true"
                className="mt-0.5 size-4 shrink-0 text-red-700 dark:text-red-300"
              />
              <div className="space-y-2">
                <p className="font-medium">Gagal menyimpan profil</p>
                <p>{formError}</p>
                {conflictError && (
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    className="h-8 rounded-lg"
                    onClick={() => void onReload()}
                  >
                    Muat ulang versi terbaru
                  </Button>
                )}
              </div>
            </div>
          )}

          <div className="flex flex-wrap items-center justify-between gap-3 border-t border-border pt-4">
            <p className="text-xs text-muted-foreground">
              Status persiapan bisnis:{' '}
              <span className="font-medium text-foreground">
                {onboardingStatusLabel(profile.onboarding_status)}
              </span>
            </p>
            <Button
              type="submit"
              size="lg"
              className="h-9 rounded-lg px-5"
              disabled={saveMutation.isPending}
            >
              {saveMutation.isPending && (
                <Loader2 aria-hidden="true" className="mr-2 size-4 animate-spin" />
              )}
              Simpan profil bisnis
            </Button>
          </div>
        </form>
      </CardContent>
    </Card>
  )
}

function BranchesTab({ branches }: { branches: WorkspaceBranchSummary[] }) {
  const [name, setName] = useState('')
  const [code, setCode] = useState('')
  const [editing, setEditing] = useState<WorkspaceBranchSummary | null>(null)
  const [editName, setEditName] = useState('')
  const [editCode, setEditCode] = useState('')
  const [branchError, setBranchError] = useState<string | null>(null)
  const [editBranchError, setEditBranchError] = useState<string | null>(null)

  const createMutation = useCreateBranch()
  const updateMutation = useUpdateBranch()

  async function handleCreate(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setBranchError(null)
    if (!name.trim() || !code.trim()) {
      setBranchError('Nama dan kode cabang wajib diisi.')
      return
    }
    try {
      await createMutation.mutateAsync({ body: { name: name.trim(), code: code.trim() } })
      setName('')
      setCode('')
    } catch (error) {
      setBranchError(error instanceof Error ? error.message : 'Gagal menambah cabang.')
    }
  }

  async function handleUpdate(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!editing) return
    setEditBranchError(null)
    try {
      await updateMutation.mutateAsync({
        branchId: editing.id,
        body: { name: editName.trim(), code: editCode.trim() },
      })
      setEditing(null)
    } catch (error) {
      setEditBranchError(error instanceof Error ? error.message : 'Gagal memperbarui cabang.')
    }
  }

  return (
    <div className="space-y-4">
      <Card>
        <CardHeader>
          <CardTitle className="text-lg">Tambah cabang</CardTitle>
          <CardDescription>Catat lokasi atau gerai fisik di dalam bisnis Anda.</CardDescription>
        </CardHeader>
        <CardContent>
          <form
            onSubmit={(event) => void handleCreate(event)}
            className="grid grid-cols-1 gap-3 sm:grid-cols-[1fr_1fr_auto] sm:items-end"
          >
            <div className="space-y-1.5">
              <Label htmlFor="branch-name">Nama cabang</Label>
              <Input
                id="branch-name"
                value={name}
                onChange={(event) => setName(event.target.value)}
                placeholder="Contoh: Cabang Kemang"
                className="h-9"
              />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="branch-code">Kode cabang</Label>
              <Input
                id="branch-code"
                value={code}
                onChange={(event) => setCode(event.target.value)}
                placeholder="Contoh: KMG-01"
                className="h-9 font-mono"
              />
            </div>
            <Button
              type="submit"
              className="h-9 rounded-lg px-4"
              disabled={createMutation.isPending}
            >
              {createMutation.isPending ? (
                <Loader2 aria-hidden="true" className="mr-2 size-4 animate-spin" />
              ) : (
                <Plus aria-hidden="true" className="mr-2 size-4" />
              )}
              Tambah cabang
            </Button>
          </form>
          {branchError && (
            <div
              role="alert"
              className="mt-4 flex items-center gap-2 rounded-lg bg-red-50 px-4 py-3 text-sm text-red-900 dark:bg-red-950/50 dark:text-red-100"
            >
              <AlertTriangle
                aria-hidden="true"
                className="size-4 shrink-0 text-red-700 dark:text-red-300"
              />
              <span>{branchError}</span>
            </div>
          )}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle className="text-lg">Daftar cabang</CardTitle>
          <CardDescription>{branches.length} cabang terdaftar</CardDescription>
        </CardHeader>
        <CardContent>
          {branches.length === 0 ? (
            <div className="py-8 text-center text-sm text-muted-foreground">
              <Store aria-hidden="true" className="mx-auto mb-2 size-6 text-muted-foreground" />
              <p className="font-medium text-foreground">Belum ada cabang tambahan</p>
              <p className="mt-1">
                Gunakan formulir Tambah cabang di atas bila bisnis beroperasi di lebih dari satu
                lokasi.
              </p>
            </div>
          ) : (
            <div className="divide-y divide-border">
              {branches.map((branch) => (
                <div
                  key={branch.id}
                  className="flex flex-wrap items-center justify-between gap-3 py-3.5 first:pt-0 last:pb-0"
                >
                  <div className="flex min-w-0 items-center gap-3">
                    <Store aria-hidden="true" className="size-4 shrink-0 text-muted-foreground" />
                    <div className="min-w-0">
                      <p className="font-medium text-foreground">{branch.name}</p>
                      <p className="font-mono text-xs text-muted-foreground">{branch.code}</p>
                    </div>
                  </div>
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    className="h-8 rounded-lg"
                    onClick={() => {
                      setEditing(branch)
                      setEditName(branch.name)
                      setEditCode(branch.code)
                      setEditBranchError(null)
                    }}
                  >
                    Ubah
                  </Button>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>

      <Dialog
        open={editing !== null}
        onOpenChange={(open) => {
          if (!open) {
            setEditing(null)
            setEditBranchError(null)
          }
        }}
      >
        <DialogContent className={DIALOG_CONTENT_CLASS}>
          <DialogHeader>
            <DialogTitle>Ubah cabang</DialogTitle>
            <DialogDescription>Perbarui nama atau kode cabang aktif.</DialogDescription>
          </DialogHeader>
          <form onSubmit={(event) => void handleUpdate(event)} className="space-y-4">
            <div className="space-y-1.5">
              <Label htmlFor="edit-branch-name">Nama cabang</Label>
              <Input
                id="edit-branch-name"
                value={editName}
                onChange={(event) => setEditName(event.target.value)}
                className="h-9"
                required
              />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="edit-branch-code">Kode cabang</Label>
              <Input
                id="edit-branch-code"
                value={editCode}
                onChange={(event) => setEditCode(event.target.value)}
                className="h-9 font-mono"
                required
              />
            </div>
            {editBranchError && (
              <div
                role="alert"
                className="flex items-center gap-2 rounded-lg bg-red-50 px-3 py-2.5 text-sm text-red-900 dark:bg-red-950/50 dark:text-red-100"
              >
                <AlertTriangle
                  aria-hidden="true"
                  className="size-4 shrink-0 text-red-700 dark:text-red-300"
                />
                <span>{editBranchError}</span>
              </div>
            )}
            <DialogFooter className={DIALOG_FOOTER_CLASS}>
              <Button
                type="button"
                variant="outline"
                className="h-9 rounded-lg border-[#d1d5db] dark:border-[#4b453e]"
                onClick={() => {
                  setEditing(null)
                  setEditBranchError(null)
                }}
              >
                Batal
              </Button>
              <Button type="submit" className="h-9 rounded-lg" disabled={updateMutation.isPending}>
                Simpan cabang
              </Button>
            </DialogFooter>
          </form>
        </DialogContent>
      </Dialog>
    </div>
  )
}

export function WorkspacePage() {
  const [activeTab, setActiveTab] = useState<'profile' | 'branches' | 'isolation'>('profile')
  const [archiveOpen, setArchiveOpen] = useState(false)
  const [archiveError, setArchiveError] = useState<string | null>(null)
  const [auditError, setAuditError] = useState<string | null>(null)

  const workspaceQuery = useCurrentWorkspace()
  const profileQuery = useBusinessProfile()
  const isolationQuery = useIsolationStatus()
  const auditMutation = useRunIsolationAudit()
  const archiveMutation = useArchiveCurrentWorkspace()

  const workspace = workspaceQuery.data
  const profile = profileQuery.data
  const isolation = isolationQuery.data

  async function reloadAll() {
    setAuditError(null)
    await Promise.all([workspaceQuery.refetch(), profileQuery.refetch(), isolationQuery.refetch()])
  }

  async function handleRunAudit() {
    setAuditError(null)
    try {
      await auditMutation.mutateAsync({ body: { dry_run: false } })
    } catch (error) {
      setAuditError(
        error instanceof Error ? error.message : 'Gagal menjalankan verifikasi isolasi.',
      )
    }
  }

  async function handleArchive() {
    if (!workspace) return
    setArchiveError(null)
    try {
      await archiveMutation.mutateAsync({ body: { expected_version: workspace.version } })
    } catch (error) {
      setArchiveError(error instanceof Error ? error.message : 'Gagal mengarsipkan bisnis.')
    }
  }

  if (profileQuery.isLoading || workspaceQuery.isLoading) {
    return (
      <main className="flex flex-1 flex-col items-center justify-center gap-3 py-16">
        <Loader2 aria-hidden="true" className="size-6 animate-spin text-muted-foreground" />
        <p className="text-sm text-muted-foreground">Memuat profil bisnis...</p>
      </main>
    )
  }

  if (profileQuery.isError || !profile) {
    return (
      <main className="flex-1 p-6">
        <div className="mx-auto max-w-4xl">
          <Alert className="border-red-700/30 bg-red-50 text-red-900 dark:border-red-500/40 dark:bg-red-950/50 dark:text-red-100">
            <ShieldAlert aria-hidden="true" className="size-4 text-red-700 dark:text-red-300" />
            <AlertTitle>Akses bisnis tidak tersedia</AlertTitle>
            <AlertDescription className="space-y-3">
              <p>{localizeAccessError(profileQuery.error)}</p>
              <Button
                type="button"
                variant="outline"
                size="sm"
                className="h-9 rounded-lg"
                onClick={() => void reloadAll()}
              >
                Coba lagi
              </Button>
            </AlertDescription>
          </Alert>
        </div>
      </main>
    )
  }

  const verified = profile.ownership_status === 'verified'

  return (
    <main className="flex-1 p-6">
      <div className="mx-auto flex max-w-4xl flex-col gap-6">
        <PageHeader
          title={profile.business_name}
          description="Bisnis Saya · Kelola profil bisnis tunggal, cabang, dan verifikasi isolasi data."
          actions={
            <>
              <span
                className={
                  verified
                    ? 'inline-flex items-center gap-1.5 text-sm font-medium text-emerald-800 dark:text-emerald-300'
                    : 'inline-flex items-center gap-1.5 text-sm font-medium text-red-700 dark:text-red-300'
                }
              >
                <span
                  aria-hidden="true"
                  className={
                    verified
                      ? 'size-2 rounded-full bg-emerald-600 dark:bg-emerald-400'
                      : 'size-2 rounded-full bg-red-600 dark:bg-red-400'
                  }
                />
                {verified ? 'Terverifikasi' : 'Dikarantina'}
              </span>
              <span
                className="font-mono text-xs text-muted-foreground tabular-nums"
                data-testid="business-version-badge"
              >
                v{profile.version}
              </span>
              <Button
                type="button"
                variant="outline"
                size="sm"
                className="h-9 rounded-lg"
                onClick={() => void reloadAll()}
                disabled={profileQuery.isFetching || isolationQuery.isFetching}
              >
                <RefreshCw
                  aria-hidden="true"
                  className={
                    profileQuery.isFetching || isolationQuery.isFetching
                      ? 'mr-2 size-4 animate-spin'
                      : 'mr-2 size-4'
                  }
                />
                Muat ulang
              </Button>
            </>
          }
        />

        <Tabs
          value={activeTab}
          onValueChange={(value) => setActiveTab(value as 'profile' | 'branches' | 'isolation')}
          className="space-y-4"
        >
          <TabsList className="grid w-full grid-cols-3 rounded-lg bg-muted p-1 group-data-horizontal/tabs:h-auto sm:inline-flex sm:w-auto sm:self-start sm:overflow-visible">
            <TabsTrigger
              value="profile"
              data-testid="tab-profile"
              className="h-9 min-w-0 flex-none rounded-md px-2 text-xs whitespace-nowrap text-muted-foreground after:hidden data-[state=active]:bg-background data-[state=active]:text-foreground data-[state=active]:shadow-sm sm:px-3.5 sm:text-sm"
            >
              <Building2
                aria-hidden="true"
                className="mr-1 size-3.5 shrink-0 sm:mr-1.5 sm:size-4"
              />
              <span>
                Profil<span className="hidden sm:inline"> Bisnis</span>
              </span>
            </TabsTrigger>
            <TabsTrigger
              value="branches"
              data-testid="tab-branches"
              className="h-9 min-w-0 flex-none rounded-md px-2 text-xs whitespace-nowrap text-muted-foreground after:hidden data-[state=active]:bg-background data-[state=active]:text-foreground data-[state=active]:shadow-sm sm:px-3.5 sm:text-sm"
            >
              <Store aria-hidden="true" className="mr-1 size-3.5 shrink-0 sm:mr-1.5 sm:size-4" />
              <span>Cabang</span>
            </TabsTrigger>
            <TabsTrigger
              value="isolation"
              data-testid="tab-isolation"
              className="h-9 min-w-0 flex-none rounded-md px-2 text-xs whitespace-nowrap text-muted-foreground after:hidden data-[state=active]:bg-background data-[state=active]:text-foreground data-[state=active]:shadow-sm sm:px-3.5 sm:text-sm"
            >
              <ShieldCheck
                aria-hidden="true"
                className="mr-1 size-3.5 shrink-0 sm:mr-1.5 sm:size-4"
              />
              <span>
                Isolasi<span className="hidden sm:inline"> & Keamanan</span>
              </span>
            </TabsTrigger>
          </TabsList>

          <TabsContent value="profile">
            <BusinessProfileForm
              key={`${profile.business_id}-${profile.version}`}
              profile={profile}
              onReload={reloadAll}
            />
          </TabsContent>

          <TabsContent value="branches">
            <BranchesTab branches={workspace?.branches ?? []} />
          </TabsContent>

          <TabsContent value="isolation" className="space-y-4">
            <Card>
              <CardHeader className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
                <div>
                  <CardTitle className="text-lg">Status isolasi & kepemilikan</CardTitle>
                  <CardDescription>
                    Satu akun pemilik terikat pada tepat satu bisnis. Konflik historis dikarantina
                    tanpa menghapus transaksi lama.
                  </CardDescription>
                </div>
                <Button
                  type="button"
                  size="sm"
                  className="h-9 shrink-0 rounded-lg px-4"
                  onClick={() => void handleRunAudit()}
                  disabled={auditMutation.isPending}
                >
                  {auditMutation.isPending ? (
                    <Loader2 aria-hidden="true" className="mr-2 size-4 animate-spin" />
                  ) : (
                    <ShieldCheck aria-hidden="true" className="mr-2 size-4" />
                  )}
                  Verifikasi isolasi
                </Button>
              </CardHeader>
              <CardContent className="space-y-4">
                {auditError && (
                  <div
                    role="alert"
                    className="flex items-center gap-2 rounded-lg bg-red-50 px-4 py-3 text-sm text-red-900 dark:bg-red-950/50 dark:text-red-100"
                  >
                    <ShieldAlert
                      aria-hidden="true"
                      className="size-4 shrink-0 text-red-700 dark:text-red-300"
                    />
                    <span>{auditError}</span>
                  </div>
                )}

                {isolationQuery.isLoading ? (
                  <div className="flex items-center justify-center gap-2 py-8 text-sm text-muted-foreground">
                    <Loader2 aria-hidden="true" className="size-4 animate-spin" />
                    <span>Memuat status isolasi...</span>
                  </div>
                ) : isolationQuery.isError || !isolation ? (
                  <div
                    role="alert"
                    className="flex items-start gap-2.5 rounded-lg bg-red-50 px-4 py-3.5 text-sm text-red-900 dark:bg-red-950/50 dark:text-red-100"
                  >
                    <ShieldAlert
                      aria-hidden="true"
                      className="mt-0.5 size-4 shrink-0 text-red-700 dark:text-red-300"
                    />
                    <div className="space-y-2.5">
                      <p className="font-medium">Gagal memuat status isolasi</p>
                      <p>
                        {isolationQuery.error instanceof Error
                          ? isolationQuery.error.message
                          : 'Status keamanan tidak dapat diverifikasi saat ini.'}
                      </p>
                      <Button
                        type="button"
                        variant="outline"
                        size="sm"
                        className="h-8 rounded-lg"
                        onClick={() => void isolationQuery.refetch()}
                      >
                        Coba lagi
                      </Button>
                    </div>
                  </div>
                ) : (
                  <>
                    <dl className="grid grid-cols-2 gap-y-4 border-y border-border py-4 lg:grid-cols-4 lg:divide-x lg:divide-border">
                      <div className="lg:pr-6">
                        <dt className="text-xs text-muted-foreground">Status kepemilikan</dt>
                        <dd
                          className="mt-1 font-sans text-lg font-semibold text-foreground tabular-nums"
                          data-testid="isolation-ownership-status"
                        >
                          {isolation.ownership_status === 'verified'
                            ? 'Terverifikasi'
                            : isolation.ownership_status === 'quarantined'
                              ? 'Dikarantina'
                              : 'Belum disiapkan'}
                        </dd>
                      </div>
                      <div className="lg:px-6">
                        <dt className="text-xs text-muted-foreground">Lapisan isolasi aktif</dt>
                        <dd
                          className="mt-1 font-sans text-lg font-semibold text-foreground tabular-nums"
                          data-testid="isolation-rls-count"
                        >
                          {isolation.rls_tables_active}
                        </dd>
                      </div>
                      <div className="lg:px-6">
                        <dt className="text-xs text-muted-foreground">Pesanan tersimpan</dt>
                        <dd
                          className="mt-1 font-sans text-lg font-semibold text-foreground tabular-nums"
                          data-testid="isolation-orders-count"
                        >
                          {isolation.historical_orders_count}
                        </dd>
                      </div>
                      <div className="lg:pl-6">
                        <dt className="text-xs text-muted-foreground">Transaksi keuangan</dt>
                        <dd
                          className="mt-1 font-sans text-lg font-semibold text-foreground tabular-nums"
                          data-testid="isolation-transactions-count"
                        >
                          {isolation.historical_transactions_count}
                        </dd>
                      </div>
                    </dl>

                    {isolation.conflicts.length > 0 ? (
                      <div
                        role="alert"
                        className="flex items-start gap-2.5 rounded-lg bg-red-50 px-4 py-3 text-sm text-red-900 dark:bg-red-950/50 dark:text-red-100"
                      >
                        <ShieldAlert
                          aria-hidden="true"
                          className="mt-0.5 size-4 shrink-0 text-red-700 dark:text-red-300"
                        />
                        <div>
                          <p className="font-medium">Konflik kepemilikan dikarantina</p>
                          <p className="mt-0.5">
                            {isolation.conflicts.length} konflik terdeteksi. Hubungi dukungan
                            platform untuk tinjauan manual. Data historis tetap utuh.
                          </p>
                        </div>
                      </div>
                    ) : (
                      <div className="flex items-start gap-2.5 rounded-lg bg-emerald-50 px-4 py-3 text-sm text-emerald-950 dark:bg-emerald-950/40 dark:text-emerald-100">
                        <ShieldCheck
                          aria-hidden="true"
                          className="mt-0.5 size-4 shrink-0 text-emerald-700 dark:text-emerald-300"
                        />
                        <div>
                          <p className="font-medium">Tidak ada konflik kepemilikan</p>
                          <p className="mt-0.5">
                            Kepemilikan tunggal valid dan isolasi data aktif tanpa kebocoran lintas
                            akun.
                          </p>
                        </div>
                      </div>
                    )}
                  </>
                )}
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle className="text-lg">Zona bahaya</CardTitle>
                <CardDescription>
                  Pengarsipan menonaktifkan akses bisnis dan mencabut seluruh sesi aktif segera.
                </CardDescription>
              </CardHeader>
              <CardContent>
                <Button
                  type="button"
                  variant="outline"
                  className="h-9 rounded-lg border-red-700/40 text-red-700 hover:bg-red-50 hover:text-red-800 dark:border-red-500/50 dark:text-red-300 dark:hover:bg-red-950/60"
                  onClick={() => {
                    setArchiveError(null)
                    setArchiveOpen(true)
                  }}
                >
                  Arsipkan bisnis
                </Button>
              </CardContent>
            </Card>
          </TabsContent>
        </Tabs>
      </div>

      <Dialog open={archiveOpen} onOpenChange={setArchiveOpen}>
        <DialogContent className={DIALOG_CONTENT_CLASS}>
          <DialogHeader>
            <DialogTitle>Arsipkan {profile.business_name}?</DialogTitle>
            <DialogDescription>
              Semua sesi aktif akan dicabut dan Anda akan keluar dari akun. Data transaksi lama
              tidak dihapus.
            </DialogDescription>
          </DialogHeader>
          {archiveError && (
            <div
              role="alert"
              className="rounded-lg bg-red-50 px-3 py-2.5 text-sm text-red-900 dark:bg-red-950/50 dark:text-red-100"
            >
              {archiveError}
            </div>
          )}
          <DialogFooter className={DIALOG_FOOTER_CLASS}>
            <Button
              type="button"
              variant="outline"
              className="h-9 rounded-lg border-[#d1d5db] dark:border-[#4b453e]"
              onClick={() => setArchiveOpen(false)}
              disabled={archiveMutation.isPending}
            >
              Batal
            </Button>
            <Button
              type="button"
              className="h-9 rounded-lg bg-red-700 text-white hover:bg-red-800 dark:bg-red-600 dark:hover:bg-red-700"
              onClick={() => void handleArchive()}
              disabled={archiveMutation.isPending}
            >
              {archiveMutation.isPending && (
                <Loader2 aria-hidden="true" className="mr-2 size-4 animate-spin" />
              )}
              Konfirmasi arsip
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </main>
  )
}
