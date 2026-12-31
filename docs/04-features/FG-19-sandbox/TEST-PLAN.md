# FG-19 · Rencana pengujian

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- **Unit**: validasi menguji kenaikan harga sepuluh persen, aturan BR-SIM-001, konflik versi, dan idempotency key.
- **Integrasi**: constraint persistence, isolasi tenant, transaksi atomik, dan dependensi FG-18.
- **E2E**: jalankan [UF-SIM-001](USER-FLOWS.md) sebagai pemilik; pastikan selisih margin tampil tanpa mengubah harga aktif terlihat setelah pembacaan ulang.
- **Keamanan**: aktor tanpa izin/tenant salah tidak mendapat data atau efek samping.
- **Performa**: tentukan baseline dan volume realistis sebelum ambang p95; angka target belum dibuktikan.

Sumber skenario: [core.feature](bdd/core.feature). Hasil runtime belum tersedia.

## Kasus terdaftar

| ID | Jenis | Story | Flow | Status |
|---|---|---|---|---|
| UT-SIM-001 | UT | US-SIM-001 | UF-SIM-001 | planned |
| IT-SIM-001 | IT | US-SIM-001 | UF-SIM-001 | planned |
| E2E-SIM-001 | E2E | US-SIM-001 | UF-SIM-001 | planned |
| K6-SIM-001 | K6 | US-SIM-001 | UF-SIM-001 | planned |
| UT-SIM-002 | UT | US-SIM-002 | UF-SIM-002 | planned |
| IT-SIM-002 | IT | US-SIM-002 | UF-SIM-002 | planned |
| E2E-SIM-002 | E2E | US-SIM-002 | UF-SIM-002 | planned |
| K6-SIM-002 | K6 | US-SIM-002 | UF-SIM-002 | planned |

Semua baris adalah rancangan uji. Bukti runtime belum tersedia. Ambang performa ditetapkan setelah baseline terukur.
