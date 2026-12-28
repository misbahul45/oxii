# FG-02 · Rencana pengujian

- **Unit**: validasi mendaftarkan email dan sandi, aturan BR-AUT-001, konflik versi, dan idempotency key.
- **Integrasi**: constraint persistence, isolasi tenant, transaksi atomik, dan dependensi Tidak ada prasyarat fitur bisnis..
- **E2E**: jalankan [UF-AUT-001](USER-FLOWS.md) sebagai pemilik; pastikan akun menunggu verifikasi email terlihat setelah pembacaan ulang.
- **Keamanan**: aktor tanpa izin/tenant salah tidak mendapat data atau efek samping.
- **Performa**: tentukan baseline dan volume realistis sebelum ambang p95; angka target belum dibuktikan.

Sumber skenario: [core.feature](bdd/core.feature). Hasil runtime belum tersedia.

## Kasus terdaftar

| ID | Jenis | Story | Flow | Status |
|---|---|---|---|---|
| UT-AUT-001 | UT | US-AUT-001 | UF-AUT-001 | planned |
| IT-AUT-001 | IT | US-AUT-001 | UF-AUT-001 | planned |
| E2E-AUT-001 | E2E | US-AUT-001 | UF-AUT-001 | planned |
| K6-AUT-001 | K6 | US-AUT-001 | UF-AUT-001 | planned |
| UT-AUT-002 | UT | US-AUT-002 | UF-AUT-002 | planned |
| IT-AUT-002 | IT | US-AUT-002 | UF-AUT-002 | planned |
| E2E-AUT-002 | E2E | US-AUT-002 | UF-AUT-002 | planned |
| K6-AUT-002 | K6 | US-AUT-002 | UF-AUT-002 | planned |
| UT-AUT-003 | UT | US-AUT-003 | UF-AUT-003 | planned |
| IT-AUT-003 | IT | US-AUT-003 | UF-AUT-003 | planned |
| E2E-AUT-003 | E2E | US-AUT-003 | UF-AUT-003 | planned |
| K6-AUT-003 | K6 | US-AUT-003 | UF-AUT-003 | planned |
| UT-AUT-004 | UT | US-AUT-004 | UF-AUT-004 | planned |
| IT-AUT-004 | IT | US-AUT-004 | UF-AUT-004 | planned |
| E2E-AUT-004 | E2E | US-AUT-004 | UF-AUT-004 | planned |
| K6-AUT-004 | K6 | US-AUT-004 | UF-AUT-004 | planned |
| UT-AUT-005 | UT | US-AUT-005 | UF-AUT-005 | planned |
| IT-AUT-005 | IT | US-AUT-005 | UF-AUT-005 | planned |
| E2E-AUT-005 | E2E | US-AUT-005 | UF-AUT-005 | planned |
| K6-AUT-005 | K6 | US-AUT-005 | UF-AUT-005 | planned |
| UT-AUT-006 | UT | US-AUT-006 | UF-AUT-006 | planned |
| IT-AUT-006 | IT | US-AUT-006 | UF-AUT-006 | planned |
| E2E-AUT-006 | E2E | US-AUT-006 | UF-AUT-006 | planned |
| K6-AUT-006 | K6 | US-AUT-006 | UF-AUT-006 | planned |

Semua baris adalah rancangan uji. Bukti runtime belum tersedia. Ambang performa ditetapkan setelah baseline terukur.
