# FG-22 · Rencana pengujian

- **Unit**: validasi menyetujui versi usulan yang ditampilkan, aturan BR-APR-001, konflik versi, dan idempotency key.
- **Integrasi**: constraint persistence, isolasi tenant, transaksi atomik, dan dependensi FG-21, FG-34.
- **E2E**: jalankan [UF-APR-001](USER-FLOWS.md) sebagai penyetuju; pastikan keputusan terikat pada versi dan identitas penyetuju terlihat setelah pembacaan ulang.
- **Keamanan**: aktor tanpa izin/tenant salah tidak mendapat data atau efek samping.
- **Performa**: tentukan baseline dan volume realistis sebelum ambang p95; angka target belum dibuktikan.

Sumber skenario: [core.feature](bdd/core.feature). Hasil runtime belum tersedia.

## Kasus terdaftar

| ID | Jenis | Story | Flow | Status |
|---|---|---|---|---|
| UT-APR-001 | UT | US-APR-001 | UF-APR-001 | planned |
| IT-APR-001 | IT | US-APR-001 | UF-APR-001 | planned |
| E2E-APR-001 | E2E | US-APR-001 | UF-APR-001 | planned |
| K6-APR-001 | K6 | US-APR-001 | UF-APR-001 | planned |
| UT-APR-002 | UT | US-APR-002 | UF-APR-002 | planned |
| IT-APR-002 | IT | US-APR-002 | UF-APR-002 | planned |
| E2E-APR-002 | E2E | US-APR-002 | UF-APR-002 | planned |
| K6-APR-002 | K6 | US-APR-002 | UF-APR-002 | planned |

Semua baris adalah rancangan uji. Bukti runtime belum tersedia. Ambang performa ditetapkan setelah baseline terukur.
