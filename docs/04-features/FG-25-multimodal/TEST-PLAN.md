# FG-25 · Rencana pengujian

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- **Unit**: validasi mengunggah foto nota, aturan BR-MED-001, konflik versi, dan idempotency key.
- **Integrasi**: constraint persistence, isolasi tenant, transaksi atomik, dan dependensi FG-04.
- **E2E**: jalankan [UF-MED-001](USER-FLOWS.md) sebagai operator; pastikan pratinjau menunggu konfirmasi tanpa pembukuan terlihat setelah pembacaan ulang.
- **Keamanan**: aktor tanpa izin/tenant salah tidak mendapat data atau efek samping.
- **Performa**: tentukan baseline dan volume realistis sebelum ambang p95; angka target belum dibuktikan.

Sumber skenario: [core.feature](bdd/core.feature). Hasil runtime belum tersedia.

## Kasus terdaftar

| ID | Jenis | Story | Flow | Status |
|---|---|---|---|---|
| UT-MED-001 | UT | US-MED-001 | UF-MED-001 | planned |
| IT-MED-001 | IT | US-MED-001 | UF-MED-001 | planned |
| E2E-MED-001 | E2E | US-MED-001 | UF-MED-001 | planned |
| K6-MED-001 | K6 | US-MED-001 | UF-MED-001 | planned |
| UT-MED-002 | UT | US-MED-002 | UF-MED-002 | planned |
| IT-MED-002 | IT | US-MED-002 | UF-MED-002 | planned |
| E2E-MED-002 | E2E | US-MED-002 | UF-MED-002 | planned |
| K6-MED-002 | K6 | US-MED-002 | UF-MED-002 | planned |

Semua baris adalah rancangan uji. Bukti runtime belum tersedia. Ambang performa ditetapkan setelah baseline terukur.
