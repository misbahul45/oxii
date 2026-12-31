# FG-28 · Rencana pengujian

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- **Unit**: validasi mengonfirmasi preferensi dengan bukti, aturan BR-MEM-001, konflik versi, dan idempotency key.
- **Integrasi**: constraint persistence, isolasi tenant, transaksi atomik, dan dependensi FG-26.
- **E2E**: jalankan [UF-MEM-001](USER-FLOWS.md) sebagai pemilik; pastikan memori dapat ditinjau dan dicabut terlihat setelah pembacaan ulang.
- **Keamanan**: aktor tanpa izin/tenant salah tidak mendapat data atau efek samping.
- **Performa**: tentukan baseline dan volume realistis sebelum ambang p95; angka target belum dibuktikan.

Sumber skenario: [core.feature](bdd/core.feature). Hasil runtime belum tersedia.

## Kasus terdaftar

| ID | Jenis | Story | Flow | Status |
|---|---|---|---|---|
| UT-MEM-001 | UT | US-MEM-001 | UF-MEM-001 | planned |
| IT-MEM-001 | IT | US-MEM-001 | UF-MEM-001 | planned |
| E2E-MEM-001 | E2E | US-MEM-001 | UF-MEM-001 | planned |
| K6-MEM-001 | K6 | US-MEM-001 | UF-MEM-001 | planned |
| UT-MEM-002 | UT | US-MEM-002 | UF-MEM-002 | planned |
| IT-MEM-002 | IT | US-MEM-002 | UF-MEM-002 | planned |
| E2E-MEM-002 | E2E | US-MEM-002 | UF-MEM-002 | planned |
| K6-MEM-002 | K6 | US-MEM-002 | UF-MEM-002 | planned |

Semua baris adalah rancangan uji. Bukti runtime belum tersedia. Ambang performa ditetapkan setelah baseline terukur.
