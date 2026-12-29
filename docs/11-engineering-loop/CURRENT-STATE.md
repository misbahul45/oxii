# Status saat ini

**Tahap:** `SPECIFICATION_AND_DATABASE_FOUNDATION`, menunggu tinjauan Project Manager. Implementasi aplikasi bisnis belum dibuka. Database foundation boleh berkembang lewat tugas DB yang eksplisit.

## Kemampuan yang ada

Repo sudah memiliki aplikasi web Next.js, API FastAPI, autentikasi dan workspace dasar, job serta dispatch QStash/local test, model audit, checkpoint LangGraph, PostgreSQL, Redis, dan pipeline Docker. Fondasi skema baru menambah model operasional untuk profil usaha, cabang, katalog, pelanggan, order, stok, pembayaran, procurement, serta transaksi keuangan. Tabel itu belum dipakai oleh layanan bisnis.

Dokumentasi produk, katalog fitur, alur, aturan, arsitektur, database, tes, rencana, registry dan handoff tersedia di `docs/`. Registry JSON menjadi sumber jumlah dan hubungan. Jangan salin hitungan yang sedang berubah ke dokumen naratif.

## Database

- Head Alembic lokal pada `master`: `2a91d8c60f4e`.
- Branch `feat/fg02-task-aut-001-authentication` menambah migrasi `b7f1c4d92e30` yang belum di-commit; migrasi itu membuat `auth_tokens`, `auth_email_deliveries`, `auth_idempotency_records`, `auth_sessions`, `auth_rate_limit_buckets`, dan kolom `users.email_verified_at`.
- `c617a30bf821` adalah fondasi operasional dan tetap immutable.
- `2a91d8c60f4e` mengaktifkan RLS pada 16 tabel operasional baru.
- RLS tidak aktif pada tabel autentikasi, audit, jobs, dispatch, events atau checkpoint yang sudah ada. Tabel `auth_*` baru dari migrasi `b7f1c4d92e30` juga tidak mengaktifkan RLS.
- Tes DB memeriksa migrasi, integritas metadata, isolasi role terbatas, reuse koneksi setelah rollback dan kompetisi dua koneksi untuk satu unit stok.
- Role lokal `oxii` adalah superuser/BYPASSRLS. Tes policy tidak membuktikan konfigurasi role runtime.

## FG-02 TASK-AUT-001 pada branch task

Branch `feat/fg02-task-aut-001-authentication` memuat [FG-02](../04-features/FG-02-authentication/README.md) yang belum di-commit. [Verifikasi Docker](../04-features/FG-02-authentication/TEST-PLAN.md) pada 29 Desember 2026 lulus untuk `check:ci` dan `test:coverage`. OpenAPI sinkron pada 20 path. E2E Docker lulus 23/23 termasuk dua tes keamanan akun dengan login demo dan simulasi mutasi. [Smoke k6](../08-testing/performance/FG-02.md) lulus pada API tanpa reload. Pengiriman Resend langsung dan DNS produksi belum diverifikasi.

## Status aplikasi dan penugasan

Semua kelompok fitur produk tetap belum diimplementasikan sebagai fitur bisnis pada sesi ini. API dan UI lama tetap bagian dari repo dasar. Tugas aktif berikutnya perlu memilih satu task dari `docs/registry/implementation-tasks.json`, membaca dependensi dan kriteria penerimaan, lalu membuat branch terpisah saat DoR terpenuhi.

Drift OpenAPI `GET /ready` yang tercatat pada verifikasi sebelumnya sudah diperbaiki. `bun run generate:api -- --verify`, `bun run check`, dan `bun run check:ci` lulus pada stack Docker yang dibangun ulang. E2E lulus 2/2 dengan URL default dan tanpa restart setelah production build.

## Verifikasi terbaru

**Lulus:** migrasi CLI via container menerapkan head; tes `test_foundation.py` 8/8; role terbatas menemukan 16 policy dan 16 tabel dengan RLS; Ruff pada migrasi dan tes DB bersih. Hasil EXPLAIN lokal memakai query baca dan ID sintetis. Output memilih indeks yang diharapkan, tetapi data kosong tidak membuktikan performa beban.

**Lulus pada pemeriksaan terpadu terbaru:** Docker lint, typecheck, build, 47 tes web, 5 tes API unit, 12 tes integration (termasuk 8 tes foundation), dan smoke. E2E lulus 2/2 dua kali setelah web service di-restart dengan `E2E_BASE_URL=http://localhost:3000`.

**Lulus pada pemeriksaan terbaru:** `doctor`, `infra:up`, `db:migrate`, verifikasi sinkronisasi OpenAPI, `bun run check`, dan `bun run check:ci` lulus setelah stack development dibangun ulang. Pemeriksaan format menemukan 81 berkas API dan 62 berkas web yang sudah diformat sesuai Prettier. Lint melaporkan nol error dan dua peringatan navigasi Next. Typecheck, build, unit seluruh workspace, 12 tes integration, smoke, dan E2E lulus. E2E lulus 2/2 dengan URL default dan tanpa restart setelah production build. Suite unit mencakup 47 tes web, 5 tes API, 6 tes contracts, dan 1 tes adapter client. Cakupan API lulus pada 50%.

**Tidak dijalankan:** produksi, deploy, role produksi, backup restore, benchmark representatif, dan semua fitur aplikasi bisnis.

## Git dan alat

Branch `master` bergerak ke HEAD `4395e50` selama pemeriksaan Docker. Jangan menyimpulkan siapa yang membuat perubahan tersebut. Perubahan `.gitignore` user untuk `.e2e-next` tetap dipertahankan.

Arahan penulisan dokumentasi memilih Luna `gpt-6-luna`, bukan OpenCode. Tidak ada perubahan konfigurasi provider.

## Keputusan terakhir

1. `tenants` adalah batas usaha; tidak ada tabel workspace kedua.
2. `financial_transactions` adalah satu catatan transaksi keuangan pada fondasi ini.
3. `jobs` dan checkpoint tetap pemilik state eksekusi yang ada.
4. RLS baru hanya menyentuh tabel foundation. Koneksi yang memakai tabel itu kelak harus menyetel tenant lokal di transaksi.
5. Alembic CLI menggunakan `DATABASE_DIRECT_URL` bila disediakan. Pemanggilan programmatic tetap menghormati URL atau koneksi dari caller.

## Langkah berikut

1. Project Manager meninjau foundation dan bukti verifikasi.
2. Sebelum cerita aplikasi dimulai, sepakati retensi data, role runtime non-owner, dan integrasi tenant context untuk tabel RLS.
3. Pilih task fitur mandiri dengan dependensi dan acceptance criteria yang lengkap.
