# FG-18 · Rencana pengujian

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- **Unit**: validasi membekukan kondisi bisnis per tanggal, aturan BR-TWN-001, konflik versi, dan idempotency key.
- **Integrasi**: constraint persistence, isolasi tenant, transaksi atomik, dan dependensi FG-17.
- **E2E**: jalankan [UF-TWN-001](USER-FLOWS.md) sebagai analis; pastikan snapshot mencatat versi metrik dan waktu potong terlihat setelah pembacaan ulang.
- **Keamanan**: aktor tanpa izin/tenant salah tidak mendapat data atau efek samping.
- **Performa**: tentukan baseline dan volume realistis sebelum ambang p95; angka target belum dibuktikan.

Sumber skenario: [core.feature](bdd/core.feature). Hasil runtime belum tersedia.

## Kasus terdaftar

| ID | Jenis | Story | Flow | Status |
|---|---|---|---|---|
| UT-TWN-001 | UT | US-TWN-001 | UF-TWN-001 | planned |
| IT-TWN-001 | IT | US-TWN-001 | UF-TWN-001 | planned |
| E2E-TWN-001 | E2E | US-TWN-001 | UF-TWN-001 | planned |
| K6-TWN-001 | K6 | US-TWN-001 | UF-TWN-001 | planned |
| UT-TWN-002 | UT | US-TWN-002 | UF-TWN-002 | planned |
| IT-TWN-002 | IT | US-TWN-002 | UF-TWN-002 | planned |
| E2E-TWN-002 | E2E | US-TWN-002 | UF-TWN-002 | planned |
| K6-TWN-002 | K6 | US-TWN-002 | UF-TWN-002 | planned |

Semua baris adalah rancangan uji. Bukti runtime belum tersedia. Ambang performa ditetapkan setelah baseline terukur.
