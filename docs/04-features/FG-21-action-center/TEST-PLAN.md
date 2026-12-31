# FG-21 · Rencana pengujian

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- **Unit**: validasi mengajukan perubahan harga beserta alasan, aturan BR-ACT-001, konflik versi, dan idempotency key.
- **Integrasi**: constraint persistence, isolasi tenant, transaksi atomik, dan dependensi FG-04.
- **E2E**: jalankan [UF-ACT-001](USER-FLOWS.md) sebagai manajer; pastikan usulan berversi menunggu keputusan tanpa efek eksternal terlihat setelah pembacaan ulang.
- **Keamanan**: aktor tanpa izin/tenant salah tidak mendapat data atau efek samping.
- **Performa**: tentukan baseline dan volume realistis sebelum ambang p95; angka target belum dibuktikan.

Sumber skenario: [core.feature](bdd/core.feature). Hasil runtime belum tersedia.

## Kasus terdaftar

| ID | Jenis | Story | Flow | Status |
|---|---|---|---|---|
| UT-ACT-001 | UT | US-ACT-001 | UF-ACT-001 | planned |
| IT-ACT-001 | IT | US-ACT-001 | UF-ACT-001 | planned |
| E2E-ACT-001 | E2E | US-ACT-001 | UF-ACT-001 | planned |
| K6-ACT-001 | K6 | US-ACT-001 | UF-ACT-001 | planned |
| UT-ACT-002 | UT | US-ACT-002 | UF-ACT-002 | planned |
| IT-ACT-002 | IT | US-ACT-002 | UF-ACT-002 | planned |
| E2E-ACT-002 | E2E | US-ACT-002 | UF-ACT-002 | planned |
| K6-ACT-002 | K6 | US-ACT-002 | UF-ACT-002 | planned |

Semua baris adalah rancangan uji. Bukti runtime belum tersedia. Ambang performa ditetapkan setelah baseline terukur.
