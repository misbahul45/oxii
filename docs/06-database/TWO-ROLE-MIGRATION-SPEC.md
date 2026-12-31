# Spesifikasi arsitektur dan migrasi database dua peran (kanonik)

Dokumen ini adalah spesifikasi kanonik untuk evolusi skema PostgreSQL menuju model Two-Role Single-Business SaaS. Dokumen ini melengkapi [DATABASE-ARCHITECTURE.md](DATABASE-ARCHITECTURE.md), [MIGRATIONS.md](MIGRATIONS.md), dan [TENANCY-RLS.md](TENANCY-RLS.md) tanpa mengubah klaim historisnya. Verifikasi selalu dilakukan terhadap model SQLAlchemy, tabel aktual, dan head Alembic saat ini, bukan terhadap asumsi dokumen.

## 1. Prinsip dasar

- Adaptasi tabel yang sudah ada; jangan menduplikasi skema tanpa alasan teknis.
- Semua migrasi baru bersifat aditif, memiliki satu `down_revision` head tunggal, downgrade simetris untuk skema disposable, constraint bernama, dan satu head Alembic tunggal. Jangan mengedit revisi yang sudah diterapkan.
- PostgreSQL tetap menjadi sumber fakta tahan lama; Redis hanya cache/koordinasi.
- Migrasi destruktif tidak pernah diuji di database produksi; gunakan perbaikan maju dan cadangan teruji.

## 2. Model logis target

```text
users
- id, email, field autentikasi
- role: hanya ADMIN atau USER        (INV-ROLE-01)
- account_status, email_verified_at, created_at, updated_at

businesses (atau tabel tenant yang sudah ada sebagai batas kepemilikan)
- id, owner_user_id -> users.id (UNIK, NOT NULL)   (INV-OWN-01/02)
- business_name, business_category, business_profile
- onboarding_status, status, created_at, updated_at

plans / plan_entitlements
- kode plan, nama, harga, currency, billing_interval, trial_duration, status
- feature_code, metric_code, enabled, quota_limit, reset_policy

subscriptions
- id, business_id, plan_id, status (TRIALING/PENDING_PAYMENT/ACTIVE/
  PAST_DUE/GRACE_PERIOD/CANCELED/EXPIRED)
- current_period_start, current_period_end, field pembatalan, provider_reference
- tanpa periode aktif yang tumpang tindih untuk satu bisnis (INV-SUB-01)

subscription_history, billing_invoices, billing_payments,
billing_webhook_events (idempotency key unik; INV-SUB-02),
usage_records, usage_counters, support_tickets, support_messages,
platform_settings, audit_logs
```

Pemetaan konkret ke tabel existing (mis. `tenants` sebagai batas kepemilikan bisnis tunggal, `users`, `workspace_records`) diputuskan setelah audit skema aktual; hindari rewrite database yang tidak perlu.

## 3. Invarian yang ditegakkan database

- Hanya `ADMIN` dan `USER` sebagai nilai `role` aplikasi (check constraint + validasi aplikasi).
- `businesses.owner_user_id` unik: satu USER maksimal satu bisnis, enforced juga pada onboarding konkuren via unique constraint + transaksi.
- Satu bisnis memiliki tepat satu pemilik USER yang valid; ADMIN tidak otomatis menjadi pemilik.
- Kepemilikan langganan tidak ambigu; periode aktif tidak tumpang tindih; idempotency record ter-scope dengan benar.
- Integritas referensial dan composite tenant foreign key `(tenant_id, parent_id)` dipertahankan; tidak ada FK lintas tenant.
- Pembayaran SaaS (billing) terpisah dari domain pembayaran penjualan bisnis (`financial_transactions`).

## 4. Migrasi bertahap

```text
Tahap A — Inventarisasi
  Pemilik lama, staf, pemilik multi-bisnis, user di banyak workspace,
  bisnis tanpa pemilik, banyak pemilik untuk satu bisnis, admin platform,
  undangan tertunda, langganan existing, referensi data bisnis,
  approval historis dan referensi aktor.

Tahap B — Migrasi aditif
  Tambah field/relasi/indeks/constraint baru tanpa perubahan destruktif.

Tahap C — Backfill terverifikasi
  Admin platform lama yang tidak ambigu -> ADMIN.
  Pemilik bisnis tidak ambigu -> USER.
  Karyawan lama TIDAK dipromosikan otomatis menjadi USER.
  Tidak memilih bisnis sembarangan untuk pemilik multi-workspace;
  konflik dicatat di laporan migrasi dan akses tidak aman diblokir.

Tahap D — Cutover runtime
  Autentikasi, otorisasi API, routing frontend, worker, tool AI,
  dan akses data beralih ke model kepemilikan baru;
  sesi dan klaim lama diinvalidasi/direfresh dengan aman.

Tahap E — Pensiun kompatibilitas
  Hapus jalur runtime lama setelah semua pemanggil aktif termigrasi;
  jangan drop data legacy atau record historis tanpa verifikasi.
```

## 5. Prosedur migrasi wajib

- Preflight migrasi, laporan dry-run, validasi backfill, pemeriksaan integritas data, prosedur rollback/recovery, rehearsal migrasi lokal, dan perbandingan row-count sebelum/sesudah.
- Uji dua jalur: (1) inisialisasi database baru, (2) upgrade dari database existing yang representatif.
- Tahap C menghasilkan laporan konflik kepemilikan yang dapat diaudit.

## 6. RLS dan isolasi

- Pertahankan RLS pada seluruh tabel milik bisnis; kebijakan `tenant_isolation` memakai `app.tenant_id` yang dipasang `SET LOCAL`/`set_config(..., true)` dalam transaksi yang sama setelah resolusi kepemilikan terverifikasi.
- Konteks kosong tidak cocok dengan tenant mana pun; jangan pakai `SET` sesi pada koneksi pool; pastikan tidak ada kebocoran konteks antar koneksi.
- Uji RLS memakai identitas runtime terbatas (non-owner, `NOBYPASSRLS`); tes via pemilik database/BYPASSRLS bukan bukti.
- Gunakan `FORCE ROW LEVEL SECURITY` bila arsitektur menghendakinya. ADMIN bukan bypass RLS tanpa batas; sediakan batas query platform yang eksplisit.
- Tabel `tenants`, `users`, `audit_logs`, `jobs`, outbox, dan checkpoint tidak diberi kebijakan baru yang mengganggu autentikasi, worker, atau checkpointer.

## 7. Seed dan data demo

Seed development mencerminkan model baru: satu akun demo ADMIN, satu akun USER demo (mis. Keripik Nusantara dengan dataset sintetis yang sudah ada), dan satu akun USER independen untuk pengujian isolasi pelanggan. Tidak ada akun kasir/manajer/staf/analis, tidak ada banyak workspace untuk satu USER. Seed idempoten dan aman diulang; kredensial demo hanya lokal dan tidak mengandung secret produksi.

## 8. Dokumen terkait

- [Arsitektur dua peran](../03-architecture/TWO-ROLE-SAAS-ARCHITECTURE.md)
- [Model domain dua peran](../02-domain/TWO-ROLE-DOMAIN-MODEL.md)
- [Arsitektur database saat ini](DATABASE-ARCHITECTURE.md) · [Migrasi](MIGRATIONS.md) · [RLS](TENANCY-RLS.md) · [Seed](SEED-STRATEGY.md)

[Daftar bagian](README.md)

## Bukti lokal sebelum migrasi ADR-008

Pada revisi Alembic `e4b7c2d91f30`, PostgreSQL lokal mewajibkan `users.tenant_id` dan memakai FK ON DELETE CASCADE. `users.role` berupa varchar tanpa CHECK dua peran, status memakai `users.status`, dan `tenants.owner_user_id` belum ada. Ekstensi vector terpasang. Tujuh tabel plans, subscriptions, entitlements, usage_records, billing_invoices, billing_payments dan billing_webhook_events belum ditemukan di public.

D1 harus membuktikan melalui transaksi database bahwa ADMIN tanpa tenant dan USER sebelum provisioning dapat dibuat, nilai peran lama ditolak setelah cutover, dua onboarding bersamaan menghasilkan satu tenant, pemilik tunggal berstatus USER, penghapusan tenant tidak menghapus akun secara implisit, dan pemetaan ambigu dikarantina. D3 harus membuktikan reservasi atomik dan keunikan operasi. PM tidak menyimpulkan kepemilikan dari membership.
