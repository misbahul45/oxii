# FG-26 · Rencana pengujian

- **Unit**: validasi menerbitkan revisi panduan retur, aturan BR-KNO-001, konflik versi, dan idempotency key.
- **Integrasi**: constraint persistence, isolasi tenant, transaksi atomik, dan dependensi FG-04.
- **E2E**: jalankan [UF-KNO-001](USER-FLOWS.md) sebagai editor; pastikan pencarian mengutip versi yang diterbitkan terlihat setelah pembacaan ulang.
- **Keamanan**: aktor tanpa izin/tenant salah tidak mendapat data atau efek samping.
- **Performa**: tentukan baseline dan volume realistis sebelum ambang p95; angka target belum dibuktikan.

Sumber skenario: [core.feature](bdd/core.feature). Hasil runtime belum tersedia.

## Kasus terdaftar

| ID | Jenis | Story | Flow | Status |
|---|---|---|---|---|
| UT-KNO-001 | UT | US-KNO-001 | UF-KNO-001 | planned |
| IT-KNO-001 | IT | US-KNO-001 | UF-KNO-001 | planned |
| E2E-KNO-001 | E2E | US-KNO-001 | UF-KNO-001 | planned |
| K6-KNO-001 | K6 | US-KNO-001 | UF-KNO-001 | planned |
| UT-KNO-002 | UT | US-KNO-002 | UF-KNO-002 | planned |
| IT-KNO-002 | IT | US-KNO-002 | UF-KNO-002 | planned |
| E2E-KNO-002 | E2E | US-KNO-002 | UF-KNO-002 | planned |
| K6-KNO-002 | K6 | US-KNO-002 | UF-KNO-002 | planned |

Semua baris adalah rancangan uji. Bukti runtime belum tersedia. Ambang performa ditetapkan setelah baseline terukur.
