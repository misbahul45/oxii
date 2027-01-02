# FG-02 · Rencana pengujian

Pendaftaran publik selalu USER. ADMIN diprovisikan secara internal.

- **Unit**: validasi mendaftarkan email dan sandi, aturan BR-AUT-001, konflik versi, dan idempotency key.
- **Integrasi**: constraint persistence, isolasi tenant, transaksi atomik, dan dependensi tidak ada prasyarat fitur bisnis.
- **E2E**: jalankan alur terdaftar sebagai pemilik; pastikan hasil terlihat setelah pembacaan ulang.
- **Keamanan**: aktor tanpa izin/tenant salah tidak mendapat data atau efek samping.
- **Performa**: tentukan baseline dan volume realistis sebelum ambang p95; angka target belum dibuktikan.

Sumber skenario: [core.feature](bdd/core.feature).

## Kasus terdaftar

| ID | Jenis | Story | Flow | Status |
|---|---|---|---|---|
| UT-AUT-001 | UT | US-AUT-001 | UF-AUT-001 | implemented on task branch |
| IT-AUT-001 | IT | US-AUT-001 | UF-AUT-001 | implemented on task branch |
| E2E-AUT-001 | E2E | US-AUT-001 | UF-AUT-001 | passed on task branch |
| K6-AUT-001 | K6 | US-AUT-001 | UF-AUT-001 | smoke only, weak password rejection |
| UT-AUT-002 | UT | US-AUT-002 | UF-AUT-002 | implemented on task branch |
| IT-AUT-002 | IT | US-AUT-002 | UF-AUT-002 | implemented on task branch |
| E2E-AUT-002 | E2E | US-AUT-002 | UF-AUT-002 | passed on task branch |
| K6-AUT-002 | K6 | US-AUT-002 | UF-AUT-002 | planned |
| UT-AUT-003 | UT | US-AUT-003 | UF-AUT-003 | implemented on task branch |
| IT-AUT-003 | IT | US-AUT-003 | UF-AUT-003 | implemented on task branch |
| E2E-AUT-003 | E2E | US-AUT-003 | UF-AUT-003 | passed on task branch |
| K6-AUT-003 | K6 | US-AUT-003 | UF-AUT-003 | planned |
| UT-AUT-004 | UT | US-AUT-004 | UF-AUT-004 | implemented on task branch |
| IT-AUT-004 | IT | US-AUT-004 | UF-AUT-004 | implemented on task branch |
| E2E-AUT-004 | E2E | US-AUT-004 | UF-AUT-004 | passed with simulated BFF |
| K6-AUT-004 | K6 | US-AUT-004 | UF-AUT-004 | planned |
| UT-AUT-005 | UT | US-AUT-005 | UF-AUT-005 | implemented on task branch |
| IT-AUT-005 | IT | US-AUT-005 | UF-AUT-005 | implemented on task branch |
| E2E-AUT-005 | E2E | US-AUT-005 | UF-AUT-005 | passed with simulated BFF |
| K6-AUT-005 | K6 | US-AUT-005 | UF-AUT-005 | planned |
| UT-AUT-006 | UT | US-AUT-006 | UF-AUT-006 | implemented on task branch |
| IT-AUT-006 | IT | US-AUT-006 | UF-AUT-006 | implemented on task branch |
| E2E-AUT-006 | E2E | US-AUT-006 | UF-AUT-006 | passed on task branch |
| K6-AUT-006 | K6 | US-AUT-006 | UF-AUT-006 | smoke only, valid login |

Kosakata status di tabel ini berbeda dari kosakata registry. Registry [test-cases](../../registry/test-cases.json) tetap `planned` sampai commit dan review, karena implementasi masih berada di working tree.

## Pemetaan berkas dan bukti

- Unit API: `apps/api/tests/unit/test_auth_contract.py` (13 tes kontrak dan idempotensi), `apps/api/tests/unit/test_auth_session_listing.py` (5 tes daftar sesi), dan `apps/api/tests/unit/test_auth_mail.py` (transport email).
- Integrasi API: `apps/api/tests/integration/test_auth_lifecycle.py`, `apps/api/tests/integration/test_auth_delivery_regressions.py`, dan `apps/api/tests/integration/test_auth_session_listing.py`.
- Seluruh 23 tes browser lulus di Docker. Sepuluh [tes autentikasi](../../../apps/web/e2e/authentication.spec.ts) mencakup registrasi, verifikasi, permintaan reset, dan konfirmasi sandi baru dengan respons BFF simulasi.
- Dua [tes keamanan akun](../../../apps/web/e2e/account-security.spec.ts) memakai login demo nyata. Simulasi daftar sesi, pencabutan, dan penonaktifan membuktikan pembaruan daftar, konfirmasi tindakan, serta penanganan konflik pemilik tunggal. Tes integrasi API memeriksa efek pada data.
- Sebanyak 17 tes unit Resend memakai simulasi HTTP. Sebanyak 15 tes integrasi memeriksa pengiriman, konkurensi, dan urutan respons. API menyelesaikan respons 202 sebelum memanggil transport. Respons itu hanya menandakan penerimaan permintaan.
- [Hasil k6 lokal](../../08-testing/performance/FG-02.md) mencakup login dan penolakan registrasi bersandi lemah. Profil smoke tanpa reload lulus 96 dari 96 pemeriksaan dengan satu pengguna virtual. Profil standard dan beban alur lainnya belum diuji.

## Tampilan auth pada 2 Januari 2027

Di Docker, 23 uji Playwright dalam `authentication.spec.ts`, `landing.spec.ts`, dan `typography.spec.ts` lulus. Uji responsif memeriksa posisi formulir dan akses ke tautan bawah pada lebar 320, 768, dan 1440 piksel. Tanpa JavaScript, tombol daftar tetap nonaktif dan formulir menggunakan POST.

Pada `bun run smoke`, login berhasil. Job berikutnya gagal dengan kode `BUSINESS_CONTEXT_DENIED`, sehingga pengujian berhenti sebelum memeriksa peristiwa job.

## Catatan untuk Project Manager

Pada 29 Desember 2026, `bun run check`, `bun run smoke`, dan verifikasi OpenAPI untuk 20 path lulus di Docker. Suite API lulus 94 tes, termasuk 49 tes integrasi. PostgreSQL lokal memakai revisi Alembic `b7f1c4d92e30`.

Setelah Prettier memformat 12 komponen landing dan `globals.css`, `bun run check:ci` lulus di Docker dengan kode keluar 0. Unit web lulus 134/134, unit API 45/45, integrasi API 49/49, dan E2E 23/23. `bun run test:coverage` lulus dengan cakupan unit API 54%. Lint melaporkan dua peringatan navigasi Next.js dan nol galat. Tes landing mengikuti desain saat ini. Animasi logo bersama yang sudah dihapus tidak dipulihkan atau diuji.

Keenam alur berada pada branch TASK-AUT-001 yang belum di-commit. Pemilik perlu meninjau pembagian perubahan per cerita. Sesi lama tanpa identitas sesi server memerlukan login ulang.

Sebelum rilis, verifikasi domain pengirim dan kunci produksi sesuai [panduan Resend](RESEND.md). Jadwalkan callback QStash bertanda tangan ke `POST /internal/auth/deliveries/retry` untuk memulihkan pengiriman tertunda. Pengiriman nyata dan penjadwalan produksi belum diuji.

- UT-IDN-001, IT-IDN-001, E2E-IDN-001 · ADMIN hanya melalui provisioning internal, anggota lama tanpa kepemilikan dikarantina

- UT-SES-001, IT-SES-001, E2E-SES-001 · Token lama ditolak dan seed berulang tidak membuat bisnis tambahan
