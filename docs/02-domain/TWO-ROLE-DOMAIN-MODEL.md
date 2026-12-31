# Model domain dua peran (kanonik)

Dokumen ini menjabarkan model domain kanonik untuk arsitektur Two-Role Single-Business SaaS. Dokumen ini melengkapi dan mensuperses bagian model lama yang bertentangan pada [BOUNDED-CONTEXTS.md](BOUNDED-CONTEXTS.md), [BUSINESS-INVARIANTS.md](BUSINESS-INVARIANTS.md), dan [ENTITY-REGISTRY.md](ENTITY-REGISTRY.md) tanpa menghapus catatan historis.

## 1. Entitas inti

| Entitas | Fakta yang dimiliki | Catatan |
|---|---|---|
| User (akun) | `id`, `email`, kredensial/autentikasi, `role` (`ADMIN` atau `USER`), `account_status`, `email_verified_at`, timestamp | Satu-satunya pemilik peran aplikasi. |
| Business | `id`, `owner_user_id`, `business_name`, kategori, profil, `onboarding_status`, `status`, timestamp | Batas kepemilikan tunggal per USER; setara dengan tenant yang sudah ada secara internal. |
| Plan | `id`, `code`, `name`, harga, `currency`, `billing_interval`, `trial_duration`, status aktif/arsip | Produk komersial; bukan peran. |
| PlanEntitlement | `plan_id`, `feature_code`, `metric_code`, `enabled`, `quota_limit`, `reset_policy` | Hak komersial per plan. |
| Subscription | `business_id`, `plan_id`, `status`, `current_period_start/end`, pembatalan, `provider_reference` | Satu langganan aktif per bisnis. |
| SubscriptionHistory / Invoice / Payment / WebhookEvent | Jejak siklus billing SaaS | Terpisah dari transaksi penjualan bisnis. |
| UsageRecord / UsageCounter | Pemakaian AI, storage, impor, integrasi, otomasi | Update atomik; dedup retry. |
| SupportTicket / SupportMessage | Dukungan USER ke ADMIN | Bukan akses data privat. |
| PlatformSetting / AuditLog | Konfigurasi platform dan jejak audit | Audit admin terpisah dari audit bisnis. |

## 2. Bounded context yang terdampak

- **Identity and Access**: `User.role` dibatasi hanya `ADMIN`/`USER`; command seperti `Register` selalu menghasilkan `USER`; `ADMIN` tidak dibuat lewat signup publik.
- **Organization and Workspace** diperlakukan sebagai konteks kepemilikan bisnis tunggal: `Business.owner_user_id` unik mengarah ke satu `User` dengan `role = USER`. Command `CreateTenant`, `InviteMember`, `AcceptInvitation`, `RevokeMembership`, dan pemilihan workspace menjadi non-aktif di produk; data historis tetap dijaga untuk migrasi.
- **Business Profile** menjadi "Profil Bisnis / Bisnis Saya"; konteks bisnis selalu diselesaikan server-side dari akun, bukan dari pilihan klien.
- **Billing**: diperluas menjadi domain langganan SaaS lengkap (plan, entitlement, usage, invoice, payment, webhook) dan dipisahkan dari `Finance` yang mencatat transaksi penjualan bisnis.
- **Platform Operations** dan konteks admin baru menampung manajemen ADMIN atas pengguna, langganan, support, dan audit platform.
- **Approval**: alur multi-orang diganti konfirmasi langsung oleh USER dengan reautentikasi untuk aksi berisiko; agent tidak pernah menyetujui aksinya sendiri.

## 3. Invarian baru (melengkapi INV-001..INV-030)

| ID konseptual | Invarian | Penegakan |
|---|---|---|
| INV-ROLE-01 | Hanya `ADMIN` dan `USER` yang valid sebagai peran aplikasi. | Constraint database + validasi aplikasi. |
| INV-OWN-01 | Satu USER memiliki paling banyak satu bisnis. | Unique constraint pada `businesses.owner_user_id`. |
| INV-OWN-02 | Satu bisnis yang sudah diprovisioning memiliki tepat satu pemilik USER yang valid. | FK + not-null; ADMIN tidak otomatis menjadi pemilik. |
| INV-SUB-01 | Satu bisnis tidak memiliki dua periode langganan aktif yang tumpang tindih. | Constraint eksklusif/partial unique + transaksi. |
| INV-SUB-02 | Notifikasi pembayaran duplikat/terlambat tidak menggandakan efek. | Idempotency key pada webhook event. |
| INV-ISO-01 | Konteks tenant/RLS ditegakkan dari kepemilikan terverifikasi, bukan dari input klien. | RLS + `app.tenant_id` dalam transaksi yang sama. |
| INV-ADM-01 | ADMIN tidak otomatis memiliki bisnis pelanggan dan tidak menjadi bypass RLS tanpa batas. | Tidak ada grant implisit; jalur platform eksplisit. |

Invarian lama INV-001 (isolasi tenant), INV-003, INV-011..INV-019, dan INV-027 tetap berlaku dan menjadi dasar isolasi data pelanggan pada model bisnis tunggal.

## 4. Ubiquitous language yang diperbarui

- "Peran akun" hanya berarti `ADMIN` atau `USER`.
- "Bisnis" (bukan "workspace aktif") adalah batas kepemilikan data satu USER.
- "Tenant" tetap berarti mekanisme isolasi internal; "Profil Bisnis" adalah istilah antarmuka.
- "Owner" tetap berarti pemilik data (mis. `owner_user_id`), bukan peran aplikasi bernama Owner.

## 5. Dokumen terkait

- [Model produk dua peran](../01-product/TWO-ROLE-PRODUCT-MODEL.md)
- [Arsitektur dua peran](../03-architecture/TWO-ROLE-SAAS-ARCHITECTURE.md)
- [Spesifikasi migrasi database](../06-database/TWO-ROLE-MIGRATION-SPEC.md)
- [Invarian yang sudah ada](BUSINESS-INVARIANTS.md) · [Bounded contexts](BOUNDED-CONTEXTS.md)

[Daftar bagian](README.md)
