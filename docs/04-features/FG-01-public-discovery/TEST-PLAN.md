# FG-01 · Rencana pengujian

Pengunjung melihat harga per bisnis. Pendaftaran selalu menghasilkan USER.

- **Unit**: validasi membuka ringkasan produk, aturan BR-PUB-001, konflik versi, dan idempotency key.
- **Integrasi**: constraint persistence, isolasi tenant, transaksi atomik, dan dependensi Tidak ada prasyarat fitur bisnis..
- **E2E**: jalankan [UF-PUB-001](USER-FLOWS.md) sebagai pengunjung; pastikan tautan pendaftaran tampil tanpa sesi terlihat setelah pembacaan ulang.
- **Keamanan**: aktor tanpa izin/tenant salah tidak mendapat data atau efek samping.
- **Performa**: tentukan baseline dan volume realistis sebelum ambang p95; angka target belum dibuktikan.

Sumber skenario: [core.feature](bdd/core.feature). Hasil runtime belum tersedia.

## Kasus terdaftar

| ID | Jenis | Story | Flow | Status |
|---|---|---|---|---|
| UT-PUB-001 | UT | US-PUB-001 | UF-PUB-001 | planned |
| IT-PUB-001 | IT | US-PUB-001 | UF-PUB-001 | planned |
| E2E-PUB-001 | E2E | US-PUB-001 | UF-PUB-001 | planned |
| K6-PUB-001 | K6 | US-PUB-001 | UF-PUB-001 | planned |
| UT-PUB-002 | UT | US-PUB-002 | UF-PUB-002 | planned |
| IT-PUB-002 | IT | US-PUB-002 | UF-PUB-002 | planned |
| E2E-PUB-002 | E2E | US-PUB-002 | UF-PUB-002 | planned |
| K6-PUB-002 | K6 | US-PUB-002 | UF-PUB-002 | planned |

Semua baris adalah rancangan uji. Bukti runtime belum tersedia. Ambang performa ditetapkan setelah baseline terukur.
