# Arsitektur Two-Role Single-Business SaaS (kanonik)

Dokumen ini adalah spesifikasi arsitektur kanonik OXII untuk model SaaS dua peran dengan satu bisnis per USER. Dokumen ini menjadi rujukan utama dan mensuperses keputusan arsitektur lama yang bertentangan, tanpa menghapus arsip keputusan historis di `docs/14-decisions`. ADR-008 berstatus ACCEPTED dalam [registri keputusan](../registry/decisions.json).

## 1. Keputusan inti

- Tepat dua peran aplikasi: `ADMIN` dan `USER` (`AccountRole`).
- Selama provisioning USER boleh belum memiliki bisnis. Setelah provisioning satu akun USER memiliki tepat satu bisnis dan satu batas data terisolasi.
- Kepemilikan bisnis diselesaikan server-side dari akun terautentikasi; input klien (`tenant_id`, `workspace_id`, `business_id`, slug, header) bukan bukti otorisasi.
- Isolasi pelanggan tetap dijaga melalui arsitektur multi-tenant internal dan RLS; `tenant_id` dapat tetap menjadi identifier internal.
- USER memiliki otoritas penuh atas modul bisnisnya; entitlement langganan mengendalikan akses komersial dan kuota, bukan peran.
- ADMIN mengelola platform dan tidak otomatis menjadi pemilik bisnis pelanggan.

## 2. Alur request standar

```text
Alur USER:
Sesi terautentikasi
  -> validasi status akun
  -> validasi role USER
  -> resolusi bisnis server-side
  -> validasi kepemilikan bisnis
  -> konteks isolasi database (app.tenant_id dalam transaksi)
  -> evaluasi entitlement bila relevan
  -> validasi kebijakan domain
  -> operasi bisnis
  -> pencatatan audit dan pemakaian

Alur ADMIN:
Sesi terautentikasi
  -> validasi status akun
  -> validasi role ADMIN
  -> otorisasi aksi platform
  -> operasi platform
  -> pencatatan audit administratif
```

Otorisasi tidak pernah didasarkan pada navigasi tersembunyi, peran dari klien, local storage, query string, header workspace, metadata akun yang tidak terverifikasi, atau instruksi yang dihasilkan AI.

## 3. Tanggung jawab komponen

- **Autentikasi**: registrasi publik selalu membuat USER, verifikasi email, login, reset password, revokasi sesi, deaktivasi akun aman. ADMIN tidak dibuat lewat signup publik.
- **Otorisasi**: dependency backend terpusat, mis. `get_current_account()`, `require_admin()`, `require_user()`, `get_current_business()`, `require_active_account()`, `require_entitlement()`, `require_usage_capacity()`, `require_valid_execution_approval()` (nama konseptual; adaptasi mengikuti pola repository).
- **Kepemilikan bisnis**: `BusinessContextService`/`BusinessOwnershipService` menegakkan satu-bisnis-per-USER, termasuk pada onboarding konkuren.
- **Langganan**: `SubscriptionService`, `EntitlementService`, `UsageMeteringService`, `BillingService` mengelola siklus TRIALING → ACTIVE → PAST_DUE/GRACE_PERIOD → CANCELED/EXPIRED, pemisahan dari domain penjualan, dan idempotensi webhook pembayaran. Backend adalah otoritatif atas konfirmasi pembayaran; layar sukses frontend tidak mengaktifkan langganan.
- **Admin platform**: `PlatformAdministrationService` mengelola pengguna, langganan, plan, pembayaran, pemakaian, tiket support, pengaturan platform, dan audit, tanpa akses otomatis ke isi data privat pelanggan dan tanpa impersonasi.
- **Audit**: `AuditService` mencatat audit bisnis dan audit administratif secara terpisah.

## 4. Batas keamanan

- Semua endpoint lama untuk switching workspace, join workspace, undangan, manajemen membership, penetapan peran bisnis, dan izin tim diretire; endpoint yang sudah usang tidak boleh tetap dapat memberikan izin lama.
- RLS tetap diaktifkan pada tabel operasional bisnis; konteks `app.tenant_id` dipasang `SET LOCAL` dalam transaksi yang sama setelah resolusi kepemilikan terverifikasi; tidak ada kebocoran konteks lewat koneksi pool; role runtime harus non-owner tanpa `BYPASSRLS`.
- ADMIN bukan bypass RLS tanpa batas; jalur platform eksplisit dan terbatas.
- Agent AI tidak dapat memberikan otorisasi kepada dirinya sendiri; setiap write tool pada Tool Gateway memeriksa ulang akun, role, kepemilikan, entitlement, kuota, allowlist, policy, approval, dan idempotensi segera sebelum efek eksternal, termasuk pada worker yang terlambat.

## 5. Konteks eksekusi AI

Setiap run agent menerima konteks server-side terverifikasi: `authenticated_user_id`, `business_id`, `account_status`, konteks langganan, entitlement efektif, konteks pemakaian, `correlation_id`, kebijakan eksekusi, dan referensi approval bila diperlukan. Isolasi berlaku untuk thread chat, checkpoint, query retrieval, embedding, dokumen knowledge, memory, knowledge graph, eksekusi tool, file impor, cache, background job, dan outcome tracking. Model tidak boleh memilih bisnis pelanggan lain melalui parameter yang dihasilkan. Alur approval multi-orang dikonversi menjadi konfirmasi langsung USER dengan reautentikasi untuk aksi berisiko; TTL approval 24 jam dan ambang risiko finansial dipertahankan; agen tidak menyetujui aksinya sendiri.

## 6. Strategi migrasi legacy

Lima tahap berurutan (detail teknis di [spesifikasi migrasi database](../06-database/TWO-ROLE-MIGRATION-SPEC.md)):

```text
A. Inventarisasi -> B. Migrasi aditif -> C. Backfill terverifikasi
  -> D. Cutover runtime -> E. Pensiun kompatibilitas
```

- Admin platform lama yang tidak ambigu dipetakan ke ADMIN; pemilik bisnis yang tidak ambigu dipetakan ke USER.
- Karyawan lama tidak dipromosikan otomatis menjadi USER; konflik multi-workspace dicatat dalam laporan migrasi dan akses tidak aman diblokir sampai terselesaikan.
- Data historis, audit, dan migrasi lama tidak dihapus; migrasi baru bersifat aditif dengan satu head Alembic tunggal.
- Cutover memindahkan autentikasi, otorisasi API, routing frontend, worker, tool AI, dan akses data ke model kepemilikan baru, lalu menginvalidasi sesi/klaim lama dengan aman.

## 7. Konsekuensi dan trade-off

- Pengalaman produk lebih sederhana: tidak ada workspace picker, undangan, atau manajemen peran, dengan biaya migrasi data legacy yang harus ditangani hati-hati.
- Keamanan bergantung pada penegakan server-side (bukan UI) dan RLS dengan role runtime terbatas.
- Satu kepemilikan bisnis per USER menyederhanakan invarians, tetapi kasus ambigu legacy memerlukan laporan migrasi dan penanganan manual.
- Pemisahan jelas antara peran, plan, agent, dan penugasan engineering menghindari penyalahgunaan istilah "role".

## 8. Dokumen terkait

- [Model produk dua peran](../01-product/TWO-ROLE-PRODUCT-MODEL.md)
- [Model domain dua peran](../02-domain/TWO-ROLE-DOMAIN-MODEL.md)
- [Spesifikasi migrasi database](../06-database/TWO-ROLE-MIGRATION-SPEC.md)
- [Konteks sistem saat ini](SYSTEM-CONTEXT.md) · [Arsitektur AI](AI-ARCHITECTURE.md) · [Human-in-the-loop](HUMAN-IN-THE-LOOP.md)

[Daftar bagian](README.md)
