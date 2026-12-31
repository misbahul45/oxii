# FG-30 · Rencana pengujian

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- **Unit**: validasi mencatat hipotesis dari evaluasi, aturan BR-LRN-001, konflik versi, dan idempotency key.
- **Integrasi**: constraint persistence, isolasi tenant, transaksi atomik, dan dependensi FG-24.
- **E2E**: jalankan [UF-LRN-001](USER-FLOWS.md) sebagai analis; pastikan hipotesis menautkan bukti tanpa mengubah kebijakan aktif terlihat setelah pembacaan ulang.
- **Keamanan**: aktor tanpa izin/tenant salah tidak mendapat data atau efek samping.
- **Performa**: tentukan baseline dan volume realistis sebelum ambang p95; angka target belum dibuktikan.

Sumber skenario: [core.feature](bdd/core.feature). Hasil runtime belum tersedia.

## Kasus terdaftar

| ID | Jenis | Story | Flow | Status |
|---|---|---|---|---|
| UT-LRN-001 | UT | US-LRN-001 | UF-LRN-001 | planned |
| IT-LRN-001 | IT | US-LRN-001 | UF-LRN-001 | planned |
| E2E-LRN-001 | E2E | US-LRN-001 | UF-LRN-001 | planned |
| K6-LRN-001 | K6 | US-LRN-001 | UF-LRN-001 | planned |
| UT-LRN-002 | UT | US-LRN-002 | UF-LRN-002 | planned |
| IT-LRN-002 | IT | US-LRN-002 | UF-LRN-002 | planned |
| E2E-LRN-002 | E2E | US-LRN-002 | UF-LRN-002 | planned |
| K6-LRN-002 | K6 | US-LRN-002 | UF-LRN-002 | planned |

Semua baris adalah rancangan uji. Bukti runtime belum tersedia. Ambang performa ditetapkan setelah baseline terukur.
