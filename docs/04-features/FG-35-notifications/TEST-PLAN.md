# FG-35 · Rencana pengujian

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- **Unit**: validasi menandai pemberitahuan sebagai dibaca, aturan BR-NTF-001, konflik versi, dan idempotency key.
- **Integrasi**: constraint persistence, isolasi tenant, transaksi atomik, dan dependensi FG-04.
- **E2E**: jalankan [UF-NTF-001](USER-FLOWS.md) sebagai anggota; pastikan jumlah belum dibaca berkurang sekali terlihat setelah pembacaan ulang.
- **Keamanan**: aktor tanpa izin/tenant salah tidak mendapat data atau efek samping.
- **Performa**: tentukan baseline dan volume realistis sebelum ambang p95; angka target belum dibuktikan.

Sumber skenario: [core.feature](bdd/core.feature). Hasil runtime belum tersedia.

## Kasus terdaftar

| ID | Jenis | Story | Flow | Status |
|---|---|---|---|---|
| UT-NTF-001 | UT | US-NTF-001 | UF-NTF-001 | planned |
| IT-NTF-001 | IT | US-NTF-001 | UF-NTF-001 | planned |
| E2E-NTF-001 | E2E | US-NTF-001 | UF-NTF-001 | planned |
| K6-NTF-001 | K6 | US-NTF-001 | UF-NTF-001 | planned |
| UT-NTF-002 | UT | US-NTF-002 | UF-NTF-002 | planned |
| IT-NTF-002 | IT | US-NTF-002 | UF-NTF-002 | planned |
| E2E-NTF-002 | E2E | US-NTF-002 | UF-NTF-002 | planned |
| K6-NTF-002 | K6 | US-NTF-002 | UF-NTF-002 | planned |

Semua baris adalah rancangan uji. Bukti runtime belum tersedia. Ambang performa ditetapkan setelah baseline terukur.
