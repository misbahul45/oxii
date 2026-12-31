# FG-03 · Rencana pengujian

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- **Unit**: validasi mengonfirmasi jenis usaha dan target omzet, aturan BR-ONB-001, konflik versi, dan idempotency key.
- **Integrasi**: constraint persistence, isolasi tenant, transaksi atomik, dan dependensi FG-04.
- **E2E**: jalankan [UF-ONB-001](USER-FLOWS.md) sebagai pemilik; pastikan profil menyimpan jawaban yang dikonfirmasi terlihat setelah pembacaan ulang.
- **Keamanan**: aktor tanpa izin/tenant salah tidak mendapat data atau efek samping.
- **Performa**: tentukan baseline dan volume realistis sebelum ambang p95; angka target belum dibuktikan.

Sumber skenario: [core.feature](bdd/core.feature). Hasil runtime belum tersedia.

## Kasus terdaftar

| ID | Jenis | Story | Flow | Status |
|---|---|---|---|---|
| UT-ONB-001 | UT | US-ONB-001 | UF-ONB-001 | planned |
| IT-ONB-001 | IT | US-ONB-001 | UF-ONB-001 | planned |
| E2E-ONB-001 | E2E | US-ONB-001 | UF-ONB-001 | planned |
| K6-ONB-001 | K6 | US-ONB-001 | UF-ONB-001 | planned |
| UT-ONB-002 | UT | US-ONB-002 | UF-ONB-002 | planned |
| IT-ONB-002 | IT | US-ONB-002 | UF-ONB-002 | planned |
| E2E-ONB-002 | E2E | US-ONB-002 | UF-ONB-002 | planned |
| K6-ONB-002 | K6 | US-ONB-002 | UF-ONB-002 | planned |

Semua baris adalah rancangan uji. Bukti runtime belum tersedia. Ambang performa ditetapkan setelah baseline terukur.
