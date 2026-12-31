# FG-15 · Rencana pengujian

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- **Unit**: validasi mencatat pesanan pembelian ke pemasok, aturan BR-PUR-001, konflik versi, dan idempotency key.
- **Integrasi**: constraint persistence, isolasi tenant, transaksi atomik, dan dependensi FG-13.
- **E2E**: jalankan [UF-PUR-001](USER-FLOWS.md) sebagai pembeli; pastikan total mengikuti kuantitas dikali harga tanpa menambah stok terlihat setelah pembacaan ulang.
- **Keamanan**: aktor tanpa izin/tenant salah tidak mendapat data atau efek samping.
- **Performa**: tentukan baseline dan volume realistis sebelum ambang p95; angka target belum dibuktikan.

Sumber skenario: [core.feature](bdd/core.feature). Hasil runtime belum tersedia.

## Kasus terdaftar

| ID | Jenis | Story | Flow | Status |
|---|---|---|---|---|
| UT-PUR-001 | UT | US-PUR-001 | UF-PUR-001 | planned |
| IT-PUR-001 | IT | US-PUR-001 | UF-PUR-001 | planned |
| E2E-PUR-001 | E2E | US-PUR-001 | UF-PUR-001 | planned |
| K6-PUR-001 | K6 | US-PUR-001 | UF-PUR-001 | planned |
| UT-PUR-002 | UT | US-PUR-002 | UF-PUR-002 | planned |
| IT-PUR-002 | IT | US-PUR-002 | UF-PUR-002 | planned |
| E2E-PUR-002 | E2E | US-PUR-002 | UF-PUR-002 | planned |
| K6-PUR-002 | K6 | US-PUR-002 | UF-PUR-002 | planned |

Semua baris adalah rancangan uji. Bukti runtime belum tersedia. Ambang performa ditetapkan setelah baseline terukur.
