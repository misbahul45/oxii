# FG-33 · Rencana pengujian

- **Unit**: validasi mengundang anggota dengan peran terbatas, aturan BR-TEM-001, konflik versi, dan idempotency key.
- **Integrasi**: constraint persistence, isolasi tenant, transaksi atomik, dan dependensi FG-04.
- **E2E**: jalankan [UF-TEM-001](USER-FLOWS.md) sebagai pemilik; pastikan undangan berlaku sekali dan memiliki tenggat terlihat setelah pembacaan ulang.
- **Keamanan**: aktor tanpa izin/tenant salah tidak mendapat data atau efek samping.
- **Performa**: tentukan baseline dan volume realistis sebelum ambang p95; angka target belum dibuktikan.

Sumber skenario: [core.feature](bdd/core.feature). Hasil runtime belum tersedia.

## Kasus terdaftar

| ID | Jenis | Story | Flow | Status |
|---|---|---|---|---|
| UT-TEM-001 | UT | US-TEM-001 | UF-TEM-001 | planned |
| IT-TEM-001 | IT | US-TEM-001 | UF-TEM-001 | planned |
| E2E-TEM-001 | E2E | US-TEM-001 | UF-TEM-001 | planned |
| K6-TEM-001 | K6 | US-TEM-001 | UF-TEM-001 | planned |
| UT-TEM-002 | UT | US-TEM-002 | UF-TEM-002 | planned |
| IT-TEM-002 | IT | US-TEM-002 | UF-TEM-002 | planned |
| E2E-TEM-002 | E2E | US-TEM-002 | UF-TEM-002 | planned |
| K6-TEM-002 | K6 | US-TEM-002 | UF-TEM-002 | planned |

Semua baris adalah rancangan uji. Bukti runtime belum tersedia. Ambang performa ditetapkan setelah baseline terukur.
