# FG-23 · Rencana pengujian

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- **Unit**: validasi menjalankan usulan yang disetujui, aturan BR-EXE-001, konflik versi, dan idempotency key.
- **Integrasi**: constraint persistence, isolasi tenant, transaksi atomik, dan dependensi FG-22.
- **E2E**: jalankan [UF-EXE-001](USER-FLOWS.md) sebagai operator; pastikan satu pekerjaan memiliki bukti hasil untuk versi tersebut terlihat setelah pembacaan ulang.
- **Keamanan**: aktor tanpa izin/tenant salah tidak mendapat data atau efek samping.
- **Performa**: tentukan baseline dan volume realistis sebelum ambang p95; angka target belum dibuktikan.

Sumber skenario: [core.feature](bdd/core.feature). Hasil runtime belum tersedia.

## Kasus terdaftar

| ID | Jenis | Story | Flow | Status |
|---|---|---|---|---|
| UT-EXE-001 | UT | US-EXE-001 | UF-EXE-001 | planned |
| IT-EXE-001 | IT | US-EXE-001 | UF-EXE-001 | planned |
| E2E-EXE-001 | E2E | US-EXE-001 | UF-EXE-001 | planned |
| K6-EXE-001 | K6 | US-EXE-001 | UF-EXE-001 | planned |
| UT-EXE-002 | UT | US-EXE-002 | UF-EXE-002 | planned |
| IT-EXE-002 | IT | US-EXE-002 | UF-EXE-002 | planned |
| E2E-EXE-002 | E2E | US-EXE-002 | UF-EXE-002 | planned |
| K6-EXE-002 | K6 | US-EXE-002 | UF-EXE-002 | planned |

Semua baris adalah rancangan uji. Bukti runtime belum tersedia. Ambang performa ditetapkan setelah baseline terukur.
