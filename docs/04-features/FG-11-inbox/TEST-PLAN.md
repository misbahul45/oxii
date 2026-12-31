# FG-11 · Rencana pengujian

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- **Unit**: validasi menautkan percakapan ke pelanggan, aturan BR-INB-001, konflik versi, dan idempotency key.
- **Integrasi**: constraint persistence, isolasi tenant, transaksi atomik, dan dependensi FG-12.
- **E2E**: jalankan [UF-INB-001](USER-FLOWS.md) sebagai staf penjualan; pastikan riwayat tampil pada satu pelanggan yang dipilih terlihat setelah pembacaan ulang.
- **Keamanan**: aktor tanpa izin/tenant salah tidak mendapat data atau efek samping.
- **Performa**: tentukan baseline dan volume realistis sebelum ambang p95; angka target belum dibuktikan.

Sumber skenario: [core.feature](bdd/core.feature). Hasil runtime belum tersedia.

## Kasus terdaftar

| ID | Jenis | Story | Flow | Status |
|---|---|---|---|---|
| UT-INB-001 | UT | US-INB-001 | UF-INB-001 | planned |
| IT-INB-001 | IT | US-INB-001 | UF-INB-001 | planned |
| E2E-INB-001 | E2E | US-INB-001 | UF-INB-001 | planned |
| K6-INB-001 | K6 | US-INB-001 | UF-INB-001 | planned |
| UT-INB-002 | UT | US-INB-002 | UF-INB-002 | planned |
| IT-INB-002 | IT | US-INB-002 | UF-INB-002 | planned |
| E2E-INB-002 | E2E | US-INB-002 | UF-INB-002 | planned |
| K6-INB-002 | K6 | US-INB-002 | UF-INB-002 | planned |

Semua baris adalah rancangan uji. Bukti runtime belum tersedia. Ambang performa ditetapkan setelah baseline terukur.
