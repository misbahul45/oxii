# FG-36 · Rencana pengujian

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- **Unit**: validasi mencabut izin pemrosesan opsional, aturan BR-SEC-001, konflik versi, dan idempotency key.
- **Integrasi**: constraint persistence, isolasi tenant, transaksi atomik, dan dependensi FG-04.
- **E2E**: jalankan [UF-SEC-001](USER-FLOWS.md) sebagai pemilik; pastikan riwayat mencatat pencabutan dan tujuan pemrosesan terlihat setelah pembacaan ulang.
- **Keamanan**: aktor tanpa izin/tenant salah tidak mendapat data atau efek samping.
- **Performa**: tentukan baseline dan volume realistis sebelum ambang p95; angka target belum dibuktikan.

Sumber skenario: [core.feature](bdd/core.feature). Hasil runtime belum tersedia.

## Kasus terdaftar

| ID | Jenis | Story | Flow | Status |
|---|---|---|---|---|
| UT-SEC-001 | UT | US-SEC-001 | UF-SEC-001 | planned |
| IT-SEC-001 | IT | US-SEC-001 | UF-SEC-001 | planned |
| E2E-SEC-001 | E2E | US-SEC-001 | UF-SEC-001 | planned |
| K6-SEC-001 | K6 | US-SEC-001 | UF-SEC-001 | planned |
| UT-SEC-002 | UT | US-SEC-002 | UF-SEC-002 | planned |
| IT-SEC-002 | IT | US-SEC-002 | UF-SEC-002 | planned |
| E2E-SEC-002 | E2E | US-SEC-002 | UF-SEC-002 | planned |
| K6-SEC-002 | K6 | US-SEC-002 | UF-SEC-002 | planned |

Semua baris adalah rancangan uji. Bukti runtime belum tersedia. Ambang performa ditetapkan setelah baseline terukur.
