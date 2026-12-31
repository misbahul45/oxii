# FG-27 · Rencana pengujian

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- **Unit**: validasi menautkan produk ke sumber pengetahuan, aturan BR-KGR-001, konflik versi, dan idempotency key.
- **Integrasi**: constraint persistence, isolasi tenant, transaksi atomik, dan dependensi FG-26.
- **E2E**: jalankan [UF-KGR-001](USER-FLOWS.md) sebagai editor; pastikan relasi menyertakan bukti yang dapat dibuka terlihat setelah pembacaan ulang.
- **Keamanan**: aktor tanpa izin/tenant salah tidak mendapat data atau efek samping.
- **Performa**: tentukan baseline dan volume realistis sebelum ambang p95; angka target belum dibuktikan.

Sumber skenario: [core.feature](bdd/core.feature). Hasil runtime belum tersedia.

## Kasus terdaftar

| ID | Jenis | Story | Flow | Status |
|---|---|---|---|---|
| UT-KGR-001 | UT | US-KGR-001 | UF-KGR-001 | planned |
| IT-KGR-001 | IT | US-KGR-001 | UF-KGR-001 | planned |
| E2E-KGR-001 | E2E | US-KGR-001 | UF-KGR-001 | planned |
| K6-KGR-001 | K6 | US-KGR-001 | UF-KGR-001 | planned |
| UT-KGR-002 | UT | US-KGR-002 | UF-KGR-002 | planned |
| IT-KGR-002 | IT | US-KGR-002 | UF-KGR-002 | planned |
| E2E-KGR-002 | E2E | US-KGR-002 | UF-KGR-002 | planned |
| K6-KGR-002 | K6 | US-KGR-002 | UF-KGR-002 | planned |

Semua baris adalah rancangan uji. Bukti runtime belum tersedia. Ambang performa ditetapkan setelah baseline terukur.
