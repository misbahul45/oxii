# FG-08 · Rencana pengujian

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- **Unit**: validasi mencatat harga pesaing beserta sumber, aturan BR-MKT-001, konflik versi, dan idempotency key.
- **Integrasi**: constraint persistence, isolasi tenant, transaksi atomik, dan dependensi FG-04.
- **E2E**: jalankan [UF-MKT-001](USER-FLOWS.md) sebagai analis; pastikan observasi menampilkan tanggal dan asal harga terlihat setelah pembacaan ulang.
- **Keamanan**: aktor tanpa izin/tenant salah tidak mendapat data atau efek samping.
- **Performa**: tentukan baseline dan volume realistis sebelum ambang p95; angka target belum dibuktikan.

Sumber skenario: [core.feature](bdd/core.feature). Hasil runtime belum tersedia.

## Kasus terdaftar

| ID | Jenis | Story | Flow | Status |
|---|---|---|---|---|
| UT-MKT-001 | UT | US-MKT-001 | UF-MKT-001 | planned |
| IT-MKT-001 | IT | US-MKT-001 | UF-MKT-001 | planned |
| E2E-MKT-001 | E2E | US-MKT-001 | UF-MKT-001 | planned |
| K6-MKT-001 | K6 | US-MKT-001 | UF-MKT-001 | planned |
| UT-MKT-002 | UT | US-MKT-002 | UF-MKT-002 | planned |
| IT-MKT-002 | IT | US-MKT-002 | UF-MKT-002 | planned |
| E2E-MKT-002 | E2E | US-MKT-002 | UF-MKT-002 | planned |
| K6-MKT-002 | K6 | US-MKT-002 | UF-MKT-002 | planned |

Semua baris adalah rancangan uji. Bukti runtime belum tersedia. Ambang performa ditetapkan setelah baseline terukur.
