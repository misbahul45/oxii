# FG-13 · Rencana pengujian

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- **Unit**: validasi mendaftarkan SKU dan nama produk, aturan BR-PRD-001, konflik versi, dan idempotency key.
- **Integrasi**: constraint persistence, isolasi tenant, transaksi atomik, dan dependensi FG-04.
- **E2E**: jalankan [UF-PRD-001](USER-FLOWS.md) sebagai pengelola katalog; pastikan produk muncul tepat sekali saat dicari lewat SKU terlihat setelah pembacaan ulang.
- **Keamanan**: aktor tanpa izin/tenant salah tidak mendapat data atau efek samping.
- **Performa**: tentukan baseline dan volume realistis sebelum ambang p95; angka target belum dibuktikan.

Sumber skenario: [core.feature](bdd/core.feature). Hasil runtime belum tersedia.

## Kasus terdaftar

| ID | Jenis | Story | Flow | Status |
|---|---|---|---|---|
| UT-PRD-001 | UT | US-PRD-001 | UF-PRD-001 | planned |
| IT-PRD-001 | IT | US-PRD-001 | UF-PRD-001 | planned |
| E2E-PRD-001 | E2E | US-PRD-001 | UF-PRD-001 | planned |
| K6-PRD-001 | K6 | US-PRD-001 | UF-PRD-001 | planned |
| UT-PRD-002 | UT | US-PRD-002 | UF-PRD-002 | planned |
| IT-PRD-002 | IT | US-PRD-002 | UF-PRD-002 | planned |
| E2E-PRD-002 | E2E | US-PRD-002 | UF-PRD-002 | planned |
| K6-PRD-002 | K6 | US-PRD-002 | UF-PRD-002 | planned |

Semua baris adalah rancangan uji. Bukti runtime belum tersedia. Ambang performa ditetapkan setelah baseline terukur.
