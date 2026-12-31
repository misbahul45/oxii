# FG-05 · Rencana pengujian

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- **Unit**: validasi memilih periode ringkasan penjualan, aturan BR-CMD-001, konflik versi, dan idempotency key.
- **Integrasi**: constraint persistence, isolasi tenant, transaksi atomik, dan dependensi FG-17.
- **E2E**: jalankan [UF-CMD-001](USER-FLOWS.md) sebagai pemilik; pastikan kartu omzet menyertakan periode dan sumber terlihat setelah pembacaan ulang.
- **Keamanan**: aktor tanpa izin/tenant salah tidak mendapat data atau efek samping.
- **Performa**: tentukan baseline dan volume realistis sebelum ambang p95; angka target belum dibuktikan.

Sumber skenario: [core.feature](bdd/core.feature). Hasil runtime belum tersedia.

## Kasus terdaftar

| ID | Jenis | Story | Flow | Status |
|---|---|---|---|---|
| UT-CMD-001 | UT | US-CMD-001 | UF-CMD-001 | planned |
| IT-CMD-001 | IT | US-CMD-001 | UF-CMD-001 | planned |
| E2E-CMD-001 | E2E | US-CMD-001 | UF-CMD-001 | planned |
| K6-CMD-001 | K6 | US-CMD-001 | UF-CMD-001 | planned |
| UT-CMD-002 | UT | US-CMD-002 | UF-CMD-002 | planned |
| IT-CMD-002 | IT | US-CMD-002 | UF-CMD-002 | planned |
| E2E-CMD-002 | E2E | US-CMD-002 | UF-CMD-002 | planned |
| K6-CMD-002 | K6 | US-CMD-002 | UF-CMD-002 | planned |

Semua baris adalah rancangan uji. Bukti runtime belum tersedia. Ambang performa ditetapkan setelah baseline terukur.
