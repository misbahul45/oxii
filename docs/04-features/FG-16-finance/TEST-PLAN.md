# FG-16 · Rencana pengujian

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- **Unit**: validasi membukukan pengeluaran Rp25000, aturan BR-FIN-001, konflik versi, dan idempotency key.
- **Integrasi**: constraint persistence, isolasi tenant, transaksi atomik, dan dependensi FG-04.
- **E2E**: jalankan [UF-FIN-001](USER-FLOWS.md) sebagai bendahara; pastikan saldo akun berkurang tepat Rp25000 terlihat setelah pembacaan ulang.
- **Keamanan**: aktor tanpa izin/tenant salah tidak mendapat data atau efek samping.
- **Performa**: tentukan baseline dan volume realistis sebelum ambang p95; angka target belum dibuktikan.

Sumber skenario: [core.feature](bdd/core.feature). Hasil runtime belum tersedia.

## Kasus terdaftar

| ID | Jenis | Story | Flow | Status |
|---|---|---|---|---|
| UT-FIN-001 | UT | US-FIN-001 | UF-FIN-001 | planned |
| IT-FIN-001 | IT | US-FIN-001 | UF-FIN-001 | planned |
| E2E-FIN-001 | E2E | US-FIN-001 | UF-FIN-001 | planned |
| K6-FIN-001 | K6 | US-FIN-001 | UF-FIN-001 | planned |
| UT-FIN-002 | UT | US-FIN-002 | UF-FIN-002 | planned |
| IT-FIN-002 | IT | US-FIN-002 | UF-FIN-002 | planned |
| E2E-FIN-002 | E2E | US-FIN-002 | UF-FIN-002 | planned |
| K6-FIN-002 | K6 | US-FIN-002 | UF-FIN-002 | planned |

Semua baris adalah rancangan uji. Bukti runtime belum tersedia. Ambang performa ditetapkan setelah baseline terukur.
