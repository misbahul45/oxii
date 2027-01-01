# FG-37 · Rencana pengujian

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- **Unit**: validasi memeriksa konsumsi kuota bulanan, aturan BR-BIL-001, konflik versi, dan idempotency key.
- **Integrasi**: constraint persistence, isolasi tenant, transaksi atomik, dan dependensi FG-04.
- **E2E**: jalankan [UF-BIL-001](USER-FLOWS.md) sebagai pemilik; pastikan sisa kuota memakai hak paket periode aktif terlihat setelah pembacaan ulang.
- **Keamanan**: aktor tanpa izin/tenant salah tidak mendapat data atau efek samping.
- **Performa**: tentukan baseline dan volume realistis sebelum ambang p95; angka target belum dibuktikan.

Sumber skenario: [core.feature](bdd/core.feature). Hasil runtime belum tersedia.

## Kasus terdaftar

| ID | Jenis | Story | Flow | Status |
|---|---|---|---|---|
| UT-BIL-001 | UT | US-BIL-001 | UF-BIL-001 | planned |
| IT-BIL-001 | IT | US-BIL-001 | UF-BIL-001 | planned |
| E2E-BIL-001 | E2E | US-BIL-001 | UF-BIL-001 | planned |
| K6-BIL-001 | K6 | US-BIL-001 | UF-BIL-001 | planned |
| UT-BIL-002 | UT | US-BIL-002 | UF-BIL-002 | planned |
| IT-BIL-002 | IT | US-BIL-002 | UF-BIL-002 | planned |
| E2E-BIL-002 | E2E | US-BIL-002 | UF-BIL-002 | planned |
| K6-BIL-002 | K6 | US-BIL-002 | UF-BIL-002 | planned |

Bukti runtime tersedia untuk Plans. Skenario lainnya masih berupa rancangan. Ambang performa menunggu pengukuran awal.

- UT-PLN-001, IT-PLN-001, E2E-PLN-001 · Versi harga lama tetap dapat diaudit dan paket tidak mengubah peran

### TASK-PLN-001

Pengujian Docker pada gabungan lokal branch IDN-001, SES-001 dan PLN-001 dari `c82b469`. Hak ADMIN berasal dari akun internal tanpa bisnis. Registrasi publik menghasilkan USER. Bukti ini belum menjadi penerimaan PM.

- `apps/api/tests/unit/test_billing_plans.py` dan `apps/api/tests/integration/test_billing_plans.py` lulus 21 kasus. Dua ADMIN menulis versi yang sama dan mendapat `200` serta `409`. Pengujian juga mencakup pengulangan tepat saat jadwal berlaku, penolakan perubahan dan penghapusan riwayat, downgrade dan upgrade di skema sementara, serta pencabutan sesi saat menunggu kunci.
- `apps/web/src/features/billing/plans.test.tsx` lulus 7 kasus. Uji pengulangan memeriksa kunci dan isi yang dikirim kembali.
- Setelah migrasi `b7c31a9d524e`, jalankan `uv run --locked python -m oxii.modules.billing.seed` dari `apps/api` hanya pada database development/test lokal. Gunakan `provision_local_account` dari `oxii.modules.auth.provisioning` untuk ADMIN di database yang sama. Empat harga dan kuota merupakan data uji.
- Jalankan `bun run test:e2e e2e/plans.spec.ts` dari `apps/web` pada stack lokal terisolasi dengan `E2E_BASE_URL=http://localhost:3000`, `OXII_ADMIN_EMAIL`, `OXII_ADMIN_PASSWORD`, `OXII_USER_EMAIL` dan `OXII_USER_PASSWORD` sementara. Keempat skenario Chromium lulus. Pengunjung harus login, formulir tanpa JavaScript tidak mengirim sandi di URL, USER ditolak, ADMIN dapat mengubah harga Professional dan hak AI. Riwayat dan hak diperiksa setelah muat ulang, termasuk tema gelap pada lebar 375 piksel. Jangan jalankan pada data pelanggan.
- `bun run check` dan `bun run smoke` lulus. Smoke memakai USER sintetis dari provisioning lokal. Integrasi penuh menghasilkan 158 lulus, 12 gagal di `test_workspace_lifecycle.py` dan satu gagal di `test_team_lifecycle.py` pada sesi multi-tenant. `check:ci` berhenti pada format berkas di luar perubahan Plans.
- Untuk pemulihan, hentikan akses tulis dan kembalikan versi aplikasi lebih dulu. Downgrade ke `f6a8d3e21b40` menghapus tabel riwayat. Lakukan hanya setelah pencadangan dan persetujuan eksplisit.

### TASK-SUB-001

Basis pengujian `a466884` dengan PostgreSQL dan Redis sementara di Docker. [Bukti FG-04](DEPENDENCIES.md#dep-bil-001) mencakup dua akun dan pengulangan setelah pencabutan sesi. Jalankan `bun run check`, `bun run test:integration`, `bun run smoke` dan `apps/api/.venv/bin/python docs/registry/validate.py`.

Alembic `c4f9a2d81e73` menyediakan periode dengan eksklusi GiST. `d59a7314c8ef` menambahkan pembatalan dan riwayat. `test_subscription_migration_double_upgrade_and_round_trip` mengulang upgrade dan memeriksa downgrade dalam skema sementara. `test_foundation.py` memeriksa 18 kebijakan RLS, penolakan tulis lintas bisnis dan pembacaan kosong tanpa konteks.

Pengujian [kontrak SUB](CONTRACTS.md#api-sub-001) dan [skenario BDD](bdd/subscriptions.feature):

- UT-SUB-001 memeriksa transisi, batas waktu, konfirmasi pembatalan, kuota dan penggunaan ulang kunci setelah gangguan jaringan.
- IT-SUB-001 memeriksa dua penulis, isolasi riwayat, pengulangan, perubahan terjadwal, hak sampai akhir periode berbayar, pembayaran terlambat dan penolakan periode bertumpuk di PostgreSQL.
- E2E-SUB-001 di `apps/web/e2e/subscriptions.spec.ts` memerlukan dua USER lokal baru dengan bisnis terverifikasi. Gunakan `OXII_SUB_EMAIL` dan `OXII_SUB_PASSWORD` untuk perubahan paket serta `OXII_CANCEL_EMAIL` dan `OXII_CANCEL_PASSWORD` untuk pembatalan. Jalankan Playwright terhadap localhost. Periksa Trial, pembatalan tanpa kehilangan kuota, konfirmasi Starter, status menunggu pembayaran, riwayat dan kuota setelah muat ulang pada layar 375 piksel. Jangan memakai akun pelanggan.
- Pembayaran nyata, pemulihan melalui penyedia dan pengiriman callback ganda memerlukan sandbox PAY.

### Rencana uji berikutnya

- UT-PAY-001, IT-PAY-001, E2E-PAY-001 · Callback sah ganda atau terlambat tidak menggandakan pembayaran

- UT-MTR-001, IT-MTR-001, E2E-MTR-001 · Permintaan serentak tidak melampaui batas dan retry dihitung sekali
