# FG-31 · Rencana pengujian

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- **Unit**: validasi mengizinkan koneksi baca katalog, aturan BR-INT-001, konflik versi, dan idempotency key.
- **Integrasi**: constraint persistence, isolasi tenant, transaksi atomik, dan dependensi FG-36.
- **E2E**: jalankan [UF-INT-001](USER-FLOWS.md) sebagai pemilik; pastikan koneksi mencatat cakupan dan waktu persetujuan terlihat setelah pembacaan ulang.
- **Keamanan**: aktor tanpa izin/tenant salah tidak mendapat data atau efek samping.
- **Performa**: tentukan baseline dan volume realistis sebelum ambang p95; angka target belum dibuktikan.

Sumber skenario: [core.feature](bdd/core.feature). Hasil runtime belum tersedia.

## Kasus terdaftar

| ID | Jenis | Story | Flow | Status |
|---|---|---|---|---|
| UT-INT-001 | UT | US-INT-001 | UF-INT-001 | planned |
| IT-INT-001 | IT | US-INT-001 | UF-INT-001 | planned |
| E2E-INT-001 | E2E | US-INT-001 | UF-INT-001 | planned |
| K6-INT-001 | K6 | US-INT-001 | UF-INT-001 | planned |
| UT-INT-002 | UT | US-INT-002 | UF-INT-002 | planned |
| IT-INT-002 | IT | US-INT-002 | UF-INT-002 | planned |
| E2E-INT-002 | E2E | US-INT-002 | UF-INT-002 | planned |
| K6-INT-002 | K6 | US-INT-002 | UF-INT-002 | planned |

Semua baris adalah rancangan uji. Bukti runtime belum tersedia. Ambang performa ditetapkan setelah baseline terukur.
