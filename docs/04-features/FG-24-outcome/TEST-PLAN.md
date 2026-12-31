# FG-24 · Rencana pengujian

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- **Unit**: validasi membandingkan hasil tindakan dengan target, aturan BR-OUT-001, konflik versi, dan idempotency key.
- **Integrasi**: constraint persistence, isolasi tenant, transaksi atomik, dan dependensi FG-23, FG-17.
- **E2E**: jalankan [UF-OUT-001](USER-FLOWS.md) sebagai analis; pastikan evaluasi mencatat selisih dan jendela pengukuran terlihat setelah pembacaan ulang.
- **Keamanan**: aktor tanpa izin/tenant salah tidak mendapat data atau efek samping.
- **Performa**: tentukan baseline dan volume realistis sebelum ambang p95; angka target belum dibuktikan.

Sumber skenario: [core.feature](bdd/core.feature). Hasil runtime belum tersedia.

## Kasus terdaftar

| ID | Jenis | Story | Flow | Status |
|---|---|---|---|---|
| UT-OUT-001 | UT | US-OUT-001 | UF-OUT-001 | planned |
| IT-OUT-001 | IT | US-OUT-001 | UF-OUT-001 | planned |
| E2E-OUT-001 | E2E | US-OUT-001 | UF-OUT-001 | planned |
| K6-OUT-001 | K6 | US-OUT-001 | UF-OUT-001 | planned |
| UT-OUT-002 | UT | US-OUT-002 | UF-OUT-002 | planned |
| IT-OUT-002 | IT | US-OUT-002 | UF-OUT-002 | planned |
| E2E-OUT-002 | E2E | US-OUT-002 | UF-OUT-002 | planned |
| K6-OUT-002 | K6 | US-OUT-002 | UF-OUT-002 | planned |

Semua baris adalah rancangan uji. Bukti runtime belum tersedia. Ambang performa ditetapkan setelah baseline terukur.
