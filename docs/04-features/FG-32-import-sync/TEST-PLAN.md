# FG-32 · Rencana pengujian

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- **Unit**: validasi memeriksa baris impor SKU, aturan BR-SYN-001, konflik versi, dan idempotency key.
- **Integrasi**: constraint persistence, isolasi tenant, transaksi atomik, dan dependensi FG-13.
- **E2E**: jalankan [UF-SYN-001](USER-FLOWS.md) sebagai operator; pastikan pratinjau memisahkan konflik sebelum penerapan terlihat setelah pembacaan ulang.
- **Keamanan**: aktor tanpa izin/tenant salah tidak mendapat data atau efek samping.
- **Performa**: tentukan baseline dan volume realistis sebelum ambang p95; angka target belum dibuktikan.

Sumber skenario: [core.feature](bdd/core.feature). Hasil runtime belum tersedia.

## Kasus terdaftar

| ID | Jenis | Story | Flow | Status |
|---|---|---|---|---|
| UT-SYN-001 | UT | US-SYN-001 | UF-SYN-001 | planned |
| IT-SYN-001 | IT | US-SYN-001 | UF-SYN-001 | planned |
| E2E-SYN-001 | E2E | US-SYN-001 | UF-SYN-001 | planned |
| K6-SYN-001 | K6 | US-SYN-001 | UF-SYN-001 | planned |
| UT-SYN-002 | UT | US-SYN-002 | UF-SYN-002 | planned |
| IT-SYN-002 | IT | US-SYN-002 | UF-SYN-002 | planned |
| E2E-SYN-002 | E2E | US-SYN-002 | UF-SYN-002 | planned |
| K6-SYN-002 | K6 | US-SYN-002 | UF-SYN-002 | planned |

Semua baris adalah rancangan uji. Bukti runtime belum tersedia. Ambang performa ditetapkan setelah baseline terukur.
