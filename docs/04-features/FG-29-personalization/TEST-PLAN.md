# FG-29 · Rencana pengujian

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- **Unit**: validasi memilih urutan kartu ringkasan, aturan BR-PER-001, konflik versi, dan idempotency key.
- **Integrasi**: constraint persistence, isolasi tenant, transaksi atomik, dan dependensi FG-28.
- **E2E**: jalankan [UF-PER-001](USER-FLOWS.md) sebagai anggota; pastikan urutan tersimpan hanya untuk akun sendiri terlihat setelah pembacaan ulang.
- **Keamanan**: aktor tanpa izin/tenant salah tidak mendapat data atau efek samping.
- **Performa**: tentukan baseline dan volume realistis sebelum ambang p95; angka target belum dibuktikan.

Sumber skenario: [core.feature](bdd/core.feature). Hasil runtime belum tersedia.

## Kasus terdaftar

| ID | Jenis | Story | Flow | Status |
|---|---|---|---|---|
| UT-PER-001 | UT | US-PER-001 | UF-PER-001 | planned |
| IT-PER-001 | IT | US-PER-001 | UF-PER-001 | planned |
| E2E-PER-001 | E2E | US-PER-001 | UF-PER-001 | planned |
| K6-PER-001 | K6 | US-PER-001 | UF-PER-001 | planned |
| UT-PER-002 | UT | US-PER-002 | UF-PER-002 | planned |
| IT-PER-002 | IT | US-PER-002 | UF-PER-002 | planned |
| E2E-PER-002 | E2E | US-PER-002 | UF-PER-002 | planned |
| K6-PER-002 | K6 | US-PER-002 | UF-PER-002 | planned |

Semua baris adalah rancangan uji. Bukti runtime belum tersedia. Ambang performa ditetapkan setelah baseline terukur.
