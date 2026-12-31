# FG-07 · Rencana pengujian

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- **Unit**: validasi menentukan target margin dan tenggat, aturan BR-STR-001, konflik versi, dan idempotency key.
- **Integrasi**: constraint persistence, isolasi tenant, transaksi atomik, dan dependensi FG-18.
- **E2E**: jalankan [UF-STR-001](USER-FLOWS.md) sebagai pemilik; pastikan rencana mencatat selisih dari margin awal terlihat setelah pembacaan ulang.
- **Keamanan**: aktor tanpa izin/tenant salah tidak mendapat data atau efek samping.
- **Performa**: tentukan baseline dan volume realistis sebelum ambang p95; angka target belum dibuktikan.

Sumber skenario: [core.feature](bdd/core.feature). Hasil runtime belum tersedia.

## Kasus terdaftar

| ID | Jenis | Story | Flow | Status |
|---|---|---|---|---|
| UT-STR-001 | UT | US-STR-001 | UF-STR-001 | planned |
| IT-STR-001 | IT | US-STR-001 | UF-STR-001 | planned |
| E2E-STR-001 | E2E | US-STR-001 | UF-STR-001 | planned |
| K6-STR-001 | K6 | US-STR-001 | UF-STR-001 | planned |
| UT-STR-002 | UT | US-STR-002 | UF-STR-002 | planned |
| IT-STR-002 | IT | US-STR-002 | UF-STR-002 | planned |
| E2E-STR-002 | E2E | US-STR-002 | UF-STR-002 | planned |
| K6-STR-002 | K6 | US-STR-002 | UF-STR-002 | planned |

Semua baris adalah rancangan uji. Bukti runtime belum tersedia. Ambang performa ditetapkan setelah baseline terukur.
