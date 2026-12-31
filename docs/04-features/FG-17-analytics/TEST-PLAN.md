# FG-17 · Rencana pengujian

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- **Unit**: validasi menghitung omzet pesanan terpenuhi per hari, aturan BR-ANA-001, konflik versi, dan idempotency key.
- **Integrasi**: constraint persistence, isolasi tenant, transaksi atomik, dan dependensi FG-10, FG-16.
- **E2E**: jalankan [UF-ANA-001](USER-FLOWS.md) sebagai analis; pastikan hasil mengecualikan pesanan batal terlihat setelah pembacaan ulang.
- **Keamanan**: aktor tanpa izin/tenant salah tidak mendapat data atau efek samping.
- **Performa**: tentukan baseline dan volume realistis sebelum ambang p95; angka target belum dibuktikan.

Sumber skenario: [core.feature](bdd/core.feature). Hasil runtime belum tersedia.

## Kasus terdaftar

| ID | Jenis | Story | Flow | Status |
|---|---|---|---|---|
| UT-ANA-001 | UT | US-ANA-001 | UF-ANA-001 | planned |
| IT-ANA-001 | IT | US-ANA-001 | UF-ANA-001 | planned |
| E2E-ANA-001 | E2E | US-ANA-001 | UF-ANA-001 | planned |
| K6-ANA-001 | K6 | US-ANA-001 | UF-ANA-001 | planned |
| UT-ANA-002 | UT | US-ANA-002 | UF-ANA-002 | planned |
| IT-ANA-002 | IT | US-ANA-002 | UF-ANA-002 | planned |
| E2E-ANA-002 | E2E | US-ANA-002 | UF-ANA-002 | planned |
| K6-ANA-002 | K6 | US-ANA-002 | UF-ANA-002 | planned |

Semua baris adalah rancangan uji. Bukti runtime belum tersedia. Ambang performa ditetapkan setelah baseline terukur.
