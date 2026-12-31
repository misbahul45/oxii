# Skema penyedia dua peran

Dokumen ini adalah kontrak kanonik untuk pembagian kerja D1, D3, dan PM AI pada model Two-Role Single-Business SaaS. Notasi TypeScript menjelaskan bentuk data yang harus direpresentasikan oleh Pydantic, OpenAPI, event, dan fixture yang setara. Semua schema berstatus usulan sampai implementasi dan kontrak runtime diverifikasi.

Acuan produk dan domain berada di [model produk](../01-product/TWO-ROLE-PRODUCT-MODEL.md) serta [model domain](../02-domain/TWO-ROLE-DOMAIN-MODEL.md). Alur pengguna berada di [alur dua peran](../05-userflows/TWO-ROLE-USER-FLOWS.md).

## Kepemilikan kontrak

| Penyedia | Cakupan | Konsumsi utama |
|---|---|---|
| D1 | Identity, business context, confirmation | D3, PM AI, seluruh modul bisnis |
| D3 | Subscription, usage, platform administration | D1, PM AI, web ADMIN dan USER |
| PM AI | Agent context, grounded answer, tool execution, outcome | D1 confirmation, D3 entitlement dan usage |

D2 tidak memiliki schema penyedia dalam dokumen ini. PM, D1, D2, dan D3 adalah penugasan engineering, bukan peran aplikasi.

## Konvensi bersama

- `AccountRole` hanya bernilai `ADMIN` atau `USER`.
- ID memakai UUID string. Timestamp memakai ISO 8601 UTC.
- Nominal dan kuantitas desimal memakai string agar tidak memakai floating-point.
- Enum memakai huruf besar dan versi kontrak yang stabil.
- `business_id` pada response dan konteks server adalah hasil resolusi kepemilikan. Input klien tidak pernah menjadi bukti otorisasi.
- Request publik tidak menerima `role`, `tenant_id`, `business_id`, atau `owner_user_id`.
- Request ADMIN boleh menyebut resource target setelah guard ADMIN lulus. ID target tetap bukan bukti kepemilikan.
- `Record<string, unknown>` hanya dipakai pada envelope transport. Setiap payload tindakan dan tool wajib memiliki schema tertutup sendiri.

```ts
type AccountRole = "ADMIN" | "USER";
type AccountStatus = "PENDING_VERIFICATION" | "ACTIVE" | "SUSPENDED" | "DEACTIVATED";
type OnboardingStatus = "NOT_STARTED" | "IN_PROGRESS" | "CONFIRMED";
type BusinessStatus = "PROVISIONING" | "ACTIVE" | "SUSPENDED" | "CLOSED";

interface Money {
  amount: string;
  currency: string;
}

interface UsageImpact {
  metric_code: string;
  estimated_quantity: string;
}
```

## D1 identity

```ts
interface PublicRegistrationRequest {
  email: string;
  password: string;
}

interface AccountContext {
  account_id: string;
  role: AccountRole;
  account_status: AccountStatus;
  email_verified_at: string | null;
  business_id: string | null;
}

interface LoginResponse {
  account: AccountContext;
  session: {
    session_id: string;
    expires_at: string;
  };
  destination: "ONBOARDING" | "COMMAND_CENTER" | "ADMIN_DASHBOARD";
}

interface SessionRevocationRequest {
  session_id?: string;
  revoke_all: boolean;
}
```

Registrasi publik selalu menghasilkan `USER`. `business_id` boleh `null` untuk ADMIN dan USER yang belum selesai provisioning. Destination ditentukan server dari role dan status onboarding.

## D1 business

```ts
interface BusinessProfileDetails {
  location: string | null;
  description: string | null;
  target_monthly_revenue: string | null;
}

interface BusinessProfile {
  business_id: string;
  owner_user_id: string;
  business_name: string;
  business_category: string;
  details: BusinessProfileDetails;
  onboarding_status: OnboardingStatus;
  status: BusinessStatus;
  currency: string;
  timezone: string;
  version: number;
  created_at: string;
  updated_at: string;
}

interface BusinessOnboardingRequest {
  expected_version: number;
  business_name?: string;
  business_category?: string;
  location?: string;
  description?: string;
  target_monthly_revenue?: string;
  currency?: string;
  timezone?: string;
  confirm: boolean;
}

interface BusinessProvisioningResult {
  business_id: string;
  owner_user_id: string;
  onboarding_status: OnboardingStatus;
  status: BusinessStatus;
  created: boolean;
}
```

Provisioning memakai `Idempotency-Key` dan unique constraint pada `owner_user_id`. Retry dengan key yang sama mengembalikan hasil tersimpan. Request bersamaan tidak boleh membuat bisnis kedua. `BusinessOnboardingRequest` tidak memuat `business_id` atau `owner_user_id` karena server menyelesaikannya dari akun.

## D1 confirmation

```ts
type RiskLevel = "L0" | "L1" | "L2" | "L3";
type ConfirmationStatus =
  | "PENDING"
  | "APPROVED"
  | "REJECTED"
  | "REVISION_REQUESTED"
  | "EXPIRED"
  | "CANCELED"
  | "INVALIDATED";

interface ActionProposal {
  proposal_id: string;
  business_id: string;
  version: number;
  action_type: string;
  description: string;
  payload: Record<string, unknown>;
  payload_sha256: string;
  estimated_cost: Money | null;
  risk_level: RiskLevel;
  risk_reasons: string[];
  evidence_ids: string[];
  assumptions: string[];
  policy_version: string;
  usage_impact: UsageImpact[];
  idempotency_key: string;
  created_by_agent_run_id: string;
  expires_at: string;
  status: ConfirmationStatus;
}

interface ConfirmationRequest {
  proposal_id: string;
  expected_version: number;
  payload_sha256: string;
  decision: "APPROVE" | "REJECT" | "REQUEST_REVISION" | "CANCEL";
  reason: string | null;
  reauthenticated_at: string;
}

interface ConfirmationDecision {
  approval_id: string;
  proposal_id: string;
  business_id: string;
  version: number;
  payload_sha256: string;
  decision: "APPROVED" | "REJECTED" | "REVISION_REQUESTED" | "CANCELED";
  decided_by_account_id: string;
  decided_at: string;
  expires_at: string;
  policy_version: string;
}

interface ExecutionAuthorization {
  execution_id: string;
  approval_id: string;
  account_id: string;
  business_id: string;
  policy_version: string;
  entitlement_version: string;
  payload_sha256: string;
  idempotency_key: string;
  expires_at: string;
  status: "PENDING" | "RUNNING" | "SUCCEEDED" | "FAILED" | "CANCELED" | "UNKNOWN";
}
```

Kartu konfirmasi menampilkan 16 elemen berikut agar keputusan dapat ditinjau.

| Nomor | Field |
|---:|---|
| 1 | `proposal_id` |
| 2 | `version` |
| 3 | `business_id` |
| 4 | `action_type` |
| 5 | `description` |
| 6 | `payload` |
| 7 | `payload_sha256` |
| 8 | `estimated_cost` |
| 9 | `risk_level` |
| 10 | `risk_reasons` |
| 11 | `evidence_ids` |
| 12 | `assumptions` |
| 13 | `policy_version` |
| 14 | `usage_impact` |
| 15 | `expires_at` |
| 16 | `status` |

`decided_by_account_id` harus sama dengan USER terautentikasi yang memiliki bisnis. Agent tidak dapat memutuskan usulannya sendiri. ADMIN tidak dapat menyetujui tindakan pelanggan. TTL approval 24 jam dipertahankan sesuai [arsitektur kanonik](../03-architecture/TWO-ROLE-SAAS-ARCHITECTURE.md). Server menghitung `expires_at` dari policy aktif, bukan dari TTL token autentikasi. Executor memvalidasi ulang versi, hash, expiry, status akun, entitlement, kuota, dan policy sebelum efek eksternal.

## D3 subscription

```ts
type SubscriptionStatus =
  | "TRIALING"
  | "PENDING_PAYMENT"
  | "ACTIVE"
  | "PAST_DUE"
  | "GRACE_PERIOD"
  | "CANCELED"
  | "EXPIRED";

interface PlanEntitlement {
  feature_code: string;
  metric_code: string | null;
  enabled: boolean;
  quota_limit: string | null;
  reset_policy: "NEVER" | "BILLING_PERIOD" | "MONTHLY" | "YEARLY";
}

interface Plan {
  plan_id: string;
  code: string;
  name: string;
  description: string;
  price: Money;
  billing_interval: "MONTHLY" | "YEARLY";
  trial_duration_days: number;
  status: "ACTIVE" | "ARCHIVED";
  effective_at: string;
  entitlements: PlanEntitlement[];
}

interface Subscription {
  subscription_id: string;
  business_id: string;
  plan_id: string;
  status: SubscriptionStatus;
  current_period_start: string;
  current_period_end: string;
  cancel_at_period_end: boolean;
  canceled_at: string | null;
  provider_reference: string | null;
  version: number;
}

interface CheckoutRequest {
  plan_id: string;
  return_path: string;
}

interface CheckoutSession {
  checkout_id: string;
  subscription_id: string;
  provider_reference: string;
  redirect_url: string;
  expires_at: string;
  status: "PENDING_PAYMENT" | "COMPLETED" | "EXPIRED" | "CANCELED";
}

interface VerifiedPaymentEvent {
  provider: string;
  delivery_id: string;
  event_type: string;
  provider_payment_id: string;
  provider_subscription_id: string;
  amount: Money;
  status: "SUCCEEDED" | "FAILED" | "REFUNDED";
  occurred_at: string;
}

interface SubscriptionHistoryEntry {
  history_id: string;
  subscription_id: string;
  from_status: SubscriptionStatus | null;
  to_status: SubscriptionStatus;
  effective_at: string;
  reason: string;
  actor_account_id: string | null;
  provider_event_id: string | null;
}
```

Fixture development dapat memakai kode `TRIAL`, `STARTER`, `PROFESSIONAL`, dan `BUSINESS`. Harga komersial tidak ditetapkan oleh dokumen ini. Checkout memakai `Idempotency-Key` dan `return_path` internal yang divalidasi.

Backend memverifikasi raw body, signature, timestamp, `delivery_id`, nominal, mata uang, dan reference sebelum memproses `VerifiedPaymentEvent`. Unique key `(provider, delivery_id)` mencegah callback duplikat. Satu bisnis tidak boleh memiliki dua periode aktif yang tumpang tindih. Browser tidak dapat mengaktifkan subscription sendiri.

## D3 usage dan entitlement

```ts
type UsageMetric =
  | "AI_REQUEST"
  | "AI_TOKEN"
  | "DOCUMENT_PROCESS"
  | "OCR"
  | "STORAGE_BYTE"
  | "IMPORT_ROW"
  | "SYNC_RUN"
  | "INTEGRATION_EVENT"
  | "AUTOMATION_RUN";

interface UsageRecord {
  usage_id: string;
  business_id: string;
  subscription_id: string;
  metric_code: UsageMetric;
  quantity: string;
  operation_id: string;
  idempotency_key: string;
  occurred_at: string;
  provider_reference: string | null;
}

interface UsageCounter {
  business_id: string;
  metric_code: UsageMetric;
  period_start: string;
  period_end: string;
  used_quantity: string;
  quota_limit: string | null;
  version: number;
}

interface EntitlementDecision {
  feature_code: string;
  allowed: boolean;
  subscription_status: SubscriptionStatus;
  plan_code: string;
  entitlement_version: string;
  reason_code: string;
  remaining_quantity: string | null;
  reset_at: string | null;
}

interface UsageCommitResult {
  usage_record_id: string;
  counter: UsageCounter;
  duplicate: boolean;
}
```

Counter diperbarui dalam transaksi yang memeriksa kuota secara atomik. Unique key `(business_id, operation_id, metric_code)` mencegah retry menghitung penggunaan dua kali. Kehabisan kuota, akun suspended, dan subscription expired menghasilkan `reason_code` yang berbeda.

## D3 platform administration

```ts
interface AdminBusinessSummary {
  business_id: string;
  owner_user_id: string;
  business_name: string;
  business_category: string;
  onboarding_status: OnboardingStatus;
  status: BusinessStatus;
}

interface AdminSubscriptionSummary {
  subscription_id: string;
  plan_code: string;
  status: SubscriptionStatus;
  current_period_end: string;
  provider_reference: string | null;
}

interface AdminAccountSummary {
  account_id: string;
  email: string;
  role: AccountRole;
  account_status: AccountStatus;
  email_verified_at: string | null;
  business: AdminBusinessSummary | null;
  subscription: AdminSubscriptionSummary | null;
  created_at: string;
}

interface AdminUsageSummary {
  business_id: string;
  metric_code: UsageMetric;
  used_quantity: string;
  quota_limit: string | null;
  period_start: string;
  period_end: string;
}

interface AdminAccountStatusRequest {
  account_id: string;
  target_status: "ACTIVE" | "SUSPENDED";
  reason: string;
  expected_version: number;
  reauthenticated_at: string;
}

interface AdminSubscriptionAdjustmentRequest {
  subscription_id: string;
  target_plan_id: string | null;
  target_status: SubscriptionStatus | null;
  effective_at: string;
  reason: string;
  expected_version: number;
  reauthenticated_at: string;
}

interface SupportTicket {
  ticket_id: string;
  business_id: string;
  requester_account_id: string;
  subject: string;
  status: "NEW" | "OPEN" | "WAITING_ON_USER" | "WAITING_ON_SUPPORT" | "RESOLVED" | "CLOSED" | "REJECTED";
  created_at: string;
  updated_at: string;
}

interface SupportAccessGrant {
  grant_id: string;
  ticket_id: string;
  admin_account_id: string;
  business_id: string;
  scope: string[];
  reason: string;
  starts_at: string;
  expires_at: string;
  revoked_at: string | null;
  authorized_by_account_id: string | null;
}

interface AuditEvent {
  audit_id: string;
  actor_account_id: string;
  actor_role: AccountRole;
  action: string;
  target_type: string;
  target_id: string;
  reason: string | null;
  correlation_id: string;
  created_at: string;
}
```

Response ADMIN hanya memuat metadata yang diperlukan untuk operasi platform. `SupportAccessGrant` memerlukan otorisasi eksplisit, scope, expiry, pencabutan, dan audit. Grant tidak memberikan impersonasi tidak terbatas atau bypass RLS. Penyesuaian subscription oleh ADMIN memerlukan alasan dan menghasilkan `SubscriptionHistoryEntry` serta `AuditEvent`. Target status tetap melewati state machine. ADMIN tidak dapat mengaktifkan subscription tanpa bukti pembayaran atau keputusan platform yang sah.

## PM AI context dan jawaban

```ts
interface SubscriptionContext {
  subscription_id: string;
  plan_code: string;
  status: SubscriptionStatus;
  current_period_end: string;
}

interface ExecutionPolicy {
  policy_version: string;
  risk_level: RiskLevel;
  tool_allowlist: string[];
  requires_confirmation: boolean;
  requires_reauthentication: boolean;
}

interface AgentExecutionContext {
  authenticated_user_id: string;
  business_id: string;
  account_status: AccountStatus;
  subscription_context: SubscriptionContext;
  effective_entitlements: EntitlementDecision[];
  usage_context: UsageCounter[];
  correlation_id: string;
  execution_policy: ExecutionPolicy;
  approval_reference: string | null;
}

interface CopilotRequest {
  message: string;
  thread_id: string | null;
}

interface Citation {
  document_id: string;
  version: number;
  source_reference: string;
  locator: string;
}

interface GroundedAnswer {
  answer: string;
  citations: Citation[];
  abstained: boolean;
  uncertainty: string | null;
  agent_run_id: string;
}
```

`CopilotRequest` tidak memuat `business_id` atau `tenant_id`. Server membangun `AgentExecutionContext` dari sesi, kepemilikan bisnis, subscription, entitlement, dan usage terkini. Model tidak dapat memilih konteks pelanggan lain melalui prompt atau argumen tool.

## PM AI tool dan outcome

```ts
interface ToolCall {
  tool_call_id: string;
  agent_run_id: string;
  tool_name: string;
  tool_version: string;
  input: Record<string, unknown>;
  idempotency_key: string;
  approval_reference: string | null;
}

interface ToolResult {
  tool_call_id: string;
  status: "SUCCEEDED" | "FAILED" | "DENIED" | "UNKNOWN";
  output: Record<string, unknown> | null;
  error_code: string | null;
  provider_reference: string | null;
}

interface TimeWindow {
  start_at: string;
  end_at: string;
  timezone: string;
}

interface OutcomeEvaluation {
  evaluation_id: string;
  execution_id: string;
  business_id: string;
  metric_code: string;
  baseline_snapshot_id: string;
  baseline_value: string;
  target_value: string;
  unit: string;
  window: TimeWindow;
  observed_value: string | null;
  status: "WAITING" | "MEASURING" | "EVALUATED" | "INCONCLUSIVE" | "CANCELED";
  evidence_ids: string[];
}
```

Setiap write tool memeriksa akun, role `USER`, kepemilikan bisnis, entitlement, kuota, allowlist, schema, risk policy, approval, idempotency, dan state terkini. Pemeriksaan diulang segera sebelum efek eksternal, termasuk pada delayed worker. Output tool dan dokumen diperlakukan sebagai data tidak tepercaya.

[Daftar bagian](README.md)

## Konsumen PM untuk reservasi AI

Usulan untuk D3, belum tersedia di runtime. Aplikasi memasang `agent_context_factory(provider)` dan `ai_usage_provider` pada state server sebelum konstruksi JobService. Validasi status akun, kepemilikan, bisnis aktif dan entitlement diulang sebelum setiap panggilan. Snapshot bukan reservasi.

- `reserve({business_id, account_id, operation_id, correlation_id, metric_code: "AI_REQUEST", quantity: 1})` harus mengembalikan operasi yang sama, UUID reservasi dan status RESERVED, DUPLICATE atau REJECTED. D3 harus memeriksa kuota dan keunikan secara atomik. Identitas operasi adalah `job:{job_id}:ai.run:{iteration}`. Redelivery iterasi sama memakai kunci sama. Percobaan model baru memakai nomor berikutnya.
- Hanya RESERVED yang cocok mengizinkan satu panggilan. DUPLICATE, penolakan, mismatch dan kegagalan koneksi menghentikan graph. Verifikasi ulang status reservasi dari D3 sebelum pemulihan. Jangan menganggap duplicate sebagai hasil sukses.
- `finish(reservation, COMMITTED | FAILED)` harus idempoten dan mengembalikan true hanya setelah pencatatan tahan lama. FAILED mencatat kegagalan model. D3 menentukan perlakuan kuota. Jika hasil pencatatan tidak pasti, hentikan retry otomatis dengan USAGE_RECONCILIATION_REQUIRED. D3 perlu menyediakan rekonsiliasi untuk reservasi tertinggal saat proses mati.
- Belum ada provider produksi, pembuktian atomisitas, atau data token aktual. Pengujian memakai adapter terisolasi.
