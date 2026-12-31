# FG-12 · Rencana pengujian

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- **Unit**: validasi mencatat nama dan kode pelanggan, aturan BR-CUS-001, konflik versi, dan idempotency key.
- **Integrasi**: constraint persistence, isolasi tenant, transaksi atomik, dan dependensi FG-04.
- **E2E**: jalankan [UF-CUS-001](USER-FLOWS.md) sebagai staf penjualan; pastikan kode dapat dicari dalam ruang kerja terlihat setelah pembacaan ulang.
- **Keamanan**: aktor tanpa izin/tenant salah tidak mendapat data atau efek samping.
- **Performa**: tentukan baseline dan volume realistis sebelum ambang p95; angka target belum dibuktikan.

Sumber skenario: [core.feature](bdd/core.feature). Hasil runtime belum tersedia.

## Kasus terdaftar

| ID | Jenis | Story | Flow | Status |
|---|---|---|---|---|
| UT-CUS-001 | UT | US-CUS-001 | UF-CUS-001 | planned |
| IT-CUS-001 | IT | US-CUS-001 | UF-CUS-001 | planned |
| E2E-CUS-001 | E2E | US-CUS-001 | UF-CUS-001 | planned |
| K6-CUS-001 | K6 | US-CUS-001 | UF-CUS-001 | planned |
| UT-CUS-002 | UT | US-CUS-002 | UF-CUS-002 | planned |
| IT-CUS-002 | IT | US-CUS-002 | UF-CUS-002 | planned |
| E2E-CUS-002 | E2E | US-CUS-002 | UF-CUS-002 | planned |
| K6-CUS-002 | K6 | US-CUS-002 | UF-CUS-002 | planned |

Semua baris adalah rancangan uji. Bukti runtime belum tersedia. Ambang performa ditetapkan setelah baseline terukur.
