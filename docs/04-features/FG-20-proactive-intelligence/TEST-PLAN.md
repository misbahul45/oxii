# FG-20 · Rencana pengujian

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- **Unit**: validasi meninjau sinyal penurunan omzet, aturan BR-SIG-001, konflik versi, dan idempotency key.
- **Integrasi**: constraint persistence, isolasi tenant, transaksi atomik, dan dependensi FG-17.
- **E2E**: jalankan [UF-SIG-001](USER-FLOWS.md) sebagai pemilik; pastikan peringatan menunjukkan nilai awal dan selisih terlihat setelah pembacaan ulang.
- **Keamanan**: aktor tanpa izin/tenant salah tidak mendapat data atau efek samping.
- **Performa**: tentukan baseline dan volume realistis sebelum ambang p95; angka target belum dibuktikan.

Sumber skenario: [core.feature](bdd/core.feature). Hasil runtime belum tersedia.

## Kasus terdaftar

| ID | Jenis | Story | Flow | Status |
|---|---|---|---|---|
| UT-SIG-001 | UT | US-SIG-001 | UF-SIG-001 | planned |
| IT-SIG-001 | IT | US-SIG-001 | UF-SIG-001 | planned |
| E2E-SIG-001 | E2E | US-SIG-001 | UF-SIG-001 | planned |
| K6-SIG-001 | K6 | US-SIG-001 | UF-SIG-001 | planned |
| UT-SIG-002 | UT | US-SIG-002 | UF-SIG-002 | planned |
| IT-SIG-002 | IT | US-SIG-002 | UF-SIG-002 | planned |
| E2E-SIG-002 | E2E | US-SIG-002 | UF-SIG-002 | planned |
| K6-SIG-002 | K6 | US-SIG-002 | UF-SIG-002 | planned |

Semua baris adalah rancangan uji. Bukti runtime belum tersedia. Ambang performa ditetapkan setelah baseline terukur.
