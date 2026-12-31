# FG-34 · Rencana pengujian

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- **Unit**: validasi menetapkan batas persetujuan pengeluaran, aturan BR-POL-001, konflik versi, dan idempotency key.
- **Integrasi**: constraint persistence, isolasi tenant, transaksi atomik, dan dependensi FG-04.
- **E2E**: jalankan [UF-POL-001](USER-FLOWS.md) sebagai pemilik; pastikan versi kebijakan baru berlaku untuk usulan berikutnya terlihat setelah pembacaan ulang.
- **Keamanan**: aktor tanpa izin/tenant salah tidak mendapat data atau efek samping.
- **Performa**: tentukan baseline dan volume realistis sebelum ambang p95; angka target belum dibuktikan.

Sumber skenario: [core.feature](bdd/core.feature). Hasil runtime belum tersedia.

## Kasus terdaftar

| ID | Jenis | Story | Flow | Status |
|---|---|---|---|---|
| UT-POL-001 | UT | US-POL-001 | UF-POL-001 | planned |
| IT-POL-001 | IT | US-POL-001 | UF-POL-001 | planned |
| E2E-POL-001 | E2E | US-POL-001 | UF-POL-001 | planned |
| K6-POL-001 | K6 | US-POL-001 | UF-POL-001 | planned |
| UT-POL-002 | UT | US-POL-002 | UF-POL-002 | planned |
| IT-POL-002 | IT | US-POL-002 | UF-POL-002 | planned |
| E2E-POL-002 | E2E | US-POL-002 | UF-POL-002 | planned |
| K6-POL-002 | K6 | US-POL-002 | UF-POL-002 | planned |

Semua baris adalah rancangan uji. Bukti runtime belum tersedia. Ambang performa ditetapkan setelah baseline terukur.
